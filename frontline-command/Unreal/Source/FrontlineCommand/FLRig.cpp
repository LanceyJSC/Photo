#include "FLRig.h"
#include "FLAssets.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace FLAssets;

const FFLRigData& FFLRigData::For(const FString& Model)
{
	static TMap<FString, TSharedPtr<FFLRigData>> Known; if (const TSharedPtr<FFLRigData>* K = Known.Find(Model)) return **K;   // shared pointers, because the map moves its contents as it grows
	TSharedPtr<FFLRigData> Fresh = MakeShared<FFLRigData>(); Known.Add(Model, Fresh); FFLRigData& D = *Fresh; TArray<FString> Lines; FFileHelper::LoadFileToStringArray(Lines, *(FPaths::ProjectContentDir() / TEXT("Data") / (TEXT("rig_") + Model + TEXT(".txt"))));
	for (const FString& Line : Lines)
	{
		TArray<FString> W; Line.ParseIntoArray(W, TEXT(" ")); auto N = [&W](int32 I) { return I < W.Num() ? FCString::Atof(*W[I]) : 0.f; }; if (W.Num() < 2) continue;
		D.bRigged = true;
		if (W[0] == TEXT("turret")) D.Pivot = FVector(N(1), N(2), N(3));
		else if (W[0] == TEXT("gun")) D.Gun = FVector(N(1), 0, N(2));
		else if (W[0] == TEXT("muzzle")) D.Muzzle = FVector(N(1), N(2), N(3));
		else if (W[0] == TEXT("part")) (W[1] == TEXT("gun") ? D.bGun : D.bTurret) = true;   // which of the two were saved apart from the body
		else if (W[0] == TEXT("wheel")) D.Wheels.Add({(int32)N(1), FVector(N(2), N(3), N(4)), FMath::Max(1.f, N(5)), N(6) < 0});
		else if (W[0] == TEXT("track"))
		{
			FTrack T; T.Y = N(1); T.Links = (int32)N(2); float Sum = 0;
			for (int32 I = 3; I + 1 < W.Num(); I += 2) { const FVector P(N(I), T.Y, N(I + 1)); if (T.Path.Num()) Sum += FVector::Dist(P, T.Path.Last()); T.Path.Add(P); T.Along.Add(Sum); }
			if (T.Path.Num() > 2 && Sum > 0) D.Tracks.Add(T);
		}
	}
	return D;
}

AFLRig::AFLRig() { USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }

void AFLRig::Setup(const FString& Model)
{
	Data = &FFLRigData::For(Model); USceneComponent* R = GetRootComponent();
	auto Paint = [this](UStaticMeshComponent* C) { if (UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(0)) Mats.Add(M); return C; };
	Paint(Part(this, R, Mesh(Model)));
	if (Model == TEXT("Helicopter")) { Rotor = Paint(Part(this, R, Mesh(TEXT("Rotor")))); Rotor->SetRelativeLocation(FVector(0, 0, 362)); }
	if (!Data->bRigged) return;
	Ring = NewObject<USceneComponent>(this); Ring->SetMobility(EComponentMobility::Movable); Ring->SetupAttachment(R); Ring->RegisterComponent(); Ring->SetRelativeLocation(Data->Pivot);
	if (Data->bTurret) Paint(Part(this, Ring, Mesh(Model + TEXT("_Turret"))));
	if (Data->bGun) Gun = Paint(Part(this, Ring, Mesh(Model + TEXT("_Gun"))));
	auto Many = [&](const FString& N, int32 Count) { UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Mesh(N)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(R); C->RegisterComponent(); TArray<FTransform> T; T.SetNum(Count); C->AddInstances(T, false, false); Paint(C); return C; };
	int32 Kinds = 0; for (const FFLRigData::FWheel& W : Data->Wheels) Kinds = FMath::Max(Kinds, W.Kind + 1);
	for (int32 K = 0; K < Kinds; K++) { int32 N = 0; for (const FFLRigData::FWheel& W : Data->Wheels) N += W.Kind == K; Wheels.Add(Many(FString::Printf(TEXT("%s_Wheel%d"), *Model, K), N)); }
	int32 N = 0; for (const FFLRigData::FTrack& T : Data->Tracks) N += T.Links; if (N) Links = Many(Model + TEXT("_Link"), N);
}

void AFLRig::Pose(const FFLPose& P)
{
	SetActorHiddenInGame(!P.bShow); if (!P.bShow) return;
	SetActorTransform(FTransform(P.Rot, P.Pos, FVector(P.Scale)));
	if (Rotor) Rotor->SetRelativeRotation(FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(FMath::Fmod(P.Rotor, 360.f))));
	if (P.Char != Burnt) { Burnt = P.Char; for (UMaterialInstanceDynamic* M : Mats) if (M) M->SetScalarParameterValue(TEXT("Char"), P.Char); }
	if (Ring) { Ring->SetRelativeLocation(Data->Pivot + P.Pop); Ring->SetRelativeRotation(FQuat(FVector(.4, .9, .1).GetSafeNormal(), FMath::DegreesToRadians(P.Tumble)) * FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(P.Turret))); }
	if (Gun) Gun->SetRelativeLocation(Data->Gun * -P.Recoil);
	if (P.Travel == Travelled) return;
	Travelled = P.Travel; const double Run = P.Travel / FMath::Max(.01f, P.Scale);   // distance in the model's own size
	for (int32 K = 0; K < Wheels.Num(); K++)
	{
		TArray<FTransform> T; for (const FFLRigData::FWheel& W : Data->Wheels) if (W.Kind == K) T.Add(FTransform(FQuat(FVector(0, 1, 0), FMath::Fmod(Run / W.Radius, 2.0 * PI)) * FQuat(FVector(0, 0, 1), W.bFlip ? PI : 0.0), W.At, FVector(1.0)));
		Wheels[K]->BatchUpdateInstancesTransforms(0, T, false, true, true);
	}
	if (!Links) return;
	TArray<FTransform> T;
	for (const FFLRigData::FTrack& K : Data->Tracks)
	{
		const double Total = K.Along.Last(), Step = Total / K.Links, Shift = Step - FMath::Fmod(Run, Step); int32 J = 0;   // links are all alike, so moving by up to one link looks like endless running
		for (int32 I = 0; I < K.Links; I++)
		{
			const double D = FMath::Min(I * Step + Shift, Total * .99999); if (D < K.Along[J]) J = 0;
			while (J + 2 < K.Along.Num() && K.Along[J + 1] <= D) J++;
			const FVector A = K.Path[J], B = K.Path[J + 1], U = (B - A).GetSafeNormal(); const double F = (D - K.Along[J]) / FMath::Max(1e-3, (double)(K.Along[J + 1] - K.Along[J]));
			T.Add(FTransform(FQuat(FVector(0, 1, 0), FMath::Atan2(-U.Z, U.X)), FMath::Lerp(A, B, F), FVector(1.0)));
		}
	}
	Links->BatchUpdateInstancesTransforms(0, T, false, true, true);
}
