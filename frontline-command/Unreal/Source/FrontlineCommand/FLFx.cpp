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
	Puffs.SetNum(200); for (FFLPuff& P : Puffs) Make(P, TEXT("M_Sprite"));
	Numbers.SetNum(12); for (FFLPuff& P : Numbers) { Make(P, TEXT("M_Number")); P.bNumber = true; }
	auto MakeFilm = [this](FFLPyro& P) { P.Comp = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Pyro")), false); P.Mat = P.Comp->CreateDynamicMaterialInstance(0); P.Comp->SetVisibility(false); P.Kind = EFLPyro::Count; };
	Pyros.SetNum(460); for (FFLPyro& P : Pyros) MakeFilm(P);
	Chunks.SetNum(150); for (int32 I = 0; I < Chunks.Num(); I++) { Chunks[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Stone_%d"), 7 + I % 3)), nullptr, false); Chunks[I].Comp->SetVisibility(false); }
	Metal.SetNum(48); for (int32 I = 0; I < Metal.Num(); I++) { Metal[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Debris_%d"), I % 6)), nullptr, true); Metal[I].Comp->SetVisibility(false); }
	auto MakeLight = [this](const FLinearColor& C, float Radius) { UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(GetRootComponent()); L->RegisterComponent(); L->SetIntensityUnits(ELightUnits::Candelas); L->SetLightColor(C); L->SetAttenuationRadius(Radius); L->SetIntensity(0); L->SetCastShadows(false); return L; };
	Lamps.SetNum(6); for (FFLLamp& L : Lamps) L.Light = MakeLight(FLinearColor(1.f, .52f, .18f), 900);
	Fires.SetNum(12); for (FFLFire& F : Fires) { MakeFilm(F.Film); F.Light = MakeLight(FLinearColor(1.f, .40f, .10f), 560); }
	for (int32 I = 0; I < 60; I++) Tick(.15f);   // start with the smoke already risen
}
void AFLFx::SetSun(const FVector& Way, const FLinearColor& Direct, const FLinearColor& Sky) { SunWay = Way.GetSafeNormal(); SunLight = Direct; SkyLight = Sky; }

// ---------- small bright things: flashes, sparks, tracers ----------
FFLPuff& AFLFx::Add(const TCHAR* Sprite, const FVector& Pos, const FVector& Vel, float Life, float S0, float S1, const FLinearColor& C)
{
	FFLPuff& P = Puffs[Next]; Next = (Next + 1) % Puffs.Num();
	P.Mat->SetTextureParameterValue(TEXT("Sprite"), Tex(Sprite)); P.Pos = Pos; P.Vel = Vel; P.Life = Life; P.Age = 0; P.Size0 = S0; P.Size1 = S1; P.Color = C; P.Angle = Rnd.FRandRange(0, 360); P.Spin = Rnd.FRandRange(-14, 14); P.Gravity = 0; P.Drag = 0; P.FadeIn = .04f; P.Trail = P.Run = 0; P.Comp->SetVisibility(true); return P;
}
void AFLFx::Lamp(const FVector& Pos, float Power, float Life) { FFLLamp& L = Lamps[NextLamp]; NextLamp = (NextLamp + 1) % Lamps.Num(); L.Light->SetWorldLocation(Pos); L.Age = 0; L.Life = Life; L.Power = Power; }

// ---------- simulated fire and smoke ----------
/** A thin streamer of smoke behind something flying: closely spaced and spreading, so that it reads as one ribbon. */
void AFLFx::Wisp(const FVector& Pos, const FVector& Vel, float S, float& Run, float Dt)
{
	const float Speed = Vel.Size(), Every = 9 * S + 3; Run += Speed * Dt; int32 Most = 5;
	while (Run > Every && Most--) { Run -= Every; FFLPyro& P = Pyro(EFLPyro::Billow, Pos - Vel.GetSafeNormal() * Run + Rnd.VRand() * 2 * S, 1.7f, 26 * S, 74 * S, Soot); P.Start = .45f; P.Fade = .26f; P.FadeIn = .05f; P.Vel = Vel * .06; }
}
void AFLFx::Load(FFLPyro& P, EFLPyro Kind)
{
	if (P.Kind == Kind) return; P.Kind = Kind; const FString N = Films[(int32)Kind].Name; static const TCHAR* Slots[] = {TEXT("SideA"), TEXT("SideB"), TEXT("HeatA"), TEXT("HeatB")};
	for (int32 I = 0; I < 4; I++) P.Mat->SetTextureParameterValue(Slots[I], Tex(TEXT("Pyro_") + N + (I < 2 ? TEXT("_A") : TEXT("_B"))));
}
FFLPyro& AFLFx::Pyro(EFLPyro Kind, const FVector& Pos, float Life, float S0, float S1, const FLinearColor& Smoke, float Fire)
{
	FFLPyro& P = Pyros[NextPyro]; NextPyro = (NextPyro + 1) % Pyros.Num(); Load(P, Kind); const bool bBillow = Kind == EFLPyro::Billow;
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
	P.Mat->SetVectorParameterValue(TEXT("SunFrom"), FLinearColor(R, Q, FMath::Square(FMath::Max(0., Y)) + Through, FMath::Square(FMath::Max(0., Z)))); P.Mat->SetVectorParameterValue(TEXT("SunLight"), SunLight); P.Mat->SetVectorParameterValue(TEXT("SkyLight"), SkyLight);
	const float Rolled = FMath::Clamp((float)(Top | FVector::UpVector), 0.f, 1.f); P.Mat->SetVectorParameterValue(TEXT("SkyFrom"), FLinearColor(.18f + .10f * (1 - Rolled), .18f + .10f * (1 - Rolled), .42f * Rolled + .10f, .22f));
	P.Mat->SetVectorParameterValue(TEXT("Smoke"), P.Smoke); P.Mat->SetScalarParameterValue(TEXT("Fire"), P.Fire); P.Mat->SetScalarParameterValue(TEXT("Fade"), Fade);
}
void AFLFx::Ask(const FVector& Pos, const FVector& Dir, float S, bool bJet)
{
	FFLFire* Best = nullptr; double Near = FMath::Square(bJet ? 32. : 48.);
	for (FFLFire& F : Fires) if (F.bJet == bJet && !F.bKeep && F.Heat > 0 && Clock - F.Asked < 1) { const double D = FVector::DistSquared(F.Film.Pos, Pos); if (D < Near) { Near = D; Best = &F; } }
	if (!Best)   // light a new one: the coldest that nobody asks for
	{
		for (FFLFire& F : Fires) if (!F.bKeep && (!Best || F.Asked < Best->Asked)) Best = &F;
		if (!Best) return; Best->Heat = .01f; Best->bJet = bJet; Best->Next = Clock; FFLPyro& P = Best->Film; Load(P, bJet ? EFLPyro::Jet : EFLPyro::Burn); P.Age = Rnd.FRandRange(0, 2); P.Life = 1e6f; P.bFlip = Rnd.RandRange(0, 1) > 0; P.Roll = bJet ? 0 : 3; P.Pos = Pos;
	}
	Best->Asked = Clock; FFLPyro& P = Best->Film; P.Pos = FMath::Lerp(P.Pos, Pos, FVector::DistSquared(P.Pos, Pos) > 900 ? 1. : .2); P.Along = Dir; P.Size0 = P.Size1 = (bJet ? 135.f : 200.f) * S; P.Smoke = bJet ? Soot : Oil; P.Fire = bJet ? 1.5f : 1.15f;
}
void AFLFx::Burn(const FVector& Pos, float S) { Ask(Pos, (FVector::UpVector + FVector(.10, .03, 0)).GetSafeNormal(), S, false); }
void AFLFx::Jet(const FVector& Pos, const FVector& Dir, float S) { Ask(Pos, Dir, S, true); }

void AFLFx::Clear()
{
	for (FFLPuff& P : Puffs) { P.Life = 0; P.Comp->SetVisibility(false); }
	for (FFLPyro& P : Pyros) { P.Life = 0; P.Comp->SetVisibility(false); }
	for (FFLFire& F : Fires) if (!F.bKeep) { F.Heat = 0; F.Asked = -99; F.Film.Comp->SetVisibility(false); F.Light->SetIntensity(0); }
	for (TArray<FFLChunk>* All : {&Chunks, &Metal}) for (FFLChunk& C : *All) { C.Life = 0; C.Comp->SetVisibility(false); }
}
void AFLFx::Throw(TArray<FFLChunk>& From, int32& Turn, const FVector& Pos, float S, int32 Count, float Big)
{
	for (int32 I = 0; I < Count; I++)
	{
		FFLChunk& C = From[Turn]; Turn = (Turn + 1) % From.Num(); FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .55; const bool bMetal = &From == &Metal;
		C.Pos = Pos; C.Vel = V * Rnd.FRandRange(110, 360) * S; C.Axis = Rnd.VRand(); C.Spin = Rnd.FRandRange(200, 700); C.Size = Rnd.FRandRange(.35f, 1.f) * Big; C.Age = 0; C.Life = bMetal ? 30.f : Rnd.FRandRange(1.6f, 2.8f); C.bRest = false; C.Floor = Pos.Z - 38; C.Trail = bMetal && I % 3 == 0 ? .7f : 0; C.Run = 0; C.Comp->SetVisibility(true);
	}
}

// ---------- what the game asks for ----------
void AFLFx::Flame(const FVector& Pos, const FVector& Dir, float S)
{
	FFLPuff& G = Add(TEXT("Glow"), Pos, FVector::ZeroVector, .018f, 40 * S, 34 * S, FLinearColor(3.f, 1.5f, .55f, .8f)); G.FadeIn = 0;
	for (int32 I = 0; I < 3; I++) { FFLPuff& F = Add(TEXT("Fire"), Pos - Dir * (6 + I * 10) * S, FVector::ZeroVector, .018f, (18 - I * 4) * S, (17 - I * 4) * S, FLinearColor(6.f, 3.8f, 2.f, .9f)); F.FadeIn = 0; }   // for one picture only: it is asked for again, further on, in the next
}
void AFLFx::Wreck(const FVector& Pos, float S)
{
	Throw(Metal, NextMetal, Pos + FVector(0, 0, 16), S, 16, .25f);
	for (int32 I = 0; I < 7; I++)   // burning pieces trailing smoke, in long arcs
	{
		FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .8; V *= Rnd.FRandRange(190, 360) * S; FFLPuff& F = Add(TEXT("Fire"), Pos, V, Rnd.FRandRange(1.f, 1.7f), 11 * S, 4 * S, FLinearColor(9.f, 4.6f, 1.8f, 1)); F.Gravity = 300; F.FadeIn = 0;
		F.Trail = .5f * S;
	}
}
void AFLFx::Far(const FVector& Pos, float S)
{
	FFLPyro& B = Pyro(EFLPyro::Shell, Pos - FVector(0, 0, 3 * S), 3.4f, 210 * S, 250 * S, Earth, 1.2f); B.Along = FVector(Rnd.FRandRange(-.12f, .12f), 0, 1).GetSafeNormal();
	for (int32 I = 0; I < 3; I++) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + FVector(Rnd.FRandRange(-40, 40), Rnd.FRandRange(-20, 20), 40 + I * 30) * S, Rnd.FRandRange(5.f, 8.f), 90 * S, 260 * S, I % 2 ? Earth : Soot); P.Vel = FVector(18, 4, 20 + I * 10) * S; P.FadeIn = 1.f; P.Fade = .55f; }   // the cloud that hangs after the earth has fallen
}
void AFLFx::Muzzle(const FVector& Pos, const FVector& Dir, float S)
{
	Add(TEXT("Flash"), Pos + Dir * 12 * S, Dir * 60, .07f, 50 * S, 90 * S, FLinearColor(9, 5.4f, 2.4f, 1)); Add(TEXT("Glow"), Pos + Dir * 10 * S, FVector::ZeroVector, .10f, 85 * S, 110 * S, FLinearColor(1.7f, .75f, .24f, .45f));
	if (S >= .3f) { FFLPyro& B = Pyro(EFLPyro::Muzzle, Pos - Dir * 8 * S, 1.5f, 205 * S, 240 * S, Powder, 3.6f); B.Along = Dir; B.Vel = FVector(10, 3, 8); }   // burning gas driven out along the barrel, then its smoke
	else Add(TEXT("Fire"), Pos + Dir * 12 * S, Dir * 190 * S, .05f, 26 * S, 40 * S, FLinearColor(6.f, 3.6f, 1.8f, .9f));
	if (S >= .3f) for (int32 I = 0; I < 4; I++) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + Dir * (20 + I * 22) * S, Rnd.FRandRange(1.8f, 3.2f), 34 * S, 150 * S, Powder); P.Vel = Dir * Rnd.FRandRange(60, 190) * S + FVector(12, 4, 10); P.Drag = 2.4f; P.FadeIn = .12f; P.Fade = .42f; }
	Lamp(Pos + Dir * 34 * S + FVector(0, 0, 14), 60 * S, .14f); Shake = FMath::Max(Shake, 5.f * S);
}
void AFLFx::Explosion(const FVector& Pos, float S, float Drop)
{
	const FVector Low = Pos - FVector(0, 0, Drop > 0 ? Drop : 12 * S); const bool bGround = Drop > 0;
	Add(TEXT("Flash"), Pos + FVector(0, 0, 14 * S), FVector::ZeroVector, .06f, 80 * S, 150 * S, FLinearColor(9, 5.4f, 2.4f, 1)); Add(TEXT("Glow"), Pos + FVector(0, 0, 20 * S), FVector::ZeroVector, .18f, 190 * S, 240 * S, FLinearColor(1.4f, .6f, .18f, .5f));
	Pyro(EFLPyro::Fireball, Low, 3.2f, 235 * S, 275 * S, Soot, 2.2f);
	if (bGround)
	{
		FFLPyro& E = Pyro(EFLPyro::Shell, Low, 2.8f, 290 * S, 330 * S, Earth, .6f); E.Along = FVector(Rnd.FRandRange(-.15f, .15f), 0, 1).GetSafeNormal();
		for (int32 I = 0; I < 12; I++) { const double A = I * PI / 6; const FVector V(FMath::Cos(A), FMath::Sin(A), .05); FFLPyro& P = Pyro(EFLPyro::Billow, Low + V * 30 * S + FVector(0, 0, 9 * S), Rnd.FRandRange(1.6f, 2.6f), 34 * S, 145 * S, Dry); P.Vel = V * 330 * S; P.Drag = 3.2f; P.FadeIn = .05f; P.Fade = .55f; }   // the shock wave lifts a ring of dust
		FFLPuff& G = Add(TEXT("Scorch"), Low + FVector(0, 0, 1.5), FVector::ZeroVector, 9.f, 110 * S, 118 * S, FLinearColor(1, 1, 1, .8f)); G.Drag = -1;   // lies flat on the ground
	}
	for (int32 I = 0; I < 6; I++) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + FVector(Rnd.FRandRange(-45, 45), Rnd.FRandRange(-30, 30), 40 + I * 24) * S, Rnd.FRandRange(4.5f, 7.f), 95 * S, 290 * S, I % 2 ? Oil : Soot); P.Vel = FVector(20, 5, 46 + I * 12) * S; P.Drag = .5f; P.FadeIn = .9f; P.Fade = .6f; }   // the smoke left hanging when the fire is out
	Throw(Chunks, NextChunk, Pos, S, 26, .014f * S);
	for (int32 I = 0; I < 16; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .5; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(180, 520) * S, Rnd.FRandRange(.4f, 1.1f), 3.2f * S, 1.f * S, FLinearColor(16, 6.4f, 1.8f, 1)); P.Gravity = 520; }
	Lamp(Pos + FVector(0, 0, 85 * S), 60 * S * S, .5f); Shake = FMath::Max(Shake, 11.f * S);
}
void AFLFx::Tracer(const FVector& From, const FVector& To, float Time, float S) { FFLPuff& P = Add(TEXT("Glow"), From, (To - From) / Time, Time, 8 * S, 8 * S, FLinearColor(16, 7.4f, 2.4f, 1)); P.FadeIn = 0; }
void AFLFx::Trail(const FVector& Pos, float S) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + Rnd.VRand() * 2 * S, 3.4f, 40 * S, 105 * S, White); P.Vel = Rnd.VRand() * 5 + FVector(5, 2, 2); P.Drag = 1; P.FadeIn = .04f; P.Fade = .32f; P.Start = Rnd.FRandRange(.46f, .70f); }
void AFLFx::Dust(const FVector& Pos, const FVector& Vel, float S) { FFLPyro& P = Pyro(EFLPyro::Billow, Pos + Rnd.VRand() * 6, Rnd.FRandRange(1.4f, 2.8f), 18 * S, 112 * S, Dry); P.Vel = Vel + Rnd.VRand() * 12; P.Drag = 2.f; P.FadeIn = .14f; P.Fade = .42f; }
void AFLFx::Spark(const FVector& Pos, float S)
{
	Add(TEXT("Flash"), Pos, FVector::ZeroVector, .05f, 16 * S, 28 * S, FLinearColor(9, 5, 2.4f, 1)); FFLPyro& D = Pyro(EFLPyro::Billow, Pos, 1.1f, 12 * S, 62 * S, Dry); D.Vel = FVector(0, 0, 40) + Rnd.VRand() * 20; D.Drag = 2; D.Fade = .7f;
	for (int32 I = 0; I < 6; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .3; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(130, 320), Rnd.FRandRange(.15f, .4f), 3.2f * S, 1.f * S, FLinearColor(24, 12, 4, 1)); P.Gravity = 420; }
	Shake = FMath::Max(Shake, 1.6f * S);
}
void AFLFx::Number(const FVector& Pos, int32 Value, const FLinearColor& C)
{
	FFLPuff& P = Numbers[NextNumber]; NextNumber = (NextNumber + 1) % Numbers.Num(); SetNumber(P.Mat, Value); P.Mat->SetVectorParameterValue(TEXT("Color"), C); P.Mat->SetScalarParameterValue(TEXT("Lift"), .9f);
	P.Pos = Pos; P.Vel = FVector(0, 0, 62); P.Drag = 1.5f; P.Life = 1.25f; P.Age = 0; P.Size0 = 125; P.Size1 = 82; P.Angle = 0; P.Spin = 0; P.Gravity = 0; P.Comp->SetVisibility(true);
}

