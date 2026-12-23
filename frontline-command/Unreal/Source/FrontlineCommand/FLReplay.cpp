#include "FLReplay.h"
#include <algorithm>
#include <cmath>

namespace
{
constexpr double M = 100, G = 981;
constexpr double Lanes = 140 * M, HQx = 880 * M;
const double Rows[] = {60 * M, 175 * M, 270 * M, 540 * M, 880 * M};   // front line, infantry, armour, artillery, headquarters; also in Blender/theatre.py
FQuat Turned(double X, double Y, double Z, double Degrees) { return FQuat(FVector(X, Y, Z), FMath::DegreesToRadians(Degrees)); }
double Flat(const FVector& A, const FVector& B) { return std::hypot(A.X - B.X, A.Y - B.Y); }
double Wrap(double A) { while (A > 180) A -= 360; while (A < -180) A += 360; return A; }
double YawOf(const FVector& D) { return FMath::RadiansToDegrees(std::atan2(D.Y, D.X)); }
FVector Way(double Yaw) { const double A = FMath::DegreesToRadians(Yaw); return FVector(std::cos(A), std::sin(A), 0); }
double Ease(double T) { T = std::clamp(T, 0., 1.); return T * T * (3 - 2 * T); }
FString NameOf(int32 Card) { return Card >= 0 ? FString(UTF8_TO_TCHAR(FL::Cards()[Card].Name)) : FString(TEXT("Headquarters")); }
const TCHAR* const Launchers[] = {TEXT("JavelinRnd"), TEXT("NlawRnd"), TEXT("KornetRnd"), TEXT("HJ12Rnd")};
bool IsWheeled(const FString& N) { return N == TEXT("Himars") || N == TEXT("PHL16") || N == TEXT("Truck") || N == TEXT("Patriot") || N == TEXT("SkySabre") || N == TEXT("S400") || N == TEXT("HQ9"); }
}

// ---------- who is there ----------
int32 FFLReplay::GroupOf(int32 Uid) const { for (size_t I = 0; I < Groups.size(); I++) if (Groups[I].Uid == Uid) return (int32)I; return -1; }
int32 FFLReplay::Alive(int32 I) const { if (I < 0) return 0; int32 N = 0; const FFLGroup& A = Groups[I]; for (int32 K : A.Members) N += A.bFoot ? !Men[K].bDead : !Movers[K].bDead; return N; }
FVector FFLReplay::Middle(const FFLMover& U) const { return U.At + U.Pose.Rot * FVector(0, 0, U.Drive == EFLDrive::Ground || U.Drive == EFLDrive::Fixed ? 130 : U.Drive == EFLDrive::Heli ? 180 : 60); }
FVector FFLReplay::AimAt(int32 U, int32 I, const FVector& Else) const { return U >= 0 ? Middle(Movers[U]) : I >= 0 ? Men[I].At + FVector(0, 0, Men[I].bDead ? 20 : 95) : Else; }
FVector FFLReplay::Centre(int32 I) const
{
	if (I < 0) return FVector::ZeroVector; const FFLGroup& A = Groups[I]; if (A.bHQ) return Land->Spot(A.Post.X, A.Post.Y, 200); FVector S = FVector::ZeroVector; int32 N = 0;
	for (int32 Pass = 0; Pass < 2 && !N; Pass++) for (int32 K : A.Members) if (A.bFoot ? (Men[K].bShow && (Pass || !Men[K].bDead)) : (!Movers[K].bOut && (Pass || !Movers[K].bDead))) { S += A.bFoot ? Men[K].At : Movers[K].At; N++; }
	return N ? S / (double)N : Land->Spot(A.Post.X, A.Post.Y);
}
FVector FFLReplay::RowSpot(int32 Owner, int32 Row, int32 Slot, bool bFoot) const { const double S = -Forward(Owner); return FVector(S * (Rows[Row] + (Row == 0 && !bFoot ? 26 * M : 0)), (Slot - 2) * Lanes, 0); }
int32 FFLReplay::AddMover(const FFLFighter& K, int32 Owner, int32 Group, const FVector& P, const FVector& D)
{
	FFLMover U; U.K = K; U.Model = K.Model; U.Rig = &FFLRigData::For(U.Model); U.Owner = Owner; U.Group = Group; U.At = P; U.D = D; U.Goal = P; U.GoalD = D; U.Pose.Scale = 1; U.bWheels = IsWheeled(U.Model);
	U.Drive = K.Move == EFLMove::Pass ? EFLDrive::Jet : K.Move == EFLMove::Hover ? EFLDrive::Heli : EFLDrive::Ground; U.Top = U.bWheels ? 1900 : 1650;
	if (U.Model == TEXT("PHL16") || U.Model == TEXT("HQ9")) { U.HalfL = 570; } else if (U.Model == TEXT("S400")) U.HalfL = 710; else if (U.bWheels) { U.HalfL = 420; U.HalfW = 165; } else U.HalfL = 425;
	if (U.Drive != EFLDrive::Ground) { U.bOut = true; U.Top = U.Drive == EFLDrive::Heli ? 6200 : 23000 * std::clamp((double)K.Speed, .25, 1.); }
	Movers.push_back(U); return (int32)Movers.size() - 1;
}
int32 FFLReplay::AddMan(int32 Owner, int32 Group, const FVector& P) { FFLSoldier S; S.Owner = Owner; S.Group = Group; S.Nation = Nations[Owner]; S.Seed = Rnd.RandRange(1, 1 << 20); S.At = S.Post = P; S.D = S.PostD = FVector(Forward(Owner), 0, 0); Men.push_back(S); return (int32)Men.size() - 1; }
int32 FFLReplay::MakeGroup(const FL::FUnit& U, int32 Player)
{
	FFLGroup A; A.Uid = U.Uid; A.Owner = Player; A.Card = U.Card; A.Max = std::max(1, U.MaxDefense); A.Def = U.Defense; A.bHQ = U.bHQ; A.Name = NameOf(U.Card); const int32 Id = (int32)Groups.size();
	if (A.bHQ) { A.Max = A.Def = FL::HQDefense; A.Row = 4; A.Slot = 2; A.Post = Land->Spot(-Forward(Player) * HQx, Player ? 20 * M : -20 * M); A.bReady = true; Groups.push_back(A); return Id; }
	const FL::FCard& C = FL::Cards()[U.Card]; const FFLFighter K = FighterFor(C); A.bFoot = K.Move == EFLMove::Foot; A.bAir = K.Move == EFLMove::Pass || K.Move == EFLMove::Hover;
	A.Full = A.bFoot ? 10 : A.bAir ? (C.Type == FL::EType::Fighter || K.Move == EFLMove::Hover ? 2 : 1) : C.Type == FL::EType::Artillery ? (K.Round == EFLRound::Missile ? 2 : 3) : 3; A.Row = A.bAir ? 3 : A.bFoot ? 1 : C.Type == FL::EType::Artillery ? 3 : 2;
	Groups.push_back(A); return Id;
}
void FFLReplay::Begin(IFLStage* InStage, const FFLLand* InLand, const std::vector<FFLMoment>& InStory, int32 Seed, const std::vector<FWay>* InBook)
{
	std::vector<FWay> Known; if (InBook) Known = *InBook; *this = FFLReplay(); Book.swap(Known); bKnown = InBook != nullptr; Stage = InStage; Land = InLand; Story = InStory; Rnd = FRandomStream(Seed); if (Story.empty()) { Ended = 100; return; }
	for (int32 P = 0; P < 2; P++) Nations[P] = (int32)Story[0].Before.Players[P].Nation;
	static const TCHAR* Code[] = {TEXT("us"), TEXT("uk"), TEXT("ru"), TEXT("cn")};
	for (int32 P = 0; P < 2; P++)
	{
		FL::FUnit H; H.Uid = FL::HQId(P); H.bHQ = true; const int32 A = MakeGroup(H, P); const double S = -Forward(P); const FVector C = Groups[A].Post, F(Forward(P), 0, 0);
		FFLFighter Tent = FLKinds::Riflemen(TEXT("")); Tent.Move = EFLMove::Ground; const FString Model = FString(TEXT("HQ_")) + Code[Nations[P]]; const int32 B = AddMover(Tent, P, A, C, FVector(Forward(P), .55, 0).GetSafeNormal()); FFLMover& T = Movers[B]; T.Model = Model; T.Rig = &FFLRigData::For(Model); T.Drive = EFLDrive::Fixed; T.HalfL = 460; T.HalfW = 380; T.Pose.Scale = 4; Groups[A].Members.push_back(B); Groups[A].Full = 1;
		FFLFighter Lorry = FLKinds::Rockets(TEXT("Truck"), TEXT(""), 0, 0); for (int32 I = 0; I < 3; I++) AddMover(Lorry, P, -1, Land->Spot(C.X + S * (14 + I * 1.5) * M, C.Y + (I * 7.5 - 26) * M), Way(P ? 200 + I * 4 : 20 + I * 4));
		const FFLFighter Sam = BatteryOf(Code[Nations[P]]); Battery[P] = AddMover(Sam, P, -1, Land->Spot(C.X + S * 4 * M, C.Y + 36 * M), F); Movers[Battery[P]].Drive = EFLDrive::Fixed; AddMover(Sam, P, -1, Land->Spot(C.X + S * 12 * M, C.Y + 56 * M), F); Movers.back().Drive = EFLDrive::Fixed;
		for (int32 I = 0; I < 6; I++) { const double A0 = I * 1.047 + .4; const int32 N = AddMan(P, -1, Land->Spot(C.X + std::cos(A0) * 13 * M, C.Y + std::sin(A0) * 15 * M)); Men[N].bShow = true; Men[N].D = Men[N].PostD = Way(FMath::RadiansToDegrees(A0)); }
	}
	for (int32 P = 0; P < 2; P++) for (const FL::FUnit& U : Story[0].Before.Players[P].Support) if (!U.bHQ) { const int32 A = MakeGroup(U, P); Arrive(A, false); }
}

// ---------- room for everybody ----------
void FFLReplay::Hull(const FFLMover& U, const FVector& P, const FVector& D, FFLLand::FDisc Out[3]) { for (int32 I = 0; I < 3; I++) { const double A = (I - 1) * (U.HalfL - U.HalfW * .8); Out[I] = {P.X + D.X * A, P.Y + D.Y * A, U.HalfW}; } }
void FFLReplay::Discs(std::vector<FFLLand::FDisc>& Out, int32 NotMover, int32 NotMan, bool bGoals) const
{
	Out.clear(); FFLLand::FDisc H[3];
	for (size_t I = 0; I < Movers.size(); I++)
	{
		const FFLMover& U = Movers[I]; if ((int32)I == NotMover || U.bOut || (U.Drive != EFLDrive::Ground && U.Drive != EFLDrive::Fixed && !U.bDown)) continue;
		if (!U.bGoing || bGoals) { Hull(U, U.At, U.D, H); for (const FFLLand::FDisc& O : H) Out.push_back(O); }
		if (U.bGoing && bGoals) { Hull(U, U.Goal, U.GoalD, H); for (const FFLLand::FDisc& O : H) Out.push_back(O); }
	}
	for (size_t I = 0; I < Men.size(); I++) { const FFLSoldier& S = Men[I]; if ((int32)I == NotMan) continue; if (S.bShow && (!S.bGoing || S.bDead)) Out.push_back({S.At.X, S.At.Y, S.bDead ? 75. : 40.}); if (bGoals && !S.bDead && (S.bGoing || !S.bShow)) Out.push_back({S.Post.X, S.Post.Y, 40}); }
}
/** How far a vehicle standing at P would be inside something (0: it is not). Push: the way out from everything within Soft. */
double FFLReplay::Press(int32 Self, const FVector& P, const FVector& D, double Soft, FVector* Push) const
{
	FFLLand::FDisc A[3], B[3]; Hull(Movers[Self], P, D, A); FVector Go = FVector::ZeroVector; double Deep = 0;
	for (const FFLLand::FDisc& O : A) { const double R = O.R + 10 + Soft; Deep = std::max(Deep, O.R + 10 - Land->Away(O.X, O.Y, R, Go)); }
	const double Reach = Movers[Self].HalfL + 60 + Soft; auto Meet = [&](const FFLLand::FDisc& O, double X, double Y, double R) { const double Dx = O.X - X, Dy = O.Y - Y, L = std::hypot(Dx, Dy), In = O.R + R - L; if (In + Soft <= 0) return; Deep = std::max(Deep, In); if (L > 1) Go += FVector(Dx / L, Dy / L, 0) * (In + Soft); };
	for (size_t I = 0; I < Movers.size(); I++) { const FFLMover& U = Movers[I]; if ((int32)I == Self || U.bOut || (U.Drive != EFLDrive::Ground && U.Drive != EFLDrive::Fixed && !U.bDown) || Flat(U.At, P) > Reach + U.HalfL) continue; Hull(U, U.At, U.D, B); for (const FFLLand::FDisc& O : A) for (const FFLLand::FDisc& Q : B) Meet(O, Q.X, Q.Y, Q.R + 15); }
	for (const FFLSoldier& S : Men) if (S.bShow && S.Do != EFLDo::Chute && Flat(S.At, P) < Reach + 100) for (const FFLLand::FDisc& O : A) Meet(O, S.At.X, S.At.Y, S.bDead ? 65 : 35);
	if (Push) *Push = Go; return Deep;
}
/** Only a move that takes it further into something is stopped: whoever is already touching can always get away. */
bool FFLReplay::Blocked(int32 Self, const FVector& P, const FVector& D) const { const double In = Press(Self, P, D); return In > 0 && In > Press(Self, Movers[Self].At, Movers[Self].D) - .001; }
bool FFLReplay::ManBlocked(int32 Self, const FVector& P) const
{
	const FVector Was = Men[Self].At; if (!Land->Clear(P.X, P.Y, 38)) { FVector N = FVector::ZeroVector; if (Land->Away(P.X, P.Y, 38, N) <= Land->Away(Was.X, Was.Y, 38, N) + .001) return true; } FFLLand::FDisc B[3];
	for (const FFLMover& U : Movers) { if (U.bOut || (U.Drive != EFLDrive::Ground && U.Drive != EFLDrive::Fixed && !U.bDown) || Flat(U.At, P) > U.HalfL + 200) continue; Hull(U, U.At, U.D, B); for (const FFLLand::FDisc& Q : B) { const double L = std::hypot(P.X - Q.X, P.Y - Q.Y); if (L < Q.R + 45 && L < std::hypot(Was.X - Q.X, Was.Y - Q.Y) + .001) return true; } }
	for (size_t I = 0; I < Men.size(); I++) { const FFLSoldier& S = Men[I]; if ((int32)I == Self || !S.bShow || S.Do == EFLDo::Chute) continue; const double D = Flat(S.At, P), R = S.bDead ? 85 : 75; if (D < R && D < Flat(S.At, Was)) return true; }
	return false;
}
double FFLReplay::Clash(FString* Who) const
{
	double Worst = 0; FFLLand::FDisc A[3], B[3]; auto Say = [&](double D, const FString& X, const FString& Y) { if (D > Worst) { Worst = D; if (Who) *Who = X + TEXT(" in ") + Y; } };
	for (size_t I = 0; I < Movers.size(); I++)
	{
		const FFLMover& U = Movers[I]; if (U.bOut || (U.Drive != EFLDrive::Ground && U.Drive != EFLDrive::Fixed)) continue; Hull(U, U.At, U.D, A); if (U.Drive == EFLDrive::Ground) for (const FFLLand::FDisc& O : A) for (double R = O.R; R > 0; R -= 20) { if (Land->Clear(O.X, O.Y, R)) break; Say(O.R - R + 10, U.Model, TEXT("scenery")); }
		for (size_t J = I + 1; J < Movers.size(); J++) { const FFLMover& V = Movers[J]; if (V.bOut || (V.Drive != EFLDrive::Ground && V.Drive != EFLDrive::Fixed && !V.bDown) || Flat(U.At, V.At) > 1600) continue; Hull(V, V.At, V.D, B); for (const FFLLand::FDisc& O : A) for (const FFLLand::FDisc& Q : B) Say(O.R + Q.R - std::hypot(O.X - Q.X, O.Y - Q.Y), U.Model, V.Model); }
		for (const FFLSoldier& S : Men) if (S.bShow && S.Do != EFLDo::Chute) for (const FFLLand::FDisc& O : A) Say(O.R + 25 - std::hypot(O.X - S.At.X, O.Y - S.At.Y), S.bDead ? TEXT("fallen soldier") : TEXT("soldier"), U.Model);
	}
	for (size_t I = 0; I < Men.size(); I++) for (size_t J = I + 1; J < Men.size(); J++) if (Men[I].bShow && Men[J].bShow && !Men[I].bDead && !Men[J].bDead && Men[I].Do != EFLDo::Chute && Men[J].Do != EFLDo::Chute) Say(48 - Flat(Men[I].At, Men[J].At), TEXT("soldier"), TEXT("soldier"));
	return Worst;
}
bool FFLReplay::Agrees(FString* Why) const
{
	if (!NextBeat) return true; const FL::FState& S = Story[NextBeat - 1].After; auto Bad = [&](const FString& T) { if (Why) *Why = T; return false; };
	std::vector<int32> On; for (const std::vector<FL::FUnit>* L : {&S.Players[0].Support, &S.Players[1].Support, &S.Front}) for (const FL::FUnit& U : *L)
	{
		if (U.bHQ) continue; const int32 A = GroupOf(U.Uid); if (A < 0) return Bad(NameOf(U.Card) + TEXT(" is missing")); On.push_back(U.Uid); if (Alive(A) < 1) return Bad(NameOf(U.Card) + TEXT(" should be alive")); if (Groups[A].Def != U.Defense) return Bad(NameOf(U.Card) + TEXT(" has the wrong strength")); if ((Groups[A].Row == 0) != (L == &S.Front)) return Bad(NameOf(U.Card) + TEXT(" is on the wrong line"));
	}
	for (size_t I = 0; I < Groups.size(); I++) if (!Groups[I].bHQ && Alive((int32)I) && std::find(On.begin(), On.end(), Groups[I].Uid) == On.end()) return Bad(Groups[I].Name + TEXT(" should be destroyed"));
	for (int32 P = 0; P < 2; P++) if (HQLeft[P] != S.Players[P].HQ) return Bad(TEXT("a headquarters has the wrong strength"));
	return true;
}

