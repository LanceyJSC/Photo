#include "FLRules.h"
#include <algorithm>
#include <cmath>

namespace FL
{
static const std::vector<FCard> GCards = {
#include "FLCards.inl"
};
const std::vector<FCard>& Cards() { return GCards; }
const char* NationName(ENation N) { static const char* Names[] = {"USA", "UK", "Russia", "China"}; return Names[(int)N]; }

namespace
{
const FCard& CardOf(const FUnit& U) { return GCards[U.Card]; }
std::string Nm(const FState& S, int P) { return NationName(S.Players[P].Nation); }
std::string Num(int N) { return std::to_string(N); }
void Log(FState& S, const std::string& M) { if (S.bSim) return; S.Log.push_back(M); if (S.Log.size() > 120) S.Log.erase(S.Log.begin()); }

double Rand(FState& S)
{
	uint32_t T = (uint32_t)S.Seed + 0x6D2B79F5u; S.Seed = (int32_t)T;
	T = (T ^ (T >> 15)) * (T | 1u);
	T ^= T + (T ^ (T >> 7)) * (T | 61u);
	return (double)(T ^ (T >> 14)) / 4294967296.0;
}
void Shuffle(FState& S, std::vector<int>& A) { for (int I = (int)A.size() - 1; I > 0; I--) std::swap(A[I], A[(int)std::floor(Rand(S) * (I + 1))]); }
void Finish(FState& S, int W) { if (S.Winner < 0) { S.Winner = W; S.Phase = EPhase::Over; } }

void Draw(FState& S, int P)
{
	FPlayer& Pl = S.Players[P];
	if (Pl.Deck.empty())
	{
		Pl.Fatigue++; Pl.HQ -= Pl.Fatigue;
		Log(S, Nm(S, P) + " is out of cards: HQ takes " + Num(Pl.Fatigue) + " damage.");
		if (Pl.HQ <= 0) Finish(S, 1 - P);
		return;
	}
	const int Id = Pl.Deck.back(); Pl.Deck.pop_back();
	if ((int)Pl.Hand.size() >= HandLimit) { Log(S, Nm(S, P) + "'s hand is full: " + GCards[Id].Name + " is discarded."); return; }
	Pl.Hand.push_back({S.NextUid++, Id});
}

struct FLoc { std::vector<FUnit>* Line = nullptr; int Index = -1; int Side = -1; /* 0/1 support, 2 front */ };
FLoc Locate(FState& S, int Uid)
{
	std::vector<FUnit>* Lines[] = {&S.Players[0].Support, &S.Players[1].Support, &S.Front};
	for (int L = 0; L < 3; L++) for (int I = 0; I < (int)Lines[L]->size(); I++) if ((*Lines[L])[I].Uid == Uid) return {Lines[L], I, L};
	return {};
}
FLoc Locate(const FState& S, int Uid) { return Locate(const_cast<FState&>(S), Uid); }
FUnit* Get(FState& S, int Uid) { const FLoc L = Locate(S, Uid); return L.Line ? &(*L.Line)[L.Index] : nullptr; }

std::vector<const FUnit*> UnitsOf(const FState& S, int P)
{
	std::vector<const FUnit*> R;
	for (const FUnit& U : S.Players[P].Support) if (!U.bHQ) R.push_back(&U);
	if (S.FrontOwner == P) for (const FUnit& U : S.Front) R.push_back(&U);
	return R;
}
bool Ready(const FState& S, const FUnit& U)
{
	return !U.bHQ && U.Owner == S.Active && S.Phase == EPhase::Play && !U.Pinned && (!U.bJustDeployed || CardOf(U).Has(KW_Blitz));
}
bool IsTargeted(EEffect E) { return E == EEffect::DmgTank || E == EEffect::DmgUnit || E == EEffect::DmgAny || E == EEffect::Pin || E == EEffect::Buff; }
bool FrontOpen(const FState& S, int P) { return S.FrontOwner != 1 - P && (int)S.Front.size() < FrontSlots; }

FUnit MakeUnit(FState& S, int Card, int P)
{
	const FCard& C = GCards[Card]; FUnit U;
	U.Uid = S.NextUid++; U.Card = Card; U.Owner = P; U.Attack = C.Attack; U.Defense = U.MaxDefense = C.Defense;
	U.bJustDeployed = true; U.bSmoke = C.Has(KW_Smoke);
	return U;
}
bool CanMove(const FState& S, const FUnit& U)
{
	if (!Ready(S, U)) return false;
	const FCard& C = CardOf(U);
	if (C.Type != EType::Infantry && C.Type != EType::Tank) return false;
	if (Locate(S, U.Uid).Side != U.Owner || U.bMoved) return false;
	if (C.Type == EType::Infantry && U.Attacks) return false;
	return FrontOpen(S, U.Owner) && S.Players[U.Owner].Kredits >= C.OpCost;
}
bool Guarded(const FState& S, const FUnit& X)
{
	const FLoc L = Locate(S, X.Uid); if (!L.Line) return false;
	for (int D = -1; D <= 1; D += 2)
	{
		const int I = L.Index + D; if (I < 0 || I >= (int)L.Line->size()) continue;
		const FUnit& N = (*L.Line)[I];
		if (!N.bHQ && N.Owner == X.Owner && CardOf(N).Has(KW_Guard)) return true;
	}
	return false;
}
std::vector<const FUnit*> AttackTargets(const FState& S, const FUnit& U)
{
	const FCard& C = CardOf(U); const int P = U.Owner, Q = 1 - P, Side = Locate(S, U.Uid).Side;
	const std::vector<FUnit>& Sup = S.Players[Q].Support;
	const bool bGround = C.Type == EType::Infantry || C.Type == EType::Tank;
	const bool bHitsSupport = !bGround || Side == 2, bHitsFront = S.FrontOwner == Q && (!bGround || Side == P);
	bool bFighterCover = false;
	for (const FUnit& X : Sup) if (!X.bHQ && CardOf(X).Type == EType::Fighter) bFighterCover = true;
	std::vector<const FUnit*> R;
	auto Consider = [&](const FUnit& X, bool bSupport)
	{
		if (!X.bHQ && X.bSmoke) return;
		if (C.Type != EType::Artillery && C.Type != EType::Bomber && Guarded(S, X)) return;
		if (C.Type == EType::Bomber && bFighterCover && bSupport && (X.bHQ || CardOf(X).Type != EType::Fighter)) return;
		R.push_back(&X);
	};
	if (bHitsSupport) for (const FUnit& X : Sup) Consider(X, true);
	if (bHitsFront) for (const FUnit& X : S.Front) Consider(X, false);
	return R;
}
bool CanAttack(const FState& S, const FUnit& U)
{
	if (!Ready(S, U)) return false;
	const FCard& C = CardOf(U);
	if (U.Attack <= 0 || U.Attacks >= (C.Has(KW_Fury) ? 2 : 1)) return false;
	if (C.Type == EType::Infantry && U.bMoved) return false;
	return S.Players[U.Owner].Kredits >= C.OpCost && !AttackTargets(S, U).empty();
}
std::vector<int> EffectTargets(const FState& S, int P, const FCard& C)
{
	std::vector<int> R; const int Q = 1 - P;
	if (C.Effect == EEffect::Buff) { for (const FUnit* U : UnitsOf(S, P)) R.push_back(U->Uid); return R; }
	if (!IsTargeted(C.Effect)) return R;
	for (const FUnit* U : UnitsOf(S, Q))
	{
		if (U->bSmoke) continue;
		if (C.Effect == EEffect::DmgTank && CardOf(*U).Type != EType::Tank) continue;
		if (C.Effect == EEffect::Pin && U->Pinned) continue;
		R.push_back(U->Uid);
	}
	if (C.Effect == EEffect::DmgAny) R.push_back(HQId(Q));
	return R;
}
std::vector<int> DeployPositions(const FState& S, int P, const FCard& C)
{
	std::vector<int> R; const int N = (int)S.Players[P].Support.size();
	if (N < SupportSlots) for (int I = 0; I <= N; I++) R.push_back(I);
	if (C.Has(KW_Para) && FrontOpen(S, P)) R.push_back(FrontPos);
	return R;
}
bool CanPlay(const FState& S, int P, const FHandCard& H)
{
	if (S.Phase != EPhase::Play || S.Active != P) return false;
	const FCard& C = GCards[H.Card]; const FPlayer& Pl = S.Players[P];
	if (Pl.Kredits < C.Cost) return false;
	if (C.IsUnit()) return !DeployPositions(S, P, C).empty();
	if (C.Type == EType::Counter) return (int)Pl.Counters.size() < CounterSlots;
	if (IsTargeted(C.Effect)) return !EffectTargets(S, P, C).empty();
	if (C.Effect == EEffect::Summon) return (int)Pl.Support.size() < SupportSlots;
	return true;
}
using FEvents = std::vector<FEvent>;
void Hit(FUnit& U, int N, bool bFromUnit, FEvents& Ev)
{
	const int D = std::max(0, N - (bFromUnit ? CardOf(U).Armor : 0)); U.Defense -= D;
	Ev.push_back({EEvent::Damage, U.Uid, 0, D});
}
void HitHQ(FState& S, int Q, int N, FEvents& Ev)
{
	S.Players[Q].HQ -= N; Ev.push_back({EEvent::Damage, HQId(Q), 0, N});
	if (S.Players[Q].HQ <= 0) { Log(S, Nm(S, Q) + " HQ destroyed."); Finish(S, 1 - Q); }
}
void Clean(FState& S, FEvents& Ev)
{
	for (std::vector<FUnit>* L : {&S.Players[0].Support, &S.Players[1].Support, &S.Front})
		for (int I = (int)L->size() - 1; I >= 0; I--)
		{
			const FUnit& U = (*L)[I]; if (U.bHQ || U.Defense > 0) continue;
			Ev.push_back({EEvent::Die, U.Uid}); Log(S, std::string(CardOf(U).Name) + " destroyed."); L->erase(L->begin() + I);
		}
	if (S.Front.empty()) S.FrontOwner = -1;
}
void TriggerCounter(FState& S, int Q, EEffect F, int Uid, FEvents& Ev)
{
	if (S.bSim) return;
	std::vector<int>& Cs = S.Players[Q].Counters;
	const auto It = std::find_if(Cs.begin(), Cs.end(), [F](int Id) { return GCards[Id].Effect == F; });
	if (It == Cs.end()) return;
	const int Id = *It; Cs.erase(It);
	FUnit* U = Get(S, Uid);
	Log(S, std::string("Countermeasure: ") + GCards[Id].Name + " hits " + CardOf(*U).Name + " for " + Num(GCards[Id].Value) + ".");
	Ev.push_back({EEvent::Counter, Uid, 0, GCards[Id].Value, Id, Q});
	Hit(*U, GCards[Id].Value, false, Ev);
}
void RunEffect(FState& S, int P, const FCard& C, int Target, FEvents& Ev)
{
	const int Q = 1 - P; FUnit* T = Target != NoTarget ? Get(S, Target) : nullptr;
	switch (C.Effect)
	{
	case EEffect::DmgTank: case EEffect::DmgUnit: case EEffect::DmgAny:
		if (T) { if (T->bHQ) HitHQ(S, Q, C.Value, Ev); else Hit(*T, C.Value, false, Ev); } break;
	case EEffect::AoeFront: if (S.FrontOwner == Q) for (FUnit& U : S.Front) Hit(U, C.Value, false, Ev); break;
	case EEffect::Draw: for (int I = 0; I < C.Value; I++) Draw(S, P); break;
	case EEffect::HQ: S.Players[P].HQ += C.Value; Ev.push_back({EEvent::Heal, HQId(P), 0, C.Value}); break;
	case EEffect::Pin: if (T) { T->Pinned = 1; Ev.push_back({EEvent::Pin, T->Uid}); Log(S, std::string(CardOf(*T).Name) + " is pinned."); } break;
	case EEffect::Buff: if (T) { T->Attack += C.Value; T->Defense += C.Value; T->MaxDefense += C.Value; Ev.push_back({EEvent::Buff, T->Uid, 0, C.Value}); } break;
	case EEffect::Summon:
	{
		const int Token = (int)GCards.size() - 1;   // the only token card is last in the table
		for (int I = 0; I < C.Value && (int)S.Players[P].Support.size() < SupportSlots; I++)
		{
			S.Players[P].Support.push_back(MakeUnit(S, Token, P)); Ev.push_back({EEvent::Deploy, S.Players[P].Support.back().Uid});
		}
		Log(S, Nm(S, P) + " calls up reserves."); break;
	}
	default: break;
	}
}
void StartTurn(FState& S)
{
	const int P = S.Active; FPlayer& Pl = S.Players[P];
	S.Turn++; Pl.KreditSlots = std::min(MaxKredits, Pl.KreditSlots + 1); Pl.Kredits = Pl.KreditSlots;
	for (std::vector<FUnit>* L : {&Pl.Support, &S.Front}) for (FUnit& U : *L)
	{
		if (U.bHQ || U.Owner != P) continue;
		U.bJustDeployed = U.bMoved = false; U.Attacks = 0; U.Pinned = U.Pinned == 1 ? 2 : 0;
	}
	Log(S, "Turn " + Num((S.Turn + 1) / 2) + ": " + Nm(S, P) + ".");
	if (S.Turn > 1) Draw(S, P);
}
}   // namespace

const FUnit* FindUnit(const FState& S, int Uid) { return Get(const_cast<FState&>(S), Uid); }

FState NewGame(ENation P0, ENation P1, int First, int32_t Seed)
{
	FState S; S.Seed = Seed; S.Active = First;
	for (int P = 0; P < 2; P++)
	{
		FPlayer& Pl = S.Players[P]; Pl.Nation = P ? P1 : P0;
		for (int I = 0; I < (int)GCards.size(); I++) if (GCards[I].Nation == Pl.Nation) Pl.Deck.insert(Pl.Deck.end(), GCards[I].Copies, I);
		Shuffle(S, Pl.Deck);
		FUnit HQ; HQ.Uid = HQId(P); HQ.Owner = P; HQ.bHQ = true; Pl.Support.push_back(HQ);
	}
	for (int P = 0; P < 2; P++) for (int I = 0; I < (P == First ? 4 : 5); I++) Draw(S, P);
	Log(S, Nm(S, First) + " goes first. " + Nm(S, 1 - First) + " starts with an extra card.");
	return S;
}

bool Apply(FState& S, const FAction& A, FEvents& Ev)
{
	Ev.clear();
	if (A.Player < 0 || A.Player > 1) return false;
	const int P = A.Player, Q = 1 - P; FPlayer& Pl = S.Players[P];
	if (A.Type == EAction::Mulligan)
	{
		if (S.Phase != EPhase::Mulligan || Pl.bMulliganed) return false;
		std::vector<FHandCard> Keep; std::vector<int> Back;
		for (const FHandCard& H : Pl.Hand)
			if (std::find(A.Replace.begin(), A.Replace.end(), H.Uid) != A.Replace.end()) Back.push_back(H.Card); else Keep.push_back(H);
		Pl.Hand = Keep; Pl.Deck.insert(Pl.Deck.end(), Back.begin(), Back.end()); Shuffle(S, Pl.Deck);
		for (size_t I = 0; I < Back.size(); I++) Draw(S, P);
		Pl.bMulliganed = true;
		if (!Back.empty()) Log(S, Nm(S, P) + " replaced " + Num((int)Back.size()) + " card" + (Back.size() > 1 ? "s" : "") + ".");
		if (S.Players[0].bMulliganed && S.Players[1].bMulliganed) { S.Phase = EPhase::Play; StartTurn(S); Ev.push_back({EEvent::Turn, 0, 0, 0, -1, S.Active}); }
		return true;
	}
	if (S.Phase != EPhase::Play || S.Active != P) return false;
	if (A.Type == EAction::EndTurn)
	{
		Log(S, Nm(S, P) + " ends the turn."); S.Active = Q; StartTurn(S); Ev.push_back({EEvent::Turn, 0, 0, 0, -1, Q}); return true;
	}
	if (A.Type == EAction::Deploy || A.Type == EAction::Play)
	{
		const auto It = std::find_if(Pl.Hand.begin(), Pl.Hand.end(), [&](const FHandCard& H) { return H.Uid == A.Hand; });
		if (It == Pl.Hand.end() || !CanPlay(S, P, *It)) return false;
		const int Id = It->Card; const FCard& C = GCards[Id];
		if (C.IsUnit() != (A.Type == EAction::Deploy)) return false;
		if (C.IsUnit()) { const std::vector<int> Ps = DeployPositions(S, P, C); if (std::find(Ps.begin(), Ps.end(), A.Pos) == Ps.end()) return false; }
		const std::vector<int> Ts = EffectTargets(S, P, C); int Target = NoTarget;
		if (!Ts.empty()) { if (std::find(Ts.begin(), Ts.end(), A.Target) == Ts.end()) return false; Target = A.Target; }
		Pl.Kredits -= C.Cost; Pl.Hand.erase(It);
		if (C.IsUnit())
		{
			const FUnit U = MakeUnit(S, Id, P); const bool bFront = A.Pos == FrontPos;
			if (bFront) { S.Front.push_back(U); S.FrontOwner = P; } else Pl.Support.insert(Pl.Support.begin() + A.Pos, U);
			Log(S, Nm(S, P) + " deploys " + C.Name + (bFront ? " straight into the frontline" : "") + ".");
			Ev.push_back({EEvent::Deploy, U.Uid, 0, 0, Id, P}); RunEffect(S, P, C, Target, Ev);
			if (bFront) TriggerCounter(S, Q, EEffect::CmMine, U.Uid, Ev);
		}
		else if (C.Type == EType::Counter) { Pl.Counters.push_back(Id); Log(S, Nm(S, P) + " sets a countermeasure."); Ev.push_back({EEvent::Set, 0, 0, 0, -1, P}); }
		else { Log(S, Nm(S, P) + " plays " + C.Name + "."); Ev.push_back({EEvent::Order, 0, Target, 0, Id, P}); RunEffect(S, P, C, Target, Ev); }
		Clean(S, Ev); return true;
	}
	const FLoc L = Locate(S, A.Unit); if (!L.Line) return false;
	FUnit& U = (*L.Line)[L.Index]; if (U.bHQ || U.Owner != P) return false;
	const FCard& C = CardOf(U);
	if (A.Type == EAction::Move)
	{
		if (!CanMove(S, U)) return false;
		Pl.Kredits -= C.OpCost; FUnit M = U; L.Line->erase(L.Line->begin() + L.Index);
		M.bMoved = true; M.bSmoke = false; S.Front.push_back(M); S.FrontOwner = P;
		Log(S, Nm(S, P) + " moves " + C.Name + " into the frontline."); Ev.push_back({EEvent::Move, M.Uid});
		TriggerCounter(S, Q, EEffect::CmMine, M.Uid, Ev); Clean(S, Ev); return true;
	}
	if (A.Type != EAction::Attack || !CanAttack(S, U)) return false;
	bool bOk = false; for (const FUnit* X : AttackTargets(S, U)) bOk |= X->Uid == A.Target;
	if (!bOk) return false;
	FUnit& T = *Get(S, A.Target);
	Pl.Kredits -= C.OpCost; U.Attacks++; U.bSmoke = false; Ev.push_back({EEvent::Attack, U.Uid, T.Uid});
	Log(S, std::string(C.Name) + " attacks " + (T.bHQ ? Nm(S, Q) + " HQ" : std::string(CardOf(T).Name)) + ".");
	if (C.IsAir()) { TriggerCounter(S, Q, EEffect::CmAir, U.Uid, Ev); if (U.Defense <= 0) { Clean(S, Ev); return true; } }
	if (T.bHQ) HitHQ(S, Q, U.Attack, Ev);
	else
	{
		const FCard& B = CardOf(T); const int TA = T.Attack, UA = U.Attack;
		const bool bReturn = C.Type != EType::Artillery && !(C.Type == EType::Bomber && B.Type != EType::Fighter) && B.Type != EType::Bomber && !C.Has(KW_Shock) && TA > 0;
		if (bReturn && B.Has(KW_Ambush)) { Log(S, std::string("Ambush! ") + B.Name + " fires first."); Hit(U, TA, true, Ev); if (U.Defense > 0) Hit(T, UA, true, Ev); }
		else { Hit(T, UA, true, Ev); if (bReturn) Hit(U, TA, true, Ev); }
	}
	Clean(S, Ev); return true;
}

std::vector<FAction> Legal(const FState& S, int P)
{
	std::vector<FAction> R; if (S.Phase != EPhase::Play || S.Active != P) return R;
	for (const FHandCard& H : S.Players[P].Hand)
	{
		if (!CanPlay(S, P, H)) continue;
		const FCard& C = GCards[H.Card]; std::vector<int> Ts = EffectTargets(S, P, C); if (Ts.empty()) Ts.push_back(NoTarget);
		FAction A; A.Player = P; A.Hand = H.Uid; A.Type = C.IsUnit() ? EAction::Deploy : EAction::Play;
		const std::vector<int> Ps = C.IsUnit() ? DeployPositions(S, P, C) : std::vector<int>{0};
		for (int Pos : Ps) for (int T : Ts) { A.Pos = Pos; A.Target = T; R.push_back(A); }
	}
	for (const std::vector<FUnit>* L : {&S.Players[P].Support, &S.Front}) for (const FUnit& U : *L)
	{
		if (U.bHQ || U.Owner != P) continue;
		FAction A; A.Player = P; A.Unit = U.Uid;
		if (CanMove(S, U)) { A.Type = EAction::Move; R.push_back(A); }
		if (CanAttack(S, U)) { A.Type = EAction::Attack; for (const FUnit* X : AttackTargets(S, U)) { A.Target = X->Uid; R.push_back(A); } }
	}
	return R;
}

std::string WhyNot(const FState& S, int P, const FHandCard& H)
{
	const FCard& C = GCards[H.Card];
	if (S.Players[P].Kredits < C.Cost) return "You need " + Num(C.Cost) + " Kredits for " + C.Name + ".";
	if (C.IsUnit() || C.Effect == EEffect::Summon) return "Your support line is full.";
	if (C.Type == EType::Counter) return "You can only have " + Num(CounterSlots) + " countermeasures set.";
	return "There is no valid target.";
}
std::string EffectText(const FCard& C)
{
	const std::string V = Num(C.Value); std::string T;
	switch (C.Effect)
	{
	case EEffect::DmgTank: T = "deal " + V + " damage to an enemy tank."; break;
	case EEffect::DmgUnit: T = "deal " + V + " damage to an enemy unit."; break;
	case EEffect::DmgAny: T = "deal " + V + " damage to an enemy unit or HQ."; break;
	case EEffect::AoeFront: T = "deal " + V + " damage to every enemy unit in the frontline."; break;
	case EEffect::Draw: T = C.Value > 1 ? "draw " + V + " cards." : "draw a card."; break;
	case EEffect::Pin: T = "pin an enemy unit. It can't move or attack on its next turn."; break;
	case EEffect::Buff: T = "give a friendly unit +" + V + " attack and +" + V + " defense."; break;
	case EEffect::Summon: return "Deploy " + V + " PLA Reservists (1 attack, 1 defense) to your support line.";
	case EEffect::HQ: return "Give your HQ +" + V + " defense.";
	case EEffect::CmAir: return "Hidden. When an enemy fighter or bomber attacks, deal " + V + " damage to it first.";
	case EEffect::CmMine: return "Hidden. When an enemy unit enters the frontline, deal " + V + " damage to it.";
	default: return "";
	}
	if (C.IsUnit()) return "Deploy: " + T;
	T[0] = (char)(T[0] - 'a' + 'A'); return T;
}

double Score(const FState& S, int P)
{
	if (S.Winner == P) return 1e4;
	if (S.Winner == 1 - P) return -1e4;
	double Sum = 0;
	for (int Side : {P, 1 - P})
	{
		const FPlayer& Pl = S.Players[Side];
		double V = 6 * std::sqrt((double)std::max(Pl.HQ, 0)) + (double)Pl.Hand.size() + (double)Pl.Counters.size() * 2;
		auto Add = [&](const FUnit& U, bool bFront)
		{
			const FCard& C = CardOf(U);
			V += (U.Pinned ? -U.Attack * .6 : 0) + 1 + U.Attack * 1.1 + U.Defense * .9 + C.Armor * 1.2 + (C.Has(KW_Guard) ? 1 : 0) + (U.bSmoke ? 1 : 0) + (C.Has(KW_Fury) ? U.Attack * .5 : 0) + (bFront ? .6 : 0);
		};
		for (const FUnit& U : Pl.Support) if (!U.bHQ) Add(U, false);
		if (S.FrontOwner == Side) { for (const FUnit& U : S.Front) Add(U, true); V += 1.5; }
		Sum += Side == P ? V : -V;
	}
	return Sum;
}
FAction PickAction(const FState& S, int P, uint32_t Noise)
{
	FAction Best; Best.Player = P; double BestScore = Score(S, P) + .3;
	FState R; R.Seed = (int32_t)Noise; FEvents Ev;
	for (const FAction& A : Legal(S, P))
	{
		FState C = S; C.bSim = true; if (!Apply(C, A, Ev)) continue;
		const double V = Score(C, P) + Rand(R) * .25; if (V > BestScore) { BestScore = V; Best = A; }
	}
	return Best;
}
std::vector<int> PickMulligan(const FState& S, int P)
{
	std::vector<int> R; for (const FHandCard& H : S.Players[P].Hand) if (GCards[H.Card].Cost >= 5) R.push_back(H.Uid); return R;
}
}
