#include "FLTheatre.h"
#include "FLAssets.h"
#include "FLFx.h"
#include "FLRig.h"
#include "FLScene.h"
#include "FLUnits.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "HAL/RunnableThread.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ReferenceSkeleton.h"
#include "Sound/SoundAttenuation.h"

using namespace FLAssets;

namespace
{
constexpr float Beat = 1 / 24.f;             // one picture of film
constexpr double Metre = 100;
const TCHAR* Codes[] = {TEXT("us"), TEXT("uk"), TEXT("ru"), TEXT("cn")};
/** Which of a nation's two men this is; Blender/film_battle.py chooses the same way. */
FString TroopOf(const FFLSoldier& S) { return FString::Printf(TEXT("%s%d"), Codes[S.Nation], S.Seed / 3 % 2); }
float Between(float A, float B, float T) { float D = FMath::Fmod(B - A, 360.f); if (D > 180) D -= 360; if (D < -180) D += 360; return A + D * T; }
FFLPose Mix(const FFLPose& A, const FFLPose& B, float T)
{
	FFLPose P = B; if (!A.bShow || FVector::DistSquared(A.Pos, B.Pos) > 9e6) return P;   // it was somewhere else altogether
	P.Pos = FMath::Lerp(A.Pos, B.Pos, T); P.Pop = FMath::Lerp(A.Pop, B.Pop, T); P.Rot = FQuat::Slerp(A.Rot, B.Rot, T); P.Body = FQuat::Slerp(A.Body, B.Body, T);
	P.Turret = Between(A.Turret, B.Turret, T); P.Recoil = FMath::Lerp(A.Recoil, B.Recoil, T); P.Travel = FMath::Lerp(A.Travel, B.Travel, T); P.Rotor = FMath::Lerp(A.Rotor, B.Rotor, T); P.Tumble = FMath::Lerp(A.Tumble, B.Tumble, T); P.Char = FMath::Lerp(A.Char, B.Char, T); return P;
}
FQuat Heading(const FFLFilm::FRound& R) { return R.bTurn ? R.Turn : FRotationMatrix::MakeFromXZ(R.Dir, FVector(0, .1, 1)).ToQuat(); }

/** For the battle that is played in advance: nothing is seen or heard. */
struct FQuietStage : IFLStage
{
	const FFLLand& L; explicit FQuietStage(const FFLLand& In) : L(In) {}
	virtual float Ground(double X, double Y) const override { return (float)L.Ground(X, Y); }
	virtual void Sound(const FString&, float, float) override {} virtual void Engine(const FString&, float) override {} virtual void Muzzle(const FVector&, const FVector&, float) override {} virtual void Explosion(const FVector&, float) override {} virtual void Spark(const FVector&, float) override {}
	virtual void Tracer(const FVector&, const FVector&, float, float) override {} virtual void Trail(const FVector&, float) override {} virtual void Dust(const FVector&, const FVector&, float) override {} virtual void Burn(const FVector&, float) override {} virtual void Jet(const FVector&, const FVector&, float) override {}
	virtual void Flame(const FVector&, const FVector&, float) override {} virtual void Wreck(const FVector&, float) override {} virtual void Far(const FVector&, float) override {} virtual void Results() override {}
};
}

/** Passes what the battle does on to the smoke, fire and sound of the big battlefield. Quiet while the film jumps over a dull stretch. */
struct FFLFieldStage : IFLStage
{
	AFLTheatre& T; explicit FFLFieldStage(AFLTheatre& In) : T(In) {}
	bool On() const { return !T.bMute && T.Fx; }
	virtual float Ground(double X, double Y) const override { return (float)T.Scout->Land.Ground(X, Y); }
	virtual void Sound(const FString&, float, float) override {}                  // engines are heard from the vehicles themselves
	virtual void SoundAt(const FVector& P, const FString& N, float V, float Pitch) override { if (On()) T.Sound(P, N, V, Pitch); }
	virtual void Engine(const FString&, float) override {}
	virtual void Muzzle(const FVector& P, const FVector& D, float S) override { if (On()) T.Fx->Muzzle(P, D, S); }
	virtual void Explosion(const FVector& P, float S) override { if (!On()) return; const float H = P.Z - Ground(P.X, P.Y); T.Fx->Explosion(P, S, H < 380 ? FMath::Max(H, 1.f) : 0); }
	virtual void Spark(const FVector& P, float S) override { if (On()) T.Fx->Spark(P, S); }
	virtual void Tracer(const FVector& A, const FVector& B, float L, float S) override { if (On()) T.Fx->Tracer(A, B, L, S); }
	virtual void Trail(const FVector& P, float S) override { if (On()) T.Fx->Trail(P, S); }
	virtual void Dust(const FVector& P, const FVector& V, float S) override { if (On()) T.Fx->Dust(P, V, S); }
	virtual void Burn(const FVector& P, float S) override { if (On()) T.Fx->Burn(P, S); }
	virtual void Jet(const FVector& P, const FVector& D, float S) override { if (On()) T.Fx->Jet(P, D, S); }
	virtual void Flame(const FVector& P, const FVector& D, float S) override { if (On()) T.Fx->Flame(P, D, S); }
	virtual void Wreck(const FVector& P, float S) override { if (On()) T.Fx->Wreck(P, S); }
	virtual void Far(const FVector& P, float S) override { if (On()) T.Fx->Far(P, S); }
	virtual void Results() override {}
};

