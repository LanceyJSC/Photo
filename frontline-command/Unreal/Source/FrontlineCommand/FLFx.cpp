#include "FLFx.h"
#include "FLAssets.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Kismet/GameplayStatics.h"

using namespace FLAssets;

namespace
{
const FVector FireAt[] = {At(-7.5, 1.3, .1), At(8.0, 1.0, .1), At(5.6, 7.8, .2), At(-2.5, 13.8, .4)};
struct FFLFilmOf { const TCHAR* Name; float Tall; };   // height of the picture for each unit of width
const FFLFilmOf Films[] = {{TEXT("shell"), 1.f}, {TEXT("fireball"), 1.25f}, {TEXT("burn"), 2.f}, {TEXT("jet"), 2.f}, {TEXT("muzzle"), 1.5f}, {TEXT("puff"), 1.f}};
constexpr float Foot = .047f;   // the ground line, above the bottom edge of the picture, in widths
// how much light each kind of smoke gives back
const FLinearColor Oil(.030f, .027f, .025f), Soot(.075f, .068f, .062f), Earth(.150f, .112f, .078f), Dry(.235f, .185f, .130f), White(.36f, .345f, .325f), Powder(.25f, .235f, .215f);
}

AFLFx::AFLFx() { PrimaryActorTick.bCanEverTick = true; USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }

