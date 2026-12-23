#include "FLDirector.h"
#include <algorithm>
#include <cmath>

static constexpr double M = 100;
static const FVector Sun(.62, -.56, -.40);                    // the way the light falls; the same as in FLTheatre
static double Flat(const FVector& A, const FVector& B) { return std::hypot(A.X - B.X, A.Y - B.Y); }
static FVector Way(double Deg) { const double A = FMath::DegreesToRadians(Deg); return FVector(std::cos(A), std::sin(A), 0); }
static double YawOf(const FVector& D) { return FMath::RadiansToDegrees(std::atan2(D.Y, D.X)); }
static float ZoomFor(double Wide, double Dist, double Lo, double Hi) { return (float)std::clamp(FMath::RadiansToDegrees(2 * std::atan(Wide * .5 / std::max(1., Dist))), Lo, Hi); }

// ---------- the plan ----------
void FFLDirector::Plan(const FFLReplay& Played, const FFLLand* InLand, int32 Seed)
{
	*this = FFLDirector(); Land = InLand; Rnd = FRandomStream(Seed); Side = Rnd.RandRange(0, 1) ? 1 : -1; using ECue = FFLReplay::ECue; const float End = std::max(12.f, Played.Clock); std::vector<FShot> Want;
	auto Pick = [this](std::initializer_list<EShot> L) { return *(L.begin() + Rnd.RandRange(0, (int32)L.size() - 1)); };
	struct FScene { float On = -1, Fire = -1, Done = -1; int32 By = -1, ByMan = -1, From = -1, To = -1, Kills = 0; std::vector<FFLReplay::FCue> Hits; float Size = 0; bool bHQ = false; FVector A = FVector::ZeroVector, B = FVector::ZeroVector; };
	std::vector<FScene> Scenes; float LastDown = -99;
	for (const FFLReplay::FCue& C : Played.Cues)
	{
		if (C.Strike >= 0)
		{
			if ((int32)Scenes.size() <= C.Strike) Scenes.resize(C.Strike + 1); FScene& S = Scenes[C.Strike]; S.From = C.From; S.To = C.To;
			if (C.Kind == ECue::Ready) { S.On = C.When; S.A = C.At; S.B = C.Mark; } else if (C.Kind == ECue::Fire && S.Fire < 0) { S.Fire = C.When; S.By = C.Mover; S.ByMan = C.Man; if (S.A.IsNearlyZero()) S.A = C.At; } else if (C.Kind == ECue::Done) S.Done = C.When;
			else if (C.Kind == ECue::Kill || C.Kind == ECue::Hit || C.Kind == ECue::HQHit) { S.Hits.push_back(C); S.Kills += C.Kind == ECue::Kill; S.bHQ |= C.Kind == ECue::HQHit; S.Size = std::max(S.Size, C.Size); }
		}
		else if (C.Kind == ECue::Crash)
		{
			float Down = C.When + 7; FVector At = C.At; for (const FFLReplay::FCue& D : Played.Cues) if (D.Kind == ECue::Down && D.Mover == C.Mover && D.When >= C.When) { Down = D.When; At = D.At; break; }
			FShot S; if (Down - C.When > 4.6f) { S.Kind = Pick({EShot::Wing, EShot::Wing, EShot::Chase}); S.From = C.When - .9f; S.To = Down - 2.7f; S.Key = C.When; S.Mover = C.Mover; S.Mark = At; S.Rank = 9; Want.push_back(S); }   // beside it as it is hit and burns, then from the ground as it comes down
			S = FShot(); S.Kind = EShot::Fall; S.From = Down - C.When > 4.6f ? Down - 2.7f : C.When - .7f; S.To = Down + 3.2f; S.Key = Down; S.Mover = C.Mover; S.Mark = At; S.Rank = 9 + (Down - LastDown > 25 ? 2 : -2); S.Size = 3; S.bSlow = true; LastDown = Down; Want.push_back(S);
		}
	}
	for (size_t I = 0; I < Scenes.size(); I++)
	{
		const FScene& S = Scenes[I]; if (S.On < 0) continue; const bool bAirBy = S.From >= 0 && Played.Groups[S.From].bAir, bFootBy = S.From >= 0 && Played.Groups[S.From].bFoot, bAirTo = S.To >= 0 && Played.Groups[S.To].bAir, bFootTo = S.To >= 0 && Played.Groups[S.To].bFoot;
		float Rank = 2 + std::min(3, S.Kills) * .7f + (bAirBy ? 1.6f : 0) + (S.bHQ ? 1.2f : 0) + S.Size * .5f + Rnd.FRandRange(0.f, 1.2f); const float Fire = S.Fire >= 0 ? S.Fire : S.On; float Key = -1; const FFLReplay::FCue* Hit = nullptr;
		for (const FFLReplay::FCue& C : S.Hits) if (C.Kind == ECue::Kill || C.Kind == ECue::HQHit) { Hit = &C; break; } if (!Hit && !S.Hits.empty()) Hit = &S.Hits[S.Hits.size() / 2]; if (Hit) Key = Hit->When;
		// whoever fires
		if (S.From >= 0 && (S.By >= 0 || S.ByMan >= 0 || bFootBy))
		{
			FShot A; A.Strike = (int32)I; A.Group = S.From; A.Mover = S.By; A.Man = S.ByMan; A.Key = Fire; A.Rank = Rank; A.Mark = S.B; if (bFootBy && A.Man < 0 && !Played.Groups[S.From].Members.empty()) A.Man = Played.Groups[S.From].Members[Rnd.RandRange(0, (int32)Played.Groups[S.From].Members.size() - 1)];
			A.Kind = bFootBy ? Pick({EShot::Men, EShot::MenBack}) : bAirBy ? Pick({EShot::Chase, EShot::Wing, EShot::SkyUp}) : Pick({EShot::Tank, EShot::Tank, EShot::TankFar}); A.From = Fire - (bAirBy ? 3.4f : 2.1f); A.To = Key > Fire ? std::min(Fire + (bAirBy ? 1.6f : 2.4f), std::max(Fire + .5f, Key - 1.f)) : Fire + 2.6f; Want.push_back(A);
		}
		// whoever is hit
		if (Hit && !bAirTo)
		{
			FShot B; B.Strike = (int32)I; B.Mover = Hit->Mover; B.Man = Hit->Man; B.Group = S.To; B.Mark = Hit->At; B.Source = S.A; B.Key = Key; B.Size = Hit->Size; B.Rank = Rank + (S.Kills > 0 && !bFootTo ? 5.f : 1.5f); float Late = Key; for (const FFLReplay::FCue& C : S.Hits) if (C.When > Late && C.When < Key + 3.5f && C.Kind != ECue::Hit) Late = C.When;
			if (S.Kills > 1 && !bFootTo) { FVector Sum = FVector::ZeroVector; int32 N = 0; for (const FFLReplay::FCue& C : S.Hits) if (C.Kind == ECue::Kill && C.When < Key + 4) { Sum += C.At; N++; } if (N > 1) { B.bMany = true; B.Mark = Sum / N; for (const FFLReplay::FCue& C : S.Hits) if (C.Kind == ECue::Kill && C.When < Key + 4) B.Wide = std::max(B.Wide, Flat(C.At, B.Mark) + 6 * M); } }
			B.Kind = Pick({EShot::Hit, EShot::Hit, EShot::HitFar}); if (bFootTo && B.Size < .5f) B.Kind = EShot::MenBack; B.From = Key - 1.5f; B.To = Late + 2.7f; B.bSlow = S.Kills > 0 && !bFootTo && B.Size >= .8f; Want.push_back(B);
		}
	}
	// troops on their way
	for (const FFLReplay::FCue& C : Played.Cues) if ((C.Kind == ECue::Arrive || C.Kind == ECue::Advance) && C.From >= 0 && !Played.Groups[C.From].Members.empty())
	{
		const FFLGroup& G = Played.Groups[C.From]; if (G.bAir) continue; FShot S; S.Group = C.From; S.Rank = C.Kind == ECue::Arrive ? .8f + Rnd.FRandRange(0.f, .8f) + (C.Size > 1.5f ? 3 : 0) : 1.6f + Rnd.FRandRange(0.f, .8f); (G.bFoot ? S.Man : S.Mover) = G.Members[Rnd.RandRange(0, (int32)G.Members.size() - 1)]; S.Kind = G.bFoot ? EShot::Men : Pick({EShot::Move, EShot::MoveLow});
		if (G.bFoot && C.Kind == ECue::Arrive && C.Size < 1.5f) continue; const float At = C.When + (C.Kind == ECue::Arrive ? (C.Size > 1.5f ? .6f : Rnd.FRandRange(6.f, 18.f)) : Rnd.FRandRange(1.5f, 4.f)); S.From = At; S.To = At + Rnd.FRandRange(3.8f, 5.6f); Want.push_back(S);
	}
	{ FShot W; W.Kind = EShot::Wide; W.From = 0; W.To = 7.5f; W.Rank = 99; Want.push_back(W); W.From = End - 8.5f; W.To = End; W.Rank = 98; W.Mark = Played.Winner >= 0 ? FVector((Played.Winner ? -1 : 1) * 860 * M, 0, 0) : FVector::ZeroVector; W.Size = 2; Want.push_back(W); }
	// the best shots take their time first; what does not fit is left out
	std::stable_sort(Want.begin(), Want.end(), [](const FShot& A, const FShot& B) { return A.Rank > B.Rank; });
	for (FShot S : Want)
	{
		S.From = std::max(0.f, S.From); S.To = std::min(End, S.To); const float Core = S.Key >= 0 ? S.Key : (S.From + S.To) * .5f; bool bOk = true;
		for (const FShot& O : Shots) { if (O.From < Core + (S.Key >= 0 ? 1.1f : .4f) && O.To > Core - .7f) { bOk = false; break; } if (O.To <= Core && O.To > S.From) S.From = O.To; if (O.From >= Core && O.From < S.To) S.To = O.From; }
		if (bOk && S.To - S.From >= 1.75f) Shots.push_back(S);
	}
	auto Sort = [this]() { std::sort(Shots.begin(), Shots.end(), [](const FShot& A, const FShot& B) { return A.From < B.From; }); }; Sort();
	// between them: the shot before lingers a little, the next begins early, and longer waits are filled or left out
	std::vector<FShot> Fill; int32 Kind = Rnd.RandRange(0, 2);
	for (size_t I = 0; I + 1 < Shots.size(); I++)
	{
		FShot &A = Shots[I], &B = Shots[I + 1]; float Hole = B.From - A.To; if (Hole <= .01f) continue; const float Give = std::min(Hole, std::max(0.f, 6.5f - (A.To - A.From)) * .35f); A.To += Give; Hole -= Give; const float Early = std::min(Hole, B.Key >= 0 ? 1.4f : .8f); B.From -= Early; Hole -= Early; if (Hole <= .01f) continue;
		if (Hole < 2.4f) { A.To += Hole * .6f; B.From = A.To; continue; }
		float T = A.To; if (Hole > 8) { const float Keep = Rnd.FRandRange(3.8f, 5.f); Skips.push_back({T + Keep, B.From}); Hole = Keep; }
		const int32 N = Hole > 6.4f ? 2 : 1; for (int32 K = 0; K < N; K++)
		{
			FShot F; F.From = T + Hole * K / N; F.To = T + Hole * (K + 1) / N; F.Rank = 0; F.Kind = EShot::Wide; if (Kind++ % 3 != 0) { std::vector<int32> Who; for (size_t G = 0; G < Played.Groups.size(); G++) { const FFLGroup& X = Played.Groups[G]; if (X.bHQ || X.bAir || X.Members.empty()) continue; float In = -1; for (const FFLReplay::FCue& C : Played.Cues) if (C.Kind == ECue::Arrive && C.From == (int32)G) { In = C.When; break; } if (In < 0 || In + 45 > F.From) continue; const int32 I0 = X.Members[0]; const float Dead = X.bFoot ? (Played.Men[I0].bDead ? Played.Clock - Played.Men[I0].DeadAge : 1e9f) : (Played.Movers[I0].bDead ? Played.Clock - Played.Movers[I0].DeadAge : 1e9f); if (Dead > F.To) Who.push_back((int32)G); }
				if (Who.size()) { F.Group = Who[Rnd.RandRange(0, (int32)Who.size() - 1)]; const FFLGroup& X = Played.Groups[F.Group]; if (X.bFoot) { F.Man = X.Members[0]; F.Kind = EShot::Men; } else { F.Mover = X.Members[0]; F.Kind = EShot::Tank; } } }
			Fill.push_back(F);
		}
		if (Skips.empty() || Skips.back().To != B.From) B.From = T + Hole;
	}
	Shots.insert(Shots.end(), Fill.begin(), Fill.end()); Sort();
	// nothing is held too long: the same thing is then seen from somewhere else
	for (size_t I = 0; I < Shots.size(); I++)
	{
		FShot& A = Shots[I]; const float L = A.To - A.From; if (L < 6.8f || A.Kind == EShot::Fall || (A.Kind == EShot::Wide && I == 0)) continue; FShot B = A; float Cut = A.From + L * Rnd.FRandRange(.42f, .58f); if (A.Key > 0 && std::abs(Cut - A.Key) < 1.6f) Cut = A.Key - A.From > A.To - A.Key ? A.Key - 1.6f : A.Key + 1.6f; if (Cut < A.From + 1.8f || Cut > A.To - 1.8f) continue;
		EShot K = A.Kind; switch (A.Kind) { case EShot::Tank: case EShot::Move: K = Pick({EShot::TankFar, EShot::MoveLow}); break; case EShot::TankFar: case EShot::MoveLow: K = EShot::Tank; break; case EShot::Men: K = EShot::MenBack; break; case EShot::MenBack: K = EShot::Men; break; case EShot::Chase: K = Pick({EShot::Wing, EShot::SkyUp}); break; case EShot::Wing: case EShot::SkyUp: K = EShot::Chase; break; case EShot::Hit: K = EShot::HitFar; break; case EShot::HitFar: K = EShot::Hit; break; default: break; }
		(A.Key >= Cut ? A : B).Kind = K; A.To = B.From = Cut; if (A.Key >= Cut) A.bSlow = false; else B.bSlow = false; Shots.insert(Shots.begin() + I + 1, B);
	}
	int32 Slow = 0; std::vector<FShot*> Big; for (FShot& S : Shots) if (S.bSlow) Big.push_back(&S); std::stable_sort(Big.begin(), Big.end(), [](const FShot* A, const FShot* B) { return A->Rank > B->Rank; }); for (FShot* S : Big) { bool bNear = false; for (FShot* O : Big) if (O != S && O->bSlow && O->Rank > S->Rank && std::abs(O->Key - S->Key) < 20) bNear = true; if (bNear || Slow >= 5) S->bSlow = false; else Slow++; }
	Length = 0; for (const FShot& S : Shots) Length += S.To - S.From + (S.bSlow ? 1.9f : 0);
}
float FFLDirector::Pace(float Clock) const { const FShot* S = Showing(); if (!S || !S->bSlow) return 1; const float A = Clock - S->Key; return A < -.12f || A > 1.05f ? 1.f : A > .75f ? .35f + .65f * (A - .75f) / .3f : .35f; }