// ---------- the battle in advance ----------
FFLScout::~FFLScout() { bStop = true; if (Thread) Thread->WaitForCompletion(); }
void FFLScout::Go() { if (Thread) { Thread->WaitForCompletion(); Thread.Reset(); } bDone = false; Thread.Reset(FRunnableThread::Create(this, TEXT("FLScout"), 8 * 1024 * 1024, TPri_BelowNormal)); if (!Thread) { Run(); } }
uint32 FFLScout::Run()
{
	if (!bPlayed)
	{
		bPlayed = true; if (!Land.Load(&Things)) { UE_LOG(LogTemp, Error, TEXT("Frontline Command: the battlefield (theatre.bin) could not be read")); bDone = true; return 0; }
		FQuietStage Quiet(Land); Played.Begin(&Quiet, &Land, Story, Seed); while (!bStop && !Played.Over() && Played.Clock < 1500) { Played.Step(Beat); Share = Played.Progress(); } bOk = true;
	}
	if (!bStop && bOk) { Director = FFLDirector(); Director.Plan(Played, &Land, Showing); FQuietStage Quiet(Land); FFLReplay Again; Again.Begin(&Quiet, &Land, Story, Seed, &Played.Book); if (!bStop) Director.Rehearse(Again, Played); }
	Share = 1; bDone = true; return 0;
}

// ---------- loading ----------
AFLTheatre::AFLTheatre() { PrimaryActorTick.bCanEverTick = false; USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }
void AFLTheatre::EndPlay(const EEndPlayReason::Type Reason) { Live.Reset(); Scout.Reset(); Super::EndPlay(Reason); }
void AFLTheatre::Forget()
{
	if (bOpen) Close(); Live.Reset(); Scout.Reset(); bReady = false; Was.Empty(); Rolled.Empty(); for (AFLRig* R : Rigs) if (R) R->Destroy(); Rigs.Empty(); for (AFLRig* R : Flying) if (R) R->Destroy(); Flying.Empty(); FlyingModel.Empty();
	for (FFLTrooper& M : Men) { if (M.Body) M.Body->DestroyComponent(); if (M.Weapon) M.Weapon->DestroyComponent(); } Men.Empty(); Loaded = FMath::Min(Loaded, 3);   // the battlefield itself is kept
}
void AFLTheatre::Prepare(const std::vector<FFLMoment>& Story, int32 InSeed)
{
	Forget(); if (Story.empty()) return; Seed = InSeed; Showing = FMath::Rand(); if (!bMoves) { bMoves = Moves.Load(); if (!bMoves) UE_LOG(LogTemp, Error, TEXT("Frontline Command: the soldiers' movements (moves.bin) could not be read")); }
	Scout = MakeShared<FFLScout>(); Scout->Story = Story; Scout->Seed = Seed; Scout->Showing = Showing; Scout->Go();
}
float AFLTheatre::Loading() const
{
	if (Ready()) return 1; if (!Scout) return 0; if (!Scout->bDone) return .5f * Scout->Share;
	const int32 All = Scout->Things.Num() + (int32)Scout->Played.Movers.size() + (int32)Scout->Played.Men.size() + 40; return .5f + .5f * FMath::Min(1.f, float(LoadThing + Rigs.Num() + Men.Num()) / All);
}
UHierarchicalInstancedStaticMeshComponent* AFLTheatre::Many(const FString& Name, const TArray<FTransform>& At, float Near, float Far, bool bShadow, bool bFarShadow)
{
	UStaticMesh* M = Mesh(Name); if (!M) return nullptr; UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(bShadow); C->bCastFarShadow = bFarShadow; if (!bShadow) { C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; } if (Far > 0) C->SetCullDistances((int32)Far, (int32)Far);
	if (Near > 0) if (UMaterialInstanceDynamic* I = C->CreateDynamicMaterialInstance(0)) I->SetScalarParameterValue(TEXT("Near"), Near);   // stands in for the full tree only from here on
	C->SetupAttachment(GetRootComponent()); C->RegisterComponent(); C->AddInstances(At, false, false); return C;
}
void AFLTheatre::Load()
{
	if (bReady || !Scout) return; const double Until = FPlatformTime::Seconds() + .010; auto Time = [Until] { return FPlatformTime::Seconds() < Until; };
	if (!Scout->bDone) return; if (!Scout->bOk) return;
	if (Loaded == 0)   // the ground, in tiles of 512 metres
	{
		SetActorHiddenInGame(true);
		for (int32 K = 0; K < 36; K++) { UStaticMeshComponent* C = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Land_%02d"), K))); C->SetRelativeLocation(FVector((-1536 + 512 * (K % 6 + .5)) * Metre, -(-1536 + 512 * (K / 6 + .5)) * Metre, 0)); C->SetCastShadow(false); }   // under a low sun its broad triangles only threw speckled patches of shadow on themselves; its slopes are shaded all the same
		Part(this, GetRootComponent(), Mesh(TEXT("LandFar")), nullptr, false); Part(this, GetRootComponent(), Mesh(TEXT("River")), nullptr, false);
		FFileHelper::LoadFileToArray(Green, *(FPaths::ProjectContentDir() / TEXT("Data/theatre_grass.bin"))); Loaded = 1; LoadThing = 0; return;
	}
	if (Loaded == 1)   // houses, trees, hedges, sandbags and stones
	{
		for (; LoadThing < Scout->Things.Num(); LoadThing++)
		{
			if (!Time()) return; const FFLThing& T = Scout->Things[LoadThing]; const FString& N = T.Mesh; const bool bTree = N.StartsWith(TEXT("Oak")) || N.StartsWith(TEXT("Ash"));
			if (N.StartsWith(TEXT("Wood"))) Many(N, T.At, 0, 0, false, false);
			else if (N.EndsWith(TEXT("Leaf")))
			{
				// close to, a full tree; further off one with a third of the leaves; in the distance two crossed pictures
				const bool bHedge = N == TEXT("HedgeLeaf"); const float A = bHedge ? 6000 : 7500, B = bHedge ? 110000 : 30000; Many(N, T.At, 0, A + 500, true, false); Many(N + TEXT("Mid"), T.At, A, B + (bHedge ? 0 : 800), true, !bHedge);
				if (!bHedge) { const bool bOak = N[0] == 'O'; TArray<FTransform> Far = T.At; const double K = bOak ? .90 : .80; for (FTransform& F : Far) F = FTransform(F.GetRotation(), F.GetLocation(), F.GetScale3D() * K); Many(bOak ? TEXT("Wood_0") : TEXT("Wood_1"), Far, B, 0, false, false); }
			}
			else if (bTree) Many(N, T.At, 0, 32000, true, false);
			else { const bool bPebble = N == TEXT("Stone_7") || N == TEXT("Stone_8") || N == TEXT("Stone_9"), bSmall = bPebble || N.StartsWith(TEXT("Bark")) || N.StartsWith(TEXT("Sandbag")) || N.StartsWith(TEXT("Stone")) || N.StartsWith(TEXT("Log")) || N == TEXT("Stump"); Many(N, T.At, 0, bPebble ? 12000 : bSmall ? 45000 : 0, !bPebble, N[0] == 'V'); }
		}
		Loaded = 2; return;
	}
	if (Loaded == 2)
	{
		for (int32 I = 0; I < 8; I++) { UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Mesh(FString::Printf(TEXT("Tuft_%d"), I % 4))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetupAttachment(GetRootComponent()); C->RegisterComponent(); Grass.Add(C); }
		auto Some = [this](const TCHAR* N) { UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Mesh(N)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(GetRootComponent()); C->RegisterComponent(); return C; }; Chutes = Some(TEXT("Chute")); Crates = Some(TEXT("Crate"));
		Fx = GetWorld()->SpawnActorDeferred<AFLFx>(AFLFx::StaticClass(), FTransform::Identity); Fx->Big = 4; Fx->bField = true; UGameplayStatics::FinishSpawningActor(Fx, FTransform::Identity); Fx->SetActorHiddenInGame(true); Fx->SetActorTickEnabled(false);
		Reach = NewObject<USoundAttenuation>(this); FSoundAttenuationSettings& A = Reach->Attenuation; A.bAttenuate = A.bSpatialize = true; A.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound; A.dBAttenuationAtMax = -40.f; A.AttenuationShape = EAttenuationShape::Sphere; A.AttenuationShapeExtents = FVector(1800.f); A.FalloffDistance = 160000.f; A.bAttenuateWithLPF = true; A.LPFRadiusMin = 6000.f; A.LPFRadiusMax = 120000.f; A.LPFFrequencyAtMin = 20000.f; A.LPFFrequencyAtMax = 900.f;   // far guns are only a rumble
		Loaded = 3; return;
	}
	const FFLReplay& R = Scout->Played;
	while (Rigs.Num() < (int32)R.Movers.size()) { if (!Time()) return; AFLRig* A = GetWorld()->SpawnActor<AFLRig>(); A->Setup(R.Movers[Rigs.Num()].Model); A->SetActorHiddenInGame(true); Rigs.Add(A); }
	while (Men.Num() < (int32)R.Men.size())
	{
		if (!Time()) return; const FFLSoldier& S = R.Men[Men.Num()]; FFLTrooper M; M.Code = TroopOf(S);
		M.Body = NewObject<UPoseableMeshComponent>(this); M.Body->SetMobility(EComponentMobility::Movable); M.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); M.Body->BoundsScale = 2.5f; M.Body->SetupAttachment(GetRootComponent()); M.Body->RegisterComponent(); M.Body->SetVisibility(false);
		M.Weapon = Part(this, GetRootComponent(), Mesh(FString(S.bLauncher ? TEXT("Launcher_") : TEXT("Rifle_")) + Codes[S.Nation])); M.Weapon->SetVisibility(false); Men.Add(M);
	}
	bReady = true;
}

