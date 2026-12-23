#include "FLTable.h"
#include "FLAssets.h"
#include "FLCard.h"
#include "FLFight.h"
#include "FLOrder.h"
#include "FLFx.h"
#include "FLHud.h"
#include "FLRig.h"
#include "FLScene.h"
#include "FLTheatre.h"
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
	virtual void Explosion(const FVector& P, float S) override { const float H = P.Z - Ground(P.X, P.Y); T.Fx->Explosion(P, S, H < 95 ? FMath::Max(H, 0.f) : 0); }
	virtual void Spark(const FVector& P, float S) override { T.Fx->Spark(P, S); }
	virtual void Tracer(const FVector& A, const FVector& B, float L, float S) override { T.Fx->Tracer(A, B, L, S); }
	virtual void Trail(const FVector& P, float S) override { T.Fx->Trail(P, S); }
	virtual void Dust(const FVector& P, const FVector& V, float S) override { T.Fx->Dust(P, V, S); }
	virtual void Burn(const FVector& P, float S) override { T.Fx->Burn(P, S); }
	virtual void Jet(const FVector& P, const FVector& D, float S) override { T.Fx->Jet(P, D, S); }
	virtual void Flame(const FVector& P, const FVector& D, float S) override { T.Fx->Flame(P, D, S); }
	virtual void Wreck(const FVector& P, float S) override { T.Fx->Wreck(P, S); }
	virtual void Far(const FVector& P, float S) override { T.Fx->Far(P, S); }
	virtual void Results() override { if (OnResults) OnResults(); }
};

AFLTable::AFLTable() { PrimaryActorTick.bCanEverTick = true; USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }

void AFLTable::BeginPlay()
{
	Super::BeginPlay();
	Fx = GetWorld()->SpawnActor<AFLFx>(); Theatre = GetWorld()->SpawnActor<AFLTheatre>(); Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->SetConstraintAspectRatio(false); Camera->GetCameraComponent()->SetFieldOfView(Fov);
	CamPos = CamPosGoal = HomePos + FVector(0, 260, 120); CamLook = CamLookGoal = HomeLook;
	for (int32 I = 0; I < 16; I++) { UStaticMeshComponent* D = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Sprite")), false); if (UMaterialInstanceDynamic* M = D->CreateDynamicMaterialInstance(0)) M->SetVectorParameterValue(TEXT("Color"), FLinearColor(5, 1.6f, .3f, 1)); D->SetVisibility(false); Dots.Add(D); }
	SAssignNew(Hud, SFLHud).Table(this);
	if (GEngine && GEngine->GameViewport) GEngine->GameViewport->AddViewportWidgetContent(Hud.ToSharedRef(), 10);
	Quality = 0; CycleQuality(); LoadGround();
	bDemo = FParse::Param(FCommandLine::Get(), TEXT("FLDemo")); bShow = bDemo && FParse::Param(FCommandLine::Get(), TEXT("FLShow")); bWatch = bDemo && FParse::Param(FCommandLine::Get(), TEXT("FLWatch")); bHits = bWatch && FParse::Param(FCommandLine::Get(), TEXT("FLHits")); FParse::Value(FCommandLine::Get(), TEXT("FLFor="), HitsFor); if (bShow) FightStyle = 0; bNoShots = FParse::Param(FCommandLine::Get(), TEXT("FLNoShots")); FParse::Value(FCommandLine::Get(), TEXT("FLMine="), Mine); FParse::Value(FCommandLine::Get(), TEXT("FLTheirs="), Theirs); Mine = FMath::Clamp(Mine, 0, 3); Theirs = FMath::Clamp(Theirs, 0, 3); if (bDemo) StartMatch(); if (bWatch) { std::vector<FL::FEvent> WatchEvents; Record([] { FL::FAction A; A.Type = FL::EAction::Mulligan; A.Player = 0; return A; }(), WatchEvents); while (Real.Phase == FL::EPhase::Play && (int32)Story.size() < 900) if (!Record(FL::PickAction(Real, Real.Active, (uint32)FMath::Rand()), WatchEvents)) break; Sync(Real, false); Screen = EFLScreen::Over; Theatre->Prepare(Story, FMath::Rand()); }   // -FLWatch: a whole match in the blink of an eye, then its film in all three views
}
void AFLTable::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Hud.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Hud.ToSharedRef());
	Hud.Reset(); Super::EndPlay(Reason);
}

