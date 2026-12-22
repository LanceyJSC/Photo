#include "../Unreal/Source/FrontlineCommand/Rules/FLRules.h"
#include <cstdio>
#include <iostream>
#include <sstream>
using namespace FL; using std::string;
template<class V, class F> string Join(const V& A, F f) { string R; for (auto& X : A) { if (&X != &A[0]) R += ' '; R += f(X); } return R; }
static string I(int N) { return std::to_string(N); }
static string Line(const std::vector<FUnit>& L) { return Join(L, [](const FUnit& U) { return U.bHQ ? string("H") : I(U.Uid)+","+I(U.Card)+","+I(U.Owner)+","+I(U.Attack)+","+I(U.Defense)+","+I(U.MaxDefense)+","+I(U.bJustDeployed)+","+I(U.bMoved)+","+I(U.Attacks)+","+I(U.Pinned)+","+I(U.bSmoke); }); }
static string Act(const FAction& A) { return I((int)A.Type)+","+I(A.Player)+","+I(A.Hand)+","+I(A.Unit)+","+I(A.Target)+","+I(A.Pos); }
static string Dump(const FState& S)
{
	string R = I(S.Seed)+"|"+I(S.Turn)+"|"+I(S.Active)+"|"+I((int)S.Phase)+"|"+I(S.FrontOwner)+"|"+I(S.Winner)+"|"+I(S.NextUid)+"|"+Line(S.Front);
	for (auto& P : S.Players) R += "|"+I(P.Kredits)+";"+I(P.KreditSlots)+";"+I(P.HQ)+";"+I(P.Fatigue)+";"+Join(P.Deck, I)+";"+Join(P.Hand, [](const FHandCard& H) { return I(H.Uid)+":"+I(H.Card); })+";"+Join(P.Counters, I)+";"+Line(P.Support);
	char B[80]; snprintf(B, 80, "|%.6f %.6f|", Score(S, 0), Score(S, 1));
	return R + B + Join(Legal(S, S.Active), Act) + "|" + S.Log.back();
}
int main()
{
	string L; FState S; std::vector<FEvent> Ev; int Games = 0, Steps = 0, Texts = 0;
	while (std::getline(std::cin, L))
	{
		std::istringstream In(L.substr(2)); bool Ok = true;
		if (L[0] == 'T') { Ok = EffectText(Cards()[Texts++]) == L.substr(2); }
		else if (L[0] == 'G') { int A, B, F, Sd; In >> A >> B >> F >> Sd; S = NewGame((ENation)A, (ENation)B, F, Sd); Games++; }
		else if (L[0] == 'M') { FAction A; A.Type = EAction::Mulligan; In >> A.Player; int H; while (In >> H) A.Replace.push_back(H); Ok = Apply(S, A, Ev); }
		else if (L[0] == 'A') { FAction A; int T; char c; In >> T >> c >> A.Player >> c >> A.Hand >> c >> A.Unit >> c >> A.Target >> c >> A.Pos; A.Type = (EAction)T; Ok = Apply(S, A, Ev); Steps++; }
		else Ok = Dump(S) == L.substr(2);
		if (!Ok) { std::cout << "MISMATCH game " << Games << " step " << Steps << "\nJS : " << L.substr(2) << "\nC++: " << (L[0]=='T' ? EffectText(Cards()[Texts-1]) : Dump(S)) << "\n"; return 1; }
	}
	int Wins[4] = {}, Played[4] = {}, Stuck = 0;   // C++ AI against itself
	for (int G = 0; G < 240; G++)
	{
		const int A = G % 4, B = (A + 1 + G / 4 % 3) % 4; S = NewGame((ENation)A, (ENation)B, G % 2, G * 7919 + 13);
		for (int P = 0; P < 2; P++) { FAction M; M.Type = EAction::Mulligan; M.Player = P; M.Replace = PickMulligan(S, P); Apply(S, M, Ev); }
		int N = 0; while (S.Phase == EPhase::Play && N++ < 3000) if (!Apply(S, PickAction(S, S.Active, G * 31 + N), Ev)) { std::cout << "AI made an illegal move\n"; return 1; }
		Played[A]++; Played[B]++; if (S.Winner >= 0) Wins[S.Winner ? B : A]++; else Stuck++;
	}
	std::cout << "OK: " << Texts << " card texts, " << Games << " games, " << Steps << " actions match. AI games unfinished: " << Stuck << ". Win rates:";
	for (int N = 0; N < 4; N++) std::cout << " " << NationName((ENation)N) << " " << Wins[N] * 100 / Played[N] << "%";
	std::cout << "\n";
}
