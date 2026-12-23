#pragma once
#include "CoreMinimal.h"
#include "FLFight.h"
#include "FLLand.h"
#include "FLOrder.h"
#include "Rules/FLRules.h"
#include <vector>

/** One move of a match as it was really played. The table writes these down; the battle film is made from nothing else. */
struct FFLMoment { FL::FState Before, After; FL::FAction Action; std::vector<FL::FEvent> Events; };

enum class EFLDrive : uint8 { Ground, Jet, Heli, Fixed };
/** A vehicle, aircraft or gun on the battlefield. Everything is life size: 100 units are one metre. */
struct FFLMover
{
	FString Model; FFLFighter K; const FFLRigData* Rig = nullptr; FFLPose Pose; FFLDoom Doom; EFLDrive Drive = EFLDrive::Ground; int32 Group = -1, Owner = 0; double HalfL = 400, HalfW = 195; bool bWheels = false;
	FVector At = FVector::ZeroVector, D = FVector::ForwardVector, Goal = FVector::ZeroVector, GoalD = FVector::ZeroVector, Vel = FVector::ZeroVector, Up = FVector::UpVector; FVector Born = FVector::ZeroVector;      // where it set out from
	double Speed = 0, Top = 1600, Push = 0, Best = 1e9;
	std::vector<FVector> Way; size_t Next = 0; bool bGoing = false, bLeave = false, bPlan = false, bDead = false, bDown = false, bOut = false; float Stuck = 0, Idle = 0, Back = 0, DeadAge = 0, HitAge = 99, FireAge = 99, Turret = 0, Pitch = 0, PitchV = 0, Roll = 0, RollV = 0, Hurt = 0, Spin = 0, Flares = 0, Puff = 0; int32 Tries = 0, Fired = 0;
	FVector FallAt = FVector::ZeroVector, FallV = FVector::ZeroVector, HitAt = FVector::ZeroVector, HitV = FVector::ZeroVector; double FallT = 5;   // shot down: the curve it falls along, from where and how fast it flew to where it strikes the ground
	FVector Side = FVector::ZeroVector; std::vector<FFLDoom::FLoose> Bits;    // what an aircraft breaks into
	std::vector<int32> Load;                                                     // the soldiers a lorry carries
};
/** What a soldier is doing. The model that shows him turns this into a moving body. */
enum class EFLDo : uint8 { Stand, Run, Aim, Fire, Kneel, KneelFire, Prone, ProneFire, Duck, Fall, Chute };
struct FFLSoldier
{
	int32 Group = -1, Owner = 0, Nation = 0, Seed = 0; bool bLauncher = false, bShow = false, bDead = false, bGoing = false; EFLDo Do = EFLDo::Stand, Old = EFLDo::Stand; float Since = 0, OldSince = 0, FireAge = 99, DeadAge = 0, Duck = 0, Stuck = 0, Stride = 0; int32 Tries = 0; double Best = 1e9;
	FVector At = FVector::ZeroVector, D = FVector::ForwardVector, Post = FVector::ZeroVector, PostD = FVector::ForwardVector, Vel = FVector::ZeroVector, Blast = FVector::ZeroVector, Mark = FVector::ZeroVector; std::vector<FVector> Way; size_t Next = 0; bool bPlan = false;
};
/** The vehicles or soldiers one card stands for. They are lost in step with the card's defence. */
struct FFLGroup { int32 Uid = 0, Owner = 0, Card = -1, Full = 0, Max = 1, Def = 1, Row = 0, Slot = 0; bool bHQ = false, bFoot = false, bAir = false, bReady = false, bPinned = false, bOpened = false; std::vector<int32> Members; FString Name; FVector Post = FVector::ZeroVector; };