// ---------- opening and closing ----------
void AFLTheatre::Hide(bool bHide) { SetActorHiddenInGame(bHide); if (Fx) { Fx->SetActorHiddenInGame(bHide); Fx->SetActorTickEnabled(!bHide); } if (bHide) { for (AFLRig* R : Rigs) if (R) R->SetActorHiddenInGame(true); for (AFLRig* R : Flying) if (R) R->SetActorHiddenInGame(true); } }
void AFLTheatre::Open(AFLScene* InScene, ACameraActor* InCamera)
{
	if (!bReady || !Scout->bDone) return; Scene = InScene; Camera = InCamera;
	Director = Scout->Director; Stage = MakeShared<FFLFieldStage>(*this); Live = MakeShared<FFLReplay>(); Live->Begin(Stage.Get(), &Scout->Land, Scout->Story, Seed, &Scout->Played.Book);
	bOpen = true; bPaused = bOver = bMute = false; Speed = 1; Rest = 0; SkipTo = -1; Dark = 1; View = EFLView::Film; Idle = 0; Clock = 0; Late.Empty(); Passed.Empty(); Was.Empty(); WasRounds.clear(); WasChutes.Empty(); Rolled.Empty(); GrassEye = MeadowEye = FVector(1e9); GrassAt.Empty(); for (FFLTrooper& M : Men) M.bNew = true;
	if (Scene) Scene->SetField(true); Hide(false); Fx->Clear(); if (Scene) Fx->SetSun(Scene->SunWay, Scene->SunSeen, Scene->SkySeen); High = 0; Tick24(true); Director.EnterFilm(); Lens = FFLLens(); Director.Film(*Live, 0, Lens); bCut = true; Show(1);
}
void AFLTheatre::Close()
{
	if (!bOpen) return; bOpen = false; Hide(true); for (UAudioComponent* A : Engines) if (A) { A->Stop(); A->DestroyComponent(); } Engines.Empty(); EngineOf.Empty(); if (Scene) Scene->SetField(false);
	if (APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0)) M->StopCameraFade();
	Live.Reset(); if (Scout) { Scout->Showing = Showing = Showing * 7919 + 104729; Scout->Go(); }   // the next showing gets a film of its own
}
void AFLTheatre::SetView(EFLView V) { if (V == View) return; View = V; SkipTo = -1; if (V == EFLView::Command) { if (Live) Director.EnterCommand(*Live, Lens); } else if (V == EFLView::Free) Director.EnterFree(Lens); else Director.EnterFilm(); }
int32 AFLTheatre::Losses(float& Since) const
{
	int32 N = 0; Since = 1e9f; if (!Live || SkipTo >= 0) return -1; for (const FFLReplay::FCue& C : Live->Cues) if ((C.Kind == FFLReplay::ECue::Kill && C.Mover >= 0 && Live->Movers[C.Mover].Drive != EFLDrive::Fixed) || C.Kind == FFLReplay::ECue::Down) { N++; Since = Live->Clock - C.When; } return N;
}
FString AFLTheatre::Caption() const { if (!Live || Live->Notes.empty()) return FString(); const FFLReplay::FNote& N = Live->Notes.back(); return Live->Clock - N.When < 3.6f ? N.Text : FString(); }
int32 AFLTheatre::CaptionOwner() const { return Live && !Live->Notes.empty() ? Live->Notes.back().Owner : 0; }

