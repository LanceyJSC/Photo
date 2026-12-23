#pragma once
#include "CoreMinimal.h"
#include "FLRig.h"

struct IFLStage;

/** How a vehicle on the ground is destroyed. Its ammunition catches fire first and burns out through the hatches and the turret ring; then the rest goes up at once.
 *  Tanks that carry their shells in a ring under the turret lose the turret; the others burn out through the back of it. Wheels and track links fly off, and what is left keeps burning. */
struct FFLDoom
{
	struct FLoose { FString Model; FVector Pos, Vel, Axis; float Turn = 0, Spin = 0, Low = 3; bool bRest = false; };
	bool bOn = false, bToss = false, bBlown = false, bLanded = false; float Age = 0, Blow = .5f; TArray<FLoose> Loose;
	void Begin(const FString& Model, const FFLRigData& Rig, int32 Seed);
	/** Moves the wreck and everything torn off it by Dt. bPuff: time to ask for more fire. */
	void Step(const IFLStage& Ground, IFLStage& Stage, FFLPose& P, const FFLRigData& Rig, float Dt, bool bPuff);
	/** How slowly the film should run: the moment it goes up is stretched. */
	float Slow() const { return bOn && Age > Blow - .05f && Age < Blow + .38f ? .35f : 1.f; }
	/** Where the turret is, for the camera to follow. */
	FVector Turret(const FFLPose& P, const FFLRigData& Rig) const;
	/** The same vehicle long after: burnt out, with its turret lying beside it or knocked aside. */
	static void Cold(FFLPose& P, const FFLRigData& Rig, bool bToss);
	static bool Tosses(const FString& Model) { return Model == TEXT("T90") || Model == TEXT("T14") || Model == TEXT("Type99") || Model == TEXT("Type15"); }
private:
	static void Lay(FFLPose& P, const FFLRigData& Rig, const FVector& Centre, float Tumble, float Turn);
	FString Name; FVector Way = FVector::ZeroVector; FRandomStream Rnd{1};
};
