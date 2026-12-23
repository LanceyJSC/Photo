#pragma once
#include "CoreMinimal.h"
#include "FLRig.h"
#include "FLUnits.h"
#include "FLBattle.h"
#include "FLDoom.h"

/** What a fight asks of the game while it plays: smoke, sound and the shape of the ground. */
struct IFLStage
{
	virtual ~IFLStage() = default;
	virtual float Ground(double X, double Y) const = 0;
	virtual void Sound(const FString& Name, float Volume, float Pitch) = 0;
	virtual void SoundAt(const FVector& At, const FString& Name, float Volume, float Pitch) { Sound(Name, Volume, Pitch); }   // heard from where it happens
	virtual void Engine(const FString& Name, float Volume) = 0;    // starts a loop; an empty name fades it out
	virtual void Muzzle(const FVector& Pos, const FVector& Dir, float Size) = 0;
	virtual void Explosion(const FVector& Pos, float Size) = 0;
	virtual void Spark(const FVector& Pos, float Size) = 0;        // a bullet strike
	virtual void Tracer(const FVector& From, const FVector& To, float Time, float Size) = 0;
	virtual void Trail(const FVector& Pos, float Size) = 0;
	virtual void Dust(const FVector& Pos, const FVector& Vel, float Size) = 0;
	virtual void Burn(const FVector& Pos, float Size) = 0;
	virtual void Jet(const FVector& Pos, const FVector& Dir, float Size) = 0;     // ammunition burning out of a hatch or turret ring, asked for every frame
	virtual void Flame(const FVector& Pos, const FVector& Dir, float Size) = 0;   // a rocket motor burning, asked for every frame
	virtual void Wreck(const FVector& Pos, float Size) = 0;        // a vehicle blowing up: torn metal, burning fragments
	virtual void Far(const FVector& Pos, float Size) = 0;          // a shell landing in the distance
	virtual void Results() = 0;                                    // back at the table: show the damage on the cards
};

/** Stands a vehicle on the ground at At, facing D: finds its height and how much it pitches and leans (degrees). */
void FLStand(const IFLStage& Stage, const FVector& At, const FVector& D, double HalfLength, double HalfWidth, double Lift, FVector& Pos, float& Slope, float& Lean);

/** A filmed moment: where the models, the camera and the rounds in the air are right now. The table shows whatever this says. */
class FFLFilm
{
public:
	struct FRound { FString Model; FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector; float Scale = .25f; FQuat Turn = FQuat::Identity; bool bTurn = false; float Char = 0; };   // Model is the missile, shell or bomb itself, or a part torn off a vehicle, which tumbles (bTurn)
	virtual ~FFLFilm() = default;
	virtual bool Step(float Dt) = 0;   // true once it is over
	virtual void Skip() = 0;           // jump to the result
	virtual const FFLPose& PoseOf(int32 Model) const = 0;
	TArray<FString> Models;            // one for each pose
	TArray<FRound> Rounds;
	void Debris(const FFLDoom& X, float Scale) { for (const FFLDoom::FLoose& L : X.Loose) { FRound R; R.Model = L.Model; R.Pos = L.Pos; R.Scale = Scale; R.Turn = FQuat(L.Axis, FMath::DegreesToRadians(L.Turn)); R.bTurn = true; R.Char = 1; Rounds.Add(R); } }
	FVector Cam = FVector::ZeroVector, Look = FVector::ZeroVector; float Fov = 60, Fade = 0, Slow = 1, Bars = 0; bool bTable = true;
	int32 Shot = 0; float T = 0;       // which camera shot is running, and for how long
	float Still = .7f;                 // the best moment of this shot for a picture
};

/** One fight, told as a short film: a dive to the card, the attacker arrives, fires, the hit, any return fire, and home to the table.
 *  It only works out positions, cameras and timing, so it can be tested without Unreal. */
class FFLFight : public FFLFilm
{
public:
	struct FSide { FFLFighter K; bool bHQ = false, bDies = false; int32 Damage = 0; FString Model, Nation; };   // Damage is what this side takes; Nation is us, uk, ru or cn
	enum class EShot : uint8 { Dive, Advance, Fire, Impact, Home, Launch, Wide };   // Wide: both sides seen across the field

	/** Side 0 attacks. bLeft: the attacker belongs to the player and stands on the left.
	 *  bAirDefence: a missile battery fires at the attacker first; bStopped: the attacker never gets its shot off. bPins: the shells only keep the defender's head down. */
	void Begin(IFLStage* InStage, const FSide& Attacker, const FSide& Defender, bool bLeft, bool bAirDefence, bool bStopped, bool bReturn, bool bPins, bool bQuick, const FVector& CardA, const FVector& CardB, const FVector& Home, const FVector& HomeAt, float InHomeFov, int32 Seed);
	virtual bool Step(float Dt) override;
	virtual void Skip() override;
	virtual const FFLPose& PoseOf(int32 I) const override { return I < Own ? Pose[I] : Field.PoseOf(I - Own); }

	FFLPose Pose[3];              // attacker, defender, air defence battery
	EShot Now() const { return Shots[Index].Kind; }
	int32 Who() const { return Shots[Index].Who; }
private:
	struct FShot { EShot Kind; int32 Who; float Len; bool bBattery = false, bFinal = true; };   // bFinal: no later shot hits the same side
	struct FState { FFLFighter K; FFLRigData Rig; FFLDoom Doom; bool bHQ = false, bDies = false, bDead = false, bCrashed = false, bLit = false; int32 Damage = 0, Fired = 0, Hits = 0; uint32 Gone = 0; float FireAge = 99, HitAge = 99, DeadAge = 0, Swing = 24; FVector Base = FVector::ZeroVector, Dir = FVector::ForwardVector, Fall = FVector::ZeroVector; };
	/** A round in the air. Incoming ones run From -> To in Time; outgoing ones (bOut) fly by themselves: they keep the speed of what carried them, fall until their motor lights at Light, then speed up and turn towards Goal. */
	struct FFlying { FString Model; float Scale = .25f, Age = 0, Time = 0; bool bHit = false, bOut = false; int32 Victim = 0; FVector From = FVector::ZeroVector, To = FVector::ZeroVector, Pos = FVector::ZeroVector, Vel = FVector::ZeroVector, Dir = FVector::ForwardVector, Goal = FVector::ForwardVector; float Light = 0, Push = 2400, Steer = 0, Smoke = 1, Run = 0; bool bLit = false; };
	void Enter(); void Move(float Dt); void Shoot(int32 I, int32 N); void Strike(int32 Victim, int32 N, int32 Total); void Film(float Dt); void Fly(FFlying& F, float Dt); FFlying Release(int32 I, int32 N);
	FVector Aim(int32 I) const; FVector MuzzleOf(int32 I, int32 N = 0) const; FString RoundOf(int32 I) const; float After(int32 I) const; float Pre(int32 I) const; float FlightTime(EFLRound R) const;
	FVector From(const FVector& P, const FVector& D, double Ahead, double Near, double Up) const { return P + D * Ahead + FVector(0, Near, Up); }
	IFLStage* Stage = nullptr; FState S[2]; TArray<FShot> Shots; TArray<FFlying> Air; FFLFighter Battery, Gun; FFLRigData BatteryRig; FFLBattle Field; int32 Own = 2, Index = 0, View = 0; float Puff = 0, Clock = 0; bool bResults = false, bPin = false; FRandomStream Rnd{1};
	FVector CardPos[2], HomePos, HomeLook, Follow; float HomeFov = 60;
};
