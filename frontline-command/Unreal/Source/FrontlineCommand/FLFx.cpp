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
	Puffs.SetNum(640); for (FFLPuff& P : Puffs) Make(P, TEXT("M_Sprite"));
	Numbers.SetNum(12); for (FFLPuff& P : Numbers) { Make(P, TEXT("M_Number")); P.bNumber = true; }
	Blasts.SetNum(26); for (FFLPuff& P : Blasts) { Make(P, TEXT("M_Blast")); P.bBlast = true; }
	Chunks.SetNum(48); for (int32 I = 0; I < Chunks.Num(); I++) { Chunks[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Stone_%d"), 7 + I % 3)), nullptr, false); Chunks[I].Comp->SetVisibility(false); }
	Metal.SetNum(36); for (int32 I = 0; I < Metal.Num(); I++) { Metal[I].Comp = Part(this, GetRootComponent(), Mesh(FString::Printf(TEXT("Debris_%d"), I % 6)), nullptr, true); Metal[I].Comp->SetVisibility(false); }
	auto MakeLight = [this](const FLinearColor& C, float Radius) { UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(GetRootComponent()); L->RegisterComponent(); L->SetIntensityUnits(ELightUnits::Candelas); L->SetLightColor(C); L->SetAttenuationRadius(Radius); L->SetIntensity(0); L->SetCastShadows(false); return L; };
	Lamps.SetNum(5); for (FFLLamp& L : Lamps) L.Light = MakeLight(FLinearColor(1.f, .52f, .18f), 900);
	for (const FVector& F : FireAt) { UPointLightComponent* L = MakeLight(FLinearColor(1.f, .40f, .10f), 520); L->SetRelativeLocation(F + FVector(0, 0, 55)); Fires.Add(L); }
	for (int32 I = 0; I < 90; I++) { Emit = 1; Tick(.15f); }   // start with the smoke already risen
}

FFLPuff& AFLFx::Add(const TCHAR* Sprite, const FVector& Pos, const FVector& Vel, float Life, float S0, float S1, const FLinearColor& C)
{
	FFLPuff& P = Puffs[Next]; Next = (Next + 1) % Puffs.Num();
	P.Mat->SetTextureParameterValue(TEXT("Sprite"), Tex(Sprite)); P.Pos = Pos; P.Vel = Vel; P.Life = Life; P.Age = 0; P.Size0 = S0; P.Size1 = S1; P.Color = C; P.Angle = Rnd.FRandRange(0, 360); P.Spin = Rnd.FRandRange(-14, 14); P.Gravity = 0; P.Drag = 0; P.FadeIn = .04f; P.bKeep = false; P.Comp->SetVisibility(true); return P;
}
void AFLFx::Lamp(const FVector& Pos, float Power, float Life) { FFLLamp& L = Lamps[NextLamp]; NextLamp = (NextLamp + 1) % Lamps.Num(); L.Light->SetWorldLocation(Pos); L.Age = 0; L.Life = Life; L.Power = Power; }

void AFLFx::Blast(const FVector& Base, const FVector& Along, float Delay, float Life, float Size, float Wide)
{
	FFLPuff& P = Blasts[NextBlast]; NextBlast = (NextBlast + 1) % Blasts.Num();
	P.Pos = Base; P.Along = Along; P.Vel = FVector::ZeroVector; P.Drag = 0; P.Gravity = 0; P.Age = -Delay; P.Life = Life; P.Size0 = P.Size1 = Size; P.Angle = Rnd.FRandRange(-6, 6); P.Spin = 0; P.bFlip = Rnd.FRand() < .5f; P.Color = FLinearColor(1, 1, 1, 1); P.Wide = Wide; P.Comp->SetVisibility(false);
}
void AFLFx::Clear()
{
	for (FFLPuff& P : Puffs) if (!P.bKeep) { P.Life = 0; P.Comp->SetVisibility(false); }
	for (FFLPuff& P : Blasts) { P.Life = 0; P.Comp->SetVisibility(false); }
	for (TArray<FFLChunk>* All : {&Chunks, &Metal}) for (FFLChunk& C : *All) { C.Life = 0; C.Comp->SetVisibility(false); }
}
void AFLFx::Throw(TArray<FFLChunk>& From, int32& Turn, const FVector& Pos, float S, int32 Count, float Big)
{
	for (int32 I = 0; I < Count; I++)
	{
		FFLChunk& C = From[Turn]; Turn = (Turn + 1) % From.Num(); FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .55; const bool bMetal = &From == &Metal;
		C.Pos = Pos; C.Vel = V * Rnd.FRandRange(110, 330) * S; C.Axis = Rnd.VRand(); C.Spin = Rnd.FRandRange(200, 700); C.Size = Rnd.FRandRange(.35f, 1.f) * Big; C.Age = 0; C.Life = bMetal ? Rnd.FRandRange(5.f, 7.f) : Rnd.FRandRange(1.3f, 2.2f); C.bRest = false; C.Floor = Pos.Z - 38; C.Trail = bMetal && I % 3 == 0 ? .8f : 0; C.Comp->SetVisibility(true);
	}
}
void AFLFx::Flame(const FVector& Pos, const FVector& Dir, float S)
{
	FFLPuff& G = Add(TEXT("Glow"), Pos, FVector::ZeroVector, .045f, 40 * S, 34 * S, FLinearColor(3.f, 1.5f, .55f, .8f)); G.FadeIn = 0;
	for (int32 I = 0; I < 2; I++) { FFLPuff& F = Add(TEXT("Fire"), Pos - Dir * (7 + I * 12) * S, -Dir * 60, .055f, (17 - I * 4) * S, 9 * S, FLinearColor(3.6f, 2.3f, 1.2f, .9f)); F.FadeIn = 0; }
}
void AFLFx::Wreck(const FVector& Pos, float S)
{
	Throw(Metal, NextMetal, Pos + FVector(0, 0, 16), S, 11, .25f);
	for (int32 I = 0; I < 9; I++)   // burning pieces trailing smoke, in long arcs
	{
		FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .8; const float Speed = Rnd.FRandRange(170, 330) * S; FFLPuff& F = Add(TEXT("Fire"), Pos, V * Speed, Rnd.FRandRange(.9f, 1.6f), 15 * S, 5 * S, FLinearColor(3.4f, 1.9f, .9f, 1)); F.Gravity = 300; F.FadeIn = 0;
		for (int32 J = 1; J < 4; J++) { FFLPuff& P = Add(TEXT("Puff2"), Pos, V * Speed * (1 - J * .07f), 1.5f, 12 * S, 46 * S, FLinearColor(.05f, .045f, .04f, .42f)); P.Gravity = 300; P.FadeIn = .1f + J * .12f; }
	}
	for (int32 I = 0; I < 5; I++) { FFLPuff& P = Add(TEXT("Puff2"), Pos + FVector(Rnd.FRandRange(-26, 26), Rnd.FRandRange(-26, 26), 20 + I * 16) * S, FVector(14, 4, 58 + I * 16) * S, 4.5f + I * .5f, 60 * S, 230 * S, FLinearColor(.034f, .030f, .027f, .62f)); P.Drag = .35f; P.FadeIn = .25f; }   // the black column that marks a burning vehicle from far away
}
void AFLFx::Far(const FVector& Pos, float S)
{
	Blast(Pos - FVector(0, 0, 4 * S), FVector::UpVector, 0, 2.6f, 150 * S);
	for (int32 I = 0; I < 5; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) * 1.6 + .7; FFLPuff& P = Add(I % 2 ? TEXT("Puff2") : TEXT("Puff0"), Pos, V * Rnd.FRandRange(50, 110) * S, Rnd.FRandRange(2.6f, 4.4f), 34 * S, 150 * S, I % 2 ? FLinearColor(.07f, .062f, .054f, .6f) : FLinearColor(.16f, .128f, .092f, .6f)); P.Drag = 1.5f; P.FadeIn = .1f; }   // earth thrown up, then a hanging cloud
}
void AFLFx::Muzzle(const FVector& Pos, const FVector& Dir, float S)
{
	Add(TEXT("Flash"), Pos + Dir * 12 * S, Dir * 60, .11f, 60 * S, 105 * S, FLinearColor(5, 3.1f, 1.5f, 1)); Add(TEXT("Glow"), Pos + Dir * 10 * S, FVector::ZeroVector, .12f, 95 * S, 120 * S, FLinearColor(1.7f, .75f, .24f, .55f));
	if (S >= .6f) Blast(Pos - Dir * 9 * S, Dir, 0, .95f, 125 * S, .62f);   // a cannon: a real burst of burning gas along the barrel; rocket launches stay below this size
	else Add(TEXT("Fire"), Pos + Dir * 12 * S, Dir * 190 * S, .08f, 26 * S, 40 * S, FLinearColor(3.6f, 2.2f, 1.2f, .9f));
	for (int32 I = 0; I < 7; I++) { FFLPuff& P = Add(I % 2 ? TEXT("Puff1") : TEXT("Puff0"), Pos + Dir * I * 7 * S, Dir * Rnd.FRandRange(40, 210) * S + Rnd.VRand() * 26 * S, Rnd.FRandRange(.9f, 1.8f), 18 * S, 74 * S, FLinearColor(.36f, .32f, .27f, .42f)); P.Drag = 3; }
	Lamp(Pos + Dir * 34 * S + FVector(0, 0, 14), 34 * S, .16f); Shake = FMath::Max(Shake, 5.f * S);
}
void AFLFx::Explosion(const FVector& Pos, float S, float Drop)
{
	Add(TEXT("Flash"), Pos + FVector(0, 0, 14 * S), FVector::ZeroVector, .07f, 80 * S, 130 * S, FLinearColor(5, 3.f, 1.4f, 1)); Add(TEXT("Glow"), Pos + FVector(0, 0, 20 * S), FVector::ZeroVector, .22f, 170 * S, 210 * S, FLinearColor(1.2f, .5f, .15f, .5f));
	const double Aside = Rnd.FRandRange(0, 2 * PI); const float Low = Drop > 0 ? Drop + 3 : 12 * S; Blast(Pos - FVector(0, 0, Low), FVector::UpVector, 0, 2.9f, 225 * S); Blast(Pos + FVector(FMath::Cos(Aside) * 34 * S, FMath::Sin(Aside) * 34 * S, -Low), FVector(FMath::Cos(Aside) * .4, FMath::Sin(Aside) * .4, 1).GetSafeNormal(), .09f, 2.5f, 150 * S); Throw(Chunks, NextChunk, Pos, S, 12, .035f * S);
	for (int32 I = 0; I < 3; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .25; FFLPuff& P = Add(TEXT("Fire"), Pos + V * 9 * S, V * Rnd.FRandRange(50, 150) * S, Rnd.FRandRange(.25f, .5f), 30 * S, 72 * S, FLinearColor(2.6f, 1.5f, .8f, .9f)); P.Drag = 3; }
	for (int32 I = 0; I < 7; I++) { const double A = I * .9 + Rnd.FRandRange(0, .5f); const FVector V(FMath::Cos(A) * .34, FMath::Sin(A) * .34, 1.15); FFLPuff& P = Add(TEXT("Puff0"), Pos, V * Rnd.FRandRange(190, 330) * S, Rnd.FRandRange(1.1f, 1.9f), 16 * S, 74 * S, FLinearColor(.085f, .066f, .046f, .85f)); P.Gravity = 260; P.Drag = .9f; P.FadeIn = .03f; }   // fountains of earth
	for (int32 I = 0; I < 9; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) * .8 + .35; FFLPuff& P = Add(I % 3 ? TEXT("Puff2") : TEXT("Puff0"), Pos + V * 12 * S, V * Rnd.FRandRange(40, 130) * S, Rnd.FRandRange(2.f, 4.2f), 40 * S, 165 * S, FLinearColor(.062f, .055f, .048f, .62f)); P.Drag = 1.8f; P.FadeIn = .14f; }
	for (int32 I = 0; I < 10; I++) { const double A = I * PI / 5; FFLPuff& P = Add(I % 2 ? TEXT("Puff0") : TEXT("Puff1"), Pos - FVector(0, 0, 8), FVector(FMath::Cos(A), FMath::Sin(A), .10) * 270 * S, 1.4f, 22 * S, 100 * S, FLinearColor(.20f, .16f, .11f, .40f)); P.Drag = 3.4f; }   // the shock wave lifts a ring of dust
	for (int32 I = 0; I < 14; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .5; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(150, 420) * S, Rnd.FRandRange(.4f, 1.f), 4 * S, 1.2f * S, FLinearColor(9, 3.6f, 1, 1)); P.Gravity = 520; }
	if (Drop > 0) { FFLPuff& G = Add(TEXT("Scorch"), Pos - FVector(0, 0, Drop - 1.5), FVector::ZeroVector, 7.f, 110 * S, 118 * S, FLinearColor(1, 1, 1, .8f)); G.Drag = -1; }   // lies flat on the ground
	Lamp(Pos + FVector(0, 0, 85 * S), 34 * S * S, .45f); Shake = FMath::Max(Shake, 11.f * S);
}
void AFLFx::Tracer(const FVector& From, const FVector& To, float Time, float S) { FFLPuff& P = Add(TEXT("Glow"), From, (To - From) / Time, Time, 11 * S, 11 * S, FLinearColor(9, 4.2f, 1.4f, 1)); P.FadeIn = 0; }
void AFLFx::Trail(const FVector& Pos, float S) { FFLPuff& P = Add(TEXT("Puff1"), Pos, Rnd.VRand() * 7, 1.7f, 10 * S, 46 * S, FLinearColor(.50f, .48f, .45f, .46f)); P.Drag = 1; }
void AFLFx::Dust(const FVector& Pos, const FVector& Vel, float S) { FFLPuff& P = Add(Rnd.RandRange(0, 1) ? TEXT("Puff1") : TEXT("Puff0"), Pos + Rnd.VRand() * 6, Vel + Rnd.VRand() * 12, Rnd.FRandRange(.9f, 1.7f), 16 * S, 78 * S, FLinearColor(.30f, .235f, .16f, .34f)); P.Drag = 2.2f; P.FadeIn = .10f; }
void AFLFx::Spark(const FVector& Pos, float S)
{
	Add(TEXT("Flash"), Pos, FVector::ZeroVector, .06f, 18 * S, 30 * S, FLinearColor(5, 3, 1.5f, 1)); FFLPuff& D = Add(TEXT("Puff0"), Pos, FVector(0, 0, 40) + Rnd.VRand() * 20, .7f, 10 * S, 44 * S, FLinearColor(.26f, .21f, .15f, .5f)); D.Drag = 2;
	for (int32 I = 0; I < 4; I++) { FVector V = Rnd.VRand(); V.Z = FMath::Abs(V.Z) + .3; FFLPuff& P = Add(TEXT("Glow"), Pos, V * Rnd.FRandRange(110, 260), Rnd.FRandRange(.15f, .4f), 5 * S, 1.5f * S, FLinearColor(18, 9, 3, 1)); P.Gravity = 420; }
	Shake = FMath::Max(Shake, 1.6f * S);
}
void AFLFx::Burn(const FVector& Pos, float S)
{
	const FVector O(Rnd.FRandRange(-16, 16) * S, Rnd.FRandRange(-16, 16) * S, 0); FFLPuff& F = Add(TEXT("Fire"), Pos + O, FVector(6, 2, 70) * S, .55f, 40 * S, 18 * S, FLinearColor(2.6f, 1.45f, .75f, .9f)); F.FadeIn = .08f;
	FFLPuff& P = Add(TEXT("Puff2"), Pos + O + FVector(0, 0, 22 * S), FVector(20, 5, 82) * S, 3.0f, 30 * S, 150 * S, FLinearColor(.036f, .032f, .029f, .40f)); P.FadeIn = .25f;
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
		FFLPuff& P = Add(I % 2 ? TEXT("Puff0") : TEXT("Puff2"), FireAt[I] + FVector(Rnd.FRandRange(-22, 22), Rnd.FRandRange(-22, 22), 45), FVector(16, 5, 62) * S, 8.f, 55 * S, 300 * S, FLinearColor(.055f, .048f, .042f, .55f)); P.FadeIn = 1.2f; P.bKeep = true;
		FFLPuff& F = Add(TEXT("Fire"), FireAt[I] + FVector(Rnd.FRandRange(-20, 20), Rnd.FRandRange(-20, 20), 14), FVector(5, 0, 60) * S, .8f, 42 * S, 20 * S, FLinearColor(5, 3, 1.8f, .85f)); F.FadeIn = .15f; F.bKeep = true;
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
		const FVector Along = P.bBlast ? (P.Along - N * (P.Along | N)).GetSafeNormal() : A, Top = Along.IsNearlyZero() ? A : Along;
		const FQuat Q = FQuat(N, FMath::DegreesToRadians(P.Angle)) * FRotationMatrix::MakeFromZY(N, -Top).ToQuat();
		const double Long = P.bBlast && P.Wide < 1 ? FMath::Lerp(.5, 1.0, (P.Along - N * (P.Along | N)).Size()) : 1;   // a jet of flame coming towards the camera looks shorter
		P.Comp->SetWorldTransform(FTransform(Q, P.bBlast ? P.Pos + Top * 42.9 * S * Long : P.Pos, FVector((P.bBlast && P.bFlip ? -S : S) * (P.bBlast ? P.Wide : 1.f), S * Long, 1)));   // the film's ground line is 7% above the bottom of its picture
		if (P.bBlast)   // two neighbouring frames of the film, blended
		{
			const float F = FMath::Pow(T, .85f) * 53.f; const int32 A0 = (int32)F, A1 = A0 + 1; P.Mat->SetVectorParameterValue(TEXT("Cells"), FLinearColor((A0 % 8) / 8.f, (A0 / 8) / 8.f, (A1 % 8) / 8.f, (A1 / 8) / 8.f)); P.Mat->SetScalarParameterValue(TEXT("Mix"), F - A0); P.Mat->SetScalarParameterValue(TEXT("Fade"), FMath::Min(1.f, (1 - T) * 3));
		}
		else if (!P.bNumber)
		{
			// smoke drifting right up to the camera thins out instead of blacking out the whole picture
			const float Near = bGround ? 1.f : FMath::Clamp(((float)FVector::Dist(Eye, P.Pos) - 65 * S - 30) / (110.f + 80 * S), 0.f, 1.f);
			FLinearColor C = P.Color; C.A *= Near * FMath::Clamp(P.FadeIn > 0 ? P.Age / P.FadeIn : 1.f, 0.f, 1.f) * FMath::Pow(1 - T, bGround ? .5f : 1.1f); P.Comp->SetVisibility(C.A > .004f); P.Mat->SetVectorParameterValue(TEXT("Color"), C);
		}
	};
	for (FFLPuff& P : Puffs) Step(P);
	for (FFLPuff& P : Numbers) Step(P);
	for (FFLPuff& P : Blasts) Step(P);
	auto Drop = [&](FFLChunk& C)
	{
		if (C.Life <= 0) return;
		C.Age += Dt; if (C.Age >= C.Life) { C.Life = 0; C.Comp->SetVisibility(false); return; } if (C.bRest) return;
		C.Vel.Z -= 420 * Dt; C.Pos += C.Vel * Dt; if (C.Pos.Z < C.Floor && C.Vel.Z < 0) { if (C.Vel.Z > -70) C.bRest = true; C.Pos.Z = C.Floor; C.Vel = FVector(C.Vel.X * .45, C.Vel.Y * .45, C.Vel.Z * -.28); C.Spin *= .4f; }   // bounces, then lies still
		C.Comp->SetWorldTransform(FTransform(FQuat(C.Axis, FMath::DegreesToRadians(C.Spin * C.Age)), C.Pos, FVector(C.Size)));
		if (C.Trail > 0 && C.Age < 1.4f && Rnd.FRandRange(0, 1) < Dt * 24) Trail(C.Pos, C.Trail);
	};
	for (FFLChunk& C : Chunks) Drop(C);
	for (FFLChunk& C : Metal) Drop(C);
	for (FFLLamp& L : Lamps) { L.Age += Dt; L.Light->SetIntensity(L.Age < L.Life ? L.Power * FMath::Square(1 - L.Age / L.Life) : 0); }
	for (int32 I = 0; I < Fires.Num(); I++) Fires[I]->SetIntensity(16.f * (1 + .30f * FMath::PerlinNoise1D(Clock * 5 + I * 9.7f) + .18f * FMath::PerlinNoise1D(Clock * 13 + I * 3.1f)));
}