// ---------- time ----------
void AFLTheatre::Tick24(bool bLive)
{
	FFLReplay& R = *Live; Was.SetNum((int32)R.Movers.size()); for (int32 I = 0; I < Was.Num(); I++) Was[I] = R.Movers[I].Pose; WasRounds.assign(R.Rounds.GetData(), R.Rounds.GetData() + R.Rounds.Num()); bMute = !bLive; R.Step(Beat); bMute = false; Was.SetNum((int32)R.Movers.size()); Clock += Beat;
	if (!bLive) return;
	for (int32 I = 0; I < Men.Num() && I < (int32)R.Men.size(); I++)
	{
		const FFLSoldier& S = R.Men[I]; FFLTrooper& M = Men[I]; if (!S.bShow) { M.bShow = false; M.bNew = true; continue; }
		M.Lean += ((S.bDead || S.Do == EFLDo::Prone || S.Do == EFLDo::ProneFire ? 1.f : 0.f) - M.Lean) * .12f; if (S.bDead && S.DeadAge > 6 && M.bShow && !M.bNew) { M.Was = M.Is; M.WasAt = M.At; M.WasYaw = M.Yaw; continue; }   // he lies still
		const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(S.D.Y, S.D.X)); if (!M.bNew) { M.Was = M.Is; M.WasAt = M.At; M.WasYaw = M.Yaw; }
		if (bMoves) Moves.Pose(S, R.Clock, M.Is); M.At = S.At; M.Yaw = Yaw; if (M.bNew) { M.Was = M.Is; M.WasAt = M.At; M.WasYaw = Yaw; M.bNew = false; } M.bShow = true;
	}
}
void AFLTheatre::Step(float Dt)
{
	if (!bOpen || !Live) return; Dt = FMath::Min(Dt, .1f); FFLHands H; Input(Dt, H); APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0); const FFLLens Before = Lens;
	bOver = Live->Over(); const bool bFilm = View == EFLView::Film; float Rate = bPaused || bOver ? 0.f : (float)Speed; if (bFilm && !bPaused) Rate *= Director.Pace(Live->Clock);
	if (SkipTo >= 0)   // a dull stretch: the picture goes dark, the battle runs on unseen, and the film goes on where something happens
	{
		Dark = FMath::Min(1.f, Dark + Dt * 4); if (Eye) Eye->SetManualCameraFade(Dark, FLinearColor::Black, false); if (Dark < 1) { /* still fading: the battle goes on */ }
		else
		{
			const double Until = FPlatformTime::Seconds() + .03; const float Smoke = SkipTo - 5;   // the last seconds are played with their smoke, so that what burns is burning when the light comes back
			while (Live->Clock < SkipTo && !Live->Over() && FPlatformTime::Seconds() < Until) { const bool bSmoke = Live->Clock > Smoke; Tick24(bSmoke); if (bSmoke && Fx) Fx->Tick(Beat); }
			if (Live->Clock < SkipTo && !Live->Over()) return;
			SkipTo = -1; Late.Empty(); for (FFLTrooper& M : Men) M.bNew = true; Director.EnterFilm();
		}
	}
	else if (bFilm && !bPaused && !bOver) { const float To = Director.Next(Live->Clock); if (To > Live->Clock + 1.f) SkipTo = To; }
	if (SkipTo < 0 && Dark > 0) { Dark = FMath::Max(0.f, Dark - Dt * 1.6f); if (Eye) { if (Dark > 0) Eye->SetManualCameraFade(Dark, FLinearColor::Black, false); else Eye->StopCameraFade(); } }
	Rest += Dt * 24 * Rate; int32 Most = 10; while (Rest >= 1 && Most--) { Rest -= 1; Tick24(true); } if (Rest >= 1) Rest = 0; if (Fx) Fx->CustomTimeDilation = Rate;
	Director.Behind = bOver ? 0.f : (1 - FMath::Clamp(Rest, 0.f, 1.f)) * Beat; if (bFilm) Director.Film(*Live, Dt * FMath::Max(Rate, bPaused ? 0.f : .2f), Lens); else if (View == EFLView::Command) Director.Command(*Live, H, Dt, Lens); else Director.Free(*Live, H, Dt, Lens);
	const bool bJump = bCut || Lens.bCut || (Lens.Eye - Before.Eye).SizeSquared() > 9e6 * FMath::Max(1, Speed); bCut = false;
	if (Camera)
	{
		FRotator Way = (Lens.Look - Lens.Eye).Rotation(); Way.Roll = Lens.Roll; Camera->SetActorLocationAndRotation(Lens.Eye, Way); UCameraComponent* C = Camera->GetCameraComponent(); C->SetFieldOfView(Lens.Fov); FPostProcessSettings& P = C->PostProcessSettings; const bool bBlur = bFilm;
		P.bOverride_DepthOfFieldFocalDistance = P.bOverride_DepthOfFieldFstop = bBlur; P.DepthOfFieldFocalDistance = Lens.Focus; P.DepthOfFieldFstop = Lens.Stop; if (bJump && Eye) Eye->SetGameCameraCutThisFrame();
	}
	Show(bOver ? 1.f : FMath::Clamp(Rest, 0.f, 1.f)); Grow(bJump); ShowSounds(Dt * Rate); Light();
}
void AFLTheatre::Light()
{
	if (!Scene || !Scout) return; const double Up = FMath::Max(0.0, Lens.Eye.Z - Scout->Land.Ground(Lens.Eye.X, Lens.Eye.Y)), Want = FMath::Clamp(Up * 3.2, 26000.0, 90000.0); if (FMath::Abs(Want - High) > High * .15) { High = Want; Scene->SetShadowReach((float)Want); }   // from above, shadows have to reach further
}