void AFLFx::BeginPlay()
{
	Super::BeginPlay();
	auto Make = [this](FFLPuff& P, const TCHAR* M) { P.Comp = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(M), false); P.Mat = P.Comp->CreateDynamicMaterialInstance(0); P.Comp->SetVisibility(false); };
	Puffs.SetNum(bField ? 320 : 200); for (FFLPuff& P : Puffs) Make(P, TEXT("M_Sprite"));
	Numbers.SetNum(12); for (FFLPuff& P : Numbers) { Make(P, TEXT("M_Number")); P.bNumber = true; }
	auto MakeFilm = [this](FFLPyro& P) { P.Comp = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Pyro")), false); P.Mat = P.Comp->CreateDynamicMaterialInstance(0); P.Mat->SetScalarParameterValue(TEXT("Soft"), 30 * Big); P.Comp->SetVisibility(false); P.Kind = EFLPyro::Count; };
	Large = bField ? 800 : 340; Pyros.SetNum(bField ? 1500 : 560); for (FFLPyro& P : Pyros) MakeFilm(P);
	Chunks.SetNum(bField ? 260 : 150); for (int32 I = 0; I < Chunks.Num(); I++) { Chunks[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Stone_%d"), 7 + I % 3)), nullptr, false); Chunks[I].Comp->SetVisibility(false); }
	Metal.SetNum(bField ? 120 : 48); for (int32 I = 0; I < Metal.Num(); I++) { Metal[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Debris_%d"), I % 6)), nullptr, true); Metal[I].Comp->SetVisibility(false); }
	auto MakeLight = [this](const FLinearColor& C, float Radius) { UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(GetRootComponent()); L->RegisterComponent(); L->SetIntensityUnits(ELightUnits::Candelas); L->SetLightColor(C); L->SetAttenuationRadius(Radius); L->SetIntensity(0); L->SetCastShadows(false); return L; };
	Lamps.SetNum(bField ? 10 : 6); for (FFLLamp& L : Lamps) L.Light = MakeLight(FLinearColor(1.f, .52f, .18f), 900 * Big);
	Fires.SetNum(bField ? 48 : 12); for (FFLFire& F : Fires) { MakeFilm(F.Film); F.Light = MakeLight(FLinearColor(1.f, .40f, .10f), 560 * Big); }
	if (!bField) for (int32 I = 0; I < 60; I++) Tick(.15f);   // start with the smoke already risen
}
void AFLFx::SetSun(const FVector& Way, const FLinearColor& Direct, const FLinearColor& Sky) { SunWay = Way.GetSafeNormal(); SunLight = Direct; SkyLight = Sky; }

// ---------- small bright things: flashes, sparks, tracers ----------
FFLPuff& AFLFx::Add(const TCHAR* Sprite, const FVector& Pos, const FVector& Vel, float Life, float S0, float S1, const FLinearColor& C)
{
	FFLPuff& P = Puffs[Next]; Next = (Next + 1) % Puffs.Num();
	P.Mat->SetTextureParameterValue(TEXT("Sprite"), Tex(Sprite)); P.Pos = Pos; P.Vel = Vel; P.Life = Life; P.Age = 0; P.Size0 = S0; P.Size1 = S1; P.Color = C; P.Angle = Rnd.FRandRange(0, 360); P.Spin = Rnd.FRandRange(-14, 14); P.Gravity = 0; P.Drag = 0; P.FadeIn = .04f; P.Trail = P.Run = 0; P.Comp->SetVisibility(true); return P;
}
void AFLFx::Lamp(const FVector& Pos, float Power, float Life) { FFLLamp& L = Lamps[NextLamp]; NextLamp = (NextLamp + 1) % Lamps.Num(); L.Light->SetWorldLocation(Pos); L.Age = 0; L.Life = Life; L.Power = Power * Big * Big; }

// ---------- simulated fire and smoke ----------
/** A thin streamer of smoke behind something flying: closely spaced and spreading, so that it reads as one ribbon. */
void AFLFx::Wisp(const FVector& Pos, const FVector& Vel, float S, float& Run, float Dt)
{
	const float Speed = Vel.Size(), Every = 9 * S + 3 * Big; Run += Speed * Dt; int32 Most = 5;
	while (Run > Every && Most--) { Run -= Every; FFLPyro& P = Pyro(EFLPyro::Billow, Pos - Vel.GetSafeNormal() * Run + Rnd.VRand() * 2 * S, 1.7f, 26 * S, 74 * S, Soot, 0, true); P.Start = .45f; P.Fade = .26f; P.FadeIn = .05f; P.Vel = Vel * .06; }
}
void AFLFx::Load(FFLPyro& P, EFLPyro Kind)
{
	if (P.Kind == Kind) return; P.Kind = Kind; const FString N = Films[(int32)Kind].Name; static const TCHAR* Slots[] = {TEXT("SideA"), TEXT("SideB"), TEXT("HeatA"), TEXT("HeatB")};
	for (int32 I = 0; I < 4; I++) P.Mat->SetTextureParameterValue(Slots[I], Tex(TEXT("Pyro_") + N + (I < 2 ? TEXT("_A") : TEXT("_B"))));
}
FFLPyro& AFLFx::Pyro(EFLPyro Kind, const FVector& Pos, float Life, float S0, float S1, const FLinearColor& Smoke, float Fire, bool bSmall)
{
	const int32 Turn0 = bSmall ? Large + NextSmall : NextPyro; if (bSmall) NextSmall = (NextSmall + 1) % (Pyros.Num() - Large); else NextPyro = (NextPyro + 1) % Large; FFLPyro& P = Pyros[Turn0]; Load(P, Kind); const bool bBillow = Kind == EFLPyro::Billow;
	P.Pos = Pos; P.Vel = FVector::ZeroVector; P.Along = FVector::UpVector; P.Smoke = Smoke; P.Age = 0; P.Life = Life; P.Size0 = S0; P.Size1 = S1; P.Fire = Fire; P.Fade = 1; P.Drag = P.Gravity = P.FadeIn = 0; P.Roll = bBillow ? Rnd.FRandRange(0, 360) : Rnd.FRandRange(-5, 5); P.Spin = bBillow ? Rnd.FRandRange(-9, 9) : 0; P.bFlip = Rnd.RandRange(0, 1) > 0; P.bFlat = false;
	P.Start = bBillow ? Rnd.FRandRange(.10f, .26f) : 0; P.End = 1; P.Comp->SetVisibility(false); return P;
}
/** Turns one film towards the camera, picks its frame and works out how much light reaches it from each side. */
void AFLFx::Show(FFLPyro& P, float Film, float Fade, const FVector& Eye, const FVector& Up)
{
	if (Fade < .004f) { P.Comp->SetVisibility(false); return; }
	const FFLFilmOf& K = Films[(int32)P.Kind]; const bool bBillow = P.Kind == EFLPyro::Billow, bLoop = P.Kind == EFLPyro::Burn || P.Kind == EFLPyro::Jet; const FVector N = (Eye - P.Pos).GetSafeNormal(), Way = bBillow ? Up : P.Along, Flat = Way - N * (Way | N);
	const FVector Top = FQuat(N, FMath::DegreesToRadians(P.Roll)) * (Flat.SizeSquared() < 1e-4 ? Up : Flat.GetSafeNormal()), Right = N ^ Top;   // right as the camera sees it
	const double S = FMath::Lerp(P.Size0, P.Size1, FMath::Sqrt(FMath::Clamp(P.Age / P.Life, 0.f, 1.f))) / 100., Long = K.Tall * (P.Kind == EFLPyro::Muzzle || P.Kind == EFLPyro::Jet ? FMath::Lerp(.45, 1., Flat.Size()) : 1.);   // a jet of flame coming towards the camera looks shorter
	P.Comp->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZY(N, -Top).ToQuat(), bBillow ? P.Pos : P.Pos + Top * (Long * .5 - Foot) * 100 * S, FVector(P.bFlip ? -S : S, S * Long, 1))); P.Comp->SetVisibility(true);
	const float F = Film * (bLoop ? 64.f : 62.99f); const int32 A = (int32)F % 64, B = (A + 1) % 64;
	P.Mat->SetVectorParameterValue(TEXT("Cells"), FLinearColor((A % 8) / 8.f, (A / 8) / 8.f, (B % 8) / 8.f, (B / 8) / 8.f)); P.Mat->SetScalarParameterValue(TEXT("Mix"), FMath::Frac(F));
	const FVector L = -SunWay; const double X = L | Right, Y = L | Top, Z = L | N; const float Through = .22f * FMath::Square(FMath::Min(0., Z)) + .15f * FMath::Square(FMath::Min(0., Y)); float R = FMath::Square(FMath::Max(0., X)) + Through, Q = FMath::Square(FMath::Max(0., -X)) + Through; if (P.bFlip) Swap(R, Q);
	P.Mat->SetVectorParameterValue(TEXT("SunFrom"), FLinearColor(R, Q, FMath::Square(FMath::Max(0., Y)) + Through, FMath::Square(FMath::Max(0., Z))) * 1.35f); P.Mat->SetVectorParameterValue(TEXT("SunLight"), SunLight); P.Mat->SetVectorParameterValue(TEXT("SkyLight"), SkyLight);
	const float Rolled = FMath::Clamp((float)(Top | FVector::UpVector), 0.f, 1.f); P.Mat->SetVectorParameterValue(TEXT("SkyFrom"), FLinearColor(.12f + .07f * (1 - Rolled), .12f + .07f * (1 - Rolled), .36f * Rolled + .07f, .13f));
	P.Mat->SetVectorParameterValue(TEXT("Smoke"), P.Smoke); P.Mat->SetScalarParameterValue(TEXT("Fire"), P.Fire); P.Mat->SetScalarParameterValue(TEXT("Fade"), Fade);
}
void AFLFx::Ask(const FVector& Pos, const FVector& Dir, float S, bool bJet)
{
	FFLFire* Best = nullptr; double Near = FMath::Square((bJet ? 32. : bField ? 26. : 48.) * Big);
	for (FFLFire& F : Fires) if (F.bJet == bJet && !F.bKeep && F.Heat > 0 && Clock - F.Asked < 1) { const double D = FVector::DistSquared(bJet && bField ? F.Goal : F.Film.Pos, Pos); if (D < Near) { Near = D; Best = &F; } }
	if (!Best && bJet && bField)   // a flame on something fast: the one that was just behind here a moment ago
	{
		double Side = 250; for (FFLFire& F : Fires) if (F.bJet && !F.bKeep && F.Heat > 0 && Clock - F.Asked < .15f) { const FVector G = Pos - F.Goal; const double Go = -(G | Dir), Off = (G + Dir * Go).Size(); if (Go > 0 && Go < 3000 && Off < Side + Go * .35) { Side = Off; Best = &F; } }
	}
	if (!Best)   // light a new one: the coldest that nobody asks for
	{
		for (FFLFire& F : Fires) if (!F.bKeep && (!Best || F.Asked < Best->Asked)) Best = &F;
		if (!Best) return; Best->Heat = .01f; Best->bJet = bJet; Best->Next = Clock; FFLPyro& P = Best->Film; Load(P, bJet ? EFLPyro::Jet : EFLPyro::Burn); P.Age = Rnd.FRandRange(0, 2); P.Life = 1e6f; P.bFlip = Rnd.RandRange(0, 1) > 0; P.Roll = bJet ? 0 : 3; P.Pos = Best->Goal = Pos; Best->Vel = FVector::ZeroVector; Best->Asked = Clock;
	}
	if (bJet && bField) { const float Since = Clock - Best->Asked; Best->Vel = (Pos - Best->Goal) * (Since > .001f ? 1.f / Since : 24.f); Best->Goal = Pos; Best->Asked = Clock; FFLPyro& P = Best->Film; P.Along = Dir; P.Size0 = P.Size1 = 135.f * S; P.Smoke = Soot; P.Fire = 1.5f; return; }   // drawn a step behind, like everything that moves
	Best->Asked = Clock; FFLPyro& P = Best->Film; P.Pos = FMath::Lerp(P.Pos, Pos, FVector::DistSquared(P.Pos, Pos) > 900 * Big * Big ? 1. : .2); P.Along = Dir; P.Size0 = P.Size1 = (bJet ? 135.f : 200.f) * S; P.Smoke = bJet ? Soot : Oil; P.Fire = bJet ? 1.5f : 1.15f;
}
void AFLFx::Burn(const FVector& Pos, float S)
{
	S *= Big; const FVector Up = (FVector::UpVector + FVector(.10, .03, 0)).GetSafeNormal(); if (!bField) { Ask(Pos, Up, S, false); return; }
	// several flames of different heights standing round one another, not one sheet of fire
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0); const double D = Cam ? FVector::Dist(Cam->GetCameraLocation(), Pos) : 1e5; if (D > 32000) { Ask(Pos, Up, S * .9f, false); return; }
	static const float Where[][4] = {{.9f, .25f, 0, .62f}, {-.55f, .75f, .1f, .5f}, {-.35f, -.85f, 0, .55f}, {.1f, 0, .35f, .8f}}; for (const auto& W : Where) Ask(Pos + FVector(W[0], W[1], W[2]) * 38 * S, (Up + FVector(W[0], W[1], 0) * .16).GetSafeNormal(), S * W[3], false);
}
void AFLFx::Jet(const FVector& Pos, const FVector& Dir, float S) { Ask(Pos, Dir, S * Big, true); }

void AFLFx::Clear()
{
	for (FFLPuff& P : Puffs) { P.Life = 0; P.Comp->SetVisibility(false); }
	for (FFLPyro& P : Pyros) { P.Life = 0; P.Comp->SetVisibility(false); }
	for (FFLFire& F : Fires) if (!F.bKeep) { F.Heat = 0; F.Asked = -99; F.Film.Comp->SetVisibility(false); F.Light->SetIntensity(0); }
	for (TArray<FFLChunk>* All : {&Chunks, &Metal}) for (FFLChunk& C : *All) { C.Life = 0; C.Comp->SetVisibility(false); }
}
void AFLFx::Throw(TArray<FFLChunk>& From, int32& Turn, const FVector& Pos, float S, int32 Count, float Lump)
{
	for (int32 I = 0; I < Count; I++)
	{
		FFLChunk& C = From[Turn]; Turn = (Turn + 1) % From.Num(); FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .55; const bool bMetal = &From == &Metal;
		C.Pos = Pos; C.Vel = V * Rnd.FRandRange(110, 360) * S; C.Axis = Rnd.VRand(); C.Spin = Rnd.FRandRange(200, 700); C.Size = Rnd.FRandRange(.35f, 1.f) * Lump; C.Age = 0; C.Life = bMetal ? 30.f : Rnd.FRandRange(1.9f, 3.6f); C.bRest = false; C.Floor = Pos.Z - 38 * Big; C.Trail = bMetal && I % 3 == 0 ? .7f : 0; C.Run = 0; C.Comp->SetVisibility(true);
	}
}

// ---------- what the game asks for ----------
void AFLFx::Flame(const FVector& Pos, const FVector& Dir, float S)
{
	S *= Big; FFLPuff& G = Add(TEXT("Glow"), Pos, FVector::ZeroVector, .03f, 40 * S, 34 * S, FLinearColor(3.f, 1.5f, .55f, .8f)); G.FadeIn = 0;
	for (int32 I = 0; I < 3; I++) { FFLPuff& F = Add(TEXT("Fire"), Pos - Dir * (6 + I * 10) * S, FVector::ZeroVector, .03f, (18 - I * 4) * S, (17 - I * 4) * S, FLinearColor(6.f, 3.8f, 2.f, .9f)); F.FadeIn = 0; }   // for one picture only: it is asked for again, further on, in the next
}
void AFLFx::Wreck(const FVector& Pos, float S)
{
	S *= Big; Throw(Metal, NextMetal, Pos + FVector(0, 0, 4 * S), S, 14, bField ? .8f : .25f);
	for (int32 I = 0; I < 9; I++)   // burning pieces trailing smoke, in long arcs
	{
		FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .8; V *= Rnd.FRandRange(150, 330) * S; FFLPuff& F = Add(TEXT("Glow"), Pos, V, Rnd.FRandRange(1.1f, 2.1f), 5.f * S, 1.8f * S, FLinearColor(22.f, 8.f, 1.6f, 1)); F.Gravity = 300 * Big; F.FadeIn = 0;
		F.Trail = .45f * S;
	}
}
void AFLFx::Far(const FVector& Pos, float S)
{
	S *= Big; FFLPyro& B = Pyro(EFLPyro::Shell, Pos - FVector(0, 0, 3 * S), 3.4f, 210 * S, 250 * S, Earth, 1.f); B.Along = FVector(Rnd.FRandRange(-.12f, .12f), 0, 1).GetSafeNormal();
	for (int32 I = 0; I < 3; I++) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + FVector(Rnd.FRandRange(-40, 40), Rnd.FRandRange(-20, 20), 40 + I * 30) * S, Rnd.FRandRange(5.f, 8.f), 90 * S, 260 * S, I % 2 ? Earth : Soot); P.Vel = FVector(18, 4, 20 + I * 10) * S; P.FadeIn = 1.f; P.Fade = .55f; }   // the cloud that hangs after the earth has fallen
}
void AFLFx::Muzzle(const FVector& Pos, const FVector& Dir, float S)
{
	const float K = S; S *= Big; Add(TEXT("Flash"), Pos + Dir * 12 * S, Dir * 60 * Big, .07f, 50 * S, 90 * S, FLinearColor(9, 5.4f, 2.4f, 1)); Add(TEXT("Glow"), Pos + Dir * 10 * S, FVector::ZeroVector, .10f, 85 * S, 110 * S, FLinearColor(1.7f, .75f, .24f, .45f));
	if (K >= .3f)
	{
		FFLPyro& B = Pyro(EFLPyro::Muzzle, Pos - Dir * 8 * S, 1.5f, 175 * S, 215 * S, Powder, 2.8f); B.Along = Dir; B.Vel = FVector(10, 3, 8) * Big;   // burning gas driven out along the barrel, then its smoke
		const FVector Rt = (Dir ^ FVector::UpVector).GetSafeNormal(), Up = Rt ^ Dir; for (int32 I = 0; I < 4; I++) { const double A = I * HALF_PI + .8; FFLPyro& P = Pyro(EFLPyro::Muzzle, Pos, 1.1f, 80 * S, 115 * S, Powder, 1.7f); P.Along = (Dir * .75 + (Rt * FMath::Cos(A) + Up * FMath::Sin(A)) * .65).GetSafeNormal(); P.Fade = .8f; }   // and out of the sides of the muzzle brake
		for (int32 I = 0; I < 6; I++) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + (Dir * (14 + I * 18) + Rnd.VRand() * 12) * S, Rnd.FRandRange(2.2f, 4.2f), 30 * S, 135 * S, Powder); P.Vel = Dir * Rnd.FRandRange(50, 190) * S + (Rnd.VRand() * 14 + FVector(12, 4, 10)) * Big; P.Drag = 2.4f; P.FadeIn = .12f; P.Fade = .40f; }
	}
	else Add(TEXT("Fire"), Pos + Dir * 12 * S, Dir * 190 * S, .05f, 26 * S, 40 * S, FLinearColor(6.f, 3.6f, 1.8f, .9f));
	Lamp(Pos + (Dir * 34 * K + FVector(0, 0, 14)) * Big, 60 * K, .14f); Shake = FMath::Max(Shake, 5.f * K);
}
/** Smoke that wells up in many separate rolls, some nearer to the viewer than others, some later than others. */
void AFLFx::Smother(const FVector& Pos, float S, int32 Count, float Wide, float Late)
{
	for (int32 I = 0; I < Count; I++)
	{
		const double A = I * 2.4 + Rnd.FRandRange(-.4f, .4f), R = Wide * FMath::Sqrt((I + .5) / Count); const FVector O(FMath::Cos(A) * R, FMath::Sin(A) * R, Rnd.FRandRange(.05f, .6f) * Wide); FFLPyro& P = Pyro(EFLPyro::Billow, Pos + O * S, Rnd.FRandRange(4.5f, 8.5f), Rnd.FRandRange(52, 84) * S, Rnd.FRandRange(170, 270) * S, I % 3 ? Oil : Soot);
		P.Age = -Rnd.FRandRange(.05f, Late); P.Vel = (FVector(O.X, O.Y, 0) * .28 + FVector(18, 5, Rnd.FRandRange(34, 88))) * S; P.Drag = .45f; P.FadeIn = .55f; P.Fade = .72f;
	}
}
/** The shock runs out along the ground and lifts everything loose. */
void AFLFx::Ring(const FVector& Low, float S, int32 Count, const FLinearColor& C)
{
	for (int32 I = 0; I < Count / 2; I++) { const double A = Rnd.FRandRange(0.f, 6.28f); const FVector V(FMath::Cos(A), FMath::Sin(A), 0); FFLPyro& P = Pyro(EFLPyro::Shell, Low + V * Rnd.FRandRange(10, 30) * S, Rnd.FRandRange(1.1f, 1.9f), Rnd.FRandRange(60, 120) * S, Rnd.FRandRange(110, 190) * S, I % 2 ? Earth : C, .15f); P.Along = (V * Rnd.FRandRange(.8f, 1.6f) + FVector(0, 0, .7)).GetSafeNormal(); P.Fade = Rnd.FRandRange(.30f, .55f); }   // earth torn out in low jets
	for (int32 I = 0; I < Count; I++) { const double A = (I + Rnd.FRandRange(-.3f, .3f)) * 2 * PI / Count; const FVector V(FMath::Cos(A), FMath::Sin(A), .06); FFLPyro& P = Pyro(EFLPyro::Billow, Low + (V * Rnd.FRandRange(18, 42) + FVector(0, 0, 8)) * S, Rnd.FRandRange(1.9f, 3.6f), Rnd.FRandRange(46, 74) * S, Rnd.FRandRange(125, 200) * S, C); P.Vel = V * Rnd.FRandRange(230, 520) * S; P.Drag = 3.1f; P.FadeIn = .16f; P.Fade = Rnd.FRandRange(.22f, .46f); P.Start = Rnd.FRandRange(.25f, .55f); }
}
void AFLFx::Explosion(const FVector& Pos, float S, float Drop)
{
	const float K = S; S *= Big; const bool bGround = Drop > 0, bEarth = bGround && Drop < 14 * Big; const FVector Low = Pos - FVector(0, 0, bGround ? Drop : 12 * S);   // bEarth: went off in the soil, not on something made of steel
	Add(TEXT("Flash"), Pos + FVector(0, 0, 14 * S), FVector::ZeroVector, .06f, 80 * S, 150 * S, FLinearColor(9, 5.4f, 2.4f, 1)); Add(TEXT("Glow"), Pos + FVector(0, 0, 20 * S), FVector::ZeroVector, .16f, 170 * S, 220 * S, FLinearColor(1.3f, .52f, .15f, .45f));
	if (bEarth)
	{
		// a fountain of soil: one tall jet and others leaning out all round it, with only a wink of fire
		{ FFLPyro& E = Pyro(EFLPyro::Shell, Low, 3.f, 215 * S, 250 * S, Earth, .9f); E.Along = FVector(Rnd.FRandRange(-.1f, .1f), Rnd.FRandRange(-.1f, .1f), 1).GetSafeNormal(); }
		const double Turn = Rnd.FRandRange(0.f, 6.28f); for (int32 I = 0; I < 5; I++) { const double A = Turn + I * 1.2566; const FVector V(FMath::Cos(A), FMath::Sin(A), 0); FFLPyro& E = Pyro(EFLPyro::Shell, Low + V * 20 * S, Rnd.FRandRange(2.1f, 2.9f), Rnd.FRandRange(105, 160) * S, Rnd.FRandRange(130, 190) * S, I % 2 ? Earth : Dry, .35f); E.Along = (V * Rnd.FRandRange(.25f, .55f) + FVector(0, 0, 1)).GetSafeNormal(); E.Age = -Rnd.FRandRange(0.f, .07f); }
		Ring(Low, S, 16, Dry); Throw(Chunks, NextChunk, Pos, S, 34, .014f * S);
		for (int32 I = 0; I < 8; I++) { const double A = I * 2.4, R = 14 + I * 7; FFLPyro& P = Pyro(EFLPyro::Billow, Low + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 30 + I * 13) * S, Rnd.FRandRange(5.f, 9.f), 60 * S, Rnd.FRandRange(190, 280) * S, I % 2 ? Earth : Dry); P.Age = -Rnd.FRandRange(.1f, .7f); P.Vel = FVector(17, 5, 14 + I * 4) * S; P.Drag = .4f; P.FadeIn = 1.f; P.Fade = .42f; }   // the dust that hangs when the earth has come down
	}
	else
	{
		// fire bursts out on every side of what was hit and rolls up round it
		const double Turn = Rnd.FRandRange(0.f, 6.28f); const int32 N = K > 1.4f ? 7 : 5;
		for (int32 I = 0; I < N; I++) { const double A = Turn + I * 2.4, R = I ? 26 + 9 * (I % 3) : 0; const FVector V(FMath::Cos(A) * R, FMath::Sin(A) * R, I ? Rnd.FRandRange(-10, 22) : 8); FFLPyro& P = Pyro(EFLPyro::Fireball, Pos + (V - FVector(0, 0, 14)) * S, Rnd.FRandRange(1.5f, 3.1f), (I ? Rnd.FRandRange(84, 150) : 178) * S, (I ? Rnd.FRandRange(130, 215) : 262) * S, I % 2 ? Oil : Soot, Rnd.FRandRange(1.5f, 2.6f)); P.Start = I ? Rnd.FRandRange(0.f, .10f) : .02f; P.Along = (V.GetSafeNormal() * (I ? .75 : 0) + FVector(0, 0, 1)).GetSafeNormal(); P.Age = -(I ? Rnd.FRandRange(0.f, .16f) : 0.f); P.Vel = V * 1.6 * S; P.Drag = 2.5f; }
		if (bGround) Ring(Low, S * .9f, 20, Dry); Smother(Pos, S, K > 1.4f ? 12 : 8, 48, 1.5f); Throw(Chunks, NextChunk, Pos, S, 12, .010f * S); if (K > .6f) Throw(Metal, NextMetal, Pos, S * .9f, 5, bField ? .5f : .18f);
		for (int32 I = 0; I < 5; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .45; FFLPuff& F = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(170, 380) * S, Rnd.FRandRange(.7f, 1.4f), 3.6f * S, 1.3f * S, FLinearColor(22.f, 8.f, 1.6f, 1)); F.Gravity = 300 * Big; F.FadeIn = 0; F.Trail = .30f * S; }
	}
	if (bGround) { FFLPuff& G = Add(TEXT("Scorch"), Low + FVector(0, 0, 1.5 * Big), FVector::ZeroVector, 9.f, 110 * S, 118 * S, FLinearColor(1, 1, 1, .8f)); G.Drag = -1; }   // lies flat on the ground
	for (int32 I = 0; I < 22; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .4; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(180, 620) * S, Rnd.FRandRange(.35f, 1.2f), 2.2f * S, .7f * S, FLinearColor(12, 3.4f, .25f, 1)); P.Gravity = 420 * Big; }
	Lamp(Pos + FVector(0, 0, 85 * S), (bField ? 26 : 60) * K * K, .5f); Shake = FMath::Max(Shake, 11.f * K);
}
void AFLFx::Tracer(const FVector& From, const FVector& To, float Time, float S) { S *= Big * (bField ? .5f : 1.f); FFLPuff& P = Add(TEXT("Glow"), From, (To - From) / Time, Time, 8 * S, 8 * S, FLinearColor(16, 7.4f, 2.4f, 1)); P.FadeIn = 0; }
void AFLFx::Trail(const FVector& Pos, float S) { S *= Big; FFLPyro& P = Pyro(EFLPyro::Billow, Pos + Rnd.VRand() * 2 * S, bField ? 5.5f : 3.4f, (bField ? 150 : 40) * S, (bField ? 235 : 115) * S, S > 1.6f * Big ? Oil : White, 0, true); P.Vel = (Rnd.VRand() * 5 + FVector(5, 2, 2)) * Big; P.Drag = 1; P.FadeIn = .04f; P.Fade = S > 1.6f * Big ? .6f : bField ? .17f : .32f; P.Start = Rnd.FRandRange(.46f, .70f); }
void AFLFx::Dust(const FVector& Pos, const FVector& Vel, float S) { S *= Big; FFLPyro& P = Pyro(EFLPyro::Billow, Pos + Rnd.VRand() * 6 * Big, Rnd.FRandRange(1.4f, 2.8f), 18 * S, 112 * S, Dry, 0, true); P.Vel = Vel + Rnd.VRand() * 12 * Big; P.Drag = 2.f; P.FadeIn = .14f; P.Fade = .42f; }
void AFLFx::Spark(const FVector& Pos, float S)
{
	const float K = S; S *= Big; Add(TEXT("Flash"), Pos, FVector::ZeroVector, .05f, 16 * S, 28 * S, FLinearColor(9, 5, 2.4f, 1)); FFLPyro& D = Pyro(EFLPyro::Billow, Pos, 1.1f, 12 * S, 62 * S, Dry); D.Vel = (FVector(0, 0, 40) + Rnd.VRand() * 20) * Big; D.Drag = 2; D.Fade = .7f;
	for (int32 I = 0; I < 6; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .3; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(130, 320) * Big, Rnd.FRandRange(.15f, .4f), 3.2f * S, 1.f * S, FLinearColor(24, 8.5f, 1.4f, 1)); P.Gravity = 420 * Big; }
	Shake = FMath::Max(Shake, 1.6f * K);
}
void AFLFx::Number(const FVector& Pos, int32 Value, const FLinearColor& C)
{
	FFLPuff& P = Numbers[NextNumber]; NextNumber = (NextNumber + 1) % Numbers.Num(); SetNumber(P.Mat, Value); P.Mat->SetVectorParameterValue(TEXT("Color"), C); P.Mat->SetScalarParameterValue(TEXT("Lift"), .9f);
	P.Pos = Pos; P.Vel = FVector(0, 0, 62); P.Drag = 1.5f; P.Life = 1.25f; P.Age = 0; P.Size0 = 125; P.Size1 = 82; P.Angle = 0; P.Spin = 0; P.Gravity = 0; P.Comp->SetVisibility(true);
}

