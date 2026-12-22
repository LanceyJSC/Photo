#include "FLTable.h"
#include "FLAssets.h"
#include "FLCard.h"
#include "FLFight.h"
#include "FLFx.h"
#include "FLHud.h"
#include "FLRig.h"
#include "FLScene.h"
#include "FLUnits.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

using namespace FLAssets;

namespace
{
const FVector HomePos(0, 920, 1040), HomeLook(0, 45, 0); constexpr float Fov = 61.9f;
const FLinearColor Ready(.20f, 1.f, .25f), Threat(2.2f, .30f, .10f), Marked(1.8f, .70f, .08f), Off(0, 0, 0);
const TCHAR* Code(FL::ENation N) { static const TCHAR* C[] = {TEXT("us"), TEXT("uk"), TEXT("ru"), TEXT("cn")}; return C[(int32)N]; }
const FL::FCard& Def(int32 Card) { return FL::Cards()[Card]; }
FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
FQuat Tilt(double Degrees) { return FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(-Degrees)); }   // lean a card back towards the player
float Ease(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
}

/** Passes what a fight asks for on to the effects and sound of the running game. */
struct FFLStage : IFLStage
{
	AFLTable& T; TFunction<void()> OnResults; explicit FFLStage(AFLTable& In) : T(In) {}
	virtual float Ground(double X, double Y) const override { return T.GroundAt(X, Y); }
	virtual void Sound(const FString& N, float V, float P) override { T.Play(N, V, P); }
	virtual void Engine(const FString& N, float V) override
	{
		if (T.EngineLoop) T.EngineLoop->FadeOut(.7f, 0);
		T.EngineLoop = nullptr; if (N.IsEmpty()) return;
		if (USoundBase* B = Snd(N)) T.EngineLoop = UGameplayStatics::SpawnSound2D(&T, B, V);
	}
	virtual void Muzzle(const FVector& P, const FVector& D, float S) override { T.Fx->Muzzle(P, D, S); }
	virtual void Explosion(const FVector& P, float S) override { T.Fx->Explosion(P, S); }
	virtual void Spark(const FVector& P, float S) override { T.Fx->Spark(P, S); }
	virtual void Tracer(const FVector& A, const FVector& B, float L, float S) override { T.Fx->Tracer(A, B, L, S); }
	virtual void Trail(const FVector& P, float S) override { T.Fx->Trail(P, S); }
	virtual void Dust(const FVector& P, const FVector& V, float S) override { T.Fx->Dust(P, V, S); }
	virtual void Burn(const FVector& P, float S) override { T.Fx->Burn(P, S); }
	virtual void Results() override { if (OnResults) OnResults(); }
};

AFLTable::AFLTable() { PrimaryActorTick.bCanEverTick = true; USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }

void AFLTable::BeginPlay()
{
	Super::BeginPlay();
	Fx = GetWorld()->SpawnActor<AFLFx>(); Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->SetConstraintAspectRatio(false); Camera->GetCameraComponent()->SetFieldOfView(Fov);
	CamPos = CamPosGoal = HomePos + FVector(0, 260, 120); CamLook = CamLookGoal = HomeLook;
	for (int32 I = 0; I < 16; I++) { UStaticMeshComponent* D = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Sprite")), false); if (UMaterialInstanceDynamic* M = D->CreateDynamicMaterialInstance(0)) M->SetVectorParameterValue(TEXT("Color"), FLinearColor(5, 1.6f, .3f, 1)); D->SetVisibility(false); Dots.Add(D); }
	SAssignNew(Hud, SFLHud).Table(this);
	if (GEngine && GEngine->GameViewport) GEngine->GameViewport->AddViewportWidgetContent(Hud.ToSharedRef(), 10);
	Quality = 0; CycleQuality(); LoadGround();
	bDemo = FParse::Param(FCommandLine::Get(), TEXT("FLDemo")); bShow = bDemo && FParse::Param(FCommandLine::Get(), TEXT("FLShow")); bNoShots = FParse::Param(FCommandLine::Get(), TEXT("FLNoShots")); FParse::Value(FCommandLine::Get(), TEXT("FLMine="), Mine); FParse::Value(FCommandLine::Get(), TEXT("FLTheirs="), Theirs); Mine = FMath::Clamp(Mine, 0, 3); Theirs = FMath::Clamp(Theirs, 0, 3); if (bDemo) StartMatch();
}
void AFLTable::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Hud.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Hud.ToSharedRef());
	Hud.Reset(); Super::EndPlay(Reason);
}

void AFLTable::CycleQuality()
{
	Quality = Quality % 3 + 1;
	auto Set = [](const TCHAR* N, float V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Set(V, ECVF_SetByGameSetting); };
	Set(TEXT("r.ScreenPercentage"), Quality == 1 ? 50.f : Quality == 2 ? 62.f : 80.f); Set(TEXT("r.Lumen.DiffuseIndirect.Allow"), Quality > 1); Set(TEXT("r.Lumen.Reflections.Allow"), Quality > 2);
	Set(TEXT("r.Shadow.MaxResolution"), Quality == 1 ? 1024.f : 2048.f); Set(TEXT("r.VolumetricFog"), Quality > 2);
}
void AFLTable::Play(const FString& S, float V, float P) { if (S.IsEmpty()) return; if (USoundBase* B = Snd(PickTake(S))) UGameplayStatics::PlaySound2D(this, B, V, P * FMath::FRandRange(.96f, 1.04f)); }

