#pragma once
#include "CoreMinimal.h"
#include "FLRig.h"
#include "FLUnits.h"

/** What a fight asks of the game while it plays: smoke, sound and the shape of the ground. */
struct IFLStage
{
	virtual ~IFLStage() = default;
	virtual float Ground(double X, double Y) const = 0;
	virtual void Sound(const FString& Name, float Volume, float Pitch) = 0;
	virtual void Engine(const FString& Name, float Volume) = 0;    // starts a loop; an empty name fades it out
	virtual void Muzzle(const FVector& Pos, const FVector& Dir, float Size) = 0;
	virtual void Explosion(const FVector& Pos, float Size) = 0;
	virtual void Spark(const FVector& Pos, float Size) = 0;        // a bullet strike
	virtual void Tracer(const FVector& From, const FVector& To, float Time, float Size) = 0;
	virtual void Trail(const FVector& Pos, float Size) = 0;
	virtual void Dust(const FVector& Pos, const FVector& Vel, float Size) = 0;
	virtual void Burn(const FVector& Pos, float Size) = 0;
	virtual void Results() = 0;                                    // back at the table: show the damage on the cards
};

/** One fight, told as a short film: a dive to the card, the attacker arrives, fires, the hit, any return fire, and home to the table.
 *  It only works out positions, cameras and timing, so it can be tested without Unreal. */
class FFLFight
{
public:
	struct FSide { FFLFighter K; bool bHQ = false, bDies = false; int32 Damage = 0; };   // Damage is what this side takes
	struct FRound { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector; bool bBomb = false; };
	enum class EShot : uint8 { Dive, Advance, Fire, Impact, Home };

	/** Side 0 attacks. bLeft: the attacker belongs to the player and stands on the left. */
	void Begin(IFLStage* InStage, const FSide& Attacker, const FSide& Defender, bool bLeft, bool bStopped, bool bReturn, bool bQuick, const FVector& CardA, const FVector& CardB, const FVector& Home, const FVector& HomeAt, float InHomeFov, int32 Seed);
	bool Step(float Dt);          // true once it is over
	void Skip();                  // jump to the result

	FFLPose Pose[2]; TArray<FRound> Rounds;
	FVector Cam = FVector::ZeroVector, Look = FVector::ZeroVector; float Fov = 60, Fade = 0, Slow = 1, Bars = 0; bool bTable = true;
	EShot Now() const { return Shots[Index].Kind; }
	int32 Who() const { return Shots[Index].Who; }
	float Time() const { return T; }
	float Length() const { return Shots[Index].Len; }
private:
	struct FShot { EShot Kind; int32 Who; float Len; };
	struct FState { FFLFighter K; FFLRigData Rig; bool bHQ = false, bDies = false, bDead = false, bCrashed = false, bLit = false; int32 Damage = 0, Fired = 0, Hits = 0; float FireAge = 99, HitAge = 99, DeadAge = 0, Swing = 24, Travel = 0; FVector Base = FVector::ZeroVector, Dir = FVector::ForwardVector, Fall = FVector::ZeroVector; };
	struct FFlying { FVector From, To; float Age, Time; bool bBomb, bHit; int32 Victim; };
	void Enter(); void Move(float Dt); void Shoot(int32 I, int32 N); void Strike(int32 Victim, int32 N, int32 Total); void Film(float Dt);
	FVector Aim(int32 I) const; FVector MuzzleOf(int32 I) const; float Pre(int32 I) const; float FlightTime(EFLRound R) const;
	FVector From(const FVector& P, const FVector& D, double Ahead, double Near, double Up) const { return P + D * Ahead + FVector(0, Near, Up); }
	IFLStage* Stage = nullptr; FState S[2]; TArray<FShot> Shots; TArray<FFlying> Air; int32 Index = 0, View = 0; float T = 0, Puff = 0, Clock = 0; bool bResults = false; FRandomStream Rnd{1};
	FVector CardPos[2], HomePos, HomeLook, Follow; float HomeFov = 60;
};
