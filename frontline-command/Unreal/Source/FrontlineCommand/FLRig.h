#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLRig.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** Where a vehicle is and what its moving parts are doing. Pos and Travel are game centimetres; Recoil and Pop are in the model's own size. */
struct FFLPose
{
	bool bShow = false;
	FVector Pos = FVector::ZeroVector, Pop = FVector::ZeroVector;   // Pop: a turret thrown off its hull
	FQuat Rot = FQuat::Identity;
	float Scale = .25f, Turret = 0, Recoil = 0, Travel = 0, Rotor = 0, Tumble = 0, Char = 0;   // angles in degrees; Char 1 = burnt out
};
/** The moving parts of one model, as written by Blender/export.py. Models without a rig file are one solid piece. */
struct FFLRigData
{
	struct FWheel { int32 Kind; FVector At; float Radius; bool bFlip; };
	struct FTrack { float Y; int32 Links; TArray<FVector> Path; TArray<float> Along; };
	bool bRigged = false, bTurret = false, bGun = false; FVector Pivot = FVector::ZeroVector, Gun = FVector(1, 0, 0), Muzzle = FVector::ZeroVector;
	TArray<FWheel> Wheels; TArray<FTrack> Tracks;
	static const FFLRigData& For(const FString& Model);
};

/** A vehicle in a fight: turret turns, gun recoils, wheels and tracks run. */
UCLASS()
class AFLRig : public AActor
{
	GENERATED_BODY()
public:
	AFLRig();
	void Setup(const FString& Model);
	void Pose(const FFLPose& P);
private:
	UPROPERTY() TObjectPtr<USceneComponent> Ring;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Gun;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Rotor;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Wheels;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Links;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Mats;
	const FFLRigData* Data = nullptr; float Travelled = -1e9f, Burnt = -1;
};