// ---------- finding a place for the camera ----------
FFLDirector::FMark FFLDirector::Subject(const FFLReplay& Now, const FShot& S) const
{
	FMark R; if (S.Kind == EShot::Wide) { R.P = Land->Spot(S.Mark.X, S.Mark.Y, 600); return R; }
	if (S.Mover >= 0 && S.Mover < (int32)Now.Movers.size() && !Now.Movers[S.Mover].bOut) { const FFLMover& U = Now.Movers[S.Mover]; R.bAir = (U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) && !U.bDown; R.P = U.At + FVector(0, 0, !R.bAir ? 130 : U.Drive == EFLDrive::Heli ? 210 : 0); R.D = U.D; R.V = R.bAir ? U.Vel : U.D * U.Speed; R.Tall = R.bAir ? 300 : 240; R.Long = R.bAir ? 750 : U.HalfL; return R; }
	if (S.Man >= 0 && S.Man < (int32)Now.Men.size() && Now.Men[S.Man].bShow) { const FFLSoldier& U = Now.Men[S.Man]; const bool bLow = U.bDead || U.Do == EFLDo::Prone || U.Do == EFLDo::ProneFire; R.P = U.At + FVector(0, 0, bLow ? 35 : 115); R.D = U.D; R.V = U.Vel; R.Tall = bLow ? 60 : 180; R.Long = 60; return R; }
	if (S.Mover >= 0 && S.Mark.IsNearlyZero() == false) { R.P = S.Mark; return R; }
	if (S.Man >= 0 && S.Man < (int32)Now.Men.size()) for (const FFLMover& U : Now.Movers) for (int32 I : U.Load) if (I == S.Man) { R.P = U.At + FVector(0, 0, 150); R.D = U.D; R.V = U.D * U.Speed; R.Long = U.HalfL; return R; }
	if (S.Group >= 0 && S.Group < (int32)Now.Groups.size() && Now.Alive(S.Group) > 0) { R.P = Now.Centre(S.Group) + FVector(0, 0, 100); return R; }
	R.P = S.Mark; return R;
}
bool FFLDirector::Seen(const FFLReplay& Now, const FVector& A, const FVector& B, int32 Not) const
{
	if (!Land->Sees(A, B)) return false; const double L = FVector::Dist(A, B); if (L < 1) return true; const FVector D = (B - A) / L;
	for (size_t I = 0; I < Now.Movers.size(); I++) { const FFLMover& U = Now.Movers[I]; if ((int32)I == Not || U.bOut || ((U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) && !U.bDown)) continue; const FVector C = U.At + FVector(0, 0, 130) - A; const double T = FVector::DotProduct(C, D); if (T < 0 || T > L - 300) continue; const FVector P = C - D * T; if (std::hypot(P.X, P.Y) < U.HalfW + 80 && std::abs(P.Z) < 190) return false; }
	return true;
}
/** How good a place this is for the shot; below 0: useless. */
double FFLDirector::Rate(const FFLReplay& Now, const FShot& S, const FMark& X, const FVector& E) const
{
	const double Above = E.Z - Land->Ground(E.X, E.Y); if (Above < 35 || (Above < 700 && !Land->Clear(E.X, E.Y, 90)) || Land->Leafy(E)) return -1;
	for (size_t I = 0; I < Now.Movers.size(); I++) { const FFLMover& U = Now.Movers[I]; if (U.bOut || Above > 420) continue; const FVector C = U.At + U.D * U.Speed * 1.5; if (Flat(U.At, E) < U.HalfL + 120 || Flat(C, E) < U.HalfL + 120) return -1; } for (const FFLSoldier& U : Now.Men) if (U.bShow && Above < 260 && Flat(U.At, E) < 130) return -1;
	if (S.Kind == EShot::Fall && !Land->Sees(E, S.Mark + FVector(0, 0, 250))) return -1;
	if (!Seen(Now, E, X.P, S.Mover)) return -1; double R = 1; if (X.V.Size() > 200 && !Seen(Now, E + (bRide ? X.V * 2. : FVector::ZeroVector), X.P + X.V * 2., S.Mover)) R -= .5; if (!S.Mark.IsNearlyZero() && S.Kind != EShot::Wide && Flat(S.Mark, X.P) > 900 && !Land->Sees(E, S.Mark + FVector(0, 0, 200))) R -= .12;
	const FVector V = (X.P - E).GetSafeNormal(); const double L = FVector::DotProduct(V, Sun.GetSafeNormal()); R += .35 * (1 - std::abs(L)) + (L < 0 ? .12 : 0); if (!LastEye.IsNearlyZero() && Flat(LastEye, E) < 700) R -= .3; return R;
}
void FFLDirector::Set(const FFLReplay& Now, const FShot& Given)
{
	FShot S = Given; if (S.Kind == EShot::Wide && S.Size < 1.5f)   // a wide view of wherever most is going on
	{
		std::vector<FVector> At; for (const FFLMover& U : Now.Movers) if (!U.bOut && U.Pose.bShow && (U.Drive == EFLDrive::Ground || U.bDown)) At.push_back(U.At); for (const FFLSoldier& U : Now.Men) if (U.bShow) At.push_back(U.At); double Most = -1;
		for (int32 T = 0; T < 6 && !At.empty(); T++) { const FVector C = At[Rnd.RandRange(0, (int32)At.size() - 1)]; double N = Rnd.FRandRange(0.f, 6.f); FVector Sum = FVector::ZeroVector; int32 K = 0; for (const FVector& P : At) if (Flat(P, C) < 170 * M) { N++; Sum += P; K++; } if (N > Most) { Most = N; S.Mark = Sum / K; } }
		Shots[Shot].Mark = S.Mark;
	}
	const FMark X = Subject(Now, S); Age = 0; bRide = false; Drift = FVector::ZeroVector; LastEye = Eye; double Best = -9; FVector At = X.P + FVector(-1500, 600, 700); float Lens = 40; const double Facing = YawOf(X.D); FVector Hold = At - X.P; bool bRode = false;
	auto Try = [&](const FVector& E, float F, bool bR) { bRide = bR; double R = Rate(Now, S, X, E); if (R > 0) R += Rnd.FRandRange(0.f, .55f); if (R > Best) { Best = R; At = E; Lens = F; Hold = E - X.P; bRode = bR; } };
	auto Around = [&](double Deg, double Dist, double Up) { const FVector P = X.P + Way(Deg) * Dist * M; return FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + Up * M); }; auto R = [&](double A, double B) { return (double)Rnd.FRandRange((float)A, (float)B); }; const double Hand = Rnd.RandRange(0, 1) ? 1 : -1;
	const int32 Tries = 56;
	for (int32 I = 0; I < Tries && (Best < 1.45 || I < 24); I++)
	{
		const double W = I < 36 ? 1 : 1.6, Sd = I % 4 ? Hand : -Hand; const bool bMoves = X.V.Size() > 250;
		switch (S.Kind)
		{
		case EShot::Tank: case EShot::Move: { const int32 K = Rnd.RandRange(0, 3); if (K == 0) Try(Around(Facing + Sd * R(150, 172), R(9, 13) * W, R(3, 4.4)), 46, bMoves); else Try(Around(Facing + Sd * (K == 1 ? R(18, 48) : R(70, 118)), R(10, 19) * W, R(.6, 2.6)), (float)R(34, 48), bMoves && I % 3); break; }
		case EShot::MoveLow: Try(Around(Facing + Sd * R(14, 60), R(9, 16) * W + X.V.Size() / M * 1.6, R(.45, .9)), (float)R(32, 44), false); break;   // it drives past
		case EShot::TankFar: Try(Around(Facing + Sd * R(10, 75), R(55, 105) * W, R(1.2, 6)), 0, false); break;
		case EShot::Men: Try(Around(Facing + Sd * R(35, 125), R(3.4, 6.5) * W, R(.7, 1.6)), (float)R(34, 46), bMoves); break;
		case EShot::MenBack: Try(Around(Facing + Sd * R(145, 176), R(3.2, 5.5) * W, R(1.3, 2.0)), (float)R(42, 55), bMoves); break;
		case EShot::Chase: if (X.bAir) { const FVector Rt(-X.D.Y, X.D.X, 0); Try(X.P - X.D * R(19, 30) * M + Rt * Sd * R(2, 11) * M + FVector(0, 0, R(2, 7) * M), (float)R(48, 62), true); } else Try(Around(Facing + 160 * Sd, 14, 4), 48, bMoves); break;
		case EShot::Wing: if (X.bAir) { const FVector Rt(-X.D.Y, X.D.X, 0); Try(X.P + X.D * R(-4, 16) * M + Rt * Sd * R(15, 24) * M + FVector(0, 0, R(-3, 4) * M), (float)R(44, 58), true); } else Try(Around(Facing + 90 * Sd, 14, 2), 45, bMoves); break;
		case EShot::SkyUp: { const FVector P = X.P + X.V * R(1.2, 3.4) + FVector(-X.D.Y, X.D.X, 0) * Sd * R(50, 240) * M; Try(FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + R(1.4, 2.2) * M), 0, false); break; }
		case EShot::Hit: { const double From = YawOf(S.Source.IsNearlyZero() ? X.D : S.Source - X.P), Far = (S.Size > 1.8f ? 1.9 : S.Man >= 0 ? .75 : 1.) * W * (Now.Groups.size() && S.Group >= 0 && Now.Groups[S.Group].bHQ ? 1.7 : 1.); Try(Around(From + Sd * R(35, 140), R(19, 34) * Far * (S.bMany ? std::clamp(S.Wide / (15 * M), 1.35, 3.2) : 1), S.bMany ? R(2.5, 9) : R(.9, 5.5)), (float)(S.bMany ? R(42, 52) : R(34, 46)), false); break; }
		case EShot::HitFar: { const double From = YawOf(S.Source.IsNearlyZero() ? X.D : S.Source - X.P); Try(Around(From + Sd * R(20, 150), R(75, 150) * W, R(2, 14)), 0, false); break; }
		case EShot::Fall: { const FVector C = S.Mark, In = (C - X.P).GetSafeNormal2D(); const double A = YawOf(In) + Sd * R(20, 130); const FVector P = C + Way(A) * R(65, 120) * M; Try(FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + R(1.5, 7) * M), 0, false); break; }
		default: { const double Sg = Rnd.RandRange(0, 1) ? 1 : -1; const FVector C = X.P, P = C + FVector(Sg * R(150, 420) * M, R(-260, 260) * M, 0); Try(FVector(P.X, P.Y, std::max(Land->Ground(P.X, P.Y), Land->Ground(C.X, C.Y)) + R(22, 85) * M), (float)R(38, 52), false); break; }
		}
	}
	if (Best < 0) { const FVector P = X.P + Way(Facing + 140 * Hand) * 34 * M; At = FVector(P.X, P.Y, std::max(Land->Ground(P.X, P.Y), X.P.Z) + 9 * M); if (Land->Leafy(At)) At.Z = std::max(At.Z, Land->Ground(P.X, P.Y) + 27 * M); Lens = 44; Hold = At - X.P; bRode = X.bAir; }   // nowhere good: from a little above
	Eye = At; Off = Hold; Fov = Lens; bRide = bRode; Look = X.P; bFirst = true;
	const FVector V = (Look - Eye).GetSafeNormal2D(), Rt(-V.Y, V.X, 0); const int32 K = Rnd.RandRange(0, 3); const double Sp = S.Kind == EShot::Wide ? 420 : S.Kind == EShot::Men || S.Kind == EShot::MenBack ? 22 : 45; Drift = K == 0 ? V * Sp : K == 1 ? Rt * Sp : K == 2 ? Rt * -Sp : S.Kind == EShot::Wide ? FVector(0, 0, 260) : V * -Sp * .6;
}
void FFLDirector::Shake(const FFLReplay& Now, float Dt, FFLLens& Out, double Hand)
{
	if (Heard > Now.Cues.size()) Heard = 0; for (; Heard < Now.Cues.size(); Heard++) { const FFLReplay::FCue& C = Now.Cues[Heard]; const bool bBig = C.Kind == FFLReplay::ECue::Hit || C.Kind == FFLReplay::ECue::HQHit || C.Kind == FFLReplay::ECue::Down || C.Kind == FFLReplay::ECue::Fire; if (!bBig || Now.Clock - C.When > .5f) continue; const double D = FVector::Dist(C.At, Out.Eye) / M; Jolt = std::min(2.2f, Jolt + (float)(C.Size * (C.Kind == FFLReplay::ECue::Fire ? 5 : 24) / (D + 12))); }
	Time += Dt; Jolt *= std::exp(-Dt * 3.4f); const double T = Time, H = Hand * Out.Fov / 45, J = Jolt * Out.Fov / 45 * (Out.Fov < 25 ? 1.4 : 1); const FVector V = Out.Look - Out.Eye; const double L = V.Size(); if (L < 1) return; const FVector F = V / L, Rt = FVector(-F.Y, F.X, 0).GetSafeNormal(), Up = FVector::CrossProduct(F, Rt);
	const double A = H * (std::sin(T * 1.1) * .5 + std::sin(T * 2.7 + 1) * .3 + std::sin(T * 5.3 + 2) * .12) + J * std::sin(T * 61) * .7, B = H * (std::sin(T * 1.4 + 3) * .5 + std::sin(T * 3.1) * .25 + std::sin(T * 6.1 + 1) * .12) + J * std::sin(T * 47 + 1);
	Out.Look = Out.Eye + (F + Rt * FMath::DegreesToRadians(A) + Up * FMath::DegreesToRadians(B)) * L; Out.Roll = (float)(H * std::sin(T * .8) * .6 + J * std::sin(T * 39) * .5);
}
void FFLDirector::Film(const FFLReplay& Now, float Dt, FFLLens& Out)
{
	if (Shots.empty() || !Land) return; int32 At = Shot; if (At < 0 || Now.Clock < Shots[At].From || Now.Clock >= Shots[At].To) { At = 0; while (At + 1 < (int32)Shots.size() && Shots[At + 1].From <= Now.Clock) At++; }
	Out.bCut = At != Shot; if (Out.bCut) { Shot = At; Set(Now, Shots[At]); }
	const FShot& S = Shots[Shot]; Age += Dt; FMark X = Subject(Now, S); if (Out.bCut) bHeld = false; else if (!bHeld && FVector::Dist(X.P, Held) > 25 * M) bHeld = true; if (bHeld) { X.P = Held; X.V = FVector::ZeroVector; X.bAir = false; } else Held = X.P;   // gone from one moment to the next: the camera stays where it was
	const bool bWide = S.Kind == EShot::Wide, bMan = S.Kind == EShot::Men || S.Kind == EShot::MenBack;
	if (bRide) { const FVector Goal = X.P + Off, To = Goal; if (bFirst) Eye = To; else Eye = X.bAir ? To + FVector(std::sin(Age * .9) * 60, std::cos(Age * .7) * 60, std::sin(Age * 1.2) * 40) : FMath::Lerp(Eye, To, std::min(1.f, Dt * 5)) + X.V * Dt * .8; Off += Drift * Dt * .5; }
	else Eye += Drift * Dt;
	const double Floor = Land->Ground(Eye.X, Eye.Y) + (X.bAir && bRide ? 500 : bMan ? 45 : 40); if (Eye.Z < Floor) Eye.Z = Floor; if (bRide && !X.bAir && !Land->Clear(Eye.X, Eye.Y, 60)) Eye.Z += 260 * Dt;
	// a little room in front of whatever is moving, and a hit is kept in the middle
	const double Dist = std::max(100., FVector::Dist(Eye, X.P)); FVector Want = X.P; if (!bWide && S.Kind != EShot::Hit && S.Kind != EShot::HitFar && S.Kind != EShot::Fall) Want += X.D * std::min(Dist * .13, X.Long * 1.2 + 80); if (S.Kind == EShot::Tank || S.Kind == EShot::Chase) Want.Z += X.Tall * .15; if (S.Kind == EShot::Hit && S.Mover >= 0) Want.Z += 90; if (S.bMany) Want = FMath::Lerp(Want, S.Mark + FVector(0, 0, 150), .92f);
	if (bWide) Want = Look + FVector::ZeroVector; else if (S.Kind == EShot::Fall && X.bAir) { const float Left = S.Key - Now.Clock; if (Left < 1.2f && Left > 0) Want = FMath::Lerp(X.P, S.Mark, .25f * (1 - Left / 1.2f)); }
	const float Quick = X.bAir ? 14.f : S.Kind == EShot::Hit || S.Kind == EShot::HitFar ? 2.5f : 5.f; const FVector Had = (Look - Eye).GetSafeNormal(); Look = bFirst ? Want : FMath::Lerp(Look, Want, std::min(1.f, Dt * Quick));
	if (!bFirst && !bRide) { const FVector Now2 = (Look - Eye).GetSafeNormal(); const double Swing = std::acos(std::clamp(FVector::DotProduct(Had, Now2), -1., 1.)), Most = FMath::DegreesToRadians(std::clamp(Fov > 0 ? Fov * 2.2 : 70., 60., 110.)) * Dt; if (Swing > Most) Look = Eye + (Had * (1 - Most / Swing) + Now2 * (Most / Swing)).GetSafeNormal() * FVector::Dist(Look, Eye); }   // nobody can swing a film camera faster than this
	bFirst = false;
	float F = Fov; if (F <= 0) F = ZoomFor(S.Kind == EShot::SkyUp ? 48 * M : S.Kind == EShot::Fall ? (X.bAir ? 60 : 46) * M : S.Kind == EShot::HitFar ? (S.bMany ? 58 : 27) * M : 17 * M, Dist, 7, 50); else if (!bWide && !X.bAir) F *= 1 - std::min(.10f, Age * .013f); if (Out.bCut || Fov > 0) Out.Fov = F; else Out.Fov = FMath::Lerp(Out.Fov, F, std::min(1.f, Dt * 4));
	Out.Eye = Eye; Out.Look = Look; Out.Focus = (float)(bWide ? 60000 : Dist); Out.Stop = bWide ? 16 : bMan ? 2.8f : Fov <= 0 ? 5.6f : 4; Out.Roll = 0; Shake(Now, Dt, Out, bWide ? .05 : bMan ? .42 : X.bAir ? .30 : Fov <= 0 ? .28 : .16);
}