/** Turns a match into a battle: works out who is where, who fires at whom and what is hit, from the moves that were played. Needs no part of Unreal that draws. */
class FFLReplay
{
public:
	struct FNote { FString Text; int32 Owner; float When; };
	/** What happens when. The battle is played once in advance, unseen, and the director plans the film from this. */
	enum class ECue : uint8 { Ready, Fire, Hit, Kill, Crash, Down, Done, Arrive, Advance, HQHit };
	struct FCue { ECue Kind; float When; int32 Strike, From, To, Mover, Man; FVector At, Mark; float Size; };
	/** The ways round that were found while playing in advance, so that nothing has to be searched for while the film runs. */
	struct FWay { bool bFound; std::vector<FVector> Way; };
	/** Something worth filming, now or in a moment. */
	struct FFocus { int32 From = -1, To = -1; bool bFight = false, bAir = false, bKill = false; float Impact = -1; FVector A = FVector::ZeroVector, B = FVector::ZeroVector, Hit = FVector::ZeroVector; int32 Hero = -1, Man = -1, Victim = -1, Beat = -1; float Age = 0; };
	void Begin(IFLStage* InStage, const FFLLand* InLand, const std::vector<FFLMoment>& InStory, int32 Seed, const std::vector<FWay>* InBook = nullptr);
	void Step(float Dt);
	bool Over() const { return Ended > 9.f; }
	float Progress() const { return Story.empty() ? 1.f : (float)NextBeat / Story.size(); }
	void Watch(std::vector<FFocus>& Out) const;                  // what is going on, most important first
	FVector Centre(int32 Group) const;
	int32 Alive(int32 Group) const;
	FVector Tip(int32 Man) const;                                // the end of a soldier's weapon
	FVector Muzzle(const FFLMover& U, int32 N = 0) const;
	/** How far anything on the ground overlaps anything else, in centimetres; for the tests. */
	double Clash(FString* Who = nullptr) const;
	/** Do the forces on the field match the cards on the table after everything played so far? */
	bool Agrees(FString* Why = nullptr) const;
	std::string State() const;                                    // what is still going on, in words; for the tests
	std::vector<FFLMover> Movers; std::vector<FFLSoldier> Men; std::vector<FFLGroup> Groups; TArray<FFLFilm::FRound> Rounds; std::vector<FNote> Notes; std::vector<FVector> Drops;   // Drops: crates under parachutes
	std::vector<FCue> Cues; std::vector<FWay> Book; size_t Page = 0; bool bKnown = false;
	/** Where every vehicle and aircraft was, four times a second, noted while playing in advance: the director looks up where things are going to be. */
	struct FSpot { float X, Y, Z; bool bThere; }; static constexpr float Often = .25f; std::vector<std::vector<FSpot>> Track; bool Where(int32 Mover, float When, FVector& At) const;
	float Clock = 0, Ended = 0; int32 Winner = -1; int32 Nations[2] = {0, 0}, Turn = 0, HQLeft[2] = {20, 20}; int32 Jams = 0, Late = 0;
private:
	enum class EFly : uint8 { Tracer, Arc, Missile, Over, Cruise, Bomb, Dive, Mine };
	struct FShot { FString Model; EFly Kind = EFly::Tracer; FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector, Dir = FVector::ForwardVector, From = FVector::ZeroVector, Mark = FVector::ZeroVector; int32 Unit = -1, Man = -1, Strike = -1; float Age = 0, Time = 1, Light = 0, Size = 1, Run = 0, Top = 30000, Scale = 1; bool bKill = false, bLit = false, bHit = false; };
	struct FPlan { float When; int32 By = -1; int32 Unit = -1, Man = -1; FVector Mark = FVector::ZeroVector; bool bKill = false, bDone = false; EFly Kind = EFly::Tracer; float Size = 1; bool bHurt = false; };
	struct FStrike { int32 From = -1, To = -1, Damage = 0, Beat = -1, Owner = 0, Card = -1; EFLScene Scene = EFLScene::Ballistic; bool bOrder = false, bBattery = false, bMine = false, bPin = false, bOn = false, bDone = false; float T = 0, Wait = 0, Offset = 0; std::vector<FPlan> Plan; int32 Flying = 0; bool bApplied = false; };
	enum class EStep : uint8 { Arrive, Advance, Strike, Heal, Buff, Convoy, Pause };
	struct FStep { EStep Kind; int32 Group = -1; std::vector<FStrike> Strikes; float Len = 0; int32 Value = 0; };
	struct FBeat { int32 Moment; std::vector<FStep> Steps; size_t Now = 0; float T = 0, Age = 0; std::vector<int32> Uses; bool bFight = false, bStarted = false; };
	IFLStage* Stage = nullptr; const FFLLand* Land = nullptr; std::vector<FFLMoment> Story; size_t NextBeat = 0; std::vector<FBeat> Beats; std::vector<FStrike> Strikes; std::vector<FShot> Shots; FRandomStream Rnd{1}; float Gap = 0, Puff = 0, Quiet = 0, Boom = 2, Smoke = 0; int32 Battery[2] = {-1, -1}; int32 Planner = 0; bool bPuff = false; int32 Holder = -1; float Calm = 0, LastLoss = -99; bool Holds(int32 Strike, const FPlan& P) const;   // the strike that has the field to itself, and when the next may begin
	void Cue(ECue Kind, int32 Strike, int32 Mover, int32 Man, const FVector& At, const FVector& Mark, float Size = 1); bool Find(const FVector& A, const FVector& B, double R, const std::vector<FFLLand::FDisc>& O, std::vector<FVector>& Out);
	int32 GroupOf(int32 Uid) const; int32 MakeGroup(const FL::FUnit& U, int32 Player); int32 AddMover(const FFLFighter& K, int32 Owner, int32 Group, const FVector& P, const FVector& D); int32 AddMan(int32 Owner, int32 Group, const FVector& P);
	void Arrive(int32 G, bool bPara); void Advance(int32 G); void Sortie(int32 G, const FVector& Mark, bool bShowOff); void Home(int32 G); void SendMover(int32 U, const FVector& To, const FVector& Face); void SendMan(int32 I, const FVector& To, const FVector& Face); void PostMen(int32 G, bool bWalk);
	bool Settled(int32 G) const; bool Open(FBeat& B); void Run(FBeat& B, float Dt); bool Ready(FStrike& S) const; int32 Losses(const FStrike& S) const; bool Free() const; void Lay(FStrike& S, bool bBothDie); void Launch(FStrike& S, FPlan& P, int32 Id); void Land_(FShot& S); void Apply(FStrike& S); void Foresee(); void Fly(FShot& S, float Dt);
	void KillMover(int32 U, const FVector& Way); void KillMan(int32 I, const FVector& Way, float Force); void Hurt(int32 U, const FVector& Way); void Bang(const FVector& P, float Size);
	void DriveMover(FFLMover& U, int32 I, float Dt); void StandMover(FFLMover& U, float Dt); void FlyJet(FFLMover& U, float Dt); void FlyHeli(FFLMover& U, float Dt); void Crash(FFLMover& U, float Dt); void StepMan(FFLSoldier& M, int32 I, float Dt); void Ambient(float Dt);
	double Press(int32 Self, const FVector& P, const FVector& D, double Soft = 0, FVector* Push = nullptr) const; bool Blocked(int32 Self, const FVector& P, const FVector& D) const; bool ManBlocked(int32 Self, const FVector& P) const; void Discs(std::vector<FFLLand::FDisc>& Out, int32 NotMover, int32 NotMan, bool bGoals) const; static void Hull(const FFLMover& U, const FVector& P, const FVector& D, FFLLand::FDisc Out[3]);
	FVector Middle(const FFLMover& U) const; FVector AimAt(int32 U, int32 M, const FVector& Else) const; FVector RowSpot(int32 Owner, int32 Row, int32 Slot, bool bFoot) const; void Note(const FString& T, int32 Owner) { Notes.push_back({T, Owner, Clock}); if (Notes.size() > 60) Notes.erase(Notes.begin()); } double Forward(int32 Owner) const { return Owner ? -1. : 1.; }
};