void AFLFx::Tick(float Dt)
{
	Super::Tick(Dt); Clock += Dt; Shake *= FMath::Exp(-6.f * Dt);
	for (int32 I = 0; I < (int32)UE_ARRAY_COUNT(FireAt); I++)   // the ruins that burn all through the battle
	{
		FFLFire& F = Fires[I]; const float S = I < 2 ? .8f : 1.5f; if (!F.bKeep) { F.bKeep = true; F.Heat = 1; F.Film.Age = I * .7f; F.Film.Life = 1e6f; F.Film.Pos = FireAt[I]; F.Film.Along = FVector(.10, .03, 1).GetSafeNormal(); F.Film.Size0 = F.Film.Size1 = 200 * S; F.Film.Smoke = Oil; F.Film.Fire = 1.1f; Load(F.Film, EFLPyro::Burn); }
		F.Asked = Clock;
	}
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector(0, 900, 1000); const FRotationMatrix CamM(Cam ? Cam->GetCameraRotation() : FRotator::ZeroRotator); const FVector Up = CamM.GetUnitAxis(EAxis::Z);
	auto Clear01 = [&](const FVector& P, float S) { return FMath::Clamp(((float)FVector::Dist(Eye, P) - .42f * S - 14) / (40.f + .45f * S), 0.f, 1.f); };   // smoke drifting right up to the camera thins out instead of blacking out the whole picture
	for (FFLFire& F : Fires)
	{
		const bool bOn = Clock - F.Asked < .3f; F.Heat = FMath::Clamp(F.Heat + Dt * (bOn ? (F.bJet ? 5.f : 1.6f) : (F.bJet ? -4.f : -.5f)), 0.f, 1.f); if (F.Heat <= 0) { F.Film.Comp->SetVisibility(false); F.Light->SetIntensity(0); continue; }
		FFLPyro& P = F.Film; const float S = P.Size0; P.Age += Dt; const float Rate = F.bJet ? .62f : .34f; Show(P, FMath::Frac(P.Age * Rate), F.Heat * Clear01(P.Pos, S), Eye, Up);
		F.Light->SetWorldLocation(P.Pos + P.Along * .35 * S + FVector(0, 0, 12)); F.Light->SetIntensity(F.Heat * S * (F.bJet ? .32f : .10f) * (1 + .30f * FMath::PerlinNoise1D(Clock * 5 + S) + .18f * FMath::PerlinNoise1D(Clock * 13 + S)));
		if (Clock < F.Next || !bOn) continue;   // above the flames the smoke goes on rising, leaning with the wind
		F.Next = Clock + (F.bKeep ? .75f : .32f); FFLPyro& Q = Pyro(EFLPyro::Billow, P.Pos + P.Along * (F.bJet ? 1.5 : 1.32) * S + FVector(Rnd.FRandRange(-.12f, .12f) * S, 0, 0), F.bKeep ? 9.f : 6.5f, .62f * S, 2.1f * S, F.bJet ? Soot : Oil); Q.Vel = FVector(.20, .05, .52) * S; Q.Drag = .10f; Q.FadeIn = .7f; Q.Fade = .85f * F.Heat;
	}
	for (FFLPyro& P : Pyros)
	{
		if (P.Life <= 0) continue;
		P.Age += Dt; if (P.Age >= P.Life) { P.Life = 0; P.Comp->SetVisibility(false); continue; }
		const float T = P.Age / P.Life; P.Vel.Z -= P.Gravity * Dt; P.Vel *= FMath::Exp(-P.Drag * Dt); P.Pos += P.Vel * Dt; P.Roll += P.Spin * Dt; const bool bBillow = P.Kind == EFLPyro::Billow; const float S = FMath::Lerp(P.Size0, P.Size1, FMath::Sqrt(T));
		const float Film = FMath::Lerp(P.Start, P.End, FMath::Pow(T, bBillow ? .8f : .72f)); Show(P, Film, P.Fade * Clear01(P.Pos, S) * FMath::Clamp(P.FadeIn > 0 ? P.Age / P.FadeIn : 1.f, 0.f, 1.f), Eye, Up);   // fast at first, then slower and slower, like the real thing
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
		C.Vel.Z -= 420 * Dt; C.Pos += C.Vel * Dt; if (C.Pos.Z < C.Floor && C.Vel.Z < 0) { if (C.Vel.Z > -70) C.bRest = true; C.Pos.Z = C.Floor; C.Vel = FVector(C.Vel.X * .45, C.Vel.Y * .45, C.Vel.Z * -.28); C.Spin *= .4f; }   // bounces, then lies still
		C.Comp->SetWorldTransform(FTransform(FQuat(C.Axis, FMath::DegreesToRadians(C.Spin * C.Age)), C.Pos, FVector(C.Size)));
		if (C.Trail > 0 && C.Age < 1.4f) Wisp(C.Pos, C.Vel, C.Trail, C.Run, Dt);
	};
	for (FFLChunk& C : Chunks) Drop(C);
	for (FFLChunk& C : Metal) Drop(C);
	for (FFLLamp& L : Lamps) { L.Age += Dt; L.Light->SetIntensity(L.Age < L.Life ? L.Power * FMath::Square(1 - L.Age / L.Life) : 0); }
}
