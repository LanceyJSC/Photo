#include "FLFx.h"
#include "FLAssets.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Kismet/GameplayStatics.h"

using namespace FLAssets;

namespace { const FVector FireAt[] = {At(-7.5, 1.3, .1), At(8.0, 1.0, .1), At(5.6, 7.8, .2), At(-2.5, 13.8, .4)}; }

AFLFx::AFLFx() { PrimaryActorTick.bCanEverTick = true; USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }

void AFLFx::BeginPlay()
{
	Super::BeginPlay();
	auto Make = [this](FFLPuff& P, const TCHAR* M) { P.Comp = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(M), false); P.Mat = P.Comp->CreateDynamicMaterialInstance(0); P.Comp->SetVisibility(false); };
	Puffs.SetNum(460); for (FFLPuff& P : Puffs) Make(P, TEXT("M_Sprite"));
	Numbers.SetNum(12); for (FFLPuff& P : Numbers) { Make(P, TEXT("M_Number")); P.bNumber = true; }
	Blasts.SetNum(18); for (FFLPuff& P : Blasts) { Make(P, TEXT("M_Blast")); P.bBlast = true; }
	Chunks.SetNum(48); for (int32 I = 0; I < Chunks.Num(); I++) { Chunks[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Stone_%d"), 7 + I % 3)), nullptr, false); Chunks[I].Comp->SetVisibility(false); }
	auto MakeLight = [this](const FLinearColor& C, float Radius) { UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(GetRootComponent()); L->RegisterComponent(); L->SetIntensityUnits(ELightUnits::Candelas); L->SetLightColor(C); L->SetAttenuationRadius(Radius); L->SetIntensity(0); L->SetCastShadows(false); return L; };
	Lamps.SetNum(5); for (FFLLamp& L : Lamps) L.Light = MakeLight(FLinearColor(1.f, .52f, .18f), 900);
	for (const FVector& F : FireAt) { UPointLightComponent* L = MakeLight(FLinearColor(1.f, .40f, .10f), 520); L->SetRelativeLocation(F + FVector(0, 0, 55)); Fires.Add(L); }
	for (int32 I = 0; I < 90; I++) { Emit = 1; Tick(.15f); }   // start with the smoke already risen
}

FFLPuff& AFLFx::Add(const TCHAR* Sprite, const FVector& Pos, const FVector& Vel, float Life, float S0, float S1, const FLinearColor& C)
{
	FFLPuff& P = Puffs[Next]; Next = (Next + 1) % Puffs.Num();
	P.Mat->SetTextureParameterValue(TEXT("Sprite"), Tex(Sprite)); P.Pos = Pos; P.Vel = Vel; P.Life = Life; P.Age = 0; P.Size0 = S0; P.Size1 = S1; P.Color = C; P.Angle = Rnd.FRandRange(0, 360); P.Spin = Rnd.FRandRange(-14, 14); P.Gravity = 0; P.Drag = 0; P.FadeIn = .04f; P.Comp->SetVisibility(true); return P;
}
void AFLFx::Lamp(const FVector& Pos, float Power, float Life) { FFLLamp& L = Lamps[NextLamp]; NextLamp = (NextLamp + 1) % Lamps.Num(); L.Light->SetWorldLocation(Pos); L.Age = 0; L.Life = Life; L.Power = Power; }

void AFLFx::Blast(const FVector& Pos, const FVector& Vel, float Delay, float Life, float Size)
{
	FFLPuff& P = Blasts[NextBlast]; NextBlast = (NextBlast + 1) % Blasts.Num();
	P.Pos = Pos; P.Vel = Vel; P.Drag = 1.2f; P.Gravity = 0; P.Age = -Delay; P.Life = Life; P.Size0 = Size * .72f; P.Size1 = Size * 1.25f; P.Angle = Rnd.FRandRange(0, 360); P.Spin = Rnd.FRandRange(-9, 9); P.Color = FLinearColor(1, 1, 1, 1); P.Comp->SetVisibility(false);
}
void AFLFx::Throw(const FVector& Pos, float S, int32 Count)
{
	for (int32 I = 0; I < Count; I++)
	{
		FFLChunk& C = Chunks[NextChunk]; NextChunk = (NextChunk + 1) % Chunks.Num(); FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .55;
		C.Pos = Pos; C.Vel = V * Rnd.FRandRange(110, 330) * S; C.Axis = Rnd.VRand(); C.Spin = Rnd.FRandRange(200, 700); C.Size = Rnd.FRandRange(.012f, .045f) * S; C.Age = 0; C.Life = Rnd.FRandRange(1.1f, 1.8f); C.Comp->SetVisibility(true);
	}
}
void AFLFx::Muzzle(const FVector& Pos, const FVector& Dir, float S)
{
	Add(TEXT("Flash"), Pos + Dir * 12 * S, Dir * 60, .11f, 60 * S, 105 * S, FLinearColor(14, 9, 5, 1)); Add(TEXT("Glow"), Pos + Dir * 10 * S, FVector::ZeroVector, .16f, 130 * S, 170 * S, FLinearColor(5, 2.4f, .8f, .7f));
	for (int32 I = 0; I < 3; I++) Add(TEXT("Fire"), Pos + Dir * (12 + I * 13) * S, Dir * 190 * S, .15f + I * .03f, 26 * S, 40 * S, FLinearColor(9, 6, 4, .9f));
	for (int32 I = 0; I < 7; I++) { FFLPuff& P = Add(I % 2 ? TEXT("Puff1") : TEXT("Puff0"), Pos + Dir * I * 7 * S, Dir * Rnd.FRandRange(40, 210) * S + Rnd.VRand() * 26 * S, Rnd.FRandRange(.9f, 1.8f), 18 * S, 74 * S, FLinearColor(.36f, .32f, .27f, .42f)); P.Drag = 3; }
	Lamp(Pos + Dir * 34 * S + FVector(0, 0, 14), 34 * S, .16f); Shake = FMath::Max(Shake, 5.f * S);
}
void AFLFx::Explosion(const FVector& Pos, float S)
{
	Add(TEXT("Flash"), Pos + FVector(0, 0, 14 * S), FVector::ZeroVector, .13f, 90 * S, 170 * S, FLinearColor(16, 10, 5, 1)); Add(TEXT("Glow"), Pos + FVector(0, 0, 20 * S), FVector::ZeroVector, .4f, 240 * S, 300 * S, FLinearColor(4, 1.7f, .5f, .7f));
	Blast(Pos + FVector(0, 0, 26 * S), FVector(0, 0, 34) * S, 0, 2.3f, 200 * S); Blast(Pos + Rnd.VRand() * 24 * S + FVector(0, 0, 44 * S), FVector(8, 4, 52) * S, .07f, 2.7f, 165 * S); Blast(Pos + Rnd.VRand() * 30 * S + FVector(0, 0, 20 * S), FVector(-10, 6, 26) * S, .13f, 2.1f, 135 * S); Throw(Pos, S, 9);
	for (int32 I = 0; I < 4; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .25; FFLPuff& P = Add(TEXT("Fire"), Pos + V * 9 * S, V * Rnd.FRandRange(50, 150) * S, Rnd.FRandRange(.3f, .62f), 34 * S, 84 * S, FLinearColor(6.5f, 4.2f, 2.8f, .95f)); P.Drag = 3; }
	for (int32 I = 0; I < 6; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) * .8 + .35; FFLPuff& P = Add(I % 3 ? TEXT("Puff2") : TEXT("Puff0"), Pos + V * 12 * S, V * Rnd.FRandRange(40, 130) * S, Rnd.FRandRange(1.4f, 2.8f), 36 * S, 125 * S, FLinearColor(.105f, .094f, .083f, .55f)); P.Drag = 1.8f; P.FadeIn = .16f; }
	for (int32 I = 0; I < 16; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .5; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(150, 420) * S, Rnd.FRandRange(.4f, 1.f), 7 * S, 2 * S, FLinearColor(16, 7, 2, 1)); P.Gravity = 520; }
	FFLPuff& G = Add(TEXT("Scorch"), Pos, FVector::ZeroVector, 5.f, 110 * S, 118 * S, FLinearColor(1, 1, 1, .8f)); G.Drag = -1;   // lies flat on the ground
	Lamp(Pos + FVector(0, 0, 85 * S), 62 * S * S, .45f); Shake = FMath::Max(Shake, 11.f * S);
}
void AFLFx::Tracer(const FVector& From, const FVector& To, float Time, float S) { FFLPuff& P = Add(TEXT("Glow"), From, (To - From) / Time, Time, 15 * S, 15 * S, FLinearColor(22, 11, 4, 1)); P.FadeIn = 0; }
void AFLFx::Trail(const FVector& Pos, float S) { FFLPuff& P = Add(TEXT("Puff1"), Pos, Rnd.VRand() * 8, 1.1f, 9 * S, 40 * S, FLinearColor(.55f, .52f, .48f, .5f)); P.Drag = 1; }
void AFLFx::Dust(const FVector& Pos, const FVector& Vel, float S) { FFLPuff& P = Add(Rnd.RandRange(0, 1) ? TEXT("Puff1") : TEXT("Puff0"), Pos + Rnd.VRand() * 6, Vel + Rnd.VRand() * 12, Rnd.FRandRange(.9f, 1.7f), 16 * S, 78 * S, FLinearColor(.30f, .235f, .16f, .34f)); P.Drag = 2.2f; P.FadeIn = .10f; }
void AFLFx::Spark(const FVector& Pos, float S)
{
	Add(TEXT("Flash"), Pos, FVector::ZeroVector, .07f, 22 * S, 40 * S, FLinearColor(14, 9, 5, 1)); FFLPuff& D = Add(TEXT("Puff0"), Pos, FVector(0, 0, 40) + Rnd.VRand() * 20, .7f, 10 * S, 44 * S, FLinearColor(.26f, .21f, .15f, .5f)); D.Drag = 2;
	for (int32 I = 0; I < 4; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .3; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(110, 260), Rnd.FRandRange(.15f, .4f), 5 * S, 1.5f * S, FLinearColor(18, 9, 3, 1)); P.Gravity = 420; }
	Shake = FMath::Max(Shake, 1.6f * S);
}
void AFLFx::Burn(const FVector& Pos, float S)
{
	const FVector O(Rnd.FRandRange(-16, 16) * S, Rnd.FRandRange(-16, 16) * S, 0); FFLPuff& F = Add(TEXT("Fire"), Pos + O, FVector(6, 2, 70) * S, .55f, 40 * S, 18 * S, FLinearColor(6, 3.6f, 2.f, .9f)); F.FadeIn = .08f;
	FFLPuff& P = Add(TEXT("Puff2"), Pos + O + FVector(0, 0, 22 * S), FVector(20, 5, 82) * S, 2.4f, 30 * S, 125 * S, FLinearColor(.060f, .054f, .048f, .34f)); P.FadeIn = .25f;
}
void AFLFx::Number(const FVector& Pos, int32 Value, const FLinearColor& C)
{
	FFLPuff& P = Numbers[NextNumber]; NextNumber = (NextNumber + 1) % Numbers.Num(); SetNumber(P.Mat, Value); P.Mat->SetVectorParameterValue(TEXT("Color"), C); P.Mat->SetScalarParameterValue(TEXT("Lift"), .9f);
	P.Pos = Pos; P.Vel = FVector(0, 0, 62); P.Drag = 1.5f; P.Life = 1.25f; P.Age = 0; P.Size0 = 125; P.Size1 = 82; P.Angle = 0; P.Spin = 0; P.Gravity = 0; P.Comp->SetVisibility(true);
}

