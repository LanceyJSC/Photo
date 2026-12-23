#include "FLRig.h"
#include "FLAssets.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"

using namespace FLAssets;

const FFLRigData& FFLRigData::For(const FString& Model)
{
	static FCriticalSection Door; FScopeLock Lock(&Door);   // the battle film is prepared on a thread of its own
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
		else if (W[0] == TEXT("store")) D.Stores.Add({(int32)N(1), FVector(N(2), N(3), N(4))});
		else if (W[0] == TEXT("bay")) D.Bays.Add(FVector(N(2), N(3), N(4)));
		else if (W[0] == TEXT("tube")) D.Tubes.Add(FVector(N(1), N(2), N(3)));
		else if (W[0] == TEXT("doors")) D.bDoors = true;
		else if (W[0] == TEXT("glass")) D.bGlass = true;
		else if (W[0] == TEXT("spin") && W.Num() > 6) D.Spins.Add({W[1], W[2] == TEXT("x") ? FVector(1, 0, 0) : W[2] == TEXT("y") ? FVector(0, 1, 0) : FVector(0, 0, 1), FVector(N(3), N(4), N(5)), N(6)});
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
	if (FFLRigData::IsSquad(Model))
	{
		bTeam = Model.StartsWith(TEXT("Team_")); FString Kind, Nation; Model.Split(TEXT("_"), &Kind, &Nation); const FString Base = FString(TEXT("Soldier_")) + Nation; static const TCHAR* Rest[] = {TEXT("Aim"), TEXT("Kneel"), TEXT("Crouch"), TEXT("Prone"), TEXT("Down")};
		for (int32 I = 0; I < Stances; I++) Frames.Add(Mesh(I < Aim ? FString::Printf(TEXT("%s_Run%d"), *Base, I) : Base + TEXT("_") + Rest[I - Aim]));
		if (bTeam) Frames.Add(Mesh(FString(TEXT("SoldierAT_")) + Nation));
		for (int32 I = 0; I < (bTeam ? 4 : 6); I++) Men.Add(Paint(Part(this, R, Frames[bTeam && I == 0 ? (int32)Stances : (int32)Aim])));
		return;
	}
	Hull = NewObject<USceneComponent>(this); Hull->SetMobility(EComponentMobility::Movable); Hull->SetupAttachment(R); Hull->RegisterComponent();
	Paint(Part(this, Hull, Mesh(Model)));
	if (!Data->bRigged) return;
	for (const FFLRigData::FStore& K : Data->Stores) { UStaticMeshComponent* C = Paint(Part(this, Hull, Mesh(FString::Printf(TEXT("%s_Store%d"), *Model, K.Kind)))); C->SetRelativeLocation(K.At); Hung.Add(C); }
	for (const FFLRigData::FSpin& K : Data->Spins) { UStaticMeshComponent* C = Paint(Part(this, Hull, Mesh(Model + TEXT("_") + K.Part))); C->SetRelativeLocation(K.At); Spinning.Add(C); }
	if (Data->bGlass) Part(this, Hull, Mesh(Model + TEXT("_Glass")), Mat(TEXT("M_Canopy")), false);   // clear, so the crew can be seen
	if (Data->bDoors) Doors = Paint(Part(this, Hull, Mesh(Model + TEXT("_Doors"))));
	Ring = NewObject<USceneComponent>(this); Ring->SetMobility(EComponentMobility::Movable); Ring->SetupAttachment(Hull); Ring->RegisterComponent(); Ring->SetRelativeLocation(Data->Pivot);
	if (Data->bTurret) Paint(Part(this, Ring, Mesh(Model + TEXT("_Turret"))));
	if (Data->bGun) Gun = Paint(Part(this, Ring, Mesh(Model + TEXT("_Gun"))));
	auto Many = [&](const FString& N, int32 Count) { UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Mesh(N)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(R); C->RegisterComponent(); TArray<FTransform> T; T.SetNum(Count); C->AddInstances(T, false, false); Paint(C); return C; };
	int32 Kinds = 0; for (const FFLRigData::FWheel& W : Data->Wheels) Kinds = FMath::Max(Kinds, W.Kind + 1);
	for (int32 K = 0; K < Kinds; K++) { int32 N = 0; for (const FFLRigData::FWheel& W : Data->Wheels) N += W.Kind == K; Wheels.Add(Many(FString::Printf(TEXT("%s_Wheel%d"), *Model, K), N)); }
	int32 N = 0; for (const FFLRigData::FTrack& T : Data->Tracks) N += T.Links; if (N) Links = Many(Model + TEXT("_Link"), N);
}

void AFLRig::Meshes(TArray<TObjectPtr<UObject>>& Out) const
{
	for (UStaticMesh* M : Frames) if (M) Out.Add(M);
	TArray<UStaticMeshComponent*> All; GetComponents(All); for (UStaticMeshComponent* C : All) if (C->GetStaticMesh()) Out.Add(C->GetStaticMesh());
}

void AFLRig::Pose(const FFLPose& P)
{
	SetActorHiddenInGame(!P.bShow); if (!P.bShow) return;
	SetActorTransform(FTransform(P.Rot, P.Pos, FVector(P.Scale)));
	for (int32 I = 0; I < Men.Num(); I++)
	{
		const bool bOn = I < P.Men.Num(); Men[I]->SetVisibility(bOn); if (!bOn) continue;
		const FFLMan& M = P.Men[I]; UStaticMesh* Want = Frames[bTeam && I == 0 && M.Frame != Down ? (int32)Stances : FMath::Clamp(M.Frame, 0, (int32)Stances - 1)]; if (Men[I]->GetStaticMesh() != Want) Men[I]->SetStaticMesh(Want);
		Men[I]->SetRelativeLocation(M.At); Men[I]->SetRelativeRotation(FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(M.Yaw)));
	}
	if (Hull) { const FVector C(0, 0, 90); Hull->SetRelativeLocation(C - P.Body * C); Hull->SetRelativeRotation(P.Body); }
	for (int32 I = 0; I < Spinning.Num(); I++) Spinning[I]->SetRelativeRotation(FQuat(Data->Spins[I].Axis, FMath::DegreesToRadians(FMath::Fmod(P.Rotor * Data->Spins[I].Speed, 360.f))));
	for (int32 I = 0; I < Hung.Num(); I++) Hung[I]->SetVisibility(!(P.Gone & (1u << I)));
	if (Doors) Doors->SetVisibility(P.bDoors);
	if (P.Char != Burnt) { Burnt = P.Char; for (UMaterialInstanceDynamic* M : Mats) if (M) M->SetScalarParameterValue(TEXT("Char"), P.Char); }
	if (Ring) { Ring->SetRelativeLocation(Data->Pivot + P.Pop); Ring->SetRelativeRotation(FLRingTurn(P)); }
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