// ---------- match flow ----------
void AFLTable::ClearTable()
{
	Steps.Empty(); StepTime = 0;
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Units) if (P.Value) P.Value->Destroy();
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Hand) if (P.Value) P.Value->Destroy();
	for (AFLCard* C : Backs) if (C) C->Destroy();
	if (Stage) Stage->Engine(FString(), 0);
	for (AFLRig* R : Rigs) if (R) R->Destroy();
	for (AFLRig* R : Missiles) if (R) R->Destroy();
	for (AFLRig* R : Bombs) if (R) R->Destroy();
	Rigs.Empty(); Missiles.Empty(); Bombs.Empty(); Fight.Reset(); Bars = 0; if (Field && bFilming) Field->SetFightLight(false);
	bFilming = false; UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	if (APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0)) M->StopCameraFade();
	if (Camera) Camera->GetCameraComponent()->SetFieldOfView(Fov);
	if (Preview) Preview->Destroy();
	if (BigCard) BigCard->Destroy();
	Units.Empty(); Hand.Empty(); Backs.Empty(); Swap.Empty(); Preview = nullptr; BigCard = nullptr; PreviewCard = -1; Options.clear(); DragHand = DragUnit = HoverHand = 0; Gap = -1; bGapFront = bPending = false;
	CamPosGoal = HomePos; CamLookGoal = HomeLook; CamSpeed = 2.5f; ShowArrow(nullptr, FVector::ZeroVector);
}
void AFLTable::ToMenu() { ClearTable(); Shown = Real = FL::FState(); Screen = EFLScreen::Menu; CamPosGoal = HomePos + FVector(0, 260, 120); }
void AFLTable::StartMatch()
{
	ClearTable(); Real = FL::NewGame((FL::ENation)Mine, (FL::ENation)Theirs, FMath::RandRange(0, 1), FMath::Rand());
	std::vector<FL::FEvent> Ev; FL::FAction A; A.Type = FL::EAction::Mulligan; A.Player = 1; A.Replace = FL::PickMulligan(Real, 1); FL::Apply(Real, A, Ev);
	Screen = EFLScreen::Mulligan; Sync(Real, false);
}
void AFLTable::ConfirmMulligan()
{
	if (Screen != EFLScreen::Mulligan) return;
	FL::FAction A; A.Type = FL::EAction::Mulligan; A.Player = 0; for (int32 U : Swap) A.Replace.push_back(U);
	Swap.Empty(); Screen = EFLScreen::Play; Do(A);
}
bool AFLTable::CanEndTurn() const { return Screen == EFLScreen::Play && !Busy() && Real.Phase == FL::EPhase::Play && Real.Active == 0 && !bPending; }
void AFLTable::EndTurn() { if (!CanEndTurn()) return; FL::FAction A; A.Type = FL::EAction::EndTurn; A.Player = 0; Do(A); }

void AFLTable::Do(const FL::FAction& A)
{
	std::vector<FL::FEvent> Ev; if (!FL::Apply(Real, A, Ev)) { Tip(TEXT("You can't do that right now.")); return; }
	Options.clear(); QueueEvents(Ev, Real);
}

void AFLTable::QueueEvents(const std::vector<FL::FEvent>& Ev, const FL::FState& After)
{
	using FL::EEvent; const FL::FState S = After, Before = Shown;
	auto Name = [S, Before](int32 Uid) { const FL::FUnit* U = FL::FindUnit(S, Uid); if (!U) U = FL::FindUnit(Before, Uid); return U && U->Card >= 0 ? FString(UTF8_TO_TCHAR(Def(U->Card).Name)) : FString(TEXT("HQ")); };
	for (size_t I = 0; I < Ev.size(); I++)
	{
		const FL::FEvent E = Ev[I];
		switch (E.Type)
		{
		case EEvent::Deploy: Queue([this, S](float T, float) { if (T == 0) { Sync(S, true); Play(TEXT("mortar_impact"), .30f, 1.3f); } return T > .45f; }); break;
		case EEvent::Move: Queue([this, S](float T, float) { if (T == 0) { Sync(S, true); Play(TEXT("engine_leopard2"), .30f); } return T > .55f; }); break;
		case EEvent::Attack:
		{
			int32 ToDamage = 0, FromDamage = 0; bool bStopped = false; size_t J = I + 1;
			for (; J < Ev.size() && (Ev[J].Type == EEvent::Damage || Ev[J].Type == EEvent::Counter); J++)
			{
				if (Ev[J].Type == EEvent::Counter) { const FString N = Str(Def(Ev[J].Card).Name); Queue([this, N](float T, float) { if (T == 0) Say(TEXT("COUNTERMEASURE: ") + N.ToUpper(), 1.8f); return T > .5f; }); bStopped = true; }
				else if (Ev[J].Unit == E.Target) { ToDamage += Ev[J].Value; bStopped = false; }
				else FromDamage += Ev[J].Value;
			}
			QueueFight(E.Unit, E.Target, ToDamage, FromDamage, bStopped, Before); I = J - 1; break;
		}
		case EEvent::Counter: { const FString N = Str(Def(E.Card).Name); Queue([this, N](float T, float) { if (T == 0) Say(TEXT("COUNTERMEASURE: ") + N.ToUpper(), 1.8f); return T > .7f; }); break; }
		case EEvent::Damage:
			Queue([this, E](float T, float) { if (T == 0) { const FVector P = UnitPos(E.Unit); Fx->Explosion(P, .75f); Fx->Number(P + FVector(0, 0, 70), E.Value, FLinearColor(1, .14f, .05f)); Play(TEXT("explosion"), .8f); if (TObjectPtr<AFLCard>* C = Units.Find(E.Unit)) { (*C)->Kick(FVector(0, 0, 26)); if ((*C)->Look != EFLLook::HQ || E.Value) (*C)->SetNumbers((*C)->Attack, FMath::Max(0, (*C)->Defense - E.Value), true, false); } } return T > .5f; }); break;
		case EEvent::Heal: case EEvent::Buff:
			Queue([this, E](float T, float) { if (T == 0) { Fx->Number(UnitPos(E.Unit) + FVector(0, 0, 60), E.Value, FLinearColor(.15f, 1.f, .25f)); if (TObjectPtr<AFLCard>* C = Units.Find(E.Unit)) (*C)->SetNumbers((*C)->Attack + (E.Type == FL::EEvent::Buff ? E.Value : 0), (*C)->Defense + E.Value, false, true); } return T > .5f; }); break;
		case EEvent::Pin: { const FString N = Name(E.Unit); Queue([this, N](float T, float) { if (T == 0) Say(N.ToUpper() + TEXT(" IS PINNED"), 1.4f); return T > .5f; }); break; }
		case EEvent::Die:
			Queue([this, E](float T, float) { if (T == 0) { if (TObjectPtr<AFLCard>* C = Units.Find(E.Unit)) { const FVector P = (*C)->GetActorLocation(); Fx->Explosion(P, 1.15f); Play(TEXT("explosion"), 1.f, .85f); (*C)->bDying = true; (*C)->Speed = 5; (*C)->Goal.SetLocation(P - FVector(0, 0, 60)); (*C)->Goal.SetScale3D(FVector(.05)); } } return T > .55f; }); break;
		case EEvent::Set: Queue([this, E, S](float T, float) { if (T == 0) { Sync(S, true); Say(E.Player ? TEXT("THE ENEMY SETS A COUNTERMEASURE") : TEXT("COUNTERMEASURE SET"), 1.4f); } return T > .6f; }); break;
		case EEvent::Order:
			Queue([this, E, S](float T, float)
			{
				if (T == 0) { Sync(S, true); BigCard = GetWorld()->SpawnActor<AFLCard>(); BigCard->Setup(EFLLook::Hand, E.Card); BigCard->Goal = HandSpot(0, 20, 480, .95, 0); BigCard->SetActorTransform(HandSpot(0, E.Player ? 260 : -260, 480, .5, 0)); Play(TEXT("rifle_m16"), .35f); }
				if (T > 1.35f) { if (BigCard) BigCard->Destroy(); BigCard = nullptr; if (Def(E.Card).Effect == FL::EEffect::DmgAny || Def(E.Card).Effect == FL::EEffect::AoeFront) Play(TEXT("rpg_fire"), .8f); return true; }
				return false;
			}); break;
		case EEvent::Turn: Queue([this, E, S](float T, float) { if (T == 0) { Sync(S, false); Say(E.Player ? TEXT("ENEMY TURN") : TEXT("YOUR TURN"), 1.3f); Think = .6f; } return T > .7f; }); break;
		}
	}
	Queue([this, S](float, float) { Sync(S, false); if (S.Phase == FL::EPhase::Over) { Screen = EFLScreen::Over; } return true; });
}