// ---------- from above ----------
void FFLDirector::EnterCommand(const FFLLens& W) { const FVector D = W.Look - W.Eye; FVector P = W.Look; if (D.Z < -1 && std::abs(D.Z) > D.Size() * .05) P = W.Eye + D * ((W.Eye.Z - 1000) / -D.Z); Over = FVector(std::clamp(P.X, -950 * M, 950 * M), std::clamp(P.Y, -600 * M, 600 * M), 0); OverV = FVector::ZeroVector; High = HighTo = 15000; Turn = 0; }
void FFLDirector::Command(const FFLReplay& Now, const FFLHands& H, float Dt, FFLLens& Out)
{
	(void)Now; HighTo = std::clamp(HighTo * std::pow(.86, H.Wheel), 2200., 62000.); High += (HighTo - High) * std::min(1.f, Dt * 7); Turn += H.TurnX; const FVector F = Way(Turn + 90 * -1), R(-F.Y, F.X, 0);   // north is up
	const double Sp = High * (H.bFast ? 2.6 : 1.2); OverV = FMath::Lerp(OverV, (F * H.Move.X + R * H.Move.Y) * Sp, std::min(1.f, Dt * 9)); Over += OverV * Dt - (R * H.DragX - F * H.DragY) * High * 1.15; Over.X = std::clamp(Over.X, -1000 * M, 1000 * M); Over.Y = std::clamp(Over.Y, -640 * M, 640 * M);
	const double Tip = 38 + 22 * std::clamp((High - 2200) / 24000, 0., 1.), Back = High / std::tan(FMath::DegreesToRadians(Tip)), G = Land->Ground(Over.X, Over.Y); const FVector P(Over.X, Over.Y, G); Out.Look = P; Out.Eye = P - F * Back + FVector(0, 0, High); Out.Eye.Z = std::max(Out.Eye.Z, Land->Ground(Out.Eye.X, Out.Eye.Y) + 1000); Out.Fov = 38; Out.Roll = 0; Out.Focus = 60000; Out.Stop = 22; Out.bCut = false;
}

