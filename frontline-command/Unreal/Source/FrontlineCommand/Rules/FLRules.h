// Frontline Command rules engine. Plain C++ with no Unreal types, so it can be unit-tested
// outside the editor and run unchanged on a dedicated server for multiplayer.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

namespace FL
{
enum class ENation : uint8_t { US, UK, RU, CN };
enum class EType : uint8_t { Infantry, Tank, Artillery, Fighter, Bomber, Order, Counter };
enum class EEffect : uint8_t { None, DmgTank, DmgUnit, DmgAny, AoeFront, Draw, HQ, Pin, Buff, Summon, CmAir, CmMine };
enum EKeyword : int { KW_Blitz = 1, KW_Fury = 2, KW_Guard = 4, KW_Smoke = 8, KW_Ambush = 16, KW_Shock = 32, KW_Para = 64 };

struct FCard
{
	const char* Id; ENation Nation; EType Type; const char* Name; const char* Short; const char* Art;
	int Cost, OpCost, Attack, Defense, Keywords, Armor; EEffect Effect; int Value, Copies;
	bool Has(EKeyword K) const { return (Keywords & K) != 0; }
	bool IsUnit() const { return Type <= EType::Bomber; }
	bool IsAir() const { return Type == EType::Fighter || Type == EType::Bomber; }
};

constexpr int MaxKredits = 12, HandLimit = 9, SupportSlots = 5, FrontSlots = 5, CounterSlots = 2, HQDefense = 20;
constexpr int FrontPos = -1;   // FAction::Pos value for deploying straight into the frontline
constexpr int NoTarget = 0;
inline int HQId(int Player) { return -1 - Player; }

struct FUnit
{
	int Uid = 0, Card = -1, Owner = 0, Attack = 0, Defense = 0, MaxDefense = 0, Attacks = 0, Pinned = 0;
	bool bHQ = false, bJustDeployed = false, bMoved = false, bSmoke = false;
};
struct FHandCard { int Uid = 0, Card = -1; };
struct FPlayer
{
	ENation Nation = ENation::US;
	std::vector<int> Deck, Counters;
	std::vector<FHandCard> Hand;
	std::vector<FUnit> Support;   // includes the HQ
	int Kredits = 0, KreditSlots = 0, HQ = HQDefense, Fatigue = 0;
	bool bMulliganed = false;
};
enum class EPhase : uint8_t { Mulligan, Play, Over };
struct FState
{
	int32_t Seed = 0;
	int Turn = 0, Active = 0, FrontOwner = -1, Winner = -1, NextUid = 1;
	EPhase Phase = EPhase::Mulligan;
	std::vector<FUnit> Front;
	FPlayer Players[2];
	std::vector<std::string> Log;
	bool bSim = false;   // set on AI look-ahead copies: hidden countermeasures are not revealed
};
enum class EAction : uint8_t { Mulligan, Deploy, Play, Move, Attack, EndTurn };
struct FAction
{
	EAction Type = EAction::EndTurn;
	int Player = 0, Hand = 0, Unit = 0, Target = NoTarget, Pos = 0;
	std::vector<int> Replace;   // mulligan only
};
enum class EEvent : uint8_t { Damage, Heal, Buff, Pin, Die, Counter, Deploy, Set, Order, Move, Attack, Turn };
struct FEvent { EEvent Type; int Unit = 0, Target = 0, Value = 0, Card = -1, Player = -1; };

const std::vector<FCard>& Cards();
const char* NationName(ENation N);
std::string EffectText(const FCard& C);

FState NewGame(ENation P0, ENation P1, int First, int32_t Seed);
bool Apply(FState& S, const FAction& A, std::vector<FEvent>& Events);   // false = illegal, state untouched
std::vector<FAction> Legal(const FState& S, int Player);
const FUnit* FindUnit(const FState& S, int Uid);
std::string WhyNot(const FState& S, int Player, const FHandCard& H);
double Score(const FState& S, int Player);
FAction PickAction(const FState& S, int Player, uint32_t Noise);   // computer opponent
std::vector<int> PickMulligan(const FState& S, int Player);
}
