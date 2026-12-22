#pragma once
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

/** Everything the import script makes lives under /Game/FL and is found by name. */
namespace FLAssets
{
constexpr double BU = 100.0;           // one Blender unit in Unreal units (4 m of battlefield)
constexpr double Lane = 245.0, Slot = 242.0;
constexpr double PlateW = 202.0, PlateH = 172.0, CardW = 150.0, CardH = 210.0;
inline FVector At(double X, double Y, double Z) { return FVector(X * BU, -Y * BU, Z * BU); }   // Blender position to Unreal
template <class T> T* Load(const TCHAR* Folder, const FString& Name)
{
	const FString Path = FString::Printf(TEXT("/Game/FL/%s/%s.%s"), Folder, *Name, *Name);
	T* Asset = LoadObject<T>(nullptr, *Path);
	if (!Asset) UE_LOG(LogTemp, Error, TEXT("Frontline Command: missing asset %s"), *Path);
	return Asset;
}
inline UStaticMesh* Mesh(const FString& N) { return Load<UStaticMesh>(TEXT("Meshes"), TEXT("SM_") + N); }
inline UTexture2D* Tex(const FString& N) { return Load<UTexture2D>(TEXT("Textures"), TEXT("T_") + N); }
inline UMaterialInterface* Mat(const FString& N) { return Load<UMaterialInterface>(TEXT("Materials"), N); }
inline USoundBase* Snd(const FString& N) { return Load<USoundBase>(TEXT("Sounds"), N); }
inline UStaticMeshComponent* Part(AActor* Owner, USceneComponent* Parent, UStaticMesh* M, UMaterialInterface* Mat = nullptr, bool bShadow = true)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
	C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(bShadow);
	if (Mat) C->SetMaterial(0, Mat);
	C->SetupAttachment(Parent); C->RegisterComponent(); return C;
}
/** Points the "UVOff" parameter at one of the numbers 0 to 31 on the number sheet. */
inline void SetNumber(UMaterialInstanceDynamic* M, int32 N)
{
	N = FMath::Clamp(N, 0, 31); if (M) M->SetVectorParameterValue(TEXT("UVOff"), FLinearColor((N % 8) / 8.f, (N / 8) / 4.f, 0, 0));
}
}