std::string FFLReplay::State() const
{
	std::string R; static const char* Kinds[] = {"arrive", "advance", "strike", "heal", "buff", "convoy", "pause"}; char T[300]; auto Tell = [&](int32 A) { if (A < 0) return std::string("nobody"); const FFLGroup& X = Groups[A]; std::string S = X.bHQ ? "HQ" : FL::Cards()[X.Card].Id; for (int32 I : X.Members) { const FVector P = X.bFoot ? Men[I].At : Movers[I].At, Q = X.bFoot ? Men[I].Post : Movers[I].Goal; const bool bD = X.bFoot ? Men[I].bDead : Movers[I].bDead, bG = X.bFoot ? Men[I].bGoing : Movers[I].bGoing, bO = X.bFoot ? !Men[I].bShow : Movers[I].bOut; snprintf(T, 300, " (%.0f %.0f>%.0f %.0f%s%s%s)", P.X / 100, P.Y / 100, Q.X / 100, Q.Y / 100, bD ? " dead" : "", bG ? " going" : "", bO ? " out" : ""); S += T; } return S; };
	for (const FBeat& B : Beats) if (B.Now < B.Steps.size()) { const FStep& S = B.Steps[B.Now]; snprintf(T, 300, "\n  move %d step %d of %d %s for %.0f s: ", B.Moment, (int)B.Now, (int)B.Steps.size(), Kinds[(int)S.Kind], B.T); R += std::string(T); R += Tell(S.Group); if (S.Kind == EStep::Strike && B.T > 0) for (int32 I = S.Value; I < S.Value + (int32)S.Len; I++) { const FStrike& K = Strikes[I]; snprintf(T, 300, " [on %d done %d wait %.0f flying %d plan %d damage %d from ", K.bOn, K.bDone, K.Wait, K.Flying, (int)K.Plan.size(), K.Damage); R += std::string(T); R += Tell(K.From) + " to " + Tell(K.To) + "]"; } }
	return R;
}

// ---------- getting there ----------
bool FFLReplay::Find(const FVector& A, const FVector& B, double R, const std::vector<FFLLand::FDisc>& O, std::vector<FVector>& Out)
{
	if (bKnown && Page < Book.size()) { const FWay& W = Book[Page++]; Out = W.Way; return W.bFound; }
	FWay W; W.bFound = Land->Path(A, B, R, O, W.Way); Out = W.Way; if (!bKnown) Book.push_back(W); return W.bFound;
}
void FFLReplay::Cue(ECue Kind, int32 Strike, int32 Mover, int32 Man, const FVector& At, const FVector& Mark, float Size) { FCue C{Kind, Clock, Strike, -1, -1, Mover, Man, At, Mark, Size}; if (Strike >= 0) { C.From = Strikes[Strike].From; C.To = Strikes[Strike].To; } Cues.push_back(C); }
void FFLReplay::SendMover(int32 I, const FVector& To, const FVector& Face)
{
	FFLMover& U = Movers[I]; std::vector<FFLLand::FDisc> O; Discs(O, I, -1, true); const FVector P = Land->Free(To, U.HalfL + 60, O); U.Goal = Land->Spot(P.X, P.Y); U.GoalD = Face; U.bGoing = U.bPlan = true; U.Tries = 0; U.Stuck = U.Idle = U.Back = 0; U.Best = 1e9; U.Way.clear(); U.Next = 0;
}
void FFLReplay::SendMan(int32 I, const FVector& To, const FVector& Face)
{
	FFLSoldier& S = Men[I]; S.bGoing = false; S.Post = S.At; std::vector<FFLLand::FDisc> O; Discs(O, -1, I, true); const FVector P = Land->Free(To, 45, O); S.Post = Land->Spot(P.X, P.Y); S.PostD = Face; S.bGoing = S.bPlan = true; S.Stuck = 0; S.Tries = 0; S.Best = 1e9; S.Way.clear(); S.Next = 0;
}
/** Where the men of a squad take up position: behind the sandbags, in three teams. */
void FFLReplay::PostMen(int32 A, bool bWalk)
{
	const FFLGroup& X = Groups[A]; const double S = Forward(X.Owner); int32 N = 0;
	for (int32 I : X.Members) { if (Men[I].bDead) continue; const int32 Team = N % 3 - 1, Row = N / 3; N++; const FVector P(X.Post.X + S * (11 - (Row == 3 ? 3 : 0)) * M, X.Post.Y + (Team * 17 + (Row - 1) * 2.1 * (Row < 3)) * M, 0); if (bWalk) SendMan(I, P, FVector(S, 0, 0)); else { std::vector<FFLLand::FDisc> O; Discs(O, -1, I, true); const FVector Q = Land->Free(P, 45, O); Men[I].Post = Land->Spot(Q.X, Q.Y); Men[I].PostD = FVector(S, 0, 0); } }
}
void FFLReplay::Arrive(int32 A, bool bPara)
{
	FFLGroup& X = Groups[A]; const double F = Forward(X.Owner); if (bPara) X.Row = 0; { Cue(ECue::Arrive, -1, -1, -1, FVector::ZeroVector, FVector::ZeroVector, bPara ? 2 : 1); Cues.back().From = A; } const bool bEarly = Turn < 3;
	int32 Order[] = {2, 1, 3, 0, 4}, Used[5] = {0}; for (const FFLGroup& O : Groups) if (&O != &X && O.Row == X.Row && O.Owner == X.Owner && O.bFoot == X.bFoot && !O.bHQ && O.Uid != X.Uid && Alive((int32)(&O - &Groups[0]))) Used[O.Slot]++;
	X.Slot = Order[0]; for (int32 K : Order) if (Used[K] < Used[X.Slot]) X.Slot = K;
	const FVector P = RowSpot(X.Owner, X.Row, X.Slot, X.bFoot); X.Post = Land->Spot(P.X, P.Y); X.bReady = true; const FFLFighter K = FighterFor(FL::Cards()[X.Card]);
	if (X.bAir) { for (int32 I = 0; I < X.Full; I++) { const int32 U = AddMover(K, X.Owner, A, FVector::ZeroVector, FVector(F, 0, 0)); Groups[A].Members.push_back(U); } if (!K.Weapon[0] || K.Launch != EFLLaunch::Dive) Sortie(A, Land->Spot(-F * 200 * M, X.Post.Y, 0), true); return; }
	const double Back = bEarly ? X.Row == 3 ? 700 * M : 470 * M : 930 * M;
	if (!X.bFoot)
	{
		for (int32 I = 0; I < X.Full; I++)
		{
			const double Side = (I - (X.Full - 1) * .5) * (X.Row == 3 ? 26 : 22) * M; const int32 U = AddMover(K, X.Owner, A, FVector::ZeroVector, FVector(F, 0, 0)); std::vector<FFLLand::FDisc> O; Discs(O, U, -1, true); const FVector S = Land->Free(FVector(-F * (Back + I * 15 * M), P.Y * .8 + Side * .9 + 45 * M, 0), Movers[U].HalfL + 60, O); Movers[U].At = Movers[U].Goal = Land->Spot(S.X, S.Y);
			Groups[A].Members.push_back(U); SendMover(U, FVector(P.X - F * (I % 2) * 9 * M, P.Y + Side, 0), FVector(F, 0, 0)); Movers[U].Speed = 900;
		}
		return;
	}
	for (int32 I = 0; I < X.Full; I++) { const int32 N = AddMan(X.Owner, A, FVector(P.X, P.Y, 0)); if (I == 0 && K.Round == EFLRound::Missile) Men[N].bLauncher = true; Groups[A].Members.push_back(N); }
	if (bPara)
	{
		const std::vector<int32> Who = Groups[A].Members; for (int32 I : Who) { FFLSoldier& S = Men[I]; std::vector<FFLLand::FDisc> O; Discs(O, -1, I, true); const FVector Q = Land->Free(FVector(P.X + Rnd.FRandRange(-24, 24) * M, P.Y + Rnd.FRandRange(-34, 34) * M, 0), 130, O); S.At = S.Post = FVector(Q.X, Q.Y, Land->Ground(Q.X, Q.Y) + (95 + 5.5 * (I - Who[0])) * M); S.bShow = true; S.Do = EFLDo::Chute; S.Since = 0; S.bGoing = true; }
		return;
	}
	PostMen(A, false);   // the places are chosen; a lorry brings the men to within a short run of them
	FFLFighter Lorry = FLKinds::Rockets(TEXT("Truck"), TEXT(""), 0, 0); const int32 U = AddMover(Lorry, X.Owner, -1, FVector::ZeroVector, FVector(F, 0, 0)); std::vector<FFLLand::FDisc> O; Discs(O, U, -1, true); const FVector S = Land->Free(FVector(-F * Back, P.Y * .8 - 45 * M, 0), 480, O); Movers[U].At = Movers[U].Born = Movers[U].Goal = Land->Spot(S.X, S.Y); Movers[U].Load = Groups[A].Members; SendMover(U, FVector(P.X - F * 26 * M, P.Y, 0), FVector(F, 0, 0)); Movers[U].Speed = 900;
}
void FFLReplay::Advance(int32 A)
{
	FFLGroup& X = Groups[A]; const double F = Forward(X.Owner); const int32 Was = X.Slot; X.Row = 0; bool Used[5] = {false}; for (const FFLGroup& O : Groups) if (&O != &X && O.Row == 0 && O.Owner == X.Owner && !O.bHQ && Alive((int32)(&O - &Groups[0]))) Used[O.Slot] = true;
	int32 Best = Was, Far = 99; for (int32 I = 0; I < 5; I++) if (!Used[I] && std::abs(I - Was) < Far) { Far = std::abs(I - Was); Best = I; } X.Slot = Best;
	const FVector P = RowSpot(X.Owner, 0, X.Slot, X.bFoot); X.Post = Land->Spot(P.X, P.Y); Cue(ECue::Advance, -1, -1, -1, Centre(A), X.Post); Cues.back().From = A; if (X.bFoot) { PostMen(A, true); return; }
	int32 N = 0; const std::vector<int32> Who = X.Members; for (int32 I : Who) if (!Movers[I].bDead) { SendMover(I, FVector(P.X - F * (N % 2) * 8 * M, P.Y + (N - 1) * 21 * M, 0), FVector(F, 0, 0)); N++; }
}
bool FFLReplay::Settled(int32 A) const
{
	if (A < 0) return true; const FFLGroup& X = Groups[A]; if (X.bHQ) return true;
	int32 Behind = 0, All = 0;   // nearly there is good enough: whoever is still on the move fights on the move
	for (int32 I : X.Members) if (X.bFoot ? !Men[I].bDead : !Movers[I].bDead) { All++; if (X.bFoot) { if (!Men[I].bShow || Men[I].Do == EFLDo::Chute) return false; Behind += Men[I].bGoing && Flat(Men[I].At, Men[I].Post) > 22 * M; } else if (Movers[I].Drive == EFLDrive::Ground) Behind += Movers[I].bGoing && Flat(Movers[I].At, Movers[I].Goal) > 45 * M; }
	return Behind * 3 <= All;
}
/** Aircraft come in from behind their own lines. bShowOff: only to be seen; otherwise they are after Mark. */
void FFLReplay::Sortie(int32 A, const FVector& Mark, bool bShowOff)
{
	FFLGroup& X = Groups[A]; const double F = Forward(X.Owner); int32 N = 0; const double Swing = Rnd.FRandRange(-.35f, .35f);
	for (int32 I : X.Members)
	{
		FFLMover& U = Movers[I]; if (U.bDead) continue; const bool bHeli = U.Drive == EFLDrive::Heli, bDrone = U.K.Speed < .5f; const double High = bHeli ? 45 * M : bDrone ? (U.K.Launch == EFLLaunch::Dive ? 160 : 330) * M : U.K.Round == EFLRound::Bomb ? 300 * M : 230 * M, Off = bHeli ? 1150 * M : bDrone ? 1300 * M : 3300 * M;
		if (U.bOut || (U.bLeave && Flat(U.At, Mark) > 1200 * M))
		{
			const FVector To = FVector(F, Swing, 0).GetSafeNormal(), Side(-To.Y, To.X, 0); FVector P = Mark - To * Off + Side * (N * (bHeli ? 45 : 38) * M) - To * (N * (bHeli ? 25 : 55) * M); P.Z = std::max(Land->Ground(P.X, P.Y), Land->Ground(Mark.X, Mark.Y)) + High; U.At = P; U.D = To; U.Vel = To * U.Top; U.Up = FVector::UpVector; U.bOut = false; U.Pose.bShow = true; U.Pose.Gone = 0;
		}
		U.bLeave = false; U.Fired = 0; const FVector To = (FVector(U.At.X, U.At.Y, 0) - FVector(Mark.X, Mark.Y, 0)).GetSafeNormal();
		if (bHeli) { const FVector Q = bShowOff ? Mark + FVector(0, N * 55 * M, 0) : Mark + To * 430 * M + FVector(-To.Y, To.X, 0) * (N * 55 - 27) * M; U.Goal = FVector(Q.X, Q.Y, Land->Ground(Q.X, Q.Y) + 34 * M + N * 5 * M); U.Side = Mark; }
		else U.Goal = FVector(Mark.X, Mark.Y, Land->Ground(Mark.X, Mark.Y) + (bShowOff ? 150 * M : High * .62));
		if (bShowOff && !bHeli) U.Fired = 1;   // flies over and on
		N++;
	}
	if (Stage && N) Stage->Sound(FString(Movers[X.Members[0]].K.Engine), .55f, 1.f);
}
void FFLReplay::Home(int32 A)
{
	if (A < 0 || !Groups[A].bAir) return; const double F = Forward(Groups[A].Owner);
	for (int32 I : Groups[A].Members) { FFLMover& U = Movers[I]; if (U.bDead || U.bOut) continue; U.bLeave = true; const double Y = U.At.Y + (U.At.Y > 0 ? 1 : -1) * 900 * M; U.Goal = FVector(-F * 3600 * M, U.Drive == EFLDrive::Heli ? U.At.Y : Y, Land->Ground(U.At.X, U.At.Y) + (U.Drive == EFLDrive::Heli ? 60 : 650) * M); U.Side = U.Goal; }
}

