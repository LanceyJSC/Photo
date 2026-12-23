#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLRig.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UStaticMesh;
class UStaticMeshComponent;

/** One soldier of a squad: where, in the model's own size from the middle of the squad, which way he faces and which moment of which movement. */
struct FFLMan { FVector At = FVector::ZeroVector; float Yaw = 0; int32 Frame = 0; };
/** The moments a soldier was modelled in. The first eight make up a run. */
enum EFLStance : int32 { Run0 = 0, Aim = 8, Kneel, Crouch, Prone, Down, Stances };

/** Where a vehicle is and what its moving parts are doing. Pos and Travel are game centimetres; Recoil and Pop are in the model's own size. */
struct FFLPose
{
	bool bShow = false;
	FVector Pos = FVector::ZeroVector, Pop = FVector::ZeroVector;   // Pop: a turret thrown off its hull
	FQuat Rot = FQuat::Identity;
	FQuat Body = FQuat::Identity;                                   // the hull rocking on its suspension while wheels and tracks stay on the ground
	float Scale = .25f, Turret = 0, Recoil = 0, Travel = 0, Rotor = 0, Tumble = 0, Char = 0;   // angles in degrees; Char 1 = burnt out
	uint32 Gone = 0; bool bDoors = false;                           // which weapons have left the wings, one bit each; and whether the weapon bay is open
	TArray<FFLMan> Men;
};
/** How a turret is turned and, once blown off, tumbled. */
inline FQuat FLRingTurn(const FFLPose& P) { return FQuat(FVector(.4, .9, .1).GetSafeNormal(), FMath::DegreesToRadians(P.Tumble)) * FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(P.Turret)); }
/** The moving parts of one model, as written by Blender/export.py. Models without a rig file are one solid piece. */
struct FFLRigData
{
	struct FWheel { int32 Kind; FVector At; float Radius; bool bFlip; };
	struct FStore { int32 Kind; FVector At; };                      // a weapon hanging under a wing, or a place inside a weapon bay
	struct FSpin { FString Part; FVector Axis, At; float Speed; };  // propellers and rotors
	struct FTrack { float Y; int32 Links; TArray<FVector> Path; TArray<float> Along; };
	bool bRigged = false, bTurret = false, bGun = false; FVector Pivot = FVector::ZeroVector, Gun = FVector(1, 0, 0), Muzzle = FVector::ZeroVector;
	bool bDoors = false, bGlass = false; TArray<FWheel> Wheels; TArray<FTrack> Tracks; TArray<FStore> Stores; TArray<FSpin> Spins; TArray<FVector> Bays, Tubes;
	static bool IsSquad(const FString& Model) { return Model.StartsWith(TEXT("Squad_")) || Model.StartsWith(TEXT("Team_")); }   // Squad_us: six riflemen; Team_us: anti-tank weapon and three riflemen
	static const FFLRigData& For(const FString& Model);
};

/** A vehicle, aircraft or squad in a fight: turret turns, gun recoils, wheels and tracks run, rotors spin, weapons leave the wings, soldiers move. */
UCLASS()
class AFLRig : public AActor
{
	GENERATED_BODY()
public:
	AFLRig();
	void Setup(const FString& Model);
	void Pose(const FFLPose& P);
	/** Every model this unit shows, so the table can hold on to them for the length of a match. */
	void Meshes(TArray<TObjectPtr<UObject>>& Out) const;
private:
	UPROPERTY() TObjectPtr<USceneComponent> Ring;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Gun;
	UPROPERTY() TObjectPtr<USceneComponent> Hull;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Doors;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Spinning;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Hung;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Men;
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Frames;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Wheels;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Links;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Mats;
	const FFLRigData* Data = nullptr; float Travelled = -1e9f, Burnt = -1; bool bTeam = false;
};