// ---------- the picture ----------
void AFLTheatre::Show(float Part)
{
	FFLReplay& R = *Live; const FVector Eye = Lens.Eye; const double Wide = FMath::Tan(FMath::DegreesToRadians(Lens.Fov * .5)) / .364; Rolled.SetNumZeroed(FMath::Max(Rolled.Num(), Rigs.Num()));
	for (int32 I = 0; I < Rigs.Num(); I++)
	{
		if (!Rigs[I]) continue; if (I >= (int32)R.Movers.size() || I >= Was.Num()) { Rigs[I]->SetActorHiddenInGame(true); continue; }
		FFLPose P = Mix(Was[I], R.Movers[I].Pose, Part); P.bShow = P.bShow && !R.Movers[I].bOut; if (FVector::Dist(P.Pos, Eye) * Wide > 40000) P.Travel = Rolled[I]; else Rolled[I] = P.Travel;   // nobody sees track links turn at four hundred metres
		Rigs[I]->Pose(P);
	}
	TBitArray<> Used(false, Flying.Num()); const bool bSame = WasRounds.size() == (size_t)R.Rounds.Num();
	for (int32 I = 0; I < R.Rounds.Num(); I++)
	{
		const FFLFilm::FRound& X = R.Rounds[I]; int32 K = 0; while (K < Flying.Num() && (Used[K] || FlyingModel[K] != X.Model)) K++;
		if (K == Flying.Num()) { AFLRig* A = GetWorld()->SpawnActor<AFLRig>(); A->Setup(X.Model); Flying.Add(A); FlyingModel.Add(X.Model); Used.Add(false); }
		Used[K] = true; FFLPose P; P.bShow = true; P.Pos = X.Pos; P.Rot = Heading(X); P.Char = X.Char; P.Scale = X.Scale; P.Rotor = Clock * 620;
		if (bSame && WasRounds[I].Model == X.Model && FVector::DistSquared(WasRounds[I].Pos, X.Pos) < 2.5e7) { P.Pos = FMath::Lerp(WasRounds[I].Pos, X.Pos, Part); P.Rot = FQuat::Slerp(Heading(WasRounds[I]), P.Rot, Part); }
		Flying[K]->Pose(P);
	}
	for (int32 K = 0; K < Flying.Num(); K++) if (!Used[K]) Flying[K]->SetActorHiddenInGame(true);
	ShowMen(Part);
	// everything that comes down by parachute
	TArray<FTransform> Up, Box; for (int32 I = 0; I < Men.Num() && I < (int32)R.Men.size(); I++) if (R.Men[I].bShow && R.Men[I].Do == EFLDo::Chute) { const float T = Clock + I * 1.7f; Up.Add(FTransform(FQuat(FVector(1, 0, 0), .07 * FMath::Sin(T * 1.1f)) * FQuat(FVector(0, 1, 0), .06 * FMath::Sin(T * .9f + 1)), FMath::Lerp(Men[I].WasAt, Men[I].At, Part) + FVector(0, 0, 150), FVector(1))); }
	for (const FVector& D : R.Drops) { Box.Add(FTransform(FQuat::Identity, D, FVector(.18))); Up.Add(FTransform(FQuat::Identity, D + FVector(0, 0, 160), FVector(1.25))); }
	auto Put = [](UInstancedStaticMeshComponent* C, const TArray<FTransform>& T) { if (!C) return; if (C->GetInstanceCount() != T.Num()) { C->ClearInstances(); if (T.Num()) C->AddInstances(T, false, false); } else if (T.Num()) C->BatchUpdateInstancesTransforms(0, T, false, true, false); }; Put(Chutes, Up); Put(Crates, Box);
}
const FFLSkeleton& AFLTheatre::Bones(const FString& Code, USkeletalMesh* Mesh)
{
	if (const FFLSkeleton* K = Skeletons.Find(Code)) return *K; FFLSkeleton S; const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton(); const int32 N = Ref.GetNum(); TArray<FTransform> Whole;
	for (int32 I = 0; I < N; I++) { const int32 Up = Ref.GetParentIndex(I); const FTransform L = Ref.GetRefBonePose()[I]; S.Local.Add(L); S.Parent.Add(Up); Whole.Add(Up >= 0 ? L * Whole[Up] : L); int32 Is = -1; for (int32 P = 0; P < 18; P++) if (Ref.GetBoneName(I) == FName(FFLMoves::Bone(P))) Is = P; S.Part.Add(Is); }
	// importers disagree about which way a model faces: find the turn that lays its joints on the recorded ones
	double Best = 1e18; for (int32 Q = 0; Q < 4; Q++) { const FQuat F(FVector(0, 0, 1), HALF_PI * Q); double Off = 0; int32 Found = 0; for (int32 I = 0; I < N; I++) if (S.Part[I] >= 0) { Off += FVector::Dist(F.RotateVector(Moves.RestAt(S.Part[I])), Whole[I].GetLocation()); Found++; } Off = Found ? Off / Found : 1e17; if (Off < Best) { Best = Off; S.Face = F; } }
	if (Best > 3) UE_LOG(LogTemp, Error, TEXT("Frontline Command: the bones of SK_Troop_%s are %.1f cm from where they should be"), *Code, Best);
	for (int32 I = 0; I < N; I++) { S.Turn.Add(Whole[I].GetRotation()); S.Size.Add(Whole[I].GetScale3D()); } return Skeletons.Add(Code, S);
}
void AFLTheatre::ShowMen(float Part)
{
	const double Wide = FMath::Tan(FMath::DegreesToRadians(Lens.Fov * .5)) / .364; const FVector Ahead = (Lens.Look - Lens.Eye).GetSafeNormal();
	for (FFLTrooper& M : Men)
	{
		const FVector At = FMath::Lerp(M.WasAt, M.At, Part); const double D = FVector::Dist(At, Lens.Eye) * Wide; const bool bOn = M.bShow && D < 150000 && (((At - Lens.Eye) | Ahead) > -1500); if (M.Body->GetVisibleFlag() != bOn) { M.Body->SetVisibility(bOn); M.Weapon->SetVisibility(bOn); } if (!bOn) continue;
		const int32 Want = D < 2600 ? 0 : D < 9000 ? 1 : 2;
		if (Want != M.Detail) { static const TCHAR* Suffix[] = {TEXT(""), TEXT("_L1"), TEXT("_L2")}; if (USkeletalMesh* S = FLAssets::Load<USkeletalMesh>(TEXT("Meshes"), FString(TEXT("SK_Troop_")) + M.Code + Suffix[Want])) M.Body->SetSkinnedAssetAndUpdate(S); M.Detail = Want; }
		USkeletalMesh* Asset = Cast<USkeletalMesh>(M.Body->GetSkinnedAsset()); if (!Asset) continue; static const TCHAR* Kind[] = {TEXT("a"), TEXT("b"), TEXT("c")}; const FFLSkeleton& S = Bones(M.Code + Kind[Want], Asset); FQuat Slope = FQuat::Identity; if (M.Lean > .02f && Scout) { const FFLLand& G = Scout->Land; const double E = 70, X = (G.Ground(At.X + E, At.Y) - G.Ground(At.X - E, At.Y)) / (2 * E), Y = (G.Ground(At.X, At.Y + E) - G.Ground(At.X, At.Y - E)) / (2 * E); Slope = FQuat::FindBetweenNormals(FVector(0, 0, 1), FVector(-X * M.Lean, -Y * M.Lean, 1).GetSafeNormal()); }   // whoever lies down lies along the slope
		const FTransform Stand(Slope * FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(Between(M.WasYaw, M.Yaw, Part))), At);
		FQuat Turn[FFLBody::Num]; FVector P[FFLBody::Num]; for (int32 I = 0; I < FFLBody::Num; I++) { Turn[I] = FQuat::Slerp(M.Was.Turn[I], M.Is.Turn[I], Part); P[I] = FMath::Lerp(M.Was.At[I], M.Is.At[I], Part); }
		const int32 N = S.Part.Num(); if (M.Body->BoneSpaceTransforms.Num() != N) continue; TArray<FTransform, TInlineAllocator<32>> Whole; int32 First = -1;
		for (int32 I = 0; I < N; I++)
		{
			const int32 K = S.Part[I], Up = S.Parent[I]; if (K < 0) { Whole.Add(Up >= 0 ? S.Local[I] * Whole[Up] : S.Local[I]); continue; }
			Whole.Add(FTransform(S.Face * Turn[K] * S.Face.Inverse() * S.Turn[I], S.Face.RotateVector(P[K]), S.Size[I])); M.Body->BoneSpaceTransforms[I] = Up >= 0 ? Whole[I].GetRelativeTransform(Whole[Up]) : Whole[I]; if (First < 0) First = I;
		}
		if (First >= 0) M.Body->SetBoneTransformByName(FName(FFLMoves::Bone(S.Part[First])), Whole[First], EBoneSpaces::ComponentSpace);   // also tells the engine that the body has moved
		M.Body->RefreshBoneTransforms(); M.Body->SetWorldTransform(FTransform(S.Face.Inverse()) * Stand); M.Weapon->SetWorldTransform(FTransform(Turn[18], P[18]) * Stand);
	}
}
/** Grass stands only round the camera, always the same tufts in the same places. */
void AFLTheatre::Grow(bool bAll)
{
	constexpr double Cell = 800; constexpr int32 Far = 8; if (Green.Num() < 1024 * 1024 || Grass.Num() < 8 || !Scout) return; const FVector E = Lens.Eye; const FFLLand& L = Scout->Land;
	if ((bAll && FVector::DistSquared2D(E, MeadowEye) > 400 * 400) || FVector::DistSquared2D(E, MeadowEye) > 1600 * 1600)   // beyond it, out to 170 metres, larger clumps standing further apart, so that a meadow does not end like a carpet
	{
		constexpr double Wide = 1600; constexpr int32 Out = 11; MeadowEye = E; TArray<FTransform> T[4]; const int32 Mx = FMath::FloorToInt(E.X / Wide), My = FMath::FloorToInt(E.Y / Wide); if (E.Z - L.Ground(E.X, E.Y) < 9000) for (int32 X = Mx - Out; X <= Mx + Out; X++) for (int32 Y = My - Out; Y <= My + Out; Y++)
		{
			const double Off = FVector2D::Distance(FVector2D((X + .5) * Wide, (Y + .5) * Wide), FVector2D(E.X, E.Y)); if (Off < 5200 || Off > 17500) continue; FRandomStream R(X * 19349663 ^ Y * 83492791); const int32 Some = Off < 10000 ? 40 : 24;
			for (int32 K = 0; K < Some; K++) { const double Px = (X + R.FRand()) * Wide, Py = (Y + R.FRand()) * Wide; const float Need = R.FRand(), Size = R.FRandRange(.9f, 1.5f), Turn = R.FRandRange(0, 2 * PI); const int32 Kind = R.RandRange(0, 3), Gx = FMath::FloorToInt((Px + 153600) / 300), Gy = FMath::FloorToInt((Py + 153600) / 300); if (Gx < 0 || Gy < 0 || Gx > 1023 || Gy > 1023) continue; const float G = Green[Gy * 1024 + Gx] / 255.f; if (Need >= G) continue; T[Kind].Add(FTransform(FQuat(FVector(0, 0, 1), Turn), FVector(Px, Py, L.Ground(Px, Py) - 5), FVector(Size * 1.5f, Size * 1.5f, Size * .62f))); }
		}
		for (int32 K = 0; K < 4; K++) { Grass[K + 4]->ClearInstances(); if (T[K].Num()) Grass[K + 4]->AddInstances(T[K], false, true); }
	}
	if (!bAll && FVector::DistSquared2D(E, GrassEye) < 300 * 300) return; const bool bHigh = E.Z - L.Ground(E.X, E.Y) > 6500; GrassEye = E; TArray<FTransform> T[4]; const int32 Cx = FMath::FloorToInt(E.X / Cell), Cy = FMath::FloorToInt(E.Y / Cell);
	if (!bHigh) for (int32 I = -Far; I <= Far; I++) for (int32 J = -Far; J <= Far; J++)
	{
		const int32 X = Cx + I, Y = Cy + J; const double Off = FVector2D::Distance(FVector2D((X + .5) * Cell, (Y + .5) * Cell), FVector2D(E.X, E.Y)); if (Off > Far * Cell) continue; FRandomStream R(X * 73856093 ^ Y * 19349663); const int32 Most = 110, Some = Off < 2200 ? Most : FMath::Max(16, (int32)(Most * FMath::Pow(2200 / Off, 1.1)));   // thinner and larger with distance
		for (int32 K = 0; K < Some; K++)
		{
			const double Px = (X + R.FRand()) * Cell, Py = (Y + R.FRand()) * Cell; const float Need = R.FRand(), Size = R.FRandRange(.28f, .62f), Turn = R.FRandRange(0, 2 * PI); const int32 Kind = R.RandRange(0, 3), Gx = FMath::FloorToInt((Px + 153600) / 300), Gy = FMath::FloorToInt((Py + 153600) / 300); if (Gx < 0 || Gy < 0 || Gx > 1023 || Gy > 1023) continue;   // rows of the map run from north to south, as y does here
			const float G = Green[Gy * 1024 + Gx] / 255.f; if (Need >= G) continue; T[Kind].Add(FTransform(FQuat(FVector(0, 0, 1), Turn), FVector(Px, Py, L.Ground(Px, Py) - 3), FVector(Size * (.5f + .5f * G) * (Off < 2200 ? 1.f : 1.25f))));
		}
	}
	for (int32 K = 0; K < 4; K++) { Grass[K]->ClearInstances(); if (T[K].Num()) Grass[K]->AddInstances(T[K], false, true); }
}