// ---------- the story ----------
/** Turns one move of the match into something that happens on the field. */
bool FFLReplay::Open(FBeat& B)
{
	using FL::EEvent; using FL::EEffect; const FFLMoment& W = Story[B.Moment]; const FL::FState &S0 = W.Before, &S1 = W.After; const std::vector<FL::FEvent>& Ev = W.Events; const int32 P = W.Action.Player;
	auto Use = [&](int32 A) { if (A >= 0 && std::find(B.Uses.begin(), B.Uses.end(), A) == B.Uses.end()) B.Uses.push_back(A); }; auto Add = [&](EStep K, int32 A) -> FStep& { FStep S; S.Kind = K; S.Group = A; B.Steps.push_back(S); return B.Steps.back(); };
	auto NewStrike = [&](int32 From, int32 To, int32 Damage) { FStrike S; S.From = From; S.To = To; S.Damage = Damage; S.Owner = From >= 0 ? Groups[From].Owner : P; Use(From); Use(To); B.bFight = true; return S; };
	int32 Source = -1; const FL::FCard* Card = nullptr; int32 CardId = -1; bool bAttack = false; int32 Target = -1;
	for (size_t I = 0; I < Ev.size(); I++)
	{
		const FL::FEvent& E = Ev[I];
		switch (E.Type)
		{
		case EEvent::Deploy:
		{
			if (const int32 A = GroupOf(E.Unit); A >= 0) { if (Groups[A].bOpened) break; Groups[A].bOpened = true; Use(A); Add(EStep::Arrive, A).Value = 2; if (E.Card >= 0) { Source = A; Card = &FL::Cards()[E.Card]; CardId = E.Card; } break; }   // already on its way
			const FL::FUnit* U = FL::FindUnit(S1, E.Unit); FL::FUnit Gone; if (!U) { Gone.Uid = E.Unit; Gone.Card = E.Card; Gone.Defense = Gone.MaxDefense = FL::Cards()[E.Card].Defense; U = &Gone; }
			FL::FUnit Fresh = *U; Fresh.Defense = Fresh.MaxDefense = FL::Cards()[U->Card].Defense; const int32 A = MakeGroup(Fresh, U == &Gone ? P : U->Owner); Groups[A].bOpened = true; Use(A); Add(EStep::Arrive, A).Value = W.Action.Type == FL::EAction::Deploy && W.Action.Pos == FL::FrontPos; if (E.Card >= 0) { Source = A; Card = &FL::Cards()[E.Card]; CardId = E.Card; } break;
		}
		case EEvent::Order: Card = &FL::Cards()[E.Card]; CardId = E.Card; Source = -1; if (Card->Effect == EEffect::Draw || Card->Effect == EEffect::HQ) Add(EStep::Convoy, -1); if (Card->Effect == EEffect::Summon) {} break;
		case EEvent::Move: { const int32 A = GroupOf(E.Unit); Use(A); Add(EStep::Advance, A); break; }
		case EEvent::Attack: { Source = GroupOf(E.Unit); Target = GroupOf(E.Target); bAttack = true; Use(Source); Use(Target); B.bFight = true; break; }
		case EEvent::Counter:
		{
			const int32 A = GroupOf(E.Unit); FStrike S = NewStrike(-1, A, 0); S.Owner = E.Player; S.Card = E.Card; const bool bMine = FL::Cards()[E.Card].Effect == EEffect::CmMine; S.bMine = bMine; S.bBattery = !bMine; if (I + 1 < Ev.size() && Ev[I + 1].Type == EEvent::Damage && Ev[I + 1].Unit == E.Unit) { S.Damage = Ev[I + 1].Value; I++; } Add(EStep::Strike, A).Strikes.push_back(S); break;
		}
		case EEvent::Damage:
		{
			const int32 A = GroupOf(E.Unit);
			if (bAttack)   // both sides of a fight are one scene, however many shots it takes
			{
				FStep& T = Add(EStep::Strike, A); for (; I < Ev.size() && Ev[I].Type == EEvent::Damage; I++) { const int32 V = GroupOf(Ev[I].Unit); T.Strikes.push_back(NewStrike(V == Target ? Source : Target, V, Ev[I].Value)); } I--;
				if (T.Strikes.size() > 1) T.Strikes[1].Offset = 1.7f; bAttack = false; Target = -1; break;
			}
			FStep& T = Add(EStep::Strike, A); for (; I < Ev.size() && Ev[I].Type == EEvent::Damage; I++) { FStrike S = NewStrike(Source, GroupOf(Ev[I].Unit), Ev[I].Value); S.bOrder = Source < 0; S.Card = CardId; if (Card) S.Scene = SceneFor(*Card); T.Strikes.push_back(S); } I--; break;
		}
		case EEvent::Pin: { const int32 A = GroupOf(E.Unit); FStrike S = NewStrike(Source, A, 0); S.bPin = true; S.Card = CardId; S.bOrder = Source < 0; Add(EStep::Strike, A).Strikes.push_back(S); break; }
		case EEvent::Heal: { const int32 A = GroupOf(E.Unit); Add(EStep::Heal, A).Value = E.Value; break; }
		case EEvent::Buff: { const int32 A = GroupOf(E.Unit); Use(A); Add(EStep::Buff, A).Value = E.Value; break; }
		case EEvent::Set: Add(EStep::Pause, -1).Len = .4f; break;
		default: break;
		}
	}
	if (bAttack) {}   // stopped before it could fire
	// what the viewer is told
	const FString Me = FString(UTF8_TO_TCHAR(FL::NationName((FL::ENation)Nations[P]))); auto Named = [&](int32 A) { return Groups[A].bHQ ? FString(UTF8_TO_TCHAR(FL::NationName((FL::ENation)Nations[Groups[A].Owner]))) + TEXT(" headquarters") : Groups[A].Name; };
	if (!Ev.empty()) switch (Ev[0].Type)
	{
	case EEvent::Deploy: Note(NameOf(Ev[0].Card >= 0 ? Ev[0].Card : 0) + TEXT(" arrives"), P); break; case EEvent::Order: Note(NameOf(Ev[0].Card), P); break; case EEvent::Move: { const int32 A = GroupOf(Ev[0].Unit); if (A >= 0) Note(Named(A) + TEXT(" moves up to the front line"), P); break; }
	case EEvent::Attack: { const int32 A = GroupOf(Ev[0].Unit), T = GroupOf(Ev[0].Target); if (A >= 0 && T >= 0) Note(Named(A) + TEXT(" attacks ") + Named(T), P); break; } case EEvent::Turn: Turn = S1.Turn; break; default: break;
	}
	return true;
}
/** The match is known to the end, so reserves set out in time to be there when their card is played. */
void FFLReplay::Foresee()
{
	for (size_t N = NextBeat; N < Story.size() && N < NextBeat + 14; N++) for (const FL::FEvent& E : Story[N].Events)
	{
		if (E.Type != FL::EEvent::Deploy || GroupOf(E.Unit) >= 0) continue; const FFLMoment& W = Story[N]; const FL::FUnit* U = FL::FindUnit(W.After, E.Unit); if (!U || (W.Action.Type == FL::EAction::Deploy && W.Action.Pos == FL::FrontPos)) continue;
		FL::FUnit Fresh = *U; Fresh.Defense = Fresh.MaxDefense = FL::Cards()[U->Card].Defense; const FFLFighter K = FighterFor(FL::Cards()[U->Card]); if (K.Move == EFLMove::Pass || K.Move == EFLMove::Hover) continue;
		Arrive(MakeGroup(Fresh, U->Owner), false); return;   // one at a time
	}
}
/** How many vehicles or aircraft this will destroy. */
int32 FFLReplay::Losses(const FStrike& S) const
{
	if (S.To < 0 || S.Damage <= 0 || S.bPin) return 0; const FFLGroup& T = Groups[S.To]; if (T.bFoot || T.bHQ) return 0; const int32 Live = Alive(S.To), Left = std::max(0, T.Def - S.Damage); return Live - (Left <= 0 ? 0 : std::clamp((int32)std::ceil((double)T.Full * Left / std::max(1, T.Max)), 1, std::max(1, Live)));
}
/** Nobody is being destroyed or falling out of the sky just now. Vehicles are lost one fight at a time, so that whoever watches can see every one of them. */
bool FFLReplay::Free() const { if (Holder >= 0 || Clock < Calm) return false; for (const FFLMover& U : Movers) if (U.bDead && !U.bDown && !U.bOut && (U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli)) return false; return true; }
/** An aircraft is not shot down in the same second as something else is destroyed: the missile leaves when the bombs have fallen, and the wingman is next. */
bool FFLReplay::Holds(int32 I, const FPlan& P) const
{
	if (!P.bKill || P.Unit < 0 || Movers[P.Unit].Drive == EFLDrive::Ground || Movers[P.Unit].Drive == EFLDrive::Fixed) return false; if (Clock < LastLoss + 2.f) return true;
	for (const FShot& S : Shots) if (S.Age >= 0 && S.bKill && S.Unit >= 0) return true;
	for (size_t J = 0; J < Strikes.size(); J++) { const FStrike& K = Strikes[J]; if ((int32)J == I || K.Beat != Strikes[I].Beat || K.bDone || !K.bOn || K.To < 0 || (Groups[K.To].bAir && (int32)J > I)) continue; for (const FPlan& Q : K.Plan) if (Q.bKill && Q.Unit >= 0 && !Q.bDone) return true; }
	return false;
}
bool FFLReplay::Where(int32 I, float When, FVector& At) const
{
	if (I < 0 || Track.empty()) return false; const float T = std::max(0.f, When / Often); const size_t K = std::min((size_t)T, Track.size() - 1), L = std::min(K + 1, Track.size() - 1); if ((size_t)I >= Track[K].size() || !Track[K][I].bThere) return false; const FSpot &A = Track[K][I], &B = (size_t)I < Track[L].size() && Track[L][I].bThere ? Track[L][I] : A; const float F = std::min(1.f, T - K);
	At = FVector(A.X + (B.X - A.X) * F, A.Y + (B.Y - A.Y) * F, A.Z + (B.Z - A.Z) * F); return true;
}
/** Is everybody in place for this to begin? */
bool FFLReplay::Ready(FStrike& S) const
{
	if (S.To < 0) return true; const FFLGroup& T = Groups[S.To];
	if (S.bMine) { for (int32 I : T.Members) if (T.bFoot ? Men[I].bGoing && Men[I].bShow && Flat(Men[I].At, Men[I].Post) > 60 * M && Men[I].Do != EFLDo::Chute : Movers[I].bGoing && Flat(Movers[I].At, Movers[I].Goal) > 45 * M) return S.Wait > 60; return true; }
	if (T.bAir)
	{
		double Near = 1e9; for (int32 I : T.Members) if (!Movers[I].bDead && !Movers[I].bOut) Near = std::min(Near, FVector::Dist(Movers[I].At, S.bBattery || S.From < 0 ? FVector(Movers[I].Goal) : Centre(S.From)));
		return Near < (S.bBattery ? 1700 * M : S.From >= 0 && Groups[S.From].bAir ? 1900 * M : 950 * M) || S.Wait > 45;
	}
	if (S.From < 0) return true; const FFLGroup& A = Groups[S.From];
	if (!A.bAir) { if (!Settled(S.From) || !Settled(S.To)) return S.Wait > 75; if (S.Wait < 1.2f) return false; if (A.bFoot) return true; for (int32 I : A.Members) if (!Movers[I].bDead && std::abs(Wrap(Movers[I].Turret - Movers[I].Pose.Turret)) > 2.f && Movers[I].Rig->bTurret) return S.Wait > 9; return true; }
	const FVector C = Centre(S.To); for (int32 I : A.Members)
	{
		const FFLMover& U = Movers[I]; if (U.bDead || U.bOut) continue; const double D = Flat(U.At, C), H = std::max(1000., U.At.Z - C.Z), Facing = FVector::DotProduct(U.Vel.GetSafeNormal2D(), (C - U.At).GetSafeNormal2D());
		if (U.Drive == EFLDrive::Heli) { if (Flat(U.At, U.Goal) < 60 * M && U.Vel.Size() < 900) return true; } else if (U.K.Launch == EFLLaunch::Dive) { if (D < 520 * M) return true; }
		else if (Facing > .97 && D < (U.K.Round == EFLRound::Bomb ? U.Vel.Size2D() * std::sqrt(2 * H / G) + 40 * M : 1250 * M)) return true;
	}
	return S.Wait > 70;
}
/** Decides who fires what, when, and what each round does. The number lost is what the match says it was. */
void FFLReplay::Lay(FStrike& S, bool bBothDie)
{
	const FFLGroup& T = Groups[S.To]; std::vector<int32> Targets; for (int32 I : T.Members) if (T.bFoot ? !Men[I].bDead : !Movers[I].bDead) Targets.push_back(I);
	const int32 Left = std::max(0, T.Def - S.Damage), Live = (int32)Targets.size(), Keep = T.bHQ ? 1 : Left <= 0 ? 0 : std::clamp((int32)std::ceil((double)T.Full * Left / std::max(1, T.Max)), 1, Live), Kill = S.Damage > 0 ? Live - Keep : 0;
	for (int32 I = (int32)Targets.size() - 1; I > 0; I--) std::swap(Targets[I], Targets[Rnd.RandRange(0, I)]); const FVector C = Centre(S.To);
	auto Near = [&](double Lo, double Hi) { for (int32 N = 0; N < 12; N++) { const double A = Rnd.FRandRange(0.f, 6.283f), R = Rnd.FRandRange((float)Lo, (float)Hi) * M; const FVector P = Land->Spot(C.X + std::cos(A) * R, C.Y + std::sin(A) * R, 5); bool bOk = true; for (const FFLMover& U : Movers) if (!U.bOut && Flat(U.At, P) < 750) bOk = false; if (!T.bHQ) for (const FFLSoldier& Q : Men) if (Q.bShow && !Q.bDead && Flat(Q.At, P) < 420) bOk = false; if (bOk) return P; } return Land->Spot(C.X + Hi * M, C.Y + Hi * M, 5); };
	auto Put = [&](float When, int32 By, int32 Victim, bool bKill, EFly Kind, float Size, const FVector& Mark) { FPlan P; P.When = When + S.Offset; P.By = By; P.bKill = bKill; P.Kind = Kind; P.Size = Size; P.Mark = Mark; if (Victim >= 0 && !T.bHQ) (T.bFoot ? P.Man : P.Unit) = Victim; S.Plan.push_back(P); };
	std::vector<int32> By; if (S.From >= 0) { const FFLGroup& A = Groups[S.From]; for (int32 I : A.Members) if (A.bFoot ? !Men[I].bDead : !Movers[I].bDead) By.push_back(I); } const int32 Nb = std::max<int32>(1, (int32)By.size()); auto Shooter = [&](int32 I) { return By.empty() ? -1 : By[I % By.size()]; };
	const FFLFighter K = S.From >= 0 && !Groups[S.From].bHQ ? FighterFor(FL::Cards()[Groups[S.From].Card]) : FFLFighter{TEXT(""), TEXT("gun_howitzer"), TEXT(""), EFLMove::Ground, 1, 0, 1, EFLRound::Shell}; const bool bFoot = S.From >= 0 && Groups[S.From].bFoot; const double Range = S.From >= 0 ? Flat(Centre(S.From), C) : 0; const float Tight = bBothDie ? .06f : .9f;
	auto Hits = [&](float First, float Each, EFly Kind, float Size, int32 Stray, double Wide)   // the rounds that count, and around them those that do not
	{
		if (T.bHQ) { const int32 N = std::clamp(S.Damage, 1, 6) + Stray; for (int32 I = 0; I < N; I++) Put(First + I * Each, Shooter(I), -1, false, Kind, Size, I < S.Damage ? Land->Spot(C.X + Rnd.FRandRange(-6, 6) * M, C.Y + Rnd.FRandRange(-6, 6) * M, 250) : Near(16, 34)); return; }
		if (T.bFoot && Kind != EFly::Tracer && Kill > 0) { const int32 Shells = std::min(Kill, 3); for (int32 I = 0; I < Shells; I++) Put(First + I * std::max(.35f, Each), Shooter(I), Targets[I], true, Kind, Size, FVector::ZeroVector); for (int32 I = Shells; I < Kill; I++) Put(First + (I % Shells) * std::max(.35f, Each) + .02f, -2, Targets[I], true, EFly::Mine, 0, FVector::ZeroVector); }   // one shell can take several men
		else for (int32 I = 0; I < Kill; I++) Put(First + I * Each, Shooter(I), Targets[I], true, Kind, Size, FVector::ZeroVector);
		if (!Kill && S.Damage > 0 && Live) { Put(First, Shooter(0), Targets[0], false, Kind, Size, FVector::ZeroVector); S.Plan.back().bHurt = true; }
		for (int32 I = 0; I < Stray; I++) Put(First + Rnd.FRandRange(-1.6f, .7f) * std::max(1.f, Each), Shooter(I), -1, false, Kind, Size, Near(9, 9 + Wide));
	};
	if (S.bMine) { for (int32 I = 0; I < std::max(1, Kill); I++) if (Live) { Put(.1f + I * .55f, -1, Targets[I % Live], I < Kill, EFly::Mine, 1.3f, FVector::ZeroVector); S.Plan.back().bHurt = I >= Kill; } }
	else if (S.bBattery) { if (Kill) Hits(.1f, .7f, EFly::Missile, 1.f, 0, 10); else Hits(.1f, .7f, EFly::Missile, .8f, 0, 10); }
	else if (S.bPin) { const int32 N = S.From >= 0 ? Nb * 3 : 8; for (int32 I = 0; I < N; I++) Put(.2f + I * .55f, Shooter(I), -1, false, EFly::Arc, 1.2f, Near(10, 28)); }
	else if (S.bOrder) { if (S.Scene == EFLScene::Barrage) Hits(1.4f, .5f, EFly::Arc, 1.35f, 7, 40); else Hits(.4f, .8f, EFly::Cruise, S.Scene == EFLScene::Ballistic ? 2.6f : 2.1f, 0, 10); }
	else if (T.bAir && S.From >= 0 && !Groups[S.From].bAir) Hits(.3f, .9f, EFly::Missile, .8f, 0, 10);
	else if (bFoot && K.Round != EFLRound::Missile && !T.bFoot) { if (Range > 620 * M) Hits(1.5f, .7f, EFly::Arc, .7f, 3, 18); else Hits(1.4f, 1.1f, EFly::Missile, .85f, 0, 10); }
	else if (bFoot && K.Round == EFLRound::Missile) { if (Range > 1500 * M) Hits(1.2f, 1.f, EFly::Arc, .7f, 3, 18); else Hits(1.f, 1.2f, K.bArc && !T.bAir ? EFly::Over : EFly::Missile, 1.f, 0, 10); }
	else if (bFoot) { Hits(bBothDie ? 4.6f : 1.8f, bBothDie ? .10f : .75f, EFly::Tracer, .13f, 0, 10); for (int32 I = 0; I < 70; I++) Put(Rnd.FRandRange(0.f, 6.2f), Shooter(Rnd.RandRange(0, 60)), -1, false, EFly::Tracer, .13f, C + FVector(Rnd.FRandRange(-9, 9) * M, Rnd.FRandRange(-22, 22) * M, Rnd.FRandRange(0, 2) * M)); }
	else if (K.Round == EFLRound::Bomb) { const FVector F(Forward(S.Owner), 0, 0); Hits(.2f, .22f, EFly::Bomb, 2.f, 0, 10); for (int32 I = 0; I < 6; I++) Put(.05f + I * .17f, Shooter(0), -1, false, EFly::Bomb, 2.f, Near(14, 60)); }
	else if (K.Launch == EFLLaunch::Dive) Hits(.1f, .3f, EFly::Dive, .9f, 0, 10);
	else if (K.Move == EFLMove::Pass) Hits(.1f, .8f, EFly::Missile, 1.2f, 0, 10);
	else if (K.Move == EFLMove::Hover && !T.bFoot) { Hits(1.2f, 1.1f, EFly::Missile, 1.05f, 0, 10); for (int32 I = 0; I < 14; I++) Put(.1f + I * .13f, Shooter(0), -1, false, EFly::Tracer, .4f, Near(5, 12)); }
	else if (K.Round == EFLRound::Bullet) { Hits(1.1f, bBothDie ? .08f : .85f, EFly::Tracer, .5f, 0, 10); for (int32 I = 0; I < 9 * Nb; I++) Put(.1f + (I / Nb % 5) * .2f + (I / Nb / 5) * 1.7f + (I % Nb) * .07f, Shooter(I), -1, false, EFly::Tracer, .45f, Near(4, 14)); }
	else if (K.Round == EFLRound::Missile) Hits(1.6f, .5f, EFly::Arc, 1.35f, K.Shots * Nb, 45);
	else if (K.bArc) Hits(1.4f, .7f, EFly::Arc, 1.35f, Nb * 2, 26);
	else { for (int32 I = 0; I < Nb; I++) Put(.15f + I * .5f, Shooter(I), -1, false, EFly::Tracer, 1.f, Near(6, 15)); Hits(4.f, bBothDie ? .06f : 1.15f, EFly::Tracer, 1.f, 0, 10); }
	std::sort(S.Plan.begin(), S.Plan.end(), [](const FPlan& X, const FPlan& Y) { return X.When < Y.When; });
}