// ---------- the fight ----------
void AFLTable::LoadGround()
{
	// written by Blender/export.py: first point, spacing, columns and rows, then heights in tenths of a centimetre, row by row away from the player
	TArray<uint8> Raw; if (!FFileHelper::LoadFileToArray(Raw, *(FPaths::ProjectContentDir() / TEXT("Data/heights.bin"))) || Raw.Num() < 20) return;
	FMemory::Memcpy(&GridX, Raw.GetData(), 4); FMemory::Memcpy(&GridY, Raw.GetData() + 4, 4); FMemory::Memcpy(&GridStep, Raw.GetData() + 8, 4); FMemory::Memcpy(&GridW, Raw.GetData() + 12, 4); FMemory::Memcpy(&GridH, Raw.GetData() + 16, 4);
	if (GridW < 2 || GridH < 2 || GridStep <= 0 || Raw.Num() < 20 + GridW * GridH * 2) { GridW = 0; return; }
	Heights.SetNum(GridW * GridH); FMemory::Memcpy(Heights.GetData(), Raw.GetData() + 20, GridW * GridH * 2);
}
float AFLTable::GroundAt(double X, double Y) const
{
	if (GridW < 2) return 0;
	const double U = FMath::Clamp((X - GridX) / GridStep, 0.0, GridW - 1.001), V = FMath::Clamp((GridY - Y) / GridStep, 0.0, GridH - 1.001); const int32 I = (int32)U, J = (int32)V; const double A = U - I, B = V - J;
	auto H = [this](int32 C, int32 R) { return Heights[R * GridW + C] * .1; };
	return (float)((H(I, J) * (1 - A) + H(I + 1, J) * A) * (1 - B) + (H(I, J + 1) * (1 - A) + H(I + 1, J + 1) * A) * B);
}
void AFLTable::HideCards(bool bHide)
{
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Units) if (P.Value) P.Value->SetActorHiddenInGame(bHide);
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Hand) if (P.Value) P.Value->SetActorHiddenInGame(bHide);
	for (AFLCard* C : Backs) if (C) C->SetActorHiddenInGame(bHide);
	if (Preview) Preview->SetActorHiddenInGame(bHide);
}
void AFLTable::QueueFight(int32 From, int32 To, int32 ToDamage, int32 FromDamage, bool bIntercepted, const FL::FState& Before)
{
	const FL::FUnit* A = FL::FindUnit(Before, From); const FL::FUnit* B = FL::FindUnit(Before, To); if (!A || !B) return;
	FFLFight::FSide Sides[2]; const FL::FUnit* U[2] = {A, B}; const int32 Taken[2] = {FromDamage, ToDamage};
	for (int32 I = 0; I < 2; I++)
	{
		FFLFight::FSide& S = Sides[I]; S.bHQ = U[I]->bHQ; S.Damage = Taken[I]; const int32 Left = S.bHQ ? Before.Players[U[I]->Owner].HQ : U[I]->Defense; S.bDies = Taken[I] > 0 && Taken[I] >= Left;
		if (S.bHQ) S.K = {TEXT(""), TEXT("mg_50cal"), TEXT(""), EFLMove::Foot, 1, 0.f, FVector(0, 0, 60), .3f}; else S.K = FighterFor(Def(U[I]->Card));
	}
	const FString Base = B->bHQ ? FString(TEXT("HQ_")) + Code(Before.Players[B->Owner].Nation) : FString(Sides[1].K.Model); const bool bLeft = A->Owner == 0, bReturn = FromDamage > 0 && !bIntercepted;
	Queue([this, Sides0 = Sides[0], Sides1 = Sides[1], Base, bLeft, bReturn, bIntercepted, From, To, ToDamage, FromDamage](float T0, float Dt) -> bool
	{
		auto Mark = [this](int32 Uid, int32 Damage)
		{
			if (Damage <= 0) return;
			const FVector P = UnitPos(Uid); Fx->Number(P + FVector(0, 0, 60), Damage, FLinearColor(1, .14f, .05f)); if (TObjectPtr<AFLCard>* C = Units.Find(Uid)) { (*C)->SetNumbers((*C)->Attack, FMath::Max(0, (*C)->Defense - Damage), true, false); (*C)->Kick(FVector(0, 0, 24)); }
		};
		auto Results = [=]() { Mark(To, ToDamage); Mark(From, FromDamage); };
		if (FightStyle == 2) { if (T0 == 0) { const FVector P = UnitPos(bIntercepted ? From : To); Fx->Explosion(P, .8f); Play(TEXT("explosion"), .8f); Results(); } return T0 > .7f; }
		if (T0 == 0)
		{
			if (!Stage) Stage = MakeShared<FFLStage>(*this);
			Stage->OnResults = Results; Fight = MakeShared<FFLFight>(); Fight->Begin(Stage.Get(), Sides0, Sides1, bLeft, bIntercepted, bReturn, FightStyle == 1, UnitPos(From), UnitPos(To), HomePos, HomeLook, Fov, FMath::Rand());
			for (const FString& N : {FString(Sides0.K.Model), Base}) { AFLRig* R = GetWorld()->SpawnActor<AFLRig>(); R->Setup(N); R->SetActorHiddenInGame(true); Rigs.Add(R); }
			DemoShot = -1; DemoFights++;
		}
		const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); if (!bDemo && T0 > .25f && PC && (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || PC->WasInputKeyJustPressed(EKeys::SpaceBar))) Fight->Skip();
		const bool bDone = Fight->Step(FMath::Min(Dt, .05f));
		for (int32 I = 0; I < 2; I++) if (Rigs.IsValidIndex(I) && Rigs[I]) Rigs[I]->Pose(Fight->Pose[I]);
		int32 Used[2] = {0, 0};   // missiles and bombs in the air
		for (const FFLFight::FRound& R : Fight->Rounds) { TArray<TObjectPtr<AFLRig>>& Pool = R.bBomb ? Bombs : Missiles; int32& N = Used[R.bBomb ? 1 : 0]; if (N == Pool.Num()) { AFLRig* M = GetWorld()->SpawnActor<AFLRig>(); M->Setup(R.bBomb ? TEXT("Bomb") : TEXT("Missile")); Pool.Add(M); } FFLPose P; P.bShow = true; P.Pos = R.Pos; P.Rot = FRotationMatrix::MakeFromXZ(R.Dir, FVector(0, .1, 1)).ToQuat(); P.Scale = R.bBomb ? .28f : .24f; Pool[N++]->Pose(P); }
		for (int32 I = Used[0]; I < Missiles.Num(); I++) Missiles[I]->SetActorHiddenInGame(true);
		for (int32 I = Used[1]; I < Bombs.Num(); I++) Bombs[I]->SetActorHiddenInGame(true);
		if (!Field) for (TActorIterator<AFLScene> It(GetWorld()); It; ++It) Field = *It;
		if (Field && bFilming == Fight->bTable) { bFilming = !Fight->bTable; Field->SetFightLight(bFilming); }
		HideCards(!Fight->bTable); Bars = Fight->Bars; UGameplayStatics::SetGlobalTimeDilation(this, Fight->Slow);
		APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0); if (M) M->SetManualCameraFade(Fight->Fade, FLinearColor::Black, false);
		CamPos = CamPosGoal = Fight->Cam; CamLook = CamLookGoal = Fight->Look; UCameraComponent* Lens = Camera->GetCameraComponent(); Lens->SetFieldOfView(Fight->Fov);
		const bool bBlur = Quality > 1 && !Fight->bTable; Lens->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = bBlur; Lens->PostProcessSettings.DepthOfFieldFocalDistance = FVector::Dist(Fight->Cam, Fight->Look); Lens->PostProcessSettings.bOverride_DepthOfFieldFstop = bBlur; Lens->PostProcessSettings.DepthOfFieldFstop = 2.2f;
		if (bDemo && !bNoShots && DemoFights <= 14)   // one picture near the middle of every camera shot, and one of the wreck
		{
			const bool bLate = Fight->Now() == FFLFight::EShot::Impact && Fight->Time() > 1.6f; const int32 Id = ((int32)Fight->Now() * 2 + Fight->Who()) * 2 + bLate; const float At = Fight->Now() == FFLFight::EShot::Fire ? FMath::Min(1.02f, Fight->Length() - .22f) : .62f;
			if (Id != DemoShot && Fight->Time() > At) { DemoShot = Id; static const TCHAR* Names[] = {TEXT("1dive"), TEXT("2advance"), TEXT("3fire"), TEXT("4impact"), TEXT("5home")}; FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Demo/fight%02d_%s_%s%d%s.png"), DemoFights, Sides0.K.Model, Names[(int32)Fight->Now()], Fight->Who(), bLate ? TEXT("_late") : TEXT("")), true, false); }
		}
		if (!bDone) return false;
		for (AFLRig* R : Rigs) if (R) R->Destroy();
		Rigs.Empty(); Fight.Reset(); Bars = 0; CamPosGoal = HomePos; CamLookGoal = HomeLook; CamSpeed = 3.4f; Lens->SetFieldOfView(Fov); if (M) M->StopCameraFade();
		return true;
	});
}