void AFLFx::Tick(float Dt)
{
	Super::Tick(Dt); if (bField) Dt = FMath::Min(Dt, .1f * FMath::Max(1.f, CustomTimeDilation)); Clock += Dt;   // after a slow picture the battle does not jump ahead, so neither may its smoke
	 Shake *= FMath::Exp(-6.f * Dt);
	if (!bField) for (int32 I = 0; I < (int32)UE_ARRAY_COUNT(FireAt); I++)   // the ruins that burn all through the battle
	{
		FFLFire& F = Fires[I]; const float S = I < 2 ? .8f : 1.5f; if (!F.bKeep) { F.bKeep = true; F.Heat = 1; F.Film.Age = I * .7f; F.Film.Life = 1e6f; F.Film.Pos = FireAt[I]; F.Film.Along = FVector(.10, .03, 1).GetSafeNormal(); F.Film.Size0 = F.Film.Size1 = 200 * S; F.Film.Smoke = Oil; F.Film.Fire = 1.1f; Load(F.Film, EFLPyro::Burn); }
		F.Asked = Clock;
	}
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector(0, 900, 1000); const FRotationMatrix CamM(Cam ? Cam->GetCameraRotation() : FRotator::ZeroRotator); const FVector Up = CamM.GetUnitAxis(EAxis::Z);
	auto Clear01 = [&](const FVector& P, float S) { return FMath::Clamp(((float)FVector::Dist(Eye, P) - .42f * S - 14 * Big) / (40.f * Big + .45f * S), 0.f, 1.f); };   // smoke drifting right up to the camera thins out instead of blacking out the whole picture
	const FVector Ahead = CamM.GetUnitAxis(EAxis::X); auto Unseen = [&](const FVector& P, float S) { if (!bField) return false; const FVector V = P - Eye; const double D = V | Ahead; return D < -S || S < V.Size() * .003; };   // behind the camera, or too far away to make out
	TArray<double> Close; if (bField) { for (const FFLFire& F : Fires) if (F.Heat > 0) Close.Add(FVector::DistSquared(F.Film.Pos, Eye)); Close.Sort(); } const double Lit = Close.Num() > 8 ? Close[8] : 1e30;   // only the nearest fires light their surroundings
	for (FFLFire& F : Fires)
	{
		const bool bOn = Clock - F.Asked < .3f; F.Heat = FMath::Clamp(F.Heat + Dt * (bOn ? (F.bJet ? 5.f : 1.6f) : (F.bJet ? -4.f : -.5f)), 0.f, 1.f); if (F.Heat <= 0) { F.Film.Comp->SetVisibility(false); F.Light->SetIntensity(0); continue; }
		FFLPyro& P = F.Film; const float S = P.Size0; P.Age += Dt; if (F.bJet && bField) P.Pos = F.Goal + F.Vel * FMath::Min(0.f, Clock - F.Asked - 1.f / 24); const float Rate = F.bJet ? .62f : .34f; if (Unseen(P.Pos, S)) P.Comp->SetVisibility(false); else Show(P, FMath::Frac(P.Age * Rate), F.Heat * Clear01(P.Pos, S), Eye, Up); F.Light->SetVisibility(FVector::DistSquared(P.Pos, Eye) <= Lit);
		F.Light->SetWorldLocation(P.Pos + P.Along * .35 * S + FVector(0, 0, 12 * Big)); F.Light->SetIntensity(F.Heat * S * Big * (F.bJet ? .20f : .034f) * (1 + .30f * FMath::PerlinNoise1D(Clock * 5 + S) + .18f * FMath::PerlinNoise1D(Clock * 13 + S)));
		if (Clock < F.Next || !bOn || (bField && FVector::DistSquared(P.Pos, Eye) > 1.6e9)) continue;   // above the flames the smoke goes on rising, leaning with the wind
		F.Next = Clock + (F.bKeep ? .75f : bField ? .62f : .32f); FFLPyro& Q = Pyro(EFLPyro::Billow, P.Pos + P.Along * (F.bJet ? 1.5 : 1.32) * S + FVector(Rnd.FRandRange(-.12f, .12f) * S, 0, 0), F.bKeep ? 9.f : 6.5f, .62f * S, 2.1f * S, F.bJet ? Soot : Oil); Q.Vel = FVector(.20, .05, .52) * S; Q.Drag = .10f; Q.FadeIn = .7f; Q.Fade = .85f * F.Heat;
	}
	for (FFLPyro& P : Pyros)
	{
		if (P.Life <= 0) continue;
		P.Age += Dt; if (P.Age < 0) continue; if (P.Age >= P.Life) { P.Life = 0; P.Comp->SetVisibility(false); continue; }   // below 0: not yet
		const float T = P.Age / P.Life; P.Vel.Z -= P.Gravity * Dt; P.Vel *= FMath::Exp(-P.Drag * Dt); P.Pos += P.Vel * Dt; P.Roll += P.Spin * Dt; const bool bBillow = P.Kind == EFLPyro::Billow; const float S = FMath::Lerp(P.Size0, P.Size1, FMath::Sqrt(T));
		const float Film = FMath::Lerp(P.Start, P.End, FMath::Pow(T, bBillow ? .8f : .72f)); if (Unseen(P.Pos, S)) { P.Comp->SetVisibility(false); continue; } Show(P, Film, P.Fade * Clear01(P.Pos, S) * FMath::Clamp(P.FadeIn > 0 ? P.Age / P.FadeIn : 1.f, 0.f, 1.f), Eye, Up);   // fast at first, then slower and slower, like the real thing
	}
	auto Step = [&](FFLPuff& P)
	{
		if (P.Life <= 0) return;
		P.Age += P.Age > 0 ? Dt : FMath::Min(Dt, P.Life * .4f); if (P.Age >= P.Life) { P.Life = 0; P.Comp->SetVisibility(false); return; }
		const float T = P.Age / P.Life; const bool bGround = P.Drag < 0; if (P.Trail > 0) Wisp(P.Pos, P.Vel, P.Trail, P.Run, Dt);
		if (!bGround) { P.Vel.Z -= P.Gravity * Dt; P.Vel *= FMath::Exp(-P.Drag * Dt); P.Pos += P.Vel * Dt; } P.Angle += P.Spin * Dt;
		const float S = FMath::Lerp(P.Size0, P.Size1, P.bNumber ? FMath::Min(1.f, T * 5) : FMath::Sqrt(T)) / 100.f;
		const FVector N = bGround ? FVector::UpVector : (Eye - P.Pos).GetSafeNormal(), A = bGround ? FVector::RightVector : Up;   // the quad faces +Z with the top of its picture at -Y
		P.Comp->SetWorldTransform(FTransform(FQuat(N, FMath::DegreesToRadians(P.Angle)) * FRotationMatrix::MakeFromZY(N, -A).ToQuat(), P.Pos, FVector(S, S, 1)));
		if (P.bNumber) return;
		FLinearColor C = P.Color; C.A *= FMath::Clamp(P.FadeIn > 0 ? P.Age / P.FadeIn : 1.f, 0.f, 1.f) * FMath::Pow(1 - T, bGround ? .5f : 1.1f); P.Comp->SetVisibility(C.A > .004f); P.Mat->SetVectorParameterValue(TEXT("Color"), C);
	};
	for (FFLPuff& P : Puffs) Step(P);
	for (FFLPuff& P : Numbers) Step(P);
	auto Drop = [&](FFLChunk& C)
	{
		if (C.Life <= 0) return;
		C.Age += Dt; if (C.Age >= C.Life) { C.Life = 0; C.Comp->SetVisibility(false); return; } if (C.bRest) return;
		C.Vel.Z -= (bField ? 981 : 420) * Dt; C.Pos += C.Vel * Dt; if (C.Pos.Z < C.Floor && C.Vel.Z < 0) { if (C.Vel.Z > -70 * Big) C.bRest = true; C.Pos.Z = C.Floor; C.Vel = FVector(C.Vel.X * .45, C.Vel.Y * .45, C.Vel.Z * -.28); C.Spin *= .4f; }   // bounces, then lies still
		C.Comp->SetWorldTransform(FTransform(FQuat(C.Axis, FMath::DegreesToRadians(C.Spin * C.Age)), C.Pos, FVector(C.Size)));
		if (C.Trail > 0 && C.Age < 1.4f) Wisp(C.Pos, C.Vel, C.Trail, C.Run, Dt);
	};
	for (FFLChunk& C : Chunks) Drop(C);
	for (FFLChunk& C : Metal) Drop(C);
	for (FFLLamp& L : Lamps) { L.Age += Dt; L.Light->SetIntensity(L.Age < L.Life ? L.Power * FMath::Square(1 - L.Age / L.Life) : 0); }
}