// ---------- shooting ----------
FVector FFLReplay::Muzzle(const FFLMover& U, int32 N) const
{
	const FFLRigData& R = *U.Rig; const FFLPose& P = U.Pose; if (!R.bRigged) return Middle(U) + U.D * 200; const FVector Q = R.Tubes.Num() ? R.Tubes[N % R.Tubes.Num()] : R.Muzzle, C(0, 0, 90); return FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(C + P.Body * (R.Pivot + Turned(0, 0, 1, P.Turret) * (Q - R.Pivot) - C));
}
FVector FFLReplay::Tip(int32 I) const { const FFLSoldier& S = Men[I]; const bool bLow = S.Do == EFLDo::Prone || S.Do == EFLDo::ProneFire, bKnee = S.Do == EFLDo::Kneel || S.Do == EFLDo::KneelFire || S.Do == EFLDo::Duck; const FVector P = S.bLauncher ? (bLow ? FVector(60, 5, 42) : bKnee ? FVector(66, 6, 105) : FVector(100, 4, 133)) : bLow ? FVector(80, 12, 36) : bKnee ? FVector(78, 14, 99) : FVector(112, 12, 127); return S.At + S.D * P.X + FVector(-S.D.Y, S.D.X, 0) * P.Y + FVector(0, 0, P.Z); }
void FFLReplay::Launch(FStrike& S, FPlan& P, int32 Id)
{
	FShot X; X.Kind = P.Kind; X.Strike = Id; X.Unit = P.Unit; X.Man = P.Man; X.bKill = P.bKill; X.bHit = P.bKill || P.bHurt; X.Mark = P.Mark; X.Size = P.Size; const FVector To = AimAt(X.Unit, X.Man, X.Mark); S.Flying++; const bool bFoot = S.From >= 0 && Groups[S.From].bFoot;
	auto Send = [&]() { X.From = X.Pos; X.Mark = To; Shots.push_back(X); };
	if (P.By == -2 || X.Kind == EFly::Mine) { X.Pos = To; X.Time = .01f; Send(); return; }
	if (!S.bBattery && S.From >= 0 && X.Unit >= 0 && Groups[S.To].bAir && !Groups[S.From].bHQ && !Alive(S.From)) S.bBattery = true;   // whoever was to fire is gone: the missiles by the headquarters do it
	if (S.bBattery) { FFLMover& B = Movers[Battery[S.Owner]]; X.Model = B.K.Weapon; X.Pos = Muzzle(B, B.Fired++); X.Dir = (FVector(0, 0, 1.6) + B.D).GetSafeNormal(); X.Vel = X.Dir * 5000; X.Light = B.K.Launch == EFLLaunch::Cold ? .35f : 0; X.Top = 120000; Stage->Muzzle(X.Pos, X.Dir, 1.f); Stage->SoundAt(X.Pos, TEXT("rpg_fire"), 1.f, .7f); Send(); return; }
	if (S.From < 0 || P.By < 0)   // fired from far behind the lines
	{
		const double F = Forward(S.Owner); if (X.Kind == EFly::Arc) { X.Time = 2.2f; X.Pos = To + FVector(-F * 420, Rnd.FRandRange(-60, 60), 640) * M; Send(); return; }
		const FString Art = S.Card >= 0 ? FString(UTF8_TO_TCHAR(FL::Cards()[S.Card].Art)) : FString(); const bool bSteep = S.Scene == EFLScene::Ballistic; X.Model = Art == TEXT("us_tomahawk") ? TEXT("Tomahawk") : Art == TEXT("uk_storm") ? TEXT("StormShadow") : TEXT("Iskander"); X.bLit = true; X.Top = bSteep ? 62000 : 24000;
		const FVector Q(To.X - F * (bSteep ? 900 : 1900) * M, To.Y + Rnd.FRandRange(-260, 260) * M, 0); X.Pos = FVector(Q.X, Q.Y, (bSteep ? To.Z + 2400 * M : Land->Ground(Q.X, Q.Y) + 60 * M)); X.Dir = (FVector(To.X, To.Y, bSteep ? To.Z : X.Pos.Z) - X.Pos).GetSafeNormal(); X.Vel = X.Dir * X.Top; Stage->SoundAt(X.Pos, TEXT("jet_f16_takeoff"), .6f, 1.2f); Send(); return;
	}
	if (bFoot)
	{
		int32 I = P.By; if (X.Kind != EFly::Tracer) for (int32 J : Groups[S.From].Members) if (Men[J].bLauncher && !Men[J].bDead) I = J;
		FFLSoldier& A = Men[I]; if (A.bDead && P.bKill) for (int32 J : Groups[S.From].Members) if (!Men[J].bDead) { I = J; break; } FFLSoldier& B = Men[I]; if (B.bDead && !P.bKill) { S.Flying--; return; }
		B.Mark = To; B.FireAge = 0; const FVector D = (To - B.At).GetSafeNormal2D(); B.D = D; X.Pos = Tip(I); X.Dir = (To - X.Pos).GetSafeNormal();
		if (X.Kind == EFly::Tracer) { X.Time = std::max(.03f, (float)(FVector::Dist(X.Pos, To) / 85000)); Stage->Muzzle(X.Pos, X.Dir, .13f); Stage->Tracer(X.Pos, To, X.Time, .13f); if (Rnd.RandRange(0, 5) == 0) Stage->SoundAt(X.Pos, TEXT("rifle_firefight"), .5f, 1.f); }
		else if (X.Kind == EFly::Arc) { X.Time = 3.4f; Stage->Muzzle(X.Pos, FVector::UpVector, .3f); Stage->SoundAt(X.Pos, TEXT("rpg_fire"), .6f, 1.4f); X.Size = .75f; }
		else { X.Model = Groups[S.To].bAir ? TEXT("Aam") : Launchers[Nations[S.Owner]]; if (X.Kind == EFly::Over) X.Dir = (D * .8 + FVector(0, 0, .6)).GetSafeNormal(); X.Vel = X.Dir * 2600; X.Light = .22f; X.Top = 24000; Stage->Muzzle(X.Pos, X.Dir, .4f); Stage->SoundAt(X.Pos, TEXT("rpg_fire"), 1.f, 1.f); for (int32 Q = 0; Q < 7; Q++) Stage->Dust(X.Pos - X.Dir * 170, -D * Rnd.FRandRange(400, 1100) + FVector(Rnd.FRandRange(-200, 200), Rnd.FRandRange(-200, 200), Rnd.FRandRange(0, 200)), .5f); }
		Send(); return;
	}
	int32 I = P.By; if (Movers[I].bDead) for (int32 J : Groups[S.From].Members) if (!Movers[J].bDead) { I = J; break; } FFLMover& U = Movers[I]; if (U.bDead && !P.bKill) { S.Flying--; return; }
	const bool bAir = U.Drive != EFLDrive::Ground && U.Drive != EFLDrive::Fixed; const FVector Out = U.Pose.Rot * (U.Pose.Body * (Turned(0, 0, 1, U.Pose.Turret) * U.Rig->Gun));
	if (X.Kind == EFly::Dive) { U.bOut = true; U.bDead = false; U.Pose.bShow = false; X.Model = U.Model; X.Pos = U.At; X.Dir = U.D; X.Vel = U.D * 5500; X.Top = 8500; X.bLit = false; X.Light = 99; Send(); return; }
	if (X.Kind == EFly::Missile || X.Kind == EFly::Bomb)
	{
		if (bAir)
		{
			FVector At = U.Rig->Muzzle; X.Model = *U.K.Weapon ? FString(U.K.Weapon) : FString(TEXT("Aam")); if (U.Rig->Bays.Num()) At = U.Rig->Bays[U.Fired % U.Rig->Bays.Num()]; else for (int32 J = U.Rig->Stores.Num() - 1; J >= 0; J--) if (!(U.Pose.Gone & (1u << J))) { U.Pose.Gone |= 1u << J; At = U.Rig->Stores[J].At; if (!*U.K.Weapon) X.Model = FString::Printf(TEXT("%s_Store%d"), *U.Model, U.Rig->Stores[J].Kind); break; }
			X.Pos = FTransform(U.Pose.Rot, U.At, FVector(1.)).TransformPosition(At); X.Dir = U.Pose.Rot * FVector::ForwardVector; X.Vel = U.Vel - U.Pose.Rot * FVector(0, 0, 500); X.Light = U.Drive == EFLDrive::Heli ? .02f : .5f; X.Top = 42000; U.Pose.bDoors = U.Rig->bDoors;
			if (X.Kind == EFly::Bomb) { const double H = std::max(500., X.Pos.Z - To.Z), T = std::sqrt(2 * H / G); X.Time = (float)T; X.Vel = FVector((To.X - X.Pos.X) / T, (To.Y - X.Pos.Y) / T, 0); X.Light = 99; }   // the bomb is steered, so that it falls where the match says it fell
		}
		else { X.Pos = Middle(U) + FVector(0, 0, 150); X.Model = TEXT("Aam"); X.Dir = (To - X.Pos).GetSafeNormal(); X.Vel = X.Dir * 3000; X.Light = .15f; X.Top = 60000; Stage->Muzzle(X.Pos, X.Dir, .5f); }
		U.Fired++; U.FireAge = 0; Stage->SoundAt(X.Pos, TEXT("rpg_fire"), .9f, .9f); Send(); return;
	}
	const FVector From = Muzzle(U, U.Fired++); X.Pos = From; U.FireAge = 0;
	if (X.Kind == EFly::Arc)
	{
		const bool bRocket = U.K.Round == EFLRound::Missile; X.Time = bRocket ? 4.8f : 4.2f; Stage->Muzzle(From, Out, bRocket ? .9f : 1.25f); Stage->SoundAt(From, U.K.Fire, 1.f, 1.f); U.PitchV -= bRocket ? 5 : 26;
		if (bRocket) { X.Model = U.K.Weapon; X.Dir = Out; } for (int32 Q = 0; Q < 10; Q++) { const FVector V = bRocket ? U.D * -Rnd.FRandRange(500, 1500) + FVector(0, Rnd.FRandRange(-400, 400), Rnd.FRandRange(0, 200)) : Way(Q * 36) * 700; const FVector B = U.At + (bRocket ? U.D * -380. : U.D * 260.); Stage->Dust(FVector(B.X, B.Y, Land->Ground(B.X, B.Y) + 40), V, 1.4f); } Send(); return;
	}
	X.Time = std::max(.03f, (float)(FVector::Dist(From, To) / (U.K.Round == EFLRound::Shell ? 130000 : 95000))); X.Dir = (To - From).GetSafeNormal(); Stage->Muzzle(From, bAir ? X.Dir : Out, U.K.Flash); Stage->Tracer(From, To, X.Time, X.Size); Stage->SoundAt(From, U.K.Fire, 1.f, 1.f);
	if (U.K.Round == EFLRound::Shell) { const FVector R = Turned(0, 0, 1, -YawOf(U.D)) * FVector(Out.X, Out.Y, 0); U.PitchV -= 34 * R.X; U.RollV += 20 * R.Y; for (int32 Q = 0; Q < 12; Q++) { const FVector V = Way(Q * 30), B = From + V * 150; Stage->Dust(FVector(B.X, B.Y, Land->Ground(B.X, B.Y) + 30), V * 900, 1.f); } }
	Send();
}
void FFLReplay::Fly(FShot& S, float Dt)
{
	const FVector To = AimAt(S.Unit, S.Man, S.Mark); S.Age += Dt; const FVector Was = S.Pos;
	auto Show = [&](const FVector& D) { if (S.Model.IsEmpty()) return; FFLFilm::FRound R; R.Model = S.Model; R.Pos = S.Pos; R.Dir = D; R.Scale = 1; Rounds.Add(R); };
	auto Tail = [&](float Size) { const FVector T = S.Pos - S.Dir * 160; Stage->Flame(T, S.Dir, Size); S.Run += FVector::Dist(S.Pos, Was); const float Every = 180 * Size; int32 Most = 18; while (S.Run > Every && Most--) { S.Run -= Every; Stage->Trail(T - S.Dir * S.Run, Size); } if (S.Run > Every) S.Run = 0; };
	switch (S.Kind)
	{
	case EFly::Tracer: case EFly::Mine: if (S.Age >= S.Time) { S.Pos = To; Land_(S); S.Age = -1; } return;
	case EFly::Arc:
		if (S.Age >= S.Time) { S.Pos = To; Land_(S); S.Age = -1; return; }
		if (!S.Model.IsEmpty() && S.Age < 1.7f) { const float V = 9000 + 26000 * S.Age; S.Dir = (S.Dir + FVector(0, 0, .10 * Dt)).GetSafeNormal(); S.Pos += S.Dir * V * Dt; Show(S.Dir); Tail(1.1f); }
		else if (S.Time - S.Age < .8f) { const FVector D = ((To - S.From).GetSafeNormal2D() * .55 - FVector(0, 0, .84)).GetSafeNormal(); S.Pos = To - D * (S.Time - S.Age) * 34000; S.Dir = D; if (!S.Model.IsEmpty()) Show(D); }
		return;
	case EFly::Bomb: S.Vel.Z -= G * Dt; S.Pos += S.Vel * Dt; S.Dir = FMath::Lerp(S.Dir, S.Vel.GetSafeNormal(), std::min(1.f, 1.2f * Dt)).GetSafeNormal(); Show(S.Dir); if (S.Pos.Z <= To.Z || S.Age > S.Time + .5f) { S.Pos = To; Land_(S); S.Age = -1; } return;
	default: break;
	}
	const double Left = FVector::Dist(S.Pos, To); FVector Aim = To;
	if (S.Kind == EFly::Over && Flat(S.Pos, To) > 70 * M) Aim.Z = std::max(To.Z, S.From.Z) + std::min(150 * M, Flat(S.From, To) * .42);                  // climbs, then comes down on the roof
	if (S.Kind == EFly::Cruise && S.Top < 40000 && Flat(S.Pos, To) > 210 * M) { const FVector A = S.Pos + (To - S.Pos).GetSafeNormal2D() * 160 * M; Aim = FVector(A.X, A.Y, std::max(Land->Ground(A.X, A.Y), Land->Ground(S.Pos.X, S.Pos.Y)) + 32 * M); }   // hugs the ground
	if (S.Age < S.Light) { S.Vel.Z -= G * Dt * (S.Kind == EFly::Dive ? 0 : 1); if (S.Kind != EFly::Dive) { S.Pos += S.Vel * Dt; Show(S.Dir); return; } }
	else if (!S.bLit) { S.bLit = true; Stage->Muzzle(S.Pos - S.Dir * 160, -S.Dir, .6f); }
	const double V = std::min((double)S.Top, S.Vel.Size() + (S.Kind == EFly::Dive ? 1500 : 26000) * Dt), Rate = (S.Kind == EFly::Dive ? 1.5 : 2.4) + S.Age * .9 + (Left < 120 * M ? 4 : 0); S.Dir = FMath::Lerp(S.Dir, (Aim - S.Pos).GetSafeNormal(), std::min(1., Rate * Dt)).GetSafeNormal(); S.Vel = S.Dir * V; const double Go = V * Dt;
	if (Left <= Go + 250 || S.Age > 17 || S.Pos.Z < Land->Ground(S.Pos.X, S.Pos.Y) - 50) { S.Pos = To; Land_(S); S.Age = -1; return; }
	S.Pos += S.Vel * Dt; Show(S.Dir); if (S.Kind != EFly::Dive && !(S.Kind == EFly::Cruise && S.Top > 40000 && S.Age > 1.f)) Tail(S.Kind == EFly::Cruise ? .55f : S.Size > .9f ? .9f : .7f); else if (S.Kind == EFly::Cruise) Tail(.5f);
}
void FFLReplay::Bang(const FVector& P, float Size)
{
	Stage->Explosion(P, Size); Stage->SoundAt(P, Size < 1 ? TEXT("mortar_impact") : TEXT("explosion"), std::min(1.f, .6f + .25f * Size), 1.1f - .12f * Size);
	for (FFLSoldier& S : Men) if (S.bShow && !S.bDead && S.Do != EFLDo::Chute && FVector::Dist(S.At, P) < 32 * M * Size) S.Duck = std::max(S.Duck, 1.6f + .6f * Size);
	for (FFLMover& U : Movers) if (!U.bOut && !U.bDead && U.Drive == EFLDrive::Ground) { const double D = FVector::Dist(U.At, P); if (D < 28 * M * Size) { U.PitchV += (Rnd.FRandRange(-8, 8)) * Size; U.RollV += Rnd.FRandRange(-9, 9) * Size; } }
}
void FFLReplay::Land_(FShot& S)
{
	FStrike* X = S.Strike >= 0 ? &Strikes[S.Strike] : nullptr; if (X) X->Flying--; const FVector D = S.Vel.IsNearlyZero() ? (S.Pos - S.From).GetSafeNormal() : S.Vel.GetSafeNormal(); const bool bSmall = S.Kind == EFly::Tracer && S.Size < .9f;
	if (S.Size > .3f && S.Strike >= 0) Cue(S.Unit < 0 && S.Man < 0 && X && X->To >= 0 && Groups[X->To].bHQ ? ECue::HQHit : ECue::Hit, S.Strike, S.Unit, S.Man, S.Pos, S.From, S.Size);
	if (S.Size > 0) { if (bSmall) Stage->Spark(S.Pos, S.Size > .3f ? .7f : .35f); else if (S.Kind == EFly::Tracer && S.bHit) Bang(S.Pos - D * 180, .75f); else Bang(S.Pos, S.Size); }
	if (S.bKill && (S.Man >= 0 || S.Unit >= 0)) Cue(ECue::Kill, S.Strike, S.Unit, S.Man, S.Pos, S.From, S.Size);
	if (S.Man >= 0 && S.bKill) { KillMan(S.Man, D, bSmall ? .6f : 3.f); return; }
	if (S.Unit >= 0) { if (S.bKill) KillMover(S.Unit, D); else if (S.bHit) Hurt(S.Unit, D); }
	if (X && !bSmall && S.Unit < 0 && S.Man < 0 && X->To >= 0 && Groups[X->To].bHQ) for (int32 I : Groups[X->To].Members) { Movers[I].HitAge = 0; }
}
void FFLReplay::Hurt(int32 I, const FVector& D) { FFLMover& U = Movers[I]; U.HitAge = 0; U.Hurt = std::min(1.f, U.Hurt + .4f); U.PitchV += 14 * FVector::DotProduct(D, U.D); U.RollV += 12; if (U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) Stage->Explosion(U.At + U.Pose.Rot * FVector(-300, 60, 0), .8f); }
void FFLReplay::KillMan(int32 I, const FVector& D, float Force)
{
	FFLSoldier& S = Men[I]; if (S.bDead) return; S.bDead = true; S.DeadAge = 0; S.bGoing = false; S.Old = S.Do; S.OldSince = S.Since; S.Do = EFLDo::Fall; S.Since = 0; S.Blast = D.GetSafeNormal2D() * 90 * Force; if (!S.bShow) { S.bShow = true; S.At = S.Post; }   // was still on the lorry
}
void FFLReplay::KillMover(int32 I, const FVector& D)
{
	FFLMover& U = Movers[I]; if (U.bDead) return; U.bDead = true; U.DeadAge = 0; U.HitAge = 0; if (U.Drive != EFLDrive::Fixed) LastLoss = Clock;
	if (U.Drive == EFLDrive::Ground) { U.bGoing = false; U.Speed = 0; U.Doom.Begin(U.Model, *U.Rig, U.Fired * 7 + I * 31 + 5); return; }
	if (U.Drive == EFLDrive::Fixed) { Bang(Middle(U), 2.4f); Stage->Wreck(Middle(U), 2.f); return; }
	if (U.bOut) { const FFLGroup& A = Groups[U.Group]; const double F = Forward(U.Owner); U.bOut = false; U.At = Land->Spot(-F * 500 * M, A.Post.Y, 220 * M); U.D = FVector(F, 0, 0); U.Vel = U.D * U.Top; }
	Cue(ECue::Crash, -1, I, -1, U.At, U.At, 2);
	// it comes down on open ground where nobody stands and the camera can see it, along a curve that starts out just as it was flying
	const bool bHeli = U.Drive == EFLDrive::Heli; Stage->Explosion(U.At, bHeli ? 1.3f : 1.7f); Stage->Wreck(U.At, 1.2f); Stage->SoundAt(U.At, TEXT("explosion"), 1.f, .8f); U.Spin = Rnd.RandRange(0, 1) ? 1.f : -1.f;
	const double High = std::max(1500., U.At.Z - Land->Ground(U.At.X, U.At.Y)), Sp = bHeli ? std::min(2600., U.Vel.Size()) : std::max(12000., U.Vel.Size()), On = YawOf(U.Vel.Size2D() > 100 ? U.Vel : U.D); double Best = -1e9; FVector To = Land->Spot(U.At.X, U.At.Y);
	for (int32 N = 0; N < 140; N++)
	{
		const double Off = Rnd.FRandRange(-1, 1) * (bHeli ? 120 : N < 70 ? 45 : 110), L = bHeli ? High * Rnd.FRandRange(.25f, 1.1f) + 1500 : std::clamp(High * Rnd.FRandRange(1.7f, 4.5f), std::max(30000., Sp * 2.9), N < 90 ? 110000. : 190000.); const FVector Dir = Way(On + Off), P = U.At + Dir * L;
		if (std::abs(P.X) > 145000 || std::abs(P.Y) > 145000) continue; double Room = 70 * M - .22 * (std::max(0., std::abs(P.X) - 92000) + std::max(0., std::abs(P.Y) - 57000)); for (const FFLMover& O : Movers) if (&O != &U && !O.bOut && (O.Drive == EFLDrive::Ground || O.Drive == EFLDrive::Fixed || O.bDown)) Room = std::min(Room, Flat(O.At, P)); for (const FFLSoldier& O : Men) if (O.bShow) Room = std::min(Room, Flat(O.At, P));
		for (int32 K = 0; K < (bHeli ? 2 : 5); K++) if (const FVector Q = P - Dir * K * 1500; !Land->Clear(Q.X, Q.Y, bHeli ? 900 : 1300)) Room -= 1600; Room -= std::abs(Off) * (bHeli ? 5 : 22); if (Room > Best) { Best = Room; To = P; }
	}
	U.FallAt = U.At; U.HitAt = Land->Spot(To.X, To.Y, 60); const FVector Go = (U.HitAt - U.At).GetSafeNormal2D(); const double Far = Flat(U.HitAt, U.At); U.FallV = U.Vel;
	if (bHeli) { U.FallT = std::clamp(High / 1000 + 1.6, 3.2, 7.5); U.HitV = Go * 700 - FVector(0, 0, 2100); } else { U.FallT = std::hypot(Far, High) * 1.05 / (Sp * .92); const double Dive = std::clamp(std::atan2(High, Far) * 1.5, .24, .70); U.HitV = (Go * std::cos(Dive) - FVector(0, 0, std::sin(Dive))) * Sp * .95; }
	for (int32 N = 0; N < 7; N++) { FFLDoom::FLoose L; L.Model = FString::Printf(TEXT("Debris_%d"), N % 6); L.Pos = U.At + Rnd.VRand() * 150; L.Vel = U.Vel * Rnd.FRandRange(.6f, 1.f) + Rnd.VRand() * 1500; L.Axis = Rnd.VRand(); L.Spin = Rnd.FRandRange(200, 700); L.Low = 15; U.Bits.push_back(L); }
}
void FFLReplay::Apply(FStrike& S)
{
	if (S.bApplied || S.To < 0) return; S.bApplied = true; FFLGroup& T = Groups[S.To];
	if (S.bPin) { T.bPinned = true; Note(T.Name + TEXT(" is pinned down"), T.Owner); return; }
	T.Def -= S.Damage; if (T.bHQ) { HQLeft[T.Owner] = T.Def; if (S.Damage > 0) Note(FString::Printf(TEXT("%s headquarters hit: %d left"), UTF8_TO_TCHAR(FL::NationName((FL::ENation)Nations[T.Owner])), std::max(0, T.Def)), T.Owner); if (T.Def <= 0) for (int32 I : T.Members) KillMover(I, FVector::UpVector); return; }
	if (T.Def <= 0) Note(T.Name + TEXT(" destroyed"), T.Owner); else if (S.Damage > 0) Note(FString::Printf(TEXT("%s hit: %d left"), *T.Name, T.Def), T.Owner);
	if (T.Def <= 0) for (int32 I : T.Members) { if (T.bFoot) KillMan(I, FVector(Forward(1 - T.Owner), 0, 0), .6f); else if (!Movers[I].bDead) { Cue(ECue::Kill, (int32)(&S - &Strikes[0]), I, -1, Movers[I].At, Movers[I].At, 1); KillMover(I, FVector(Forward(1 - T.Owner), 0, 0)); } }   // nothing is left standing that the match says is gone
}
void FFLReplay::Run(FBeat& B, float Dt)
{
	B.Age += Dt; if (B.Now >= B.Steps.size()) return; FStep& S = B.Steps[B.Now]; const bool bFirst = B.T == 0; B.T += Dt; bool bDone = false;
	switch (S.Kind)
	{
	case EStep::Arrive: if (bFirst) { if (S.Value != 2) Arrive(S.Group, S.Value == 1); } bDone = B.Now + 1 < B.Steps.size() && B.Steps[B.Now + 1].Kind == EStep::Strike && B.Steps[B.Now + 1].Strikes[0].bMine ? true : Settled(S.Group) && B.T > .5f; break;
	case EStep::Advance: if (bFirst) Advance(S.Group); bDone = B.Now + 1 < B.Steps.size() ? true : Settled(S.Group) && B.T > .5f; break;
	case EStep::Convoy: if (bFirst) { const double F = Forward(Story[B.Moment].Action.Player); FFLFighter L = FLKinds::Rockets(TEXT("Truck"), TEXT(""), 0, 0); for (int32 I = 0; I < 2; I++) { const int32 U = AddMover(L, Story[B.Moment].Action.Player, -1, FVector::ZeroVector, FVector(F, 0, 0)); std::vector<FFLLand::FDisc> O; Discs(O, U, -1, true); const FVector P = Land->Free(FVector(-F * (950 - I * 14) * M, -90 * M, 0), 480, O); Movers[U].At = Movers[U].Born = Movers[U].Goal = Land->Spot(P.X, P.Y); Movers[U].bLeave = true; SendMover(U, FVector(-F * (690 - I * 16) * M, -60 * M, 0), FVector(F, 0, 0)); } } bDone = B.T > 2.5f; break;
	case EStep::Heal: Groups[S.Group].Def += S.Value; if (Groups[S.Group].bHQ) { HQLeft[Groups[S.Group].Owner] += S.Value; Note(FString::Printf(TEXT("Headquarters strengthened by %d"), S.Value), Groups[S.Group].Owner); } bDone = true; break;
	case EStep::Buff: { FFLGroup& A = Groups[S.Group]; A.Def += S.Value; A.Max += S.Value; Note(A.Name + TEXT(" is reinforced"), A.Owner); bDone = true; break; }
	case EStep::Pause: bDone = B.T > S.Len; break;
	case EStep::Strike:
	{
		int32 Lost = 0; bool bAir = false; if (bFirst || Holder != S.Value) for (const FStrike& K : S.Strikes) { Lost += Losses(K); bAir |= (K.To >= 0 && Groups[K.To].bAir) || (K.From >= 0 && Groups[K.From].bAir); }
		if (bFirst && Lost && bAir && !Free()) { B.T = 0; return; }   // aircraft cannot wait about: they do not set out until it is their turn
		if (bFirst)
		{
			const int32 Base = (int32)Strikes.size(); for (FStrike& K : S.Strikes) { K.Beat = (int32)(&B - &Beats[0]); Strikes.push_back(K); } S.Value = Base; S.Len = (float)S.Strikes.size(); if (Lost && bAir) Holder = Base; if (S.Strikes.size() > 2 || (S.Strikes.size() == 2 && S.Strikes[0].From == S.Strikes[1].From)) { float Off = 0; for (size_t K = 0; K < S.Strikes.size(); K++) { Strikes[Base + K].Offset += Off; if (Losses(S.Strikes[K])) Off += 3.2f; } }   // one blow that destroys several units rolls from one to the next
			const FStrike& K = Strikes[Base]; if (K.To >= 0) { const FFLGroup &T = Groups[K.To]; const FVector C = Centre(K.To); if (K.From >= 0 && Groups[K.From].bAir) { if (T.bAir) { const FVector Mid = Land->Spot(0, Rnd.FRandRange(-200, 200) * M, 0); Sortie(K.From, Mid, false); Sortie(K.To, Mid, false); } else Sortie(K.From, C, false); } else if (T.bAir) Sortie(K.To, K.bBattery && Story[B.Moment].Action.Target ? Centre(GroupOf(Story[B.Moment].Action.Target)) : K.From >= 0 ? Centre(K.From) : Land->Spot(0, 0), false); }
			if (K.From >= 0) for (int32 I : Groups[K.From].Members) if (!Groups[K.From].bFoot) Movers[I].FireAge = 99;
		}
		bool bAll = true; const int32 N = (int32)S.Len; const bool bBoth = N > 1 && Groups[Strikes[S.Value].To].Def <= Strikes[S.Value].Damage && Groups[Strikes[S.Value + 1].To].Def <= Strikes[S.Value + 1].Damage; bool bGo = Ready(Strikes[S.Value]); if (bGo && !Strikes[S.Value].bOn && Lost && Holder != S.Value) { if (Free()) Holder = S.Value; else bGo = false; }
		for (int32 I = S.Value; I < S.Value + N; I++)
		{
			FStrike& K = Strikes[I]; if (K.bDone) continue; if (!K.bOn) { K.Wait += Dt; if (bGo || (I > S.Value && Strikes[S.Value].bOn)) { K.bOn = true; Lay(K, N > 1 && bBoth); Cue(ECue::Ready, I, -1, -1, K.From >= 0 ? Centre(K.From) : FVector::ZeroVector, K.To >= 0 ? Centre(K.To) : FVector::ZeroVector, (float)K.Damage); } else { bAll = false; continue; } }
			K.T += Dt; bool bFired = true; for (size_t Q = 0; Q < Strikes[I].Plan.size(); Q++) { FPlan& P = Strikes[I].Plan[Q]; if (P.bDone) continue; if (P.When <= Strikes[I].T && !Holds(I, P)) { P.bDone = true; if (P.Size > .3f) { const int32 By = Strikes[I].From >= 0 && P.By >= 0 ? P.By : -1; const bool bMen = Strikes[I].From >= 0 && Groups[Strikes[I].From].bFoot; const FVector To = AimAt(P.Unit, P.Man, P.Mark); Cue(ECue::Fire, I, bMen ? -1 : By, bMen ? By : -1, By < 0 ? To : bMen ? Men[By].At : Movers[By].At, To, P.Size); } Launch(Strikes[I], P, I); } else bFired = false; }
			FStrike& Z = Strikes[I]; if (bFired && Z.Flying <= 0) { Apply(Z); Z.bDone = true; Cue(ECue::Done, I, -1, -1, FVector::ZeroVector, FVector::ZeroVector); } else bAll = false;
		}
		if (bAll && B.T > .1f) { if (Holder == S.Value) { Holder = -1; Calm = Clock + 2.2f; } for (int32 I = S.Value; I < S.Value + N; I++) { const FStrike& K = Strikes[I]; if (B.Now + 1 >= B.Steps.size()) { Home(K.To); Home(K.From); } if (K.From >= 0 && !Groups[K.From].bFoot) for (int32 J : Groups[K.From].Members) if (Movers[J].K.Launch == EFLLaunch::Dive && !Movers[J].bDead && Movers[J].bOut) Movers[J].Pose.Gone = 0; } bDone = true; }
		break;
	}
	}
	if (bDone) { B.Now++; B.T = 0; }
}