// ---------- putting cards where they belong ----------
FTransform AFLTable::HandSpot(double X, double Up, double Depth, double Scale, double Roll) const
{
	const FRotationMatrix M((HomeLook - HomePos).Rotation()); const FVector F = M.GetUnitAxis(EAxis::X), Rt = M.GetUnitAxis(EAxis::Y), U = M.GetUnitAxis(EAxis::Z);
	const FQuat Q = FQuat(FMatrix(Rt, -U, -F, FVector::ZeroVector)); return FTransform(FQuat(F, FMath::DegreesToRadians(-Roll)) * Q, HomePos + F * Depth + Rt * X + U * Up, FVector(Scale));
}
FVector AFLTable::OnBoard(double Z) const { return FMath::Abs(RayDir.Z) < 1e-4 ? FVector::ZeroVector : RayFrom + RayDir * ((Z - RayFrom.Z) / RayDir.Z); }
FVector AFLTable::UnitPos(int32 Uid) const { const TObjectPtr<AFLCard>* C = Units.Find(Uid); return C && *C ? (*C)->Goal.GetLocation() : FVector(0, Uid == FL::HQId(0) ? Lane : -Lane, 16); }

void AFLTable::Sync(const FL::FState& S, bool bKeepDead)
{
	Shown = S; TSet<int32> Alive;
	auto Put = [&](const FL::FUnit& U)
	{
		Alive.Add(U.Uid); TObjectPtr<AFLCard>& C = Units.FindOrAdd(U.Uid); const bool bNew = !C;
		if (bNew)
		{
			C = GetWorld()->SpawnActor<AFLCard>(); C->Uid = U.Uid;
			if (U.bHQ) C->Setup(EFLLook::HQ, -1, Code(S.Players[U.Owner].Nation)); else C->Setup(EFLLook::Plate, U.Card);
			C->SetActorTransform(U.bHQ ? FTransform(FVector(0, U.Owner ? -Lane : Lane, -80)) : HandSpot(0, U.Owner ? 230 : -120, 520, .6, 0));
		}
		if (U.bHQ) C->SetNumbers(0, FMath::Max(0, S.Players[U.Owner].HQ), S.Players[U.Owner].HQ < FL::HQDefense, S.Players[U.Owner].HQ > FL::HQDefense);
		else if (!bKeepDead || bNew) C->SetNumbers(U.Attack, U.Defense, U.Defense < U.MaxDefense, U.Attack > Def(U.Card).Attack || U.MaxDefense > Def(U.Card).Defense);
		if (!U.bHQ) C->SetDim(U.Pinned ? .35f : 1.f);
	};
	for (const FL::FPlayer& P : S.Players) for (const FL::FUnit& U : P.Support) Put(U);
	for (const FL::FUnit& U : S.Front) Put(U);
	if (!bKeepDead) for (auto It = Units.CreateIterator(); It; ++It) if (!Alive.Contains(It.Key())) { if (It.Value()) It.Value()->Destroy(); It.RemoveCurrent(); }
	TSet<int32> Held;
	for (const FL::FHandCard& H : S.Players[0].Hand)
	{
		Held.Add(H.Uid); TObjectPtr<AFLCard>& C = Hand.FindOrAdd(H.Uid); if (C) continue;
		C = GetWorld()->SpawnActor<AFLCard>(); C->Uid = H.Uid; C->Setup(EFLLook::Hand, H.Card); C->SetActorTransform(HandSpot(420, -120, 560, .4, -30));
	}
	for (auto It = Hand.CreateIterator(); It; ++It) if (!Held.Contains(It.Key())) { if (It.Value()) It.Value()->Destroy(); It.RemoveCurrent(); }
	while (Backs.Num() < (int32)S.Players[1].Hand.size()) { AFLCard* C = GetWorld()->SpawnActor<AFLCard>(); C->Setup(EFLLook::Back, -1); C->SetActorTransform(HandSpot(420, 260, 620, .3, 0)); Backs.Add(C); }
	while (Backs.Num() > (int32)S.Players[1].Hand.size()) { if (Backs.Last()) Backs.Last()->Destroy(); Backs.Pop(); }
	Layout();
}