// ---------- sound ----------
void AFLTheatre::Sound(const FVector& At, const FString& Name, float Volume, float Pitch)
{
	if (Name.IsEmpty() || Late.Num() > 60) return; const float Away = FVector::Dist(At, Lens.Eye) / 34300.f; Late.Add({Clock + (View == EFLView::Command ? 0.f : FMath::Min(Away, 2.5f)), At, Name, Volume, Pitch});   // a distant gun is seen before it is heard
}
void AFLTheatre::ShowSounds(float Dt)
{
	int32 Now = 0; for (int32 I = Late.Num() - 1; I >= 0; I--) if (Late[I].When <= Clock) { if (Now++ < 6) if (USoundBase* B = Snd(PickTake(Late[I].Name))) UGameplayStatics::PlaySoundAtLocation(this, B, Late[I].At, Late[I].Volume, Late[I].Pitch * FMath::FRandRange(.95f, 1.05f), 0.f, Reach); Late.RemoveAtSwap(I); }
	// the engines of the vehicles nearest to the camera
	SoundNext -= FMath::Max(Dt, 0.f); if (Engines.Num() == 0) { Engines.SetNum(5); EngineOf.Init(-1, 5); SoundNext = 0; }
	if (SoundNext <= 0)
	{
		SoundNext = .4f; struct FNear { double D; int32 I; }; TArray<FNear> All;
		for (int32 I = 0; I < (int32)Live->Movers.size(); I++) { const FFLMover& U = Live->Movers[I]; if (U.bOut || U.bDead || !U.Pose.bShow || !U.K.Engine || !*U.K.Engine) continue; const bool bAir = U.Drive == EFLDrive::Jet; if (U.Drive == EFLDrive::Fixed || (U.Drive == EFLDrive::Ground && U.Vel.Size() < 60 && FVector::Dist(U.At, Lens.Eye) > 5000)) continue; const double D = FVector::Dist(U.At, Lens.Eye) * (bAir ? .25 : 1); if (D < (bAir ? 30000 : 45000)) All.Add({D, I}); }
		All.Sort([](const FNear& A, const FNear& B) { return A.D < B.D; }); TArray<int32> Want; for (int32 K = 0; K < FMath::Min(5, All.Num()); K++) Want.Add(All[K].I);
		for (int32 K = 0; K < 5; K++) if (EngineOf[K] >= 0 && !Want.Contains(EngineOf[K])) { if (Engines[K]) Engines[K]->FadeOut(.5f, 0); Engines[K] = nullptr; EngineOf[K] = -1; }
		for (int32 I : Want)
		{
			const FFLMover& U = Live->Movers[I]; int32 K = EngineOf.Find(I); if (K != INDEX_NONE && Engines[K] && Engines[K]->IsPlaying()) continue; if (K == INDEX_NONE) K = EngineOf.Find(-1); if (K == INDEX_NONE) break;
			if (U.Drive == EFLDrive::Jet) { float& Again = Passed.FindOrAdd(I, -99.f); if (Clock - Again < 9) continue; Again = Clock; }
			if (USoundBase* B = Snd(U.K.Engine)) { Engines[K] = UGameplayStatics::SpawnSoundAtLocation(this, B, U.At, FRotator::ZeroRotator, U.Drive == EFLDrive::Ground ? .55f : .9f, FMath::FRandRange(.94f, 1.06f), 0.f, Reach); EngineOf[K] = I; }
		}
	}
	for (int32 K = 0; K < Engines.Num(); K++) if (Engines[K] && EngineOf[K] >= 0) { const FFLMover& U = Live->Movers[EngineOf[K]]; Engines[K]->SetWorldLocation(U.At); Engines[K]->SetPaused(bPaused); if (U.Drive == EFLDrive::Ground) Engines[K]->SetPitchMultiplier(.82f + .36f * FMath::Clamp((float)U.Vel.Size() / 1400.f, 0.f, 1.f)); }
}