// ---------- moving ----------
void FFLReplay::StandMover(FFLMover& U, float Dt)
{
	const FVector N = Land->Normal(U.At.X, U.At.Y, U.HalfL * .6); U.At.Z = Land->Ground(U.At.X, U.At.Y); double Low = 0; for (const double A : {-.55, .55}) Low += Land->Ground(U.At.X + U.D.X * A * U.HalfL, U.At.Y + U.D.Y * A * U.HalfL) * .5; U.At.Z = std::max(U.At.Z, Low); U.Pose.bShow = true; U.Pose.Pos = U.At; U.Pose.Rot = FRotationMatrix::MakeFromXZ(U.D - N * FVector::DotProduct(U.D, N), N).ToQuat();
	// the hull rides on springs: it dips when braking, squats when pulling away, leans in bends and rocks when the gun fires
	const float Kp = 95, Kd = 7.5f, Want = (float)std::clamp(U.Push * -.0032, -3.2, 3.2); float Left = std::min(Dt, .1f); while (Left > 0) { const float H = std::min(Left, .01f); Left -= H; U.PitchV += (Kp * (Want - U.Pitch) - Kd * U.PitchV) * H; U.Pitch += U.PitchV * H; U.RollV += (Kp * -U.Roll - Kd * U.RollV) * H; U.Roll += U.RollV * H; } U.Pitch = std::clamp(U.Pitch, -6.f, 6.f); U.Roll = std::clamp(U.Roll, -6.f, 6.f);
	const float Shake = std::min(1.f, (float)U.Speed / 900) * .35f; if (!U.bDead) U.Pose.Body = Turned(0, 1, 0, U.Pitch + Shake * std::sin(Clock * 11.3f + U.HalfL)) * Turned(1, 0, 0, U.Roll + Shake * std::sin(Clock * 8.1f));
	if (!U.bDead) { const float D = (float)Wrap(U.Turret - U.Pose.Turret), S = 34 * Dt; U.Pose.Turret += std::clamp(D, -S, S); const float R = U.FireAge; U.Pose.Recoil = U.Rig->bGun && U.K.Round == EFLRound::Shell ? (R < .08f ? 46 * R / .08f : 46 * std::exp(-(R - .08f) * 4.5f)) : 0; }
}
void FFLReplay::DriveMover(FFLMover& U, int32 I, float Dt)
{
	if (U.bDead) { U.DeadAge += Dt; if (U.Doom.bOn && U.DeadAge < 40) { U.Doom.Step(*Stage, *Stage, U.Pose, *U.Rig, Dt, bPuff); } else if (bPuff && U.DeadAge < 150) Stage->Burn(U.At + FVector(0, 0, 150), std::max(.35f, 1.1f - U.DeadAge * .006f)); return; }
	U.Push = 0; if (U.Drive == EFLDrive::Fixed) { if (U.Model.StartsWith(TEXT("HQ_"))) { U.Pose.bShow = true; U.Pose.Pos = U.At; U.Pose.Rot = FRotationMatrix::MakeFromXZ(U.D, FVector::UpVector).ToQuat(); } else StandMover(U, Dt); return; }
	// where the turret should point
	double Turret = 0; for (const FStrike& S : Strikes) if (!S.bDone && !S.bOrder && !S.bBattery && S.From == U.Group && S.From >= 0 && S.To >= 0 && !U.K.bArc) { FVector T = Centre(S.To); if (!Groups[S.To].bFoot && !Groups[S.To].bHQ) { const std::vector<int32>& L = Groups[S.To].Members; for (size_t Q = 0; Q < L.size(); Q++) { const int32 V = L[(Q + I) % L.size()]; if (!Movers[V].bDead && !Movers[V].bOut) { T = Movers[V].At; break; } } } Turret = Wrap(YawOf(T - U.At) - YawOf(U.D)); }
	U.Turret = U.Rig->bTurret ? (float)Turret : 0;
	if (U.bGoing && U.bPlan)
	{
		if (Planner > 0) { Planner--; U.bPlan = false; std::vector<FFLLand::FDisc> O; Discs(O, I, -1, false); if (U.Tries) for (size_t J = 0; J < Movers.size(); J++) if ((int32)J != I && Movers[J].bGoing && !Movers[J].bOut && Flat(Movers[J].At, U.At) < 40 * M) { FFLLand::FDisc H[3]; Hull(Movers[J], Movers[J].At, Movers[J].D, H); for (const FFLLand::FDisc& Q : H) O.push_back(Q); }
			const FVector Before = U.Goal - U.GoalD * 13 * M; std::vector<FVector> A, C; const bool bLine = Land->Clear(Before.X, Before.Y, 330) && Flat(U.At, U.Goal) > 40 * M && Land->Straight(Before, U.Goal, U.HalfW + 30); bool bOk = bLine && Find(U.At, Before, U.HalfW + 55, O, A); if (bOk) A.push_back(U.Goal); else bOk = Find(U.At, U.Goal, U.HalfW + 55, O, A); if (!bOk && U.bLeave) for (int32 Q = 0; Q < 5 && !bOk; Q++) { const double Y[] = {-60, 60, -200, 200, 0}; std::vector<FFLLand::FDisc> All; Discs(All, I, -1, true); const FVector P = Land->Free(FVector(-Forward(U.Owner) * 940 * M, Y[(Q + I) % 5] * M, 0), U.HalfL + 60, All); bOk = Find(U.At, P, U.HalfW + 55, O, A); if (bOk) U.Goal = U.Born = Land->Spot(P.X, P.Y); }   // any way home will do
			if (!bOk) bOk = Find(U.At, U.Goal, U.HalfW + 25, {}, A); U.Way = A; U.Next = 0; if (!bOk) { U.bGoing = false; Late++; if (U.bLeave) U.Stuck = 20; } }
	}
	if (U.bGoing && !U.bPlan)
	{
		while (U.Next + 1 < U.Way.size() && (Flat(U.At, U.Way[U.Next]) < 200 || (Flat(U.At, U.Way[U.Next]) < 350 + U.Speed * .38 && Land->Straight(U.At, U.Way[U.Next + 1], U.HalfW + 45)))) U.Next++;   // no cutting corners over a wall
		if (U.Next >= U.Way.size()) U.bGoing = false;
		else
		{
			FVector To = U.Way[U.Next]; double Left = Flat(U.At, To); for (size_t J = U.Next + 1; J < U.Way.size(); J++) Left += Flat(U.Way[J - 1], U.Way[J]); double Off = Wrap(YawOf(To - U.At) - YawOf(U.D)); const bool bLast = U.Next + 1 == U.Way.size();
			double Bend = 0; if (!bLast) Bend = std::abs(Wrap(YawOf(U.Way[U.Next + 1] - To) - YawOf(To - U.At))); double Want = U.Top * (1 - .10 * std::sin(I * 1.7 + Clock * .3)); Want = std::min(Want, std::sqrt(2 * 330 * std::max(0., Left - 60)) + 60); Want *= std::clamp(1.15 - std::abs(Off) / 70, U.bWheels ? .22 : .06, 1.); if (Bend > 25) Want = std::min(Want, 450 + Flat(U.At, To) * .55);
			// gives way to whoever it is about to meet
			for (size_t J = 0; J < Movers.size(); J++) { const FFLMover& V = Movers[J]; if ((int32)J >= I || V.bOut || V.bDead || !V.bGoing || V.Drive != EFLDrive::Ground || Flat(V.At, U.At) > 45 * M || (V.Speed < 100 && V.Idle > 1)) continue; for (const double T : {.7, 1.5, 2.3}) if (Flat(V.At + V.D * V.Speed * T, U.At + U.D * std::max(U.Speed, 500.) * T) < U.HalfL + V.HalfL) { Want = std::min(Want, 120.); break; } }
			// two that meet keep to the right
			for (size_t J = 0; J < Movers.size(); J++) { const FFLMover& V = Movers[J]; if ((int32)J == I || V.bOut || V.bDead || !V.bGoing || V.Drive != EFLDrive::Ground || FVector::DotProduct(V.D, U.D) > -.3) continue; const FVector R = V.At - U.At; const double Fore = R.X * U.D.X + R.Y * U.D.Y, Side = -R.X * U.D.Y + R.Y * U.D.X; if (Fore > 0 && Fore < 40 * M && std::abs(Side) < U.HalfW + V.HalfW + 150) { Off += 14; break; } }
			const double Was = U.Speed; U.Speed += std::clamp(Want - U.Speed, -480. * Dt, 230. * Dt); U.Push = (U.Speed - Was) / Dt; const double Rate = U.bWheels ? std::max(9., FMath::RadiansToDegrees(U.Speed / 950)) : 38., Step = std::clamp(Off, -Rate * Dt, Rate * Dt); U.RollV += (float)(Step / Dt * U.Speed * -.00018);
			const FVector D = Way(YawOf(U.D) + Step), P = U.At + D * U.Speed * Dt; const bool bHard = Blocked(I, P, D);
			if (U.Back > 0) { U.Back -= Dt; const FVector Q = U.At - U.D * 190 * Dt; U.Speed = 0; if (!Blocked(I, Q, U.D)) { U.At = FVector(Q.X, Q.Y, U.At.Z); U.Pose.Travel -= (float)(190 * Dt); } else U.Back = 0; }
			else if (bHard) { U.Speed = std::max(0., U.Speed - 1500 * Dt); U.Stuck += Dt; const bool bTurn = !Blocked(I, U.At, D); if (bTurn) U.D = D; if ((!bTurn || std::abs(Off) < 6) && U.Stuck > .8f) { U.Stuck = 0; U.Back = 1.6f; } }   // backs off a little and tries again
			else { U.At = FVector(P.X, P.Y, U.At.Z); U.D = D; U.Pose.Travel += (float)(U.Speed * Dt); }
			{ FVector Off2; Press(I, U.At, U.D, 45, &Off2); const double L = Off2.Size(); if (L > 1) { const FVector Q = U.At + Off2 * (std::min(L * 2.5, 90.) / L * Dt); if (!Blocked(I, Q, U.D)) U.At = FVector(Q.X, Q.Y, U.At.Z); } }   // eases away from whatever is close
			if (Left < U.Best - 150) { U.Best = Left; U.Idle = 0; } else U.Idle += Dt * (U.Speed > 250 && !bHard ? .35f : 1.f);   // a lorry that is turning round is not stuck
			if (Flat(U.At, U.Goal) < 150 || (bLast && Left < 500 && U.Speed < 90)) U.bGoing = false;
			else if (U.Idle > 5) { U.Idle = 0; U.Best = 1e9; if (++U.Tries > 5 || (U.Tries > 1 && Flat(U.At, U.Goal) < 40 * M)) { U.bGoing = false; Jams++; if (U.bLeave) U.Stuck = 12; } else U.bPlan = true; }
			if (bPuff && U.Speed > 300) { const FVector B = U.At - U.D * U.HalfL; for (const double S : {-1., 1.}) Stage->Dust(FVector(B.X - U.D.Y * S * U.HalfW * .8, B.Y + U.D.X * S * U.HalfW * .8, Land->Ground(B.X, B.Y) + 25), U.D * U.Speed * -.12 + FVector(Rnd.FRandRange(-60, 60), Rnd.FRandRange(-60, 60), 90), .35f + .55f * (float)(U.Speed / U.Top)); }
		}
	}
	if (!U.bGoing)
	{
		U.Push = U.Speed > 0 ? -300 : 0; U.Speed = std::max(0., U.Speed - 480 * Dt); if (U.Speed > 0) { const FVector P = U.At + U.D * U.Speed * Dt; if (!Blocked(I, P, U.D)) { U.At = FVector(P.X, P.Y, U.At.Z); U.Pose.Travel += (float)(U.Speed * Dt); } else U.Speed = 0; }
		else if (!U.bWheels && U.Group >= 0) { const double Off = Wrap(YawOf(U.GoalD) - YawOf(U.D)); if (std::abs(Off) > 4) { const FVector D = Way(YawOf(U.D) + std::clamp(Off, -20. * Dt, 20. * Dt)); if (!Blocked(I, U.At, D)) { U.D = D; U.Pose.Travel += 18 * Dt; } } }
		// a lorry lets its soldiers down, one after the other, then drives back
		if (U.Load.size() && Flat(U.At, U.Goal) > 60 * M && U.Tries < 9) { const int32 T = U.Tries; SendMover(I, U.Goal, U.GoalD); U.Tries = T; }   // has not got through yet
		else if (U.Load.size()) { U.Stuck -= Dt; if (U.Stuck <= 0) for (double Back = U.HalfL + 95; Back < U.HalfL + 260 && U.Stuck <= 0; Back += 55) for (const double Side : {0., 110., -110.}) { const FVector P = U.At - U.D * Back + FVector(-U.D.Y, U.D.X, 0) * Side; const int32 N = U.Load.back(); if (!Men[N].bDead) { Men[N].At = FVector(1e7, 1e7, 0); if (ManBlocked(N, P)) continue; FFLSoldier& S = Men[N]; S.At = Land->Spot(P.X, P.Y); S.D = -U.D; S.bShow = true; S.bGoing = S.bPlan = true; S.Tries = 0; S.Best = 1e9; S.Way.clear(); S.Next = 0; } U.Load.pop_back(); U.Stuck = .42f; if (U.Load.empty()) { U.bLeave = true; U.Stuck = 2.5f; } break; } if (U.Stuck <= 0 && U.Load.size()) U.Stuck = .15f; }
		else if (U.bLeave && U.Speed <= 0) { U.Stuck -= Dt; if (U.Stuck <= 0) { if (Flat(U.At, U.Born) < 90 * M || std::abs(U.At.X) > 900 * M) U.bOut = true; else if (U.Tries < 9) { const double F = Forward(U.Owner); const int32 T = U.Tries; SendMover(I, U.Born, FVector(-F, 0, 0)); U.Tries = T + 1; U.Stuck = 0; } else U.bLeave = false; } }
	}
	if (U.bOut) { U.Pose.bShow = false; return; }
	U.Vel = U.D * U.Speed; StandMover(U, Dt); if (U.Hurt > .3f && bPuff && U.Group >= 0) Stage->Trail(U.At + U.Pose.Rot * FVector(-150, 40, 190), .8f);
}
void FFLReplay::FlyJet(FFLMover& U, float Dt)
{
	const double V = U.Top; FVector Aim = U.Goal; const double Floor = std::max(Land->Ground(U.At.X, U.At.Y), Land->Ground(U.At.X + U.D.X * V, U.At.Y + U.D.Y * V)) + (U.Fired || U.bLeave ? 110 : 75) * M; bool bHunted = false; if (U.Fired && !U.bLeave) for (const FStrike& S : Strikes) bHunted |= S.bOn && !S.bDone && S.To == U.Group && S.To >= 0; const bool bRound = bHunted && Flat(U.At, FVector::ZeroVector) > 550 * M; if (bRound) Aim = FVector(0, U.At.Y * .3, Land->Ground(U.At.X, U.At.Y) + 260 * M); else if (U.Fired && !U.bLeave) Aim = U.At + FVector(U.D.X, U.D.Y, 0).GetSafeNormal() * 800 * M + FVector(0, 0, 160 * M);   // pulls up once it has let go; while it is being shot at it comes round again instead of leaving
	if (!U.bLeave && !bHunted && U.Fired && Flat(U.At, U.Goal) > 1500 * M && FVector::DotProduct(U.D, U.Goal - U.At) < 0 && U.Group >= 0) { const int32 A = U.Group; Home(A); }
	FVector Want = (Aim - U.At).GetSafeNormal(); if (U.At.Z < Floor) Want = (Want + FVector(0, 0, std::min(1., (Floor - U.At.Z) / (60 * M)))).GetSafeNormal();
	const double Most = 58 * M / V * Dt, Off = std::acos(std::clamp(FVector::DotProduct(U.D, Want), -1., 1.)); FVector D = U.D; if (Off > 1e-4) { if (Off > 1.7) Want = (FVector(-U.D.Y, U.D.X, 0) * (FVector::DotProduct(FVector(-U.D.Y, U.D.X, 0), Want) < 0 ? -1. : 1.) + FVector(0, 0, .12)).GetSafeNormal(); D = (U.D + (Want - U.D * FVector::DotProduct(U.D, Want)).GetSafeNormal() * std::tan(std::min(Most, Off))).GetSafeNormal(); }
	if (U.At.Z < Floor && D.Z < 0) D = FVector(D.X, D.Y, std::min(.25, (Floor - U.At.Z) / (90 * M))).GetSafeNormal();   // never lower than this
	if (const double Over = U.At.Z - Floor - 450 * M; !U.bLeave && Over > 0 && D.Z > -.12) D = FVector(D.X, D.Y, std::max(D.Z - 1.2 * Dt, -.12 * std::min(1., Over / (80 * M)))).GetSafeNormal();   // nor does it spiral up out of sight while it waits its turn
	const FVector Pull = (D - U.D) * V / Dt + FVector(0, 0, G); U.Up = FMath::Lerp(U.Up, Pull.GetSafeNormal(), std::min(1.f, 2.6f * Dt)).GetSafeNormal(); U.D = D; U.Vel = D * V; U.At += U.Vel * Dt; U.Pose.bShow = true; U.Pose.Pos = U.At; U.Pose.Rot = FRotationMatrix::MakeFromXZ(D, U.Up).ToQuat(); U.Pose.Body = FQuat::Identity; U.Pose.Rotor += 900 * Dt; if (U.FireAge > 1.2f) U.Pose.bDoors = false;
	if (U.Hurt > .3f && bPuff) Stage->Trail(U.At - D * 500, 1.3f);
	if (U.bLeave && (std::abs(U.At.X) > 2700 * M || std::abs(U.At.Y) > 2700 * M)) { U.bOut = true; U.Pose.bShow = false; }
}
void FFLReplay::FlyHeli(FFLMover& U, float Dt)
{
	FVector To = U.Goal - U.At; const double H = Land->Ground(U.At.X + U.Vel.X * 1.5, U.At.Y + U.Vel.Y * 1.5) + 28 * M; if (U.At.Z < H) To.Z = std::max(To.Z, (H - U.At.Z) * 3); const double L = To.Size(), Top = U.Top; const FVector Want = To.GetSafeNormal() * std::min(Top, std::sqrt(2 * 420 * L) * .9); FVector Acc = (Want - U.Vel) * 1.1; const double A = Acc.Size(); if (A > 620) Acc = Acc * (620 / A);
	U.Vel += Acc * Dt; U.At += U.Vel * Dt + FVector(std::sin(Clock * .9f + U.HalfW) * 6, std::cos(Clock * .7f) * 6, std::sin(Clock * 1.3f) * 5) * Dt * 3; U.Up = FMath::Lerp(U.Up, (Acc * 1.0 + U.Vel * .06 + FVector(0, 0, G)).GetSafeNormal(), std::min(1.f, 2.2f * Dt)).GetSafeNormal();
	const FVector Look = U.Vel.Size2D() > 1800 ? U.Vel : (U.Side - U.At); const double Off = Wrap(YawOf(Look) - YawOf(U.D)); const FVector D = Way(YawOf(U.D) + std::clamp(Off * 1.6, -55., 55.) * Dt); U.D = D; U.Pose.bShow = true; U.Pose.Pos = U.At; U.Pose.Rot = FRotationMatrix::MakeFromXZ(D - U.Up * FVector::DotProduct(D, U.Up), U.Up).ToQuat(); U.Pose.Body = FQuat::Identity; U.Pose.Rotor += 1750 * Dt;
	const double Over = U.At.Z - Land->Ground(U.At.X, U.At.Y); if (bPuff && Over < 55 * M) for (int32 I = 0; I < 3; I++) { const FVector V = Way(Rnd.FRandRange(0, 360)); const FVector P = U.At + V * 900; Stage->Dust(FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + 30), V * 1300 + FVector(0, 0, 60), 1.3f); }
	if (U.Hurt > .3f && bPuff) Stage->Trail(U.At + U.Pose.Rot * FVector(-250, 0, 230), 1.1f);
	if (U.bLeave && std::abs(U.At.X) > 1450 * M) { U.bOut = true; U.Pose.bShow = false; } else if (!U.bLeave && U.Group >= 0) { bool bWanted = false; for (const FBeat& B : Beats) if (B.Now < B.Steps.size() && std::find(B.Uses.begin(), B.Uses.end(), U.Group) != B.Uses.end()) bWanted = true; U.Puff = bWanted ? 0 : U.Puff + Dt; if (U.Puff > 6) { U.Puff = 0; Home(U.Group); } }
}
/** Shot down: burning and out of control all the way to the ground, where it breaks up. */
void FFLReplay::Crash(FFLMover& U, float Dt)
{
	const float Was = U.DeadAge; U.DeadAge += Dt; const bool bHeli = U.Drive == EFLDrive::Heli;
	for (FFLDoom::FLoose& L : U.Bits) { if (L.bRest) continue; L.Vel.Z -= G * Dt; L.Vel *= 1 - .18 * Dt; L.Pos += L.Vel * Dt; L.Turn += L.Spin * Dt; const double Z = Land->Ground(L.Pos.X, L.Pos.Y) + L.Low; if (L.Pos.Z < Z && L.Vel.Z < 0) { L.Pos.Z = Z; if (L.Vel.Z > -260 && L.Vel.Size() < 500) L.bRest = true; L.Vel = FVector(L.Vel.X * .55, L.Vel.Y * .55, L.Vel.Z * -.3); L.Spin *= .55f; } }
	for (const FFLDoom::FLoose& L : U.Bits) { FFLFilm::FRound R; R.Model = L.Model; R.Pos = L.Pos; R.Scale = 1; R.Turn = FQuat(L.Axis, FMath::DegreesToRadians(L.Turn)); R.bTurn = true; R.Char = 1; Rounds.Add(R); }
	if (U.bDown) { if (bPuff && U.DeadAge < 120) { Stage->Burn(U.At + FVector(0, 0, 60), bHeli ? 1.3f : 1.7f); if (U.Bits.size() > 9) for (int32 I = 9; I < 12; I++) if (U.Bits[I].bRest && U.DeadAge < 45) Stage->Burn(U.Bits[I].Pos, .6f); } return; }
	U.Pose.Char = std::min(.34f, U.Pose.Char + Dt * .12f); const float T = U.DeadAge; const double F = std::min(1., T / U.FallT), F2 = F * F, F3 = F2 * F, L = U.FallT;   // sooted, not burnt out: it has only been alight for seconds
	U.At = U.FallAt * (2 * F3 - 3 * F2 + 1) + U.FallV * L * (F3 - 2 * F2 + F) + U.HitAt * (3 * F2 - 2 * F3) + U.HitV * L * (F3 - F2); U.Vel = (U.FallAt - U.HitAt) * ((6 * F2 - 6 * F) / L) + U.FallV * (3 * F2 - 4 * F + 1) + U.HitV * (3 * F2 - 2 * F); U.Pose.Rotor += (bHeli ? 1750 * std::max(.25f, 1 - T * .12f) : 200) * Dt;
	if (bHeli)
	{
		const double Yaw = YawOf(U.D) + U.Spin * std::min(260.f, 70 + 95 * T) * Dt; U.D = Way(Yaw); const double Tip = std::min(1., T * .4); U.Up = (FVector(0, 0, 1) + Way(Yaw * .5 + 40) * .55 * Tip).GetSafeNormal(); U.Pose.Rot = FRotationMatrix::MakeFromXZ(U.D - U.Up * FVector::DotProduct(U.D, U.Up), U.Up).ToQuat();
	}
	else
	{
		U.D = FMath::Lerp(U.D, U.Vel.GetSafeNormal(), std::min(1.f, 2.4f * Dt)).GetSafeNormal(); const double A = U.Spin * std::min(170.f, 14 + 34 * T) * Dt; U.Up = FQuat(U.D, FMath::DegreesToRadians(A)) * U.Up; U.Up = (U.Up - U.D * FVector::DotProduct(U.Up, U.D)).GetSafeNormal(); U.Pose.Rot = FRotationMatrix::MakeFromXZ(U.D, U.Up).ToQuat();   // rolls over slowly at first, then faster and faster
	}
	U.Pose.Pos = U.At; U.Pose.bShow = true; const FVector Back = U.Pose.Rot * FVector(bHeli ? -120 : -480, 0, bHeli ? 210 : 40), Dir = -U.Vel.GetSafeNormal(); Stage->Jet(U.At + Back, (Dir + FVector(0, 0, .15)).GetSafeNormal(), bHeli ? 1.5f : 2.7f); U.Puff += (float)U.Vel.Size() * Dt; const float Every = 330; int32 Most = 10; while (U.Puff > Every && Most--) { U.Puff -= Every; Stage->Trail(U.At + Back + Dir * U.Puff, bHeli ? 2.4f : 2.8f); }
	if (Was < 1.1f && U.DeadAge >= 1.1f) { Stage->Explosion(U.At + Back, 1.1f); Stage->SoundAt(U.At, TEXT("explosion"), .8f, 1.1f); }
	const double Z = Land->Ground(U.At.X, U.At.Y); if (F < 1 && U.At.Z > Z + 60) return;
	const int32 Self = (int32)(&U - &Movers[0]); { std::vector<FFLLand::FDisc> O; Discs(O, Self, -1, true); const FVector Q = Land->Free(U.At, 640, O); if (Flat(Q, U.At) < 30 * M) U.At = FVector(Q.X, Q.Y, Z); }   // never on top of anybody
	U.bDown = true; U.At.Z = Land->Ground(U.At.X, U.At.Y); U.HalfL = bHeli ? 520 : 480; U.HalfW = 250; Cue(ECue::Down, -1, Self, -1, U.At, U.At, 3); Calm = std::max(Calm, Clock + 2.2f); const FVector Go = U.Vel.GetSafeNormal2D(); Bang(U.At + FVector(0, 0, 80), bHeli ? 2.6f : 3.4f); Stage->Wreck(U.At + FVector(0, 0, 80), 2.4f); if (!bHeli) for (int32 I = 1; I < 4; I++) Stage->Explosion(Land->Spot(U.At.X + Go.X * I * 900, U.At.Y + Go.Y * I * 900, 60), 1.9f - .35f * I);   // a fast jet spreads its fire along the ground
	U.D = Go.IsNearlyZero() ? U.D : Go; if (bHeli) { U.Pose.Pos = U.At + FVector(0, 0, 60); U.Pose.Rot = FRotationMatrix::MakeFromXZ(U.D, (FVector(0, 0, .45) + FVector(-U.D.Y, U.D.X, 0) * U.Spin).GetSafeNormal()).ToQuat(); U.Pose.Char = 1; } else U.Pose.bShow = false;
	for (int32 I = 0; I < (bHeli ? 8 : 16); I++) { FFLDoom::FLoose Bit; Bit.Model = FString::Printf(TEXT("Debris_%d"), I % 6); Bit.Pos = U.At + FVector(0, 0, 80); Bit.Vel = Go * Rnd.FRandRange(300, bHeli ? 900 : 3800) + FVector(Rnd.FRandRange(-900, 900), Rnd.FRandRange(-900, 900), Rnd.FRandRange(500, 1500)); Bit.Axis = Rnd.VRand(); Bit.Spin = Rnd.FRandRange(200, 800); Bit.Low = 15; U.Bits.push_back(Bit); }
}
void FFLReplay::StepMan(FFLSoldier& S, int32 I, float Dt)
{
	S.FireAge += Dt; S.Duck = std::max(0.f, S.Duck - Dt); const EFLDo Was = S.Do;
	if (S.bDead) { const float A = S.DeadAge; S.DeadAge += Dt; if (S.Blast.Size() > 1 && A < 1.f) { const FVector P = S.At + FVector(S.Blast.X, S.Blast.Y, 0) * Dt * (1 - A); if (!ManBlocked(I, P)) { S.At.X = P.X; S.At.Y = P.Y; } } S.At.Z = Land->Ground(S.At.X, S.At.Y) + std::max(0., S.Blast.Z * S.DeadAge - .5 * G * S.DeadAge * S.DeadAge); S.Since += Dt; return; }
	if (!S.bShow) return;
	if (S.Do == EFLDo::Chute) { S.At.Z -= 610 * Dt; S.At.X += std::sin(S.Since * .8 + S.Seed) * 12 * Dt; S.Since += Dt; if (S.At.Z <= Land->Ground(S.At.X, S.At.Y)) { S.At = Land->Spot(S.At.X, S.At.Y); S.Old = EFLDo::Chute; S.OldSince = S.Since; S.Do = EFLDo::Kneel; S.Since = 0; S.bGoing = false; const int32 A = S.Group; const double F = Forward(S.Owner); const int32 N = I % 10; SendMan(I, FVector(Groups[A].Post.X + F * 11 * M, Groups[A].Post.Y + ((N % 3 - 1) * 17 + (N / 3 - 1) * 2.1) * M, 0), FVector(F, 0, 0)); } return; }
	double Speed = 0;
	for (const FFLMover& U : Movers) { if (U.bOut || U.bDead || U.Speed < 60 || U.Drive != EFLDrive::Ground || Flat(U.At, S.At) > U.HalfL + 500) continue; const FVector R = S.At - U.At; const double Fore = R.X * U.D.X + R.Y * U.D.Y, Side = -R.X * U.D.Y + R.Y * U.D.X; if (Fore < -U.HalfL || Fore > U.HalfL + 450 || std::abs(Side) > U.HalfW + 90) continue; const FVector D = FVector(-U.D.Y, U.D.X, 0) * (Side < 0 ? -1 : 1), P = S.At + D * 330 * Dt; if (!ManBlocked(I, P)) { S.At = Land->Spot(P.X, P.Y); S.D = D; Speed = 330; } break; }   // out of the way of a vehicle
	if (S.bGoing && S.bPlan && Planner > 0) { Planner--; S.bPlan = false; std::vector<FFLLand::FDisc> O; Discs(O, -1, I, false); if (!Find(S.At, S.Post, 62, O, S.Way) && !Find(S.At, S.Post, 45, {}, S.Way)) { S.bGoing = false; Late++; } S.Next = 0; }
	if (S.bGoing && !S.bPlan)
	{
		while (S.Next + 1 < S.Way.size() && Flat(S.At, S.Way[S.Next]) < 160) S.Next++;
		if (S.Next >= S.Way.size() || Flat(S.At, S.Post) < 45) S.bGoing = false;
		else
		{
			const double Want = (455 + S.Seed % 80) * (S.Duck > 0 ? .8 : 1), Yaw = YawOf(S.Way[S.Next] - S.At); bool bMoved = false;
			for (const double T : {0., 28., -28., 60., -60., 95., -95.}) { const FVector D = Way(Yaw + T), P = S.At + D * Want * Dt; if (ManBlocked(I, P)) continue; S.At = Land->Spot(P.X, P.Y); const double Off = Wrap(YawOf(D) - YawOf(S.D)); S.D = Way(YawOf(S.D) + std::clamp(Off, -420. * Dt, 420. * Dt)); Speed = Want; bMoved = true; break; }
(void)bMoved; double Left = Flat(S.At, S.Way[S.Next]); for (size_t J = S.Next + 1; J < S.Way.size(); J++) Left += Flat(S.Way[J - 1], S.Way[J]); if (Left < S.Best - 60) { S.Best = Left; S.Stuck = 0; } else S.Stuck += Dt; if (S.Stuck > 1.6f) { S.Stuck = 0; S.Best = 1e9; if (++S.Tries > 4 || Flat(S.At, S.Post) < 600) S.bGoing = false; else S.bPlan = true; }
		}
	}
	S.Vel = S.D * Speed; S.Stride += (float)Speed * Dt; const bool bPin = S.Group >= 0 && Groups[S.Group].bPinned; const int32 Kind = S.Seed % 3;
	if (Speed > 0) S.Do = EFLDo::Run; else if (S.Group < 0) S.Do = S.Duck > 0 ? EFLDo::Duck : EFLDo::Stand;
	else { bool bFight = false; for (const FStrike& K : Strikes) if (!K.bDone && K.bOn && (K.From == S.Group || K.To == S.Group)) { bFight = true; if (K.From == S.Group && K.To >= 0 && S.FireAge > .5f) S.Mark = Centre(K.To); else if (K.To == S.Group && K.From >= 0) S.Mark = Centre(K.From); }
		const bool bFired = S.FireAge < .35f; const double Yaw = bFight ? YawOf(S.Mark - S.At) : YawOf(S.PostD) + 14 * std::sin(Clock * .25 + S.Seed), Off = Wrap(Yaw - YawOf(S.D)); S.D = Way(YawOf(S.D) + std::clamp(Off, -200. * Dt, 200. * Dt)); if (S.bLauncher) S.Do = S.Duck > 0 ? EFLDo::Duck : bFired ? EFLDo::KneelFire : EFLDo::Kneel; else if (bPin) S.Do = EFLDo::Prone; else if (S.Duck > 0 && !bFired) S.Do = EFLDo::Duck; else S.Do = Kind == 0 ? (bFired ? EFLDo::ProneFire : EFLDo::Prone) : Kind == 1 ? (bFired ? EFLDo::KneelFire : EFLDo::Kneel) : bFight ? (bFired ? EFLDo::Fire : EFLDo::Aim) : EFLDo::Kneel; }
	if (S.Do == Was) S.Since += Dt; else { S.Old = Was; S.OldSince = S.Since; S.Since = 0; }
}
/** The rest of the war: guns far away, tracers that hit nobody. */
void FFLReplay::Ambient(float Dt)
{
	Boom -= Dt; if (Boom <= 0) { Boom = Rnd.FRandRange(1.6f, 5.f); const double S = Rnd.RandRange(0, 1) ? 1 : -1; const FVector P = Land->Spot(S * Rnd.FRandRange(150, 1300) * M, (Rnd.RandRange(0, 1) ? 1 : -1) * Rnd.FRandRange(480, 1150) * M); Stage->Far(P, Rnd.FRandRange(1.f, 2.f)); Stage->SoundAt(P, TEXT("mortar_impact"), .5f, .7f); }
	Quiet -= Dt; if (Quiet > 0) return; Quiet = Rnd.FRandRange(.12f, .7f); if (Groups.empty()) return;
	const int32 A = Rnd.RandRange(0, (int32)Groups.size() - 1); const FFLGroup& X = Groups[A]; if (!X.bFoot || !Alive(A) || !Settled(A) || X.bPinned) return; const int32 I = X.Members[Rnd.RandRange(0, (int32)X.Members.size() - 1)]; FFLSoldier& S = Men[I]; if (S.bDead || S.bLauncher || S.Duck > 0) return;
	const FVector To = Land->Spot(Forward(X.Owner) * Rnd.FRandRange(110, 190) * M, S.At.Y + Rnd.FRandRange(-60, 60) * M, 60); for (const FFLSoldier& O : Men) if (O.bShow && !O.bDead && Flat(O.At, To) < 700) return; for (const FFLMover& O : Movers) if (!O.bOut && Flat(O.At, To) < 1000) return;
	if (std::abs(To.X - S.At.X) < 80 * M) return; S.FireAge = 0; S.Mark = To; const FVector T = Tip(I), D = (To - T).GetSafeNormal(); Stage->Muzzle(T, D, .13f); Stage->Tracer(T, To, (float)(FVector::Dist(T, To) / 85000), .13f); Stage->SoundAt(T, TEXT("rifle_m16"), .4f, 1.f);
}
void FFLReplay::Step(float Dt)
{
	if (!Stage || !Land || Story.empty()) return; Dt = std::min(Dt, .1f); Clock += Dt; Rounds.Empty(); Puff += Dt; bPuff = Puff > .08f; if (bPuff) Puff = 0; Planner = 3; Gap -= Dt;
	if (std::fmod(Clock, .5f) < Dt) Foresee();
	// the next move of the match begins as soon as nothing it needs is still busy
	int32 Fights = 0; bool bLast = true; for (const FBeat& B : Beats) if (B.Now < B.Steps.size()) { bLast = false; Fights += B.bFight; }
	while (NextBeat < Story.size() && Gap <= 0)
	{
		const FFLMoment& W = Story[NextBeat]; const FL::EAction K = W.Action.Type; std::vector<int32> Need; for (const FL::FEvent& E : W.Events) for (int32 U : {E.Unit, E.Target}) if (U) { const int32 A = GroupOf(U); if (A >= 0) Need.push_back(A); }
		bool bWait = false, bFight = K == FL::EAction::Attack; for (const FL::FEvent& E : W.Events) bFight |= E.Type == FL::EEvent::Damage || E.Type == FL::EEvent::Pin; const bool bFront = K == FL::EAction::Move || (K == FL::EAction::Deploy && W.Action.Pos == FL::FrontPos), bOver = W.After.Phase == FL::EPhase::Over;
		for (const FBeat& B : Beats) if (B.Now < B.Steps.size()) { if ((bFront && B.bFight) || bOver) bWait = true; for (int32 A : B.Uses) if (std::find(Need.begin(), Need.end(), A) != Need.end()) bWait = true; }
		if (bWait || (bFight && Fights >= 3)) break;
		FBeat B; B.Moment = (int32)NextBeat; NextBeat++; Open(B); if (B.Steps.empty()) { for (const std::vector<FL::FUnit>* L : {&W.After.Players[0].Support, &W.After.Players[1].Support, &W.After.Front}) for (const FL::FUnit& U : *L) { const int32 A = GroupOf(U.Uid); if (A >= 0) Groups[A].bPinned = U.Pinned > 0; } continue; }
		Beats.push_back(B); Gap = bFight ? 2.4f : 1.f; Fights += bFight; bLast = false; break;
	}
	for (size_t I = 0; I < Beats.size(); I++) if (Beats[I].Now < Beats[I].Steps.size()) Run(Beats[I], Dt);
	for (size_t I = 0; I < Shots.size(); I++) if (Shots[I].Age >= 0) { FShot S = Shots[I]; Fly(S, Dt); Shots[I] = S; }
	Shots.erase(std::remove_if(Shots.begin(), Shots.end(), [](const FShot& S) { return S.Age < 0; }), Shots.end());
	for (size_t I = 0; I < Movers.size(); I++)
	{
		FFLMover& U = Movers[I]; U.HitAge += Dt; U.FireAge += Dt; if (U.bOut) { U.Pose.bShow = false; continue; }
		if (U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) { if (U.bDead) Crash(U, Dt); else if (U.Drive == EFLDrive::Jet) FlyJet(U, Dt); else FlyHeli(U, Dt); } else { DriveMover(U, (int32)I, Dt); if (U.bDead) for (const FFLDoom::FLoose& L : U.Doom.Loose) { FFLFilm::FRound R; R.Model = L.Model; R.Pos = L.Pos; R.Scale = 1; R.Turn = FQuat(L.Axis, FMath::DegreesToRadians(L.Turn)); R.bTurn = true; R.Char = 1; Rounds.Add(R); } }
	}
	for (size_t I = 0; I < Men.size(); I++) StepMan(Men[I], (int32)I, Dt);
	if (!bKnown && Clock >= Track.size() * Often) { std::vector<FSpot> Now; Now.reserve(Movers.size()); for (const FFLMover& U : Movers) Now.push_back({(float)U.At.X, (float)U.At.Y, (float)U.At.Z, !U.bOut}); while (Clock >= Track.size() * Often) Track.push_back(Now); }
	if (bPuff) for (const FFLGroup& A : Groups) if (A.bHQ && A.Def < A.Max) { const int32 N = std::clamp((A.Max - A.Def) / 4, 0, 4); for (int32 I = 0; I < N; I++) Stage->Burn(Land->Spot(A.Post.X + ((I * 7) % 11 - 5) * M, A.Post.Y + ((I * 5) % 13 - 6) * M, A.Def > 0 ? 60 : 200), A.Def > 0 ? .7f : 1.6f); }
	Ambient(Dt); if (NextBeat >= Story.size() && bLast && Gap <= 0) { Ended += Dt; Winner = Story.back().After.Winner; if (Winner >= 0 && Ended < 6 && bPuff && Rnd.RandRange(0, 5) == 0) { const FVector P = Centre(GroupOf(FL::HQId(1 - Winner))) + FVector(Rnd.FRandRange(-900, 900), Rnd.FRandRange(-900, 900), 0); Bang(P, Rnd.FRandRange(1.2f, 2.2f)); } }
}
void FFLReplay::Watch(std::vector<FFocus>& Out) const
{
	Out.clear();
	for (size_t N = 0; N < Beats.size(); N++)
	{
		const FBeat& B = Beats[N]; if (B.Now >= B.Steps.size()) continue; const FStep& S = B.Steps[B.Now]; FFocus F; F.Beat = (int32)N; F.Age = B.Age; auto Hero = [&](int32 A) { if (A < 0) return; for (int32 I : Groups[A].Members) if (Groups[A].bFoot ? Men[I].bShow && !Men[I].bDead : !Movers[I].bOut && !Movers[I].bDead) { (Groups[A].bFoot ? F.Man : F.Hero) = I; return; } if (Groups[A].bFoot) for (size_t I = 0; I < Movers.size(); I++) if (!Movers[I].Load.empty() && Movers[I].Load[0] == Groups[A].Members[0]) F.Hero = (int32)I; };
		if (S.Kind == EStep::Strike && B.T > 0) { for (int32 I = S.Value; I < S.Value + (int32)S.Len && I < (int32)Strikes.size(); I++) { const FStrike& K = Strikes[I]; if (I == S.Value) { F.From = K.From; F.To = K.To; F.bFight = K.bOn; Hero(K.From >= 0 ? K.From : K.To); } if (K.bOn) for (const FPlan& P : K.Plan) if (P.bKill && !P.bDone && (F.Impact < 0 || P.When - K.T < F.Impact)) { F.Impact = P.When - K.T; F.Hit = AimAt(P.Unit, P.Man, P.Mark); F.Victim = P.Unit; F.bKill = true; } } for (const FShot& X : Shots) if (X.bKill && X.Strike >= S.Value && X.Strike < S.Value + (int32)S.Len) { F.bKill = true; F.Impact = X.Kind == EFly::Tracer || X.Kind == EFly::Arc || X.Kind == EFly::Bomb ? X.Time - X.Age : (float)(FVector::Dist(X.Pos, AimAt(X.Unit, X.Man, X.Mark)) / std::max(1., X.Vel.Size())); F.Hit = AimAt(X.Unit, X.Man, X.Mark); F.Victim = X.Unit; } }
		else { F.From = S.Group; Hero(S.Group); }
		F.bAir = F.From >= 0 && Groups[F.From].bAir; F.A = F.From >= 0 ? Centre(F.From) : FVector::ZeroVector; F.B = F.To >= 0 ? Centre(F.To) : F.A; if (F.From < 0) F.A = F.B; if (F.From >= 0 || F.To >= 0) Out.push_back(F);
	}
	for (size_t I = 0; I < Movers.size(); I++) if (Movers[I].bDead && (Movers[I].Drive == EFLDrive::Jet || Movers[I].Drive == EFLDrive::Heli) && (!Movers[I].bDown || Movers[I].DeadAge < 9)) { FFocus F; F.Hero = F.Victim = (int32)I; F.bAir = F.bKill = F.bFight = true; F.A = F.B = F.Hit = Movers[I].At; F.Impact = Movers[I].bDown ? 0 : 1; F.Beat = 100000 + (int32)I; Out.push_back(F); }
	std::stable_sort(Out.begin(), Out.end(), [](const FFocus& X, const FFocus& Y) { auto W = [](const FFocus& F) { return (F.bFight ? 4 : 0) + (F.bKill ? 3 : 0) + (F.bAir ? 1 : 0) + (F.Beat >= 100000 ? 2 : 0) - F.Age * .02f; }; return W(X) > W(Y); });
}