void AFLTable::Layout()
{
	auto Line = [this](const std::vector<FL::FUnit>& L, double Y, int32 Hole)
	{
		const int32 N = (int32)L.size(), Total = N + (Hole >= 0); int32 HQ = -1;
		for (int32 I = 0; I < N; I++) if (L[I].bHQ) HQ = I + (Hole >= 0 && I >= Hole);
		const double Mid = HQ < 0 ? (Total - 1) / 2.0 : FMath::Clamp<double>(HQ, Total - 3.0, 2.0);   // the HQ keeps the centre until one side is full
		for (int32 I = 0; I < N; I++)
		{
			const TObjectPtr<AFLCard>* C = Units.Find(L[I].Uid); if (!C || !*C || (*C)->bDying) continue;
			const double X = (I + (Hole >= 0 && I >= Hole) - Mid) * Slot; const bool bLift = L[I].Uid == DragUnit;
			(*C)->Goal = L[I].bHQ ? FTransform(FQuat::Identity, FVector(X, Y, 12), FVector::OneVector) : FTransform(Tilt(7), FVector(X, Y, bLift ? 46 : 18), FVector::OneVector);
		}
	};
	Line(Shown.Players[0].Support, Lane, bGapFront ? -1 : Gap); Line(Shown.Players[1].Support, -Lane, -1); Line(Shown.Front, 0, bGapFront ? (int32)Shown.Front.size() : -1);
	const std::vector<FL::FHandCard>& H = Shown.Players[0].Hand; const int32 N = (int32)H.size(); const bool bPick = Screen == EFLScreen::Mulligan; const double Step = bPick ? FMath::Min(135.0, 620.0 / FMath::Max(1, N)) : FMath::Min(92.0, 470.0 / FMath::Max(1, N));
	for (int32 I = 0; I < N; I++)
	{
		const TObjectPtr<AFLCard>* C = Hand.Find(H[I].Uid); if (!C || !*C) continue;
		const double A = I - (N - 1) / 2.0;
		if (bPick) (*C)->Goal = HandSpot(A * Step, Swap.Contains(H[I].Uid) ? -28 : 6, N > 4 ? 680 : 560, .84, 0);
		else if (H[I].Uid == DragHand) (*C)->Goal = FTransform(HandSpot(0, 0, 1, 1, 0).GetRotation(), RayFrom + RayDir * 470, FVector(.52));
		else if (H[I].Uid == HoverHand) (*C)->Goal = HandSpot(A * Step, -56, 500, .98, 0);
		else (*C)->Goal = HandSpot(A * Step, -196 - 3.2 * A * A, 560 - I * 2.5, .86, A * 3.4);
	}
	for (int32 I = 0; I < Backs.Num(); I++) if (Backs[I]) { const double A = I - (Backs.Num() - 1) / 2.0; Backs[I]->Goal = HandSpot(A * 44, (Screen == EFLScreen::Mulligan ? 300 : 212) + 1.3 * A * A, 620 - I * 2, .42, -A * 3); }
}