// ---------- anywhere ----------
void FFLDirector::EnterFree(const FFLLens& W) { FreeAt = W.Eye; FreeV = FVector::ZeroVector; const FVector D = (W.Look - W.Eye).GetSafeNormal(); Yaw = YawOf(D); Tilt = FMath::RadiansToDegrees(std::asin(std::clamp(D.Z, -1., 1.))); Zoom = ZoomTo = std::clamp((double)W.Fov, 25., 65.); Tail = TailMan = -1; }
void FFLDirector::Follow(const FFLReplay& Now)
{
	if (Following()) { Tail = TailMan = -1; return; } const double T = FMath::DegreesToRadians(Tilt); const FVector D = Way(Yaw) * std::cos(T) + FVector(0, 0, std::sin(T)); double Best = .985;
	auto Try = [&](const FVector& P, int32 I, int32 J) { const FVector V = P - FreeAt; const double L = V.Size(); if (L < 100 || L > 1500 * M) return; const double C = FVector::DotProduct(V / L, D) - L / (400000 * M); if (C > Best) { Best = C; Tail = I; TailMan = J; TailWas = P; } };
	for (size_t I = 0; I < Now.Movers.size(); I++) if (!Now.Movers[I].bOut) Try(Now.Movers[I].At, (int32)I, -1); for (size_t I = 0; I < Now.Men.size(); I++) if (Now.Men[I].bShow && !Now.Men[I].bDead) Try(Now.Men[I].At, -1, (int32)I);
}
void FFLDirector::Free(const FFLReplay& Now, const FFLHands& H, float Dt, FFLLens& Out)
{
	const double Fine = Zoom / 60; Yaw += H.TurnX * Fine; Tilt = std::clamp(Tilt + H.TurnY * Fine, -88., 80.); ZoomTo = std::clamp(ZoomTo * std::pow(.88, H.Wheel), 6., 75.); Zoom += (ZoomTo - Zoom) * std::min(1.f, Dt * 8);
	const double T = FMath::DegreesToRadians(Tilt), Up = std::max(0., FreeAt.Z - Land->Ground(FreeAt.X, FreeAt.Y)), Sp = std::clamp(700 + Up * .9, 700., 16000.) * (H.bFast ? 4 : 1); const FVector F = Way(Yaw) * std::cos(T) + FVector(0, 0, std::sin(T)), R(-std::sin(FMath::DegreesToRadians(Yaw)), std::cos(FMath::DegreesToRadians(Yaw)), 0);
	FreeV = FMath::Lerp(FreeV, (F * H.Move.X + R * H.Move.Y + FVector(0, 0, H.Move.Z)) * Sp, std::min(1.f, Dt * 7)); FVector To = FreeAt + FreeV * Dt;
	if (Tail >= 0) { if (Now.Movers[Tail].bOut) Tail = -1; else { const FVector P = Now.Movers[Tail].At; To += P - TailWas; TailWas = P; } } if (TailMan >= 0) { const FVector P = Now.Men[TailMan].At; To += P - TailWas; TailWas = P; }
	To.X = std::clamp(To.X, -1450 * M, 1450 * M); To.Y = std::clamp(To.Y, -1450 * M, 1450 * M); To.Z = std::clamp(To.Z, Land->Ground(To.X, To.Y) + 60, 700 * M); const double Over2 = To.Z - Land->Ground(To.X, To.Y); if (Over2 < 700 && !Land->Clear(To.X, To.Y, 45) && Land->Clear(FreeAt.X, FreeAt.Y, 45)) { FreeV = FVector::ZeroVector; To = FVector(FreeAt.X, FreeAt.Y, To.Z); }   // not through a wall
	FreeAt = To; Out.Eye = FreeAt; Out.Look = FreeAt + F * 3000; Out.Fov = (float)Zoom; Out.Roll = 0; Out.Focus = 60000; Out.Stop = 22; Out.bCut = false;
}