void AFLFx::Tick(float Dt)
{
	Super::Tick(Dt); Clock += Dt; Emit += Dt; Shake *= FMath::Exp(-6.f * Dt);
	if (Emit > .16f)   // one puff of battlefield smoke, taking each fire in turn
	{
		Emit = 0; const int32 I = Rnd.RandRange(0, UE_ARRAY_COUNT(FireAt) - 1); const float S = I < 2 ? 1.f : 1.7f;
		FFLPuff& P = Add(I % 2 ? TEXT("Puff0") : TEXT("Puff2"), FireAt[I] + FVector(Rnd.FRandRange(-22, 22), Rnd.FRandRange(-22, 22), 45), FVector(16, 5, 62) * S, 8.f, 55 * S, 300 * S, FLinearColor(.055f, .048f, .042f, .55f)); P.FadeIn = 1.2f;
		FFLPuff& F = Add(TEXT("Fire"), FireAt[I] + FVector(Rnd.FRandRange(-20, 20), Rnd.FRandRange(-20, 20), 14), FVector(5, 0, 60) * S, .8f, 42 * S, 20 * S, FLinearColor(5, 3, 1.8f, .85f)); F.FadeIn = .15f;
	}
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector(0, 900, 1000); const FRotationMatrix CamM(Cam ? Cam->GetCameraRotation() : FRotator::ZeroRotator); const FVector Up = CamM.GetUnitAxis(EAxis::Z);
	auto Step = [&](FFLPuff& P)
	{
		if (P.Life <= 0) return;
		P.Age += Dt; if (P.Age < 0) return;
		if (P.bBlast) P.Comp->SetVisibility(true);
		if (P.Age >= P.Life) { P.Life = 0; P.Comp->SetVisibility(false); return; }
		const float T = P.Age / P.Life; const bool bGround = P.Drag < 0;
		if (!bGround) { P.Vel.Z -= P.Gravity * Dt; P.Vel *= FMath::Exp(-P.Drag * Dt); P.Pos += P.Vel * Dt; } P.Angle += P.Spin * Dt;
		const float S = FMath::Lerp(P.Size0, P.Size1, P.bNumber ? FMath::Min(1.f, T * 5) : FMath::Sqrt(T)) / 100.f;
		const FVector N = bGround ? FVector::UpVector : (Eye - P.Pos).GetSafeNormal(), A = bGround ? FVector::RightVector : Up;   // the quad faces +Z with the top of its picture at -Y
		const FQuat Q = FQuat(N, FMath::DegreesToRadians(P.Angle)) * FRotationMatrix::MakeFromZY(N, -A).ToQuat();
		P.Comp->SetWorldTransform(FTransform(Q, P.Pos, FVector(S, S, 1)));
		if (P.bBlast)   // two neighbouring frames of the film, blended
		{
			const float F = FMath::Pow(T, .85f) * 53.f; const int32 A0 = (int32)F, A1 = A0 + 1; P.Mat->SetVectorParameterValue(TEXT("Cells"), FLinearColor((A0 % 8) / 8.f, (A0 / 8) / 8.f, (A1 % 8) / 8.f, (A1 / 8) / 8.f)); P.Mat->SetScalarParameterValue(TEXT("Mix"), F - A0); P.Mat->SetScalarParameterValue(TEXT("Fade"), FMath::Min(1.f, (1 - T) * 3));
		}
		else if (!P.bNumber)
		{
			// smoke drifting right up to the camera thins out instead of blacking out the whole picture
			const float Near = bGround ? 1.f : FMath::Clamp(((float)FVector::Dist(Eye, P.Pos) - 45 * S - 25) / 110.f, 0.f, 1.f);
			FLinearColor C = P.Color; C.A *= Near * FMath::Clamp(P.FadeIn > 0 ? P.Age / P.FadeIn : 1.f, 0.f, 1.f) * FMath::Pow(1 - T, bGround ? .5f : 1.1f); P.Comp->SetVisibility(C.A > .004f); P.Mat->SetVectorParameterValue(TEXT("Color"), C);
		}
	};
	for (FFLPuff& P : Puffs) Step(P);
	for (FFLPuff& P : Numbers) Step(P);
	for (FFLPuff& P : Blasts) Step(P);
	for (FFLChunk& C : Chunks)
	{
		if (C.Life <= 0) continue;
		C.Age += Dt; if (C.Age >= C.Life) { C.Life = 0; C.Comp->SetVisibility(false); continue; }
		C.Vel.Z -= 560 * Dt; C.Pos += C.Vel * Dt; C.Comp->SetWorldTransform(FTransform(FQuat(C.Axis, FMath::DegreesToRadians(C.Spin * C.Age)), C.Pos, FVector(C.Size)));
	}
	for (FFLLamp& L : Lamps) { L.Age += Dt; L.Light->SetIntensity(L.Age < L.Life ? L.Power * FMath::Square(1 - L.Age / L.Life) : 0); }
	for (int32 I = 0; I < Fires.Num(); I++) Fires[I]->SetIntensity(16.f * (1 + .30f * FMath::PerlinNoise1D(Clock * 5 + I * 9.7f) + .18f * FMath::PerlinNoise1D(Clock * 13 + I * 3.1f)));
}