void AFLTable::Glows()
{
	TSet<int32> Can, Aim; const bool bMyMove = CanEndTurn() || bPending;
	if (bPending) for (const FL::FAction& A : Options) { if (A.Hand == Pending.Hand && A.Pos == Pending.Pos) Aim.Add(A.Target); }
	else if (bMyMove) for (const FL::FAction& A : Options)
	{
		if (DragUnit) { if (A.Unit == DragUnit && A.Type == FL::EAction::Attack) Aim.Add(A.Target); }
		else if (DragHand) { if (A.Hand == DragHand && A.Type == FL::EAction::Play && A.Target != FL::NoTarget) Aim.Add(A.Target); }
		else Can.Add(A.Hand ? A.Hand : A.Unit);
	}
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Units) if (P.Value) P.Value->SetGlow(Aim.Contains(P.Key) ? Threat : Can.Contains(P.Key) ? Ready : Off);
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Hand) if (P.Value) P.Value->SetGlow(Swap.Contains(P.Key) ? Marked : Can.Contains(P.Key) ? Ready : Off);
}

void AFLTable::ShowArrow(const FVector* From, const FVector& To)
{
	for (int32 I = 0; I < Dots.Num(); I++)
	{
		if (!Dots[I]) continue;
		Dots[I]->SetVisibility(From != nullptr); if (!From) continue;
		const double T = (I + 1.0) / Dots.Num(); FVector P = FMath::Lerp(*From, To, T); P.Z = 34 + FMath::Sin(T * PI) * 90; const double S = I == Dots.Num() - 1 ? .75 : .26 + .12 * T;
		Dots[I]->SetWorldTransform(FTransform(HandSpot(0, 0, 1, 1, 0).GetRotation(), P, FVector(S, S, 1)));
	}
}