void AFLTable::CycleQuality() { Quality = Quality % 3 + 1; Sharpness(); }
/** The table needs few pixels and a quick answer; a film gets the best picture the machine can draw. -FLBest turns everything up for still pictures, however slowly it runs. */
void AFLTable::Sharpness()
{
	static const bool bBest = FParse::Param(FCommandLine::Get(), TEXT("FLBest")); const bool bFilm = bFilming || Screen == EFLScreen::Watch; const int32 Q = Quality - 1; auto Pick = [Q](float A, float B, float C) { return Q <= 0 ? A : Q == 1 ? B : C; };
	auto Set = [](const TCHAR* N, float V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Set(V, ECVF_SetByGameSetting); };
	Set(TEXT("r.ScreenPercentage"), bBest ? (bFilm ? 150.f : 100.f) : bFilm ? Pick(58, 72, 100) : Pick(50, 62, 80)); Set(TEXT("r.Lumen.DiffuseIndirect.Allow"), Quality > 1 || bBest); Set(TEXT("r.Lumen.Reflections.Allow"), Quality > 2 || bBest);
	Set(TEXT("r.Shadow.MaxResolution"), Pick(1024, 2048, 2048)); Set(TEXT("r.Shadow.MaxCSMResolution"), (bBest || (bFilm && Quality > 1)) ? 4096.f : 2048.f); Set(TEXT("r.Shadow.CSM.MaxCascades"), bFilm ? Pick(3, 4, 4) : 4); Set(TEXT("r.Shadow.FilterMethod"), bBest ? 1.f : 0.f); Set(TEXT("r.VolumetricFog"), Quality > 2 || bBest);
	Set(TEXT("r.MotionBlurQuality"), bFilm ? Pick(2, 3, 4) : 0); Set(TEXT("r.DepthOfFieldQuality"), bFilm ? Pick(1, 2, 4) : 0); Set(TEXT("r.BloomQuality"), 5); Set(TEXT("r.MaxAnisotropy"), Pick(4, 8, 16)); Set(TEXT("r.Streaming.PoolSize"), 3000);
	Set(TEXT("r.AmbientOcclusionLevels"), -1); Set(TEXT("r.ContactShadows"), 1);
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
	for (FFLFlying& F : Flying) if (F.Rig) F.Rig->Destroy();
	Rigs.Empty(); Flying.Empty(); Film.Reset(); Bars = 0; if (Field && bFilming) Field->SetFightLight(false);
	bFilming = false; Sharpness(); UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	if (APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0)) M->StopCameraFade();
	if (Camera) Camera->GetCameraComponent()->SetFieldOfView(Fov);
	if (Preview) Preview->Destroy();
	if (BigCard) BigCard->Destroy();
	Units.Empty(); Hand.Empty(); Backs.Empty(); Swap.Empty(); Preview = nullptr; BigCard = nullptr; PreviewCard = -1; Options.clear(); DragHand = DragUnit = HoverHand = 0; Gap = -1; bGapFront = bPending = false;
	CamPosGoal = HomePos; CamLookGoal = HomeLook; CamSpeed = 2.5f; ShowArrow(nullptr, FVector::ZeroVector);
}
void AFLTable::ToMenu() { if (Screen == EFLScreen::Watch) StopWatching(); if (Theatre) Theatre->Forget(); Story.clear(); ClearTable(); Shown = Real = FL::FState(); Screen = EFLScreen::Menu; CamPosGoal = HomePos + FVector(0, 260, 120); }
void AFLTable::StartMatch()
{
	Kept.Empty(); ToLoad.Empty(); auto Want = [&](const FString& N) { if (!N.IsEmpty() && !ToLoad.Contains(N)) ToLoad.Add(N); };
	for (const FL::FCard& C : FL::Cards()) if ((int32)C.Nation == Mine || (int32)C.Nation == Theirs) { const FFLFighter K = FighterFor(C); Want(K.Model); Want(K.Weapon); }
	static const TCHAR* Light[] = {TEXT("Bradley"), TEXT("Warrior"), TEXT("BMP3"), TEXT("ZBD04")}; Want(Light[Mine]); Want(Light[Theirs]);
	if (Theatre) Theatre->Forget(); Story.clear(); ClearTable(); Real = FL::NewGame((FL::ENation)Mine, (FL::ENation)Theirs, FMath::RandRange(0, 1), FMath::Rand());
	std::vector<FL::FEvent> Ev; FL::FAction A; A.Type = FL::EAction::Mulligan; A.Player = 1; A.Replace = FL::PickMulligan(Real, 1); Record(A, Ev);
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

bool AFLTable::Record(const FL::FAction& A, std::vector<FL::FEvent>& Ev)
{
	FFLMoment M; M.Before = Real; if (!FL::Apply(Real, A, Ev)) return false;
	M.After = Real; M.Action = A; M.Events = Ev; Story.push_back(MoveTemp(M)); return true;
}
/** Everything about the battle film that the machine has to know: twenty-four pictures a second, like the cinema, and the best picture it can draw. */
void AFLTable::Film24(bool bOn)
{
	auto Set = [](const TCHAR* N, float V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Set(V, ECVF_SetByGameSetting); }; Set(TEXT("t.MaxFPS"), bOn ? 24.f : 0.f); Sharpness();
}
void AFLTable::WatchBattle()
{
	if (!Theatre || !Theatre->Ready() || Screen != EFLScreen::Over) return; Screen = EFLScreen::Watch; if (!Field) for (TActorIterator<AFLScene> It(GetWorld()); It; ++It) Field = *It;
	HideCards(true); if (Fx) { Fx->Clear(); Fx->SetActorHiddenInGame(true); Fx->SetActorTickEnabled(false); } Film24(true); Theatre->Open(Field, Camera);
}
void AFLTable::StopWatching()
{
	if (Screen != EFLScreen::Watch) return; Screen = EFLScreen::Over; Theatre->Close(); Film24(false); HideCards(false); if (Fx) { Fx->SetActorHiddenInGame(false); Fx->SetActorTickEnabled(true); } UCameraComponent* Lens = Camera->GetCameraComponent(); Lens->SetFieldOfView(Fov); Lens->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = Lens->PostProcessSettings.bOverride_DepthOfFieldFstop = false;
	CamPos = CamPosGoal = HomePos; CamLook = CamLookGoal = HomeLook; if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->bShowMouseCursor = true;
}

void AFLTable::Do(const FL::FAction& A)
{
	std::vector<FL::FEvent> Ev; if (!Record(A, Ev)) { Tip(TEXT("You can't do that right now.")); return; }
	Options.clear(); QueueEvents(Ev, Real);
}

void AFLTable::Show(const FL::FEvent& E)
{
	TObjectPtr<AFLCard>* C = Units.Find(E.Unit); if (!C || !*C) return;
	const FVector P = UnitPos(E.Unit); const bool bHQ = (*C)->Look == EFLLook::HQ;
	if (E.Type == FL::EEvent::Damage) { Fx->Explosion(P, .75f, 2); Fx->Number(P + FVector(0, 0, 70), E.Value, FLinearColor(1, .14f, .05f)); Play(TEXT("explosion"), .8f); (*C)->Kick(FVector(0, 0, 26)); if (!bHQ || E.Value) (*C)->SetNumbers((*C)->Attack, FMath::Max(0, (*C)->Defense - E.Value), true, false); }
	else { Fx->Number(P + FVector(0, 0, 60), E.Value, FLinearColor(.15f, 1.f, .25f)); (*C)->SetNumbers((*C)->Attack + (E.Type == FL::EEvent::Buff ? E.Value : 0), (*C)->Defense + E.Value, false, true); }
}
void AFLTable::QueueEvents(const std::vector<FL::FEvent>& Ev, const FL::FState& After)
{
	using FL::EEvent; using FL::EEffect; const FL::FState S = After, Before = Shown;
	auto Name = [S, Before](int32 Uid) { const FL::FUnit* U = FL::FindUnit(S, Uid); if (!U) U = FL::FindUnit(Before, Uid); return U && U->Card >= 0 ? FString(UTF8_TO_TCHAR(Def(U->Card).Name)) : FString(TEXT("HQ")); };
	auto Known = [&](int32 Uid) { return FL::FindUnit(Before, Uid) || FL::FindUnit(S, Uid); };
	for (size_t I = 0; I < Ev.size(); I++)
	{
		const FL::FEvent E = Ev[I];
		// films what a card's effect does; the events it covers are then shown as the film returns to the table
		auto Effect = [&](int32 Card, int32 Player, int32 Unit)
		{
			const EEffect X = Def(Card).Effect; std::vector<FL::FEvent> Out; std::vector<int32> Cast; size_t J = I + 1;
			if (X == EEffect::None || X == EEffect::CmAir || X == EEffect::CmMine) return;
			for (; J < Ev.size() && (Ev[J].Type == EEvent::Damage || Ev[J].Type == EEvent::Heal || Ev[J].Type == EEvent::Buff); J++) { Out.push_back(Ev[J]); Cast.push_back(Ev[J].Unit); }
			if (Unit && X == EEffect::Pin) { if (J < Ev.size() && Ev[J].Type == EEvent::Pin && Known(Unit)) { FClash C; C.From = Unit; C.To = Ev[J].Unit; C.bPins = true; QueueFight(C, Before, S); } return; }
			if (Unit && (X == EEffect::DmgTank || X == EEffect::DmgUnit || X == EEffect::DmgAny))
			{
				if (Out.empty() || !Known(Unit)) return;
				FClash C; C.From = Unit; C.To = Cast[0]; C.ToDamage = Out[0].Value; QueueFight(C, Before, S); I = J - 1; return;
			}
			if (X == EEffect::Buff) { if (Cast.empty() || (Unit && !Known(Unit))) return; if (Unit) Cast.insert(Cast.begin(), Unit); }
			if (X == EEffect::HQ) Cast.assign(1, FL::HQId(Player));
			if ((X == EEffect::DmgTank || X == EEffect::DmgUnit || X == EEffect::DmgAny) && Cast.empty()) return;
			QueueScene(Card, Player, Cast, Out, Before, S); I = J - 1;
		};
		switch (E.Type)
		{
		case EEvent::Deploy: Queue([this, S](float T, float) { if (T == 0) { Sync(S, true); Play(TEXT("mortar_impact"), .30f, 1.3f); } return T > .45f; }); if (E.Card >= 0) Effect(E.Card, E.Player, E.Unit); break;
		case EEvent::Move: Queue([this, S](float T, float) { if (T == 0) { Sync(S, true); Play(TEXT("engine_leopard2"), .30f); } return T > .55f; }); break;
		case EEvent::Attack:
		{
			FClash C; C.From = E.Unit; C.To = E.Target; size_t J = I + 1;
			for (; J < Ev.size() && (Ev[J].Type == EEvent::Damage || Ev[J].Type == EEvent::Counter); J++)
			{
				if (Ev[J].Type == EEvent::Counter) { const FString N = Str(Def(Ev[J].Card).Name); Queue([this, N](float T, float) { if (T == 0) Say(TEXT("COUNTERMEASURE: ") + N.ToUpper(), 1.8f); return T > .5f; }); C.bAirDefence = C.bStopped = true; }
				else if (Ev[J].Unit == E.Target) { C.ToDamage += Ev[J].Value; C.bStopped = false; }
				else { C.FromDamage += Ev[J].Value; if (C.bStopped) C.DefenceDamage += Ev[J].Value; }
			}
			QueueFight(C, Before, S); I = J - 1; break;
		}
		case EEvent::Counter:
		{
			const FString N = Str(Def(E.Card).Name); Queue([this, N](float T, float) { if (T == 0) Say(TEXT("COUNTERMEASURE: ") + N.ToUpper(), 1.8f); return T > .7f; });
			if (Def(E.Card).Effect == EEffect::CmMine && Known(E.Unit) && I + 1 < Ev.size() && Ev[I + 1].Type == EEvent::Damage && Ev[I + 1].Unit == E.Unit) { QueueScene(E.Card, E.Player, {E.Unit}, {Ev[I + 1]}, Before, S); I++; }
			break;
		}
		case EEvent::Damage: case EEvent::Heal: case EEvent::Buff: Queue([this, E](float T, float) { if (T == 0) Show(E); return T > .5f; }); break;
		case EEvent::Pin: { const FString N = Name(E.Unit); Queue([this, N](float T, float) { if (T == 0) Say(N.ToUpper() + TEXT(" IS PINNED"), 1.4f); return T > .5f; }); break; }
		case EEvent::Die:
			Queue([this, E](float T, float) { if (T == 0) { if (TObjectPtr<AFLCard>* C = Units.Find(E.Unit)) { const FVector P = (*C)->GetActorLocation(); Fx->Explosion(P, 1.15f, 2); Play(TEXT("explosion"), 1.f, .85f); (*C)->bDying = true; (*C)->Speed = 5; (*C)->Goal.SetLocation(P - FVector(0, 0, 60)); (*C)->Goal.SetScale3D(FVector(.05)); } } return T > .55f; }); break;
		case EEvent::Set: Queue([this, E, S](float T, float) { if (T == 0) { Sync(S, true); Say(E.Player ? TEXT("THE ENEMY SETS A COUNTERMEASURE") : TEXT("COUNTERMEASURE SET"), 1.4f); } return T > .6f; }); break;
		case EEvent::Order:
			Queue([this, E, S](float T, float)
			{
				if (T == 0) { Sync(S, true); BigCard = GetWorld()->SpawnActor<AFLCard>(); BigCard->Setup(EFLLook::Hand, E.Card); BigCard->Goal = HandSpot(0, 20, 480, .95, 0); BigCard->SetActorTransform(HandSpot(0, E.Player ? 260 : -260, 480, .5, 0)); Play(TEXT("rifle_m16"), .35f); }
				if (T > 1.35f) { if (BigCard) BigCard->Destroy(); BigCard = nullptr; return true; }
				return false;
			}); Effect(E.Card, E.Player, 0); break;
		case EEvent::Turn: Queue([this, E, S](float T, float) { if (T == 0) { Sync(S, false); Say(E.Player ? TEXT("ENEMY TURN") : TEXT("YOUR TURN"), 1.3f); Think = .6f; } return T > .7f; }); break;
		}
	}
	Queue([this, S](float, float) { Sync(S, false); if (S.Phase == FL::EPhase::Over) { Screen = EFLScreen::Over; if (Theatre) Theatre->Prepare(Story, FMath::Rand()); } return true; });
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
namespace
{
/** Who a unit is in a film: its model, and whether this much damage destroys it. */
FFLFight::FSide SideFor(int32 Uid, int32 Damage, const FL::FState& Before, const FL::FState& After)
{
	FFLFight::FSide S; const FL::FState* In = &Before; const FL::FUnit* U = FL::FindUnit(Before, Uid); if (!U) { U = FL::FindUnit(After, Uid); In = &After; } if (!U) return S;
	S.bHQ = U->bHQ; S.Nation = NationCode(In->Players[U->Owner].Nation); S.Damage = Damage; const int32 Left = S.bHQ ? In->Players[U->Owner].HQ : U->Defense; S.bDies = Damage > 0 && In == &Before && Damage >= Left;
	if (S.bHQ) { S.K = {TEXT(""), TEXT("mg_50cal"), TEXT(""), EFLMove::Foot, 1, 0.f, .3f}; S.Model = FString(TEXT("HQ_")) + Code(In->Players[U->Owner].Nation); } else { S.K = FighterFor(Def(U->Card)); S.Model = S.K.Model; }
	return S;
}
}
/** During a turn nothing takes the player away from the table: the card lunges, its weapon fires and the hit lands, all within a second. */
void AFLTable::Quick(int32 From, int32 To, int32 Card, TFunction<void()> Results, bool bAnswer)
{
	const TSharedRef<int32> Fired = MakeShared<int32>(0);
	Queue([this, From, To, Card, Results, bAnswer, Fired](float T, float) -> bool
	{
		TObjectPtr<AFLCard>* A = Units.Find(From); TObjectPtr<AFLCard>* B = Units.Find(To); const FVector P = UnitPos(From) + FVector(0, 0, 26), Q = UnitPos(To) + FVector(0, 0, 22), D = (Q - P).GetSafeNormal(); const FFLFighter K = Card >= 0 ? FighterFor(Def(Card)) : FFLFighter{TEXT(""), TEXT("mortar_fire"), TEXT(""), EFLMove::Ground, 1, 0.f, 1.f};
		const int32 Shots = FMath::Clamp(K.Shots, 1, 6); const float Gap2 = Shots > 1 ? .07f : 0.f, Flight = K.Round == EFLRound::Bullet || K.Round == EFLRound::Shell ? .10f : .24f;
		if (T == 0 && A && *A) { (*A)->Kick(D * 46); Play(FString(K.Fire).IsEmpty() ? FString(TEXT("rpg_fire")) : FString(K.Fire), .85f); }
		while (*Fired < Shots && T >= .06f + *Fired * Gap2)
		{
			++*Fired; const FVector Side(-D.Y, D.X, 0), O = Shots > 1 ? Side * FMath::FRandRange(-22.f, 22.f) : FVector::ZeroVector; Fx->Muzzle(P + D * 70 + O, D, Shots > 1 ? .5f : 1.1f); Fx->Tracer(P + D * 74 + O, Q + O, Flight, K.Round == EFLRound::Missile ? 2.2f : 1.1f); if (A && *A && Shots == 1) (*A)->Kick(D * -34);
		}
		const float Lands = .06f + (Shots - 1) * Gap2 + Flight; if (*Fired < 100 && *Fired >= Shots && T >= Lands) { *Fired = 100; Results(); if (B && *B) (*B)->Kick(D * 30); if (bAnswer && B && *B) { Fx->Muzzle(Q - D * 60, D * -1, .7f); Fx->Tracer(Q - D * 64, P, .10f, 1.f); } }
		return T > Lands + .42f;
	});
}
void AFLTable::QueueFight(const FClash& C, const FL::FState& Before, const FL::FState& After)
{
	const FL::FUnit* A = FL::FindUnit(Before, C.From); if (!A) A = FL::FindUnit(After, C.From); if (!A || !FL::FindUnit(Before, C.To)) return;
	const FFLFight::FSide Attacker = SideFor(C.From, C.FromDamage, Before, After), Defender = SideFor(C.To, C.ToDamage, Before, After); const bool bLeft = A->Owner == 0, bReturn = C.FromDamage > C.DefenceDamage && !C.bStopped;
	if (FightStyle == 2)
	{
		Quick(C.From, C.To, A->Card, [this, C]() { for (const int32 Side : {0, 1}) { FL::FEvent E; E.Type = FL::EEvent::Damage; E.Unit = Side ? C.From : C.To; E.Value = Side ? C.FromDamage : C.ToDamage; if (E.Value > 0) Show(E); } }, bReturn); return;
	}
	QueueFilm(Attacker.Model, [this, C, Attacker, Defender, bLeft, bReturn]() -> TSharedPtr<FFLFilm>
	{
		TSharedPtr<FFLFight> F = MakeShared<FFLFight>(); F->Begin(Stage.Get(), Attacker, Defender, bLeft, C.bAirDefence, C.bStopped, bReturn, C.bPins, FightStyle == 1, UnitPos(C.From), UnitPos(C.To), HomePos, HomeLook, Fov, FMath::Rand()); return F;
	}, [this, C]() { for (const int32 Side : {0, 1}) { FL::FEvent E; E.Type = FL::EEvent::Damage; E.Unit = Side ? C.From : C.To; E.Value = Side ? C.FromDamage : C.ToDamage; if (E.Value > 0) Show(E); } });
}
void AFLTable::QueueScene(int32 Card, int32 Player, const std::vector<int32>& Cast, const std::vector<FL::FEvent>& Outcome, const FL::FState& Before, const FL::FState& After)
{
	const EFLScene Kind = SceneFor(Def(Card)); TArray<FFLFight::FSide> Sides;
	for (int32 Uid : Cast) { int32 Damage = 0; for (const FL::FEvent& E : Outcome) if (E.Type == FL::EEvent::Damage && E.Unit == Uid) Damage += E.Value; Sides.Add(SideFor(Uid, Damage, Before, After)); if (Sides.Last().Model.IsEmpty()) return; }
	if (FightStyle == 2)
	{
		bool bHurts = false; for (const FL::FEvent& E : Outcome) bHurts |= E.Type == FL::EEvent::Damage;
		Queue([this, Outcome, bHurts, Player](float T, float) { if (T == 0 && bHurts) for (const FL::FEvent& E : Outcome) { const FVector Q = UnitPos(E.Unit); Fx->Tracer(Q + FVector(FMath::FRandRange(-90.f, 90.f), Player ? -420 : 420, 520), Q + FVector(0, 0, 20), .20f, 2.4f); } const bool bNow = T >= (bHurts ? .2f : 0.f); if (bNow && T < 50) { for (const FL::FEvent& E : Outcome) Show(E); StepTime = 100; } return T > 100.5f; }); return;
	}
	const int32 Marker = Cast.empty() ? FL::HQId(Player) : Cast.back();
	const FString MyCode = NationCode(Before.Players[Player].Nation), TheirCode = NationCode(Before.Players[1 - Player].Nation);
	QueueFilm(Str(Def(Card).Art), [this, Kind, Sides, Player, Marker, MyCode, TheirCode]() -> TSharedPtr<FFLFilm>
	{
		TSharedPtr<FFLOrder> F = MakeShared<FFLOrder>(); F->Begin(Stage.Get(), Kind, Sides, MyCode, TheirCode, Player == 0, FightStyle == 1, UnitPos(Marker), HomePos, HomeLook, Fov, FMath::Rand()); return F;
	}, [this, Outcome]() { for (const FL::FEvent& E : Outcome) Show(E); });
}
void AFLTable::QueueFilm(const FString& Label, TFunction<TSharedPtr<FFLFilm>()> Start, TFunction<void()> Results)
{
	Queue([this, Label, Start, Results](float T0, float Dt) -> bool
	{
		if (FightStyle == 2) { if (T0 == 0) Results(); return T0 > .7f; }
		if (T0 == 0)
		{
			if (!Stage) Stage = MakeShared<FFLStage>(*this);
			Stage->OnResults = Results; FFLBattle::bBusy = Quality > 0; Film = Start();
			for (const FString& N : Film->Models) { AFLRig* R = GetWorld()->SpawnActor<AFLRig>(); R->Setup(N); R->SetActorHiddenInGame(true); Rigs.Add(R); }
			DemoShot = -1; DemoFights++; DemoName = Label;
		}
		const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); if (!bDemo && T0 > .25f && PC && (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || PC->WasInputKeyJustPressed(EKeys::SpaceBar))) Film->Skip();
		const bool bDone = Film->Step(FMath::Min(Dt, .05f));
		for (int32 I = 0; I < Rigs.Num(); I++) if (Rigs[I]) Rigs[I]->Pose(Film->PoseOf(I));
		for (FFLFlying& F : Flying) F.bUsed = false;
		for (const FFLFilm::FRound& R : Film->Rounds)   // missiles, shells and bombs in the air, each with its own model
		{
			FFLFlying* Free = nullptr; for (FFLFlying& F : Flying) if (!F.bUsed && F.Model == R.Model) { Free = &F; break; }
			if (!Free) { FFLFlying N; N.Model = R.Model; N.Rig = GetWorld()->SpawnActor<AFLRig>(); N.Rig->Setup(R.Model); Flying.Add(N); Free = &Flying.Last(); }
			FFLPose P; P.bShow = true; P.Pos = R.Pos; P.Rot = R.bTurn ? R.Turn : FRotationMatrix::MakeFromXZ(R.Dir, FVector(0, .1, 1)).ToQuat(); P.Char = R.Char; P.Scale = R.Scale; P.Rotor = T0 * 620; Free->bUsed = true; Free->Rig->Pose(P);
		}
		for (FFLFlying& F : Flying) if (!F.bUsed) F.Rig->SetActorHiddenInGame(true);
		if (!Field) for (TActorIterator<AFLScene> It(GetWorld()); It; ++It) Field = *It;
		if (Field && bFilming == Film->bTable) { bFilming = !Film->bTable; Field->SetFightLight(bFilming); if (Fx) { Fx->SetSun(Field->SunWay, Field->SunSeen, Field->SkySeen); if (bFilming) Fx->Clear(); } Sharpness(); }
		HideCards(!Film->bTable); Bars = Film->Bars; UGameplayStatics::SetGlobalTimeDilation(this, Film->Slow);
		APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0); if (M) M->SetManualCameraFade(Film->Fade, FLinearColor::Black, false);
		CamPos = CamPosGoal = Film->Cam; CamLook = CamLookGoal = Film->Look; UCameraComponent* Lens = Camera->GetCameraComponent(); Lens->SetFieldOfView(Film->Fov);
		const bool bBlur = !Film->bTable; Lens->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = bBlur; Lens->PostProcessSettings.DepthOfFieldFocalDistance = FVector::Dist(Film->Cam, Film->Look); Lens->PostProcessSettings.bOverride_DepthOfFieldFstop = bBlur; Lens->PostProcessSettings.DepthOfFieldFstop = 11.f;   // the battlefield is a quarter of life size, so this blurs like f/2.8 on a real one; anything wider makes tanks look like toys
		if (bDemo && !bNoShots && DemoFights <= 40)   // one picture at the best moment of every camera shot, and one later on, when there may be a wreck
		{
			const bool bLate = !Film->bTable && Film->T > FMath::Max(1.6f, Film->Still + .8f); const int32 Id = Film->Shot * 2 + bLate;
			if (Id != DemoShot && Film->T > Film->Still) { DemoShot = Id; FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Demo/scene%02d_%s_%d%s.png"), DemoFights, *Label, Film->Shot, bLate ? TEXT("_late") : TEXT("")), true, false); }
		}
		if (!bDone) return false;
		for (AFLRig* R : Rigs) if (R) R->Destroy();
		Rigs.Empty(); Film.Reset(); Bars = 0; CamPosGoal = HomePos; CamLookGoal = HomeLook; CamSpeed = 3.4f; Lens->SetFieldOfView(Fov); if (M) M->StopCameraFade();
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
	if (Film && !Film->bTable) return;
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
	if (bShow && Screen == EFLScreen::Play && DemoTime > 5 && Steps.IsEmpty() && !Film)
	{
		// staged fights that between them show every model attacking, being hit and being destroyed, then one of every card scene
		enum { Plain, Stopped, Pins, Through, Scene };   // Through: air defence fires, but the attack still gets home
		struct FStaged { const char* A; const char* B; int32 To, Back, How; };
		static const FStaged Bill[] = {{"us8", "ru7", 9, 2, Plain}, {"ru7", "us8", 9, 2, Plain}, {"ru9", "us10", 9, 0, Plain}, {"us10", "ru7", 1, 1, Plain}, {"us13", "ru6", 9, 0, Plain}, {"ru6", "us13", 9, 1, Plain}, {"us14", "ru9", 9, 0, Plain}, {"us15", "", 9, 0, Plain}, {"ru11", "us12", 9, 0, Plain},
			{"us7", "ru1", 1, 9, Plain}, {"us1", "cn14", 9, 1, Plain}, {"cn15", "us8", 0, 9, Stopped}, {"us12", "ru7", 9, 1, Through}, {"us5", "ru7", 9, 1, Plain}, {"us8", "ru4", 9, 0, Plain}, {"uk10", "ru7", 0, 0, Pins},
			{"us16", "ru7", 9, 0, Scene}, {"uk15", "ru9", 9, 0, Scene}, {"ru15", "", 9, 0, Scene}, {"ru16", "us8,us1,us10", 9, 0, Scene}, {"ru18", "us8", 9, 0, Scene}, {"us17", "-", 0, 0, Scene}, {"uk16", "-", 0, 0, Scene}, {"cn17", "-", 0, 0, Scene}, {"us14", "-", 0, 0, Scene}, {"uk17", "us", 0, 0, Scene}, {"us7", "us7,us8", 0, 0, Scene}};
		// -FLOnly=1+9+14 stages just those, for a quick second look
		static const TArray<FString> Only = [] { FString W; TArray<FString> L; if (FParse::Value(FCommandLine::Get(), TEXT("FLOnly="), W)) W.ParseIntoArray(L, TEXT("+")); return L; }();
		while (Only.Num() && DemoNext < (int32)UE_ARRAY_COUNT(Bill) && !Only.Contains(FString::FromInt(DemoNext + 1))) { DemoNext++; DemoFights++; }
		if (DemoNext >= (int32)UE_ARRAY_COUNT(Bill)) DemoTime = 1001;
		else
		{
			const FStaged& X = Bill[DemoNext++]; auto Find = [](const FString& Id) { const auto& All = FL::Cards(); for (int32 I = 0; I < (int32)All.size(); I++) if (Id == UTF8_TO_TCHAR(All[I].Id)) return I; return 0; };
			FL::FState B = Real; int32 Next = 90001; const int32 Owner = X.A[0] == 'u' ? 0 : 1;
			auto Join = [&](const FString& Id, int32 O) { if (Id.IsEmpty()) return (int32)FL::HQId(O); FL::FUnit U; U.Uid = Next++; U.Card = Find(Id); U.Owner = O; U.Defense = 5; B.Players[O].Support.push_back(U); return (int32)U.Uid; };
			const FString Who = UTF8_TO_TCHAR(X.B);
			if (X.How == Scene)
			{
				std::vector<int32> Cast; std::vector<FL::FEvent> Out; TArray<FString> Ids; Who.ParseIntoArray(Ids, TEXT(","), true); if (Who.IsEmpty()) Ids.Add(FString());
				if (Who == TEXT("us")) Cast.push_back(FL::HQId(0)); else if (Who != TEXT("-")) for (const FString& Id : Ids) Cast.push_back(Join(Id, X.To ? 1 - Owner : Owner));
				if (X.To) for (int32 U : Cast) { FL::FEvent E; E.Type = FL::EEvent::Damage; E.Unit = U; E.Value = X.To; Out.push_back(E); }
				QueueScene(Find(UTF8_TO_TCHAR(X.A)), Owner, Cast, Out, B, B);
			}
			else
			{
				FClash C; C.From = Join(UTF8_TO_TCHAR(X.A), Owner); C.To = Join(Who, 1 - Owner); C.ToDamage = X.To; C.FromDamage = X.Back; C.bStopped = X.How == Stopped; C.bAirDefence = X.How == Stopped || X.How == Through; C.DefenceDamage = C.bAirDefence ? X.Back : 0; C.bPins = X.How == Pins; QueueFight(C, B, B);
			}
		}
	}
	// how smoothly the table and each film ran, in real time, written beside the pictures as speed.txt
	if (Screen == EFLScreen::Play && DemoTime > 5) DemoFrames.FindOrAdd(Film && !Film->bTable ? DemoName : FString(TEXT("table"))).Add((float)FApp::GetDeltaTime() * 1000);
	if (DemoTime > (bShow ? 1000 : 110))
	{
		FString Out;
		for (TPair<FString, TArray<float>>& P : DemoFrames)
		{
			TArray<float>& F = P.Value; F.Sort(); float Sum = 0; int32 Slow = 0; for (float V : F) { Sum += V; Slow += V > 34; }
			Out += FString::Printf(TEXT("%-14s %5d frames, average %.0f a second, slowest 1%% %.0f ms, worst %.0f ms, %d slower than 30 a second\n"), *P.Key, F.Num(), 1000 * F.Num() / FMath::Max(1.f, Sum), F[(F.Num() * 99) / 100], F.Last(), Slow);
		}
		FFileHelper::SaveStringToFile(Out, *(FPaths::ProjectSavedDir() / TEXT("Demo/speed.txt"))); FPlatformMisc::RequestExit(false);
	}
}
/** -FLHits as well: only the film, for four minutes, with (-FLFor=seconds: longer or shorter) three pictures of every vehicle and aircraft that is lost, Demo/hit_*.png: the flash, the fire and the smoke.
 *  -FLDemo -FLWatch: films a battle in every view and saves a picture every few seconds as Demo/watch_*.png, with how smoothly it ran as Demo/speed.txt. */
void AFLTable::DemoWatch(float Dt)
{
	WatchTime += Dt; if (Screen == EFLScreen::Over) { if (Theatre->Ready() && WatchTime > 3) { WatchTime = WatchShot = 0; WatchBattle(); } return; }
	WatchFrames[(int32)Theatre->View].Add((float)FApp::GetDeltaTime() * 1000); static const TCHAR* Names[] = {TEXT("film"), TEXT("command"), TEXT("free")};
	const float Every = Theatre->View == EFLView::Film ? 4.f : 3.f; float Since = 0; if (const int32 N = bHits ? Theatre->Losses(Since) : 0; N > 0)
	{
		static const float When[] = {.10f, .45f, 1.3f}; static const TCHAR* Part[] = {TEXT("a"), TEXT("b"), TEXT("c")}; if (N > HitSeen) { HitSeen = N; HitPart = Since < .4f ? 0 : 3; }
		if (HitPart < 3 && Since >= When[HitPart]) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Demo/hit_%02d%s.png"), HitSeen, Part[HitPart]), true, false); HitPart++; }
	}
	if (WatchTime - WatchShot > Every && !bNoShots && !bHits) { WatchShot = WatchTime; FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Demo/watch_%02d_%s.png"), ++WatchShots, Names[(int32)Theatre->View]), true, false); }
	const float Ends[] = {95, 115, 135, 200}; if (bHits) { if (WatchTime < HitsFor && !Theatre->bOver) return; WatchPart = 4; } if (WatchPart < 4 && (WatchTime > Ends[WatchPart] || (Theatre->bOver && WatchPart < 1))) { WatchPart++; if (WatchPart == 1) Theatre->SetView(EFLView::Command); else if (WatchPart == 2) Theatre->SetView(EFLView::Free); else if (WatchPart == 3) Theatre->SetView(EFLView::Film); }
	if (WatchPart < 4 && !(WatchPart == 3 && Theatre->bOver)) return;
	FString Out; for (int32 I = 0; I < 3; I++) { TArray<float>& F = WatchFrames[I]; if (!F.Num()) continue; F.Sort(); float Sum = 0; int32 Slow = 0; for (float V : F) { Sum += V; Slow += V > 46; } Out += FString::Printf(TEXT("%-8s %5d frames, average %.1f a second, slowest 1%% %.0f ms, worst %.0f ms, %d missed the 24 a second\n"), Names[I], F.Num(), 1000 * F.Num() / FMath::Max(1.f, Sum), F[(F.Num() * 99) / 100], F.Last(), Slow); }
	FFileHelper::SaveStringToFile(Out, *(FPaths::ProjectSavedDir() / TEXT("Demo/speed.txt"))); FPlatformMisc::RequestExit(false);
}
/** One track for the menus and a random one of two for each battle, turned down while a fight is on screen. */
void AFLTable::Music()
{
	const bool bBattle = Screen == EFLScreen::Mulligan || Screen == EFLScreen::Play || Screen == EFLScreen::Watch, bOn = ScoreName.StartsWith(bBattle ? TEXT("music_battle") : TEXT("music_menu"));
	if (!bOn)
	{
		if (Score) Score->FadeOut(1.5f, 0);
		ScoreName = bBattle ? FString::Printf(TEXT("music_battle_%d"), FMath::RandRange(1, 2)) : FString(TEXT("music_menu")); ScoreLevel = -1; USoundBase* B = Snd(ScoreName); Score = B ? UGameplayStatics::SpawnSound2D(this, B, 1.f, 1.f, 0.f, nullptr, true) : nullptr;
	}
	const float Level = !bMusic ? 0.f : (Film && !Film->bTable) || Screen == EFLScreen::Watch ? .20f : bBattle ? .34f : .50f; if (!Score || Level == ScoreLevel) return;
	Score->AdjustVolume(ScoreLevel < 0 ? 0.f : .6f, Level); ScoreLevel = Level; UE_LOG(LogTemp, Display, TEXT("Music: %s, volume %.2f, %s"), *ScoreName, Level, Score->IsPlaying() ? TEXT("playing") : TEXT("NOT PLAYING"));
}
void AFLTable::Tick(float Dt)
{
	Super::Tick(Dt);
	if (ToLoad.Num()) { const FString N = ToLoad.Last(); ToLoad.Pop(); if (AFLRig* R = GetWorld()->SpawnActor<AFLRig>()) { R->Setup(N); R->Meshes(Kept); R->Destroy(); } }
	if (Theatre && Theatre->Wanted()) Theatre->Load();
	if (Screen == EFLScreen::Watch) { Music(); if (bWatch) DemoWatch(Dt); if (Theatre->IsOpen()) { Theatre->Step(Dt); if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->bShowMouseCursor = Theatre->View == EFLView::Command || Theatre->Idle < 2.5f || Theatre->bOver; if (PC->WasInputKeyJustPressed(EKeys::Escape)) StopWatching(); } } return; }
	BannerTime = FMath::Max(0.f, BannerTime - Dt); HintTime = FMath::Max(0.f, HintTime - Dt);
	Music(); Input(Dt); if (bWatch) DemoWatch(Dt); else if (bDemo) Demo(Dt);
	if (Steps.Num())
	{
		const TSharedPtr<FStep> Now = Steps[0]; const bool bDone = Now->Run(StepTime, Dt); StepTime += Dt;
		if (Steps.Num() && Steps[0] == Now && bDone) { Steps.RemoveAt(0); StepTime = 0; }
	}
	else if (Screen == EFLScreen::Play && Real.Phase == FL::EPhase::Play && (Real.Active == 1 || bDemo) && !bShow) { Think -= Dt; if (Think <= 0) { Think = .55f; Do(FL::PickAction(Real, Real.Active, (uint32)FMath::Rand())); } }
	MoveCamera(Dt);
}