// ---------- hands ----------
void AFLTheatre::Input(float Dt, FFLHands& H)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); if (!PC) return; Idle += Dt; auto Down = [PC](const FKey& K) { return PC->IsInputKeyDown(K); }; auto Hit = [PC](const FKey& K) { return PC->WasInputKeyJustPressed(K); };
	if (Hit(EKeys::One)) SetView(EFLView::Film); if (Hit(EKeys::Two)) SetView(EFLView::Command); if (Hit(EKeys::Three)) SetView(EFLView::Free);
	if (Hit(EKeys::P) || (View == EFLView::Film && Hit(EKeys::SpaceBar))) bPaused = !bPaused; if (Hit(EKeys::Tab)) Speed = Speed == 1 ? 2 : Speed == 2 ? 4 : 1; if (View == EFLView::Free && Hit(EKeys::F) && Live) Director.Follow(*Live);
	H.Move.X = (Down(EKeys::W) || Down(EKeys::Up)) - (Down(EKeys::S) || Down(EKeys::Down)); H.Move.Y = (Down(EKeys::D) || Down(EKeys::Right)) - (Down(EKeys::A) || Down(EKeys::Left)); H.bFast = Down(EKeys::LeftShift) || Down(EKeys::RightShift);
	if (View == EFLView::Free) H.Move.Z = (Down(EKeys::E) || Down(EKeys::SpaceBar)) - (Down(EKeys::Q) || Down(EKeys::C)); else H.TurnX = ((Down(EKeys::E) ? 1 : 0) - (Down(EKeys::Q) ? 1 : 0)) * 70 * Dt;
	H.Wheel = (Hit(EKeys::MouseScrollUp) ? 1 : 0) - (Hit(EKeys::MouseScrollDown) ? 1 : 0); const float Fine = PC->GetInputAnalogKeyState(EKeys::MouseWheelAxis); if (Fine != 0) H.Wheel = Fine;
	float X = 0, Y = 0; int32 W = 0, T = 0; PC->GetViewportSize(W, T); const bool bHas = PC->GetMousePosition(X, Y) && W > 0 && T > 0; const FVector2D P(X, Y);
	if (bHas)
	{
		if (Mouse.X >= 0 && (P - Mouse).SizeSquared() > 1) Idle = 0; const bool bHold = Down(EKeys::RightMouseButton) || Down(EKeys::LeftMouseButton) || Down(EKeys::MiddleMouseButton);
		if (bHold && Mouse.X >= 0) { const FVector2D M = (P - Mouse) / T; if (View == EFLView::Free) { H.TurnX = M.X * 150; H.TurnY = -M.Y * 150; } else if (View == EFLView::Command) { if (Down(EKeys::RightMouseButton)) H.TurnX = M.X * 160; else { H.DragX = M.X; H.DragY = M.Y; } } }
		else if (View == EFLView::Command) { const double E = .012 * T; if (X < E) H.Move.Y = -1; else if (X > W - E) H.Move.Y = 1; if (Y < E) H.Move.X = 1; else if (Y > T - E) H.Move.X = -1; }   // pushing the mouse against the edge of the screen moves the view
		Mouse = P;
	}
	if (H.Move.SizeSquared() + H.Wheel * H.Wheel > 0 && View == EFLView::Film) SetView(EFLView::Free);   // reaching for the controls takes over the camera
}
