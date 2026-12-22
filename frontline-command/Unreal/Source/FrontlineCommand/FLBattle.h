#pragma once
#include "CoreMinimal.h"
#include "FLRig.h"
#include "FLUnits.h"

struct IFLStage;

/** Places the soldiers of a squad. Centre is where the squad fights and D the way it faces; Back is how far short of its places it still is.
 *  Hit and Dead are the seconds since it was last hit and since it was wiped out (Dead 0: still fighting). */
void FLSquad(const IFLStage& Stage, FFLPose& P, bool bTeam, const FVector& Centre, const FVector& D, float Back, float Clock, float Hit, float Dead, int32 Lost);
/** Where the weapon of soldier Man ends, in the game world. */
FVector FLSquadTip(const FFLPose& P, const FString& Model, int32 Man);

/** The rest of the battle, seen behind whoever is in the film: both nations' armour and infantry moving and firing, a burning wreck, shells landing far off and an aircraft overhead. */
class FFLBattle
{
public:
	void Begin(IFLStage* InStage, const FString& Left, const FString& Right, TArray<FString>& Models, int32 Seed);
	void Step(float Dt, bool bShow);
	const FFLPose& PoseOf(int32 I) const { return Units[I].Pose; }
	static bool bBusy;   // off on the lowest picture quality
private:
	struct FUnit { FString Model; FFLRigData Rig; FFLFighter K; FFLPose Pose; FVector At = FVector::ZeroVector, D = FVector::ForwardVector; float Speed = 0, Stop = 0, Next = 0, Fired = 99; bool bWreck = false; };
	struct FBurst { FVector From, To; float When; };
	void Add(TArray<FString>& Models, const FFLFighter& K, const FVector& At, const FVector& D, float Speed, float Stop, bool bWreck = false);
	FVector Land(double X, double Y) const;
	IFLStage* Stage = nullptr; TArray<FUnit> Units; TArray<FBurst> Bursts; float Clock = 0, Boom = .3f, Fight = .2f, Smoke = 0; FRandomStream Rnd{1};
};