// ---------- input ----------
AFLCard* AFLTable::UnitAt() const
{
	AFLCard* Best = nullptr; double Near = 1e9, D = 0; for (const TPair<int32, TObjectPtr<AFLCard>>& P : Units) if (P.Value && !P.Value->bDying && P.Value->Hit(RayFrom, RayDir, D) && D < Near) { Near = D; Best = P.Value; } return Best;
}
void AFLTable::Input(float Dt)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); if (!PC) return;
	if (PC->GetViewTarget() != Camera) { PC->SetViewTarget(Camera); PC->bShowMouseCursor = true; FInputModeGameAndUI M; M.SetHideCursorDuringCapture(false); M.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock); PC->SetInputMode(M); }
	FVector O, D; if (PC->DeprojectMousePositionToWorld(O, D)) { RayFrom = O; RayDir = D; }
	const bool bPress = PC->WasInputKeyJustPressed(EKeys::LeftMouseButton), bRelease = PC->WasInputKeyJustReleased(EKeys::LeftMouseButton);   // also sees a tap shorter than one frame
	bWasDown = PC->IsInputKeyDown(EKeys::LeftMouseButton);
	if (Screen == EFLScreen::Menu || Screen == EFLScreen::Over || bDemo) return;
	AFLCard* OverHand = nullptr; double Near = 1e9, Dist = 0;
	if (!DragHand && !DragUnit && !bPending) for (const TPair<int32, TObjectPtr<AFLCard>>& P : Hand) if (P.Value && P.Value->Hit(RayFrom, RayDir, Dist) && Dist < Near) { Near = Dist; OverHand = P.Value; }
	HoverHand = OverHand ? OverHand->Uid : 0; AFLCard* Over = OverHand ? nullptr : UnitAt();
	if (Screen == EFLScreen::Mulligan) { if (bPress && OverHand) { if (Swap.Contains(OverHand->Uid)) Swap.Remove(OverHand->Uid); else Swap.Add(OverHand->Uid); } Layout(); Glows(); return; }

	if (CanEndTurn() && Options.empty()) Options = FL::Legal(Real, 0);
	if (bPending)
	{
		if (PC->WasInputKeyJustPressed(EKeys::RightMouseButton) || PC->WasInputKeyJustPressed(EKeys::Escape)) { bPending = false; Tip(TEXT("Deployment cancelled.")); }
		else if (bPress && Over) for (const FL::FAction& A : Options) if (A.Hand == Pending.Hand && A.Pos == Pending.Pos && A.Target == Over->Uid) { const FL::FAction Go = A; bPending = false; Do(Go); break; }
	}
	else if (bPress && CanEndTurn())
	{
		auto Has = [this](bool bHand, int32 Id) { for (const FL::FAction& A : Options) if ((bHand ? A.Hand : A.Unit) == Id) return true; return false; };
		if (OverHand)
		{
			if (Has(true, OverHand->Uid)) DragHand = OverHand->Uid;
			else for (const FL::FHandCard& H : Real.Players[0].Hand) if (H.Uid == OverHand->Uid) Tip(Str(FL::WhyNot(Real, 0, H)));
		}
		else if (Over && Over->Look == EFLLook::Plate)
		{
			const FL::FUnit* U = FL::FindUnit(Real, Over->Uid);
			if (Has(false, Over->Uid)) DragUnit = Over->Uid;
			else if (U && U->Owner == 0) Tip(U->Pinned ? TEXT("This unit is pinned.") : U->bJustDeployed ? TEXT("This unit can act on your next turn.") : TEXT("This unit has no move or attack left, or you need more Kredits."));
		}
	}
	// where a dragged card would land
	Gap = -1; bGapFront = false;
	if (DragHand)
	{
		const FVector P = OnBoard(); bool bSupport = false, bFront = false; const TObjectPtr<AFLCard>* C = Hand.Find(DragHand); const bool bUnit = C && *C && Def((*C)->Card).IsUnit();
		for (const FL::FAction& A : Options) if (A.Hand == DragHand && A.Type == FL::EAction::Deploy) (A.Pos == FL::FrontPos ? bFront : bSupport) = true;
		if (bUnit && P.Y < Lane * 1.55)
		{
			if (bFront && P.Y < Lane * .5) bGapFront = true;
			else if (bSupport) { Gap = 0; for (const FL::FUnit& U : Shown.Players[0].Support) if (UnitPos(U.Uid).X < P.X) Gap++; }
		}
	}
	if (bRelease) Release();
	Layout(); Glows();
	const FVector From = DragUnit ? UnitPos(DragUnit) : bPending ? FVector(0, Lane, 20) : FVector::ZeroVector; ShowArrow(DragUnit || bPending ? &From : nullptr, Over && Over->Uid != DragUnit ? Over->Goal.GetLocation() : OnBoard());
	// hold the mouse over a unit to read its full card
	const int32 Want = Over && !DragUnit && !DragHand && Over->Card >= 0 ? Over->Card : -1;
	if (Want != PreviewCard) { if (Preview) Preview->Destroy(); Preview = nullptr; PreviewCard = Want; if (Want >= 0) { Preview = GetWorld()->SpawnActor<AFLCard>(); Preview->Setup(EFLLook::Hand, Want); Preview->Goal = HandSpot(Over->Goal.GetLocation().X < 0 ? 182 : -182, 20, 500, .95, 0); Preview->SetActorTransform(HandSpot(Over->Goal.GetLocation().X < 0 ? 330 : -330, 20, 500, .8, 0)); } }
}
void AFLTable::Release()
{
	const int32 H = DragHand, U = DragUnit, G = Gap; const bool bFront = bGapFront; DragHand = DragUnit = 0; Gap = -1; bGapFront = false; if (!H && !U) return;
	AFLCard* Over = UnitAt(); const FVector P = OnBoard();
	if (U)
	{
		if (Over && Over->Uid != U) for (const FL::FAction& A : Options) if (A.Unit == U && A.Type == FL::EAction::Attack && A.Target == Over->Uid) { const FL::FAction Go = A; Do(Go); return; }
		if (FMath::Abs(P.Y) < Lane * .5) for (const FL::FAction& A : Options) if (A.Unit == U && A.Type == FL::EAction::Move) { const FL::FAction Go = A; Do(Go); return; }
		if (Over && Over->Uid != U) Tip(TEXT("That target can't be attacked from here."));
		return;
	}
	if (P.Y > Lane * 1.55) return;   // dropped back into the hand
	const int32 Pos = bFront ? FL::FrontPos : G; std::vector<FL::FAction> Match;
	for (const FL::FAction& A : Options) if (A.Hand == H && (A.Type == FL::EAction::Play || A.Pos == Pos)) Match.push_back(A);
	if (Match.empty()) return;
	if (Match[0].Target == FL::NoTarget) { const FL::FAction Go = Match[0]; Do(Go); return; }
	if (Match[0].Type == FL::EAction::Deploy) { Pending = Match[0]; bPending = true; Tip(TEXT("Choose a target. Right-click to cancel.")); return; }
	if (Over) for (const FL::FAction& A : Match) if (A.Target == Over->Uid) { const FL::FAction Go = A; Do(Go); return; }
	Tip(TEXT("Drop this order on a highlighted target."));
}

// ---------- every frame ----------
void AFLTable::MoveCamera(float Dt)
{
	const float K = 1 - FMath::Exp(-CamSpeed * Dt); CamPos = FMath::Lerp(CamPos, CamPosGoal, K); CamLook = FMath::Lerp(CamLook, CamLookGoal, K); const float T = GetWorld()->GetTimeSeconds();
	const FVector Jolt = FVector(FMath::PerlinNoise1D(T * 23), FMath::PerlinNoise1D(T * 27 + 9), FMath::PerlinNoise1D(T * 25 + 5)) * (Fx ? Fx->Shake : 0); Camera->SetActorLocationAndRotation(CamPos + Jolt, (CamLook - CamPos).Rotation());
	// the hand would hang in the air during a fight, so hide it while the camera is away
	if (Fight && !Fight->bTable) return;
	const bool bAway = FVector::Dist(CamPos, HomePos) > 320 && Screen == EFLScreen::Play;
	for (TPair<int32, TObjectPtr<AFLCard>>& P : Hand) if (P.Value) P.Value->SetActorHiddenInGame(bAway);
	for (AFLCard* C : Backs) if (C) C->SetActorHiddenInGame(bAway);
	if (Preview) Preview->SetActorHiddenInGame(bAway);
}
void AFLTable::Demo(float Dt)
{
	// -FLDemo: the computer plays both sides and saves pictures, plus one of each model as it first fires, to check a build without anyone at the mouse.
	// -FLShow stages a set list of fights instead, and -FLNoShots saves no pictures, for an honest speed.txt.
	// -FLMine=0 to 3 and -FLTheirs=0 to 3 choose the forces: us, uk, ru, cn
	DemoTime += Dt; if (Screen == EFLScreen::Mulligan && DemoTime > 2) ConfirmMulligan();
	static const float At[] = {1.5f, 6, 14, 22, 30, 38, 46, 54, 62, 70};
	if (!bNoShots && DemoShots < UE_ARRAY_COUNT(At) && DemoTime > At[DemoShots]) { DemoShots++; FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Demo/shot_%02d.png"), DemoShots), true, false); }
	if (bShow && Screen == EFLScreen::Play && DemoTime > 5 && Steps.IsEmpty() && !Fight)
	{
		// staged fights that between them show every model attacking, being hit and being destroyed
		struct FStaged { const char* A; const char* B; int32 To, Back; bool bStopped; };
		static const FStaged Bill[] = {{"us8", "ru7", 9, 2}, {"ru9", "us10", 9, 0}, {"us10", "ru7", 1, 1}, {"us13", "ru6", 9, 0}, {"ru7", "us13", 9, 1}, {"us14", "ru9", 9, 0}, {"us15", "", 9, 0}, {"ru11", "us12", 9, 0}, {"us7", "ru1", 1, 9}, {"us1", "cn14", 9, 1}, {"cn15", "us8", 1, 0, true}, {"cn15", "us8", 9, 0}};
		if (DemoNext >= (int32)UE_ARRAY_COUNT(Bill)) DemoTime = 1001;
		else
		{
			const FStaged& X = Bill[DemoNext++]; auto Find = [](const char* Id) { const auto& All = FL::Cards(); for (int32 I = 0; I < (int32)All.size(); I++) if (std::string(All[I].Id) == Id) return I; return 0; };
			FL::FState B = Real; int32 Uids[2] = {90001, 90002}; const char* Ids[2] = {X.A, X.B}; const int32 Owner = X.A[0] == 'u' ? 0 : 1;
			for (int32 I = 0; I < 2; I++) { const int32 O = I ? 1 - Owner : Owner; if (!*Ids[I]) { for (const FL::FUnit& U : B.Players[O].Support) if (U.bHQ) Uids[I] = U.Uid; continue; } FL::FUnit U; U.Uid = Uids[I]; U.Card = Find(Ids[I]); U.Owner = O; U.Defense = 5; B.Players[O].Support.push_back(U); }
			QueueFight(Uids[0], Uids[1], X.To, X.Back, X.bStopped, B);
		}
	}
	// how smoothly each kind of shot ran, in real time, written beside the pictures as speed.txt
	if (Screen == EFLScreen::Play && DemoTime > 5) DemoFrames.FindOrAdd(Fight ? (int32)Fight->Now() : -1).Add((float)FApp::GetDeltaTime() * 1000);
	if (DemoTime > (bShow ? 1000 : 110))
	{
		FString Out; static const TCHAR* Names[] = {TEXT("board"), TEXT("dive"), TEXT("advance"), TEXT("fire"), TEXT("impact"), TEXT("home")};
		for (TPair<int32, TArray<float>>& P : DemoFrames)
		{
			TArray<float>& F = P.Value; F.Sort(); float Sum = 0; int32 Slow = 0; for (float V : F) { Sum += V; Slow += V > 34; }
			Out += FString::Printf(TEXT("%-8s %5d frames, average %.0f a second, slowest 1%% %.0f ms, worst %.0f ms, %d slower than 30 a second\n"), Names[P.Key + 1], F.Num(), 1000 * F.Num() / FMath::Max(1.f, Sum), F[(F.Num() * 99) / 100], F.Last(), Slow);
		}
		FFileHelper::SaveStringToFile(Out, *(FPaths::ProjectSavedDir() / TEXT("Demo/speed.txt"))); FPlatformMisc::RequestExit(false);
	}
}
void AFLTable::Tick(float Dt)
{
	Super::Tick(Dt); BannerTime = FMath::Max(0.f, BannerTime - Dt); HintTime = FMath::Max(0.f, HintTime - Dt);
	Input(Dt); if (bDemo) Demo(Dt);
	if (Steps.Num())
	{
		const TSharedPtr<FStep> Now = Steps[0]; const bool bDone = Now->Run(StepTime, Dt); StepTime += Dt;
		if (Steps.Num() && Steps[0] == Now && bDone) { Steps.RemoveAt(0); StepTime = 0; }
	}
	else if (Screen == EFLScreen::Play && Real.Phase == FL::EPhase::Play && (Real.Active == 1 || bDemo) && !bShow) { Think -= Dt; if (Think <= 0) { Think = .55f; Do(FL::PickAction(Real, Real.Active, (uint32)FMath::Rand())); } }
	MoveCamera(Dt);
}
