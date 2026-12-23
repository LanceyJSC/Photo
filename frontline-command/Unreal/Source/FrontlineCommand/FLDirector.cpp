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
	std::vector<FLoss> Losses; std::vector<FScene> Scenes;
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
			// beside it as it is hit and burns, then from the ground as it comes down
			const float Fell = Down - C.When, Over2 = Fell > 2.6f ? std::max(C.When + 1.2f, Down - 2.7f) : C.When; FShot S; if (Fell > 2.6f) { S.Kind = Pick({EShot::Wing, EShot::Wing, EShot::Chase}); S.From = C.When - 1.6f; S.To = Over2; S.Key = C.When; S.Lo = C.When - .7f; S.Hi = C.When + 1.1f; S.Mover = C.Mover; S.Mark = At; S.Rank = 108; Want.push_back(S); }
			S = FShot(); S.Kind = EShot::Fall; S.From = Fell > 2.6f ? Over2 : C.When - 1.2f; S.To = Down + 3.2f; S.Key = Down; S.Lo = Fell > 2.6f ? std::max(Over2, Down - 1.4f) : C.When - .7f; S.Hi = Fell > 2.6f ? Down + 1.3f : C.When + 1.2f; S.Mover = C.Mover; S.Mark = At; S.Rank = Fell > 2.6f ? 90.f : 106.f; S.Size = 3; S.bSlow = true; Want.push_back(S);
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
		if (Hit && !bAirTo && (bFootTo || !S.Kills))
		{
			FShot B; B.Strike = (int32)I; B.Mover = Hit->Mover; B.Man = Hit->Man; B.Group = S.To; B.Mark = Hit->At; B.Source = S.A; B.Key = Key; B.Size = Hit->Size; B.Rank = Rank + (S.Kills > 0 && !bFootTo ? 5.f : 1.5f); float Late = Key; for (const FFLReplay::FCue& C : S.Hits) if (C.When > Late && C.When < Key + 3.5f && C.Kind != ECue::Hit) Late = C.When;
			B.Kind = Pick({EShot::Hit, EShot::Hit, EShot::HitFar}); if (bFootTo && B.Size < .5f) B.Kind = EShot::MenBack; B.From = Key - 1.5f; B.To = Late + 2.7f; B.bSlow = S.Kills > 0 && !bFootTo && B.Size >= .8f; Want.push_back(B);
		}
	}
	// every vehicle that is destroyed: these shots come before everything else
	std::vector<FFLReplay::FCue> Dead; for (const FFLReplay::FCue& C : Played.Cues) if (C.Kind == ECue::Kill && C.Mover >= 0) { const FFLMover& U = Played.Movers[C.Mover]; if (U.Drive == EFLDrive::Fixed) continue; Losses.push_back({C.When, U.Drive == EFLDrive::Ground ? C.At : C.At, C.Mover}); if (U.Drive == EFLDrive::Ground) Dead.push_back(C); }
	for (size_t I = 0; I < Dead.size();)
	{
		size_t J = I + 1; while (J < Dead.size() && Dead[J].When - Dead[J - 1].When < (Dead[J].Strike == Dead[I].Strike ? 3.4f : 1.9f) && Dead[J].When - Dead[I].When < 9 && (Dead[J].When - Dead[J - 1].When < 1.05f || Flat(Dead[J].At, Dead[J - 1].At) < 120 * M)) J++;   // what is far apart gets a shot of its own if there is time for a cut
		const FFLReplay::FCue& C = Dead[I]; FShot B; B.Strike = C.Strike; B.Mover = C.Mover; B.Group = C.To; B.Key = C.When; B.Size = C.Size; B.Rank = 105; B.Lo = C.When - .8f; B.Hi = Dead[J - 1].When + 1.f; B.From = C.When - 1.7f; B.To = Dead[J - 1].When + 2.8f; B.bSlow = B.Size >= .8f; B.Kind = Pick({EShot::Hit, EShot::Hit, EShot::HitFar});
		FVector Sum = FVector::ZeroVector; for (size_t K = I; K < J; K++) Sum += Dead[K].At; B.Mark = Sum / (double)(J - I); if (C.Strike >= 0 && C.Strike < (int32)Scenes.size()) B.Source = Scenes[C.Strike].A; Want.push_back(B); I = J;
	}
	// troops on their way
	for (const FFLReplay::FCue& C : Played.Cues) if ((C.Kind == ECue::Arrive || C.Kind == ECue::Advance) && C.From >= 0 && !Played.Groups[C.From].Members.empty())
	{
		const FFLGroup& G = Played.Groups[C.From]; if (G.bAir) continue; FShot S; S.Group = C.From; S.Rank = C.Kind == ECue::Arrive ? .8f + Rnd.FRandRange(0.f, .8f) + (C.Size > 1.5f ? 3 : 0) : 1.6f + Rnd.FRandRange(0.f, .8f); (G.bFoot ? S.Man : S.Mover) = G.Members[Rnd.RandRange(0, (int32)G.Members.size() - 1)]; S.Kind = G.bFoot ? EShot::Men : Pick({EShot::Move, EShot::MoveLow});
		if (G.bFoot && C.Kind == ECue::Arrive && C.Size < 1.5f) continue; const float At = C.When + (C.Kind == ECue::Arrive ? (C.Size > 1.5f ? .6f : Rnd.FRandRange(6.f, 18.f)) : Rnd.FRandRange(1.5f, 4.f)); S.From = At; S.To = At + Rnd.FRandRange(3.8f, 5.6f); Want.push_back(S);
	}
	{ FShot W; W.Kind = EShot::Wide; W.From = 0; W.To = 7.5f; W.Rank = 99; W.Hi = 3.5f; Want.push_back(W); W.From = End - 8.5f; W.To = End; W.Lo = End - 5; W.Hi = End; W.Rank = 98; W.Mark = Played.Winner >= 0 ? FVector((Played.Winner ? -1 : 1) * 860 * M, 0, 0) : FVector::ZeroVector; W.Size = 2; Want.push_back(W); }
	// the best shots take their time first; what does not fit is left out
	std::stable_sort(Want.begin(), Want.end(), [](const FShot& A, const FShot& B) { return A.Rank > B.Rank; });
	for (FShot S : Want)
	{
		S.From = std::max(0.f, S.From); S.To = std::min(End, S.To); if (S.Hi <= S.Lo) { const float Core = S.Key >= 0 ? S.Key : (S.From + S.To) * .5f; S.Lo = Core - .7f; S.Hi = Core + (S.Key >= 0 ? 1.1f : .4f); } S.Lo = std::max(S.Lo, S.From); S.Hi = std::min(S.Hi, S.To); Fit(S);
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
			FShot F; F.From = T + Hole * K / N; F.To = T + Hole * (K + 1) / N; F.Rank = 0; F.Kind = EShot::Wide; if (Kind++ % 3 != 0) { std::vector<int32> Who; for (size_t G = 0; G < Played.Groups.size(); G++) { const FFLGroup& X = Played.Groups[G]; if (X.bHQ || X.bAir || X.Members.empty()) continue; float In = -1; for (const FFLReplay::FCue& C : Played.Cues) if (C.Kind == ECue::Arrive && C.From == (int32)G) { In = C.When; break; } if (In < 0 || In + 45 > F.From) continue; const int32 I0 = X.Members[0]; const float GoneAt = X.bFoot ? (Played.Men[I0].bDead ? Played.Clock - Played.Men[I0].DeadAge : 1e9f) : (Played.Movers[I0].bDead ? Played.Clock - Played.Movers[I0].DeadAge : 1e9f); if (GoneAt > F.To) Who.push_back((int32)G); }
				if (Who.size()) { F.Group = Who[Rnd.RandRange(0, (int32)Who.size() - 1)]; const FFLGroup& X = Played.Groups[F.Group]; if (X.bFoot) { F.Man = X.Members[0]; F.Kind = EShot::Men; } else { F.Mover = X.Members[0]; F.Kind = EShot::Tank; } } }
			Fill.push_back(F);
		}
		if (Skips.empty() || Skips.back().To != B.From) B.From = T + Hole;
	}
	Shots.insert(Shots.end(), Fill.begin(), Fill.end()); Sort();
	// nothing is held too long: the same thing is then seen from somewhere else
	for (size_t I = 0; I < Shots.size(); I++)
	{
		FShot& A = Shots[I]; const float L = A.To - A.From; if (L < 6.8f || A.Kind == EShot::Fall || (A.Kind == EShot::Wide && I == 0)) continue; FShot B = A; float Cut = A.From + L * Rnd.FRandRange(.42f, .58f); if (A.Key > 0 && std::abs(Cut - A.Key) < 1.6f) Cut = A.Key - A.From > A.To - A.Key ? A.Key - 1.6f : A.Key + 1.6f; if (A.Hi > A.Lo && Cut > A.Lo && Cut < A.Hi) Cut = A.Lo - A.From > A.To - A.Hi ? A.Lo : A.Hi; if (Cut < A.From + 1.9f || Cut > A.To - 1.9f) continue;
		EShot K = A.Kind; switch (A.Kind) { case EShot::Tank: case EShot::Move: K = Pick({EShot::TankFar, EShot::MoveLow}); break; case EShot::TankFar: case EShot::MoveLow: K = EShot::Tank; break; case EShot::Men: K = EShot::MenBack; break; case EShot::MenBack: K = EShot::Men; break; case EShot::Chase: K = Pick({EShot::Wing, EShot::SkyUp}); break; case EShot::Wing: case EShot::SkyUp: K = EShot::Chase; break; case EShot::Hit: K = EShot::HitFar; break; case EShot::HitFar: K = EShot::Hit; break; default: break; }
		(A.Key >= Cut ? A : B).Kind = K; A.To = B.From = Cut; if (A.Key >= Cut) A.bSlow = false; else B.bSlow = false; Shots.insert(Shots.begin() + I + 1, B);
	}
	int32 Slow = 0; std::vector<FShot*> Big; for (FShot& S : Shots) if (S.bSlow) Big.push_back(&S); std::stable_sort(Big.begin(), Big.end(), [](const FShot* A, const FShot* B) { return A->Rank > B->Rank; }); for (FShot* S : Big) { bool bNear = false; for (FShot* O : Big) if (O != S && O->bSlow && O->Rank > S->Rank && std::abs(O->Key - S->Key) < 20) bNear = true; if (bNear || Slow >= 5) S->bSlow = false; else Slow++; }
	for (const FLoss& L : Losses) for (FShot& S : Shots) if (L.When >= S.From && L.When < S.To) S.Loss.push_back(L);
	Length = 0; for (const FShot& S : Shots) Length += S.To - S.From + (S.bSlow ? 1.9f : 0);
}
/** Finds room for a shot among those already chosen, which give way as far as they can. */
bool FFLDirector::Fit(FShot S)
{
	const bool bLoss = S.Rank >= 100;
	for (size_t I = 0; I < Shots.size(); I++) { const FShot O = Shots[I]; if (O.Hi <= S.Lo || O.Lo >= S.Hi) continue; if (!bLoss || O.Rank < 100) return false;
		{	// far apart, and with a second between them: a cut from one to the other
			const bool bAfter = S.Lo >= O.Lo; const FShot &E = bAfter ? O : S, &L = bAfter ? S : O; const float Ended = E.Hi - 1, First = L.Lo + .75f, Gap = First - Ended; if (Gap > .95f && Flat(E.Mark, L.Mark) > 120 * M) { const float Cut = Ended + Gap * .62f; FShot &A = bAfter ? Shots[I] : S, &B = bAfter ? S : Shots[I]; A.Hi = A.To = Cut; B.Lo = B.From = Cut; continue; }
		}
		// two losses at once: one shot has to show both
		FShot A = O.Rank >= S.Rank ? O : S; const FShot& B = O.Rank >= S.Rank ? S : O; A.Lo = std::min(A.Lo, B.Lo); A.Hi = std::max(A.Hi, B.Hi); A.From = std::min(A.From, A.Lo); A.To = std::max(A.To, A.Hi + .5f); S = A; Shots.erase(Shots.begin() + I); I = (size_t)-1; }
	for (const FShot& O : Shots) { if (O.Lo < S.Lo && O.Hi > S.From) S.From = O.Hi; if (O.Lo > S.Lo && O.Lo < S.To) S.To = O.Lo; }
	if (!bLoss) { for (const FShot& O : Shots) { if (O.Lo < S.Lo && O.To > S.From) S.From = std::min(S.Lo, O.To); if (O.Lo > S.Lo && O.From < S.To) S.To = std::max(S.Hi, O.From); } if (S.To - S.From < 2.1f) return false; for (const FShot& O : Shots) if (O.From < S.To && O.To > S.From) return false; }
	for (size_t I = 0; I < Shots.size(); I++) { FShot& O = Shots[I]; if (O.Lo < S.Lo && O.To > S.From) O.To = S.From; if (O.Lo > S.Lo && O.From < S.To) O.From = S.To; }
	Shots.push_back(S); return true;
}
float FFLDirector::Pace(float Clock) const { const FShot* S = Showing(); if (!S || !S->bSlow) return 1; const float A = Clock - S->Key; return A < -.12f || A > 1.05f ? 1.f : A > .75f ? .35f + .65f * (A - .75f) / .3f : .35f; }

// ---------- finding a place for the camera ----------
FFLDirector::FMark FFLDirector::Subject(const FFLReplay& Now, const FShot& S) const
{
	FMark R; if (S.Kind == EShot::Wide) { R.P = Land->Spot(S.Mark.X, S.Mark.Y, 600); return R; }
	if (S.Mover >= 0 && S.Mover < (int32)Now.Movers.size() && !Now.Movers[S.Mover].bOut) { const FFLMover& U = Now.Movers[S.Mover]; R.bAir = (U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) && !U.bDown; R.P = U.At + FVector(0, 0, !R.bAir ? 130 : U.Drive == EFLDrive::Heli ? 210 : 0); R.D = U.D; R.V = R.bAir ? U.Vel : U.D * U.Speed; R.Tall = R.bAir ? 300 : 240; R.Long = R.bAir ? (U.Model == TEXT("H6K") || U.Model == TEXT("B1B") ? 2300 : U.Drive == EFLDrive::Jet ? 950 : 750) : U.HalfL; R.P -= R.V * Behind; return R; }
	if (S.Man >= 0 && S.Man < (int32)Now.Men.size() && Now.Men[S.Man].bShow) { const FFLSoldier& U = Now.Men[S.Man]; const bool bLow = U.bDead || U.Do == EFLDo::Prone || U.Do == EFLDo::ProneFire; R.P = U.At + FVector(0, 0, bLow ? 35 : 115); R.D = U.D; R.V = U.Vel; R.Tall = bLow ? 60 : 180; R.Long = 60; R.P -= R.V * Behind; return R; }
	if (S.Mover >= 0 && S.Mark.IsNearlyZero() == false) { R.P = S.Mark; return R; }
	if (S.Man >= 0 && S.Man < (int32)Now.Men.size()) for (const FFLMover& U : Now.Movers) for (int32 I : U.Load) if (I == S.Man) { R.P = U.At + FVector(0, 0, 150); R.D = U.D; R.V = U.D * U.Speed; R.Long = U.HalfL; return R; }
	if (S.Group >= 0 && S.Group < (int32)Now.Groups.size() && Now.Alive(S.Group) > 0) { R.P = Now.Centre(S.Group) + FVector(0, 0, 100); return R; }
	R.P = S.Mark; return R;
}
/** Is what the shot is about on the field at all, now and for most of the shot? */
bool FFLDirector::There(const FFLReplay& Now, const FShot& S) const
{
	if (S.Kind == EShot::Wide || !S.Loss.empty() || S.Kind == EShot::Fall) return true; if (S.Mover >= 0 && S.Mover < (int32)Now.Movers.size()) { if (Now.Movers[S.Mover].bOut) return false; int32 N = 0, Gone = 0; if (Ahead) for (float T = S.From; T < S.To; T += .5f) { FVector P; N++; Gone += !Ahead->Where(S.Mover, T, P); } return Gone * 3 <= N; }
	if (S.Man >= 0 && S.Man < (int32)Now.Men.size()) { if (Now.Men[S.Man].bShow) return true; for (const FFLMover& U : Now.Movers) for (int32 I : U.Load) if (I == S.Man) return true; return false; }
	if (S.Mover >= (int32)Now.Movers.size() || S.Man >= (int32)Now.Men.size() || S.Group >= (int32)Now.Groups.size()) return false;   // not even called up yet
	return S.Group >= 0 ? Now.Alive(S.Group) > 0 : !S.Mark.IsNearlyZero();
}
bool FFLDirector::Seen(const FFLReplay& Now, const FVector& A, const FVector& B, int32 Not) const
{
	if (!Land->Sees(A, B)) return false; const double L = FVector::Dist(A, B); if (L < 1) return true; const FVector D = (B - A) / L;
	for (size_t I = 0; I < Now.Movers.size(); I++) { const FFLMover& U = Now.Movers[I]; if ((int32)I == Not || U.bOut || ((U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) && !U.bDown)) continue; const FVector C = U.At + FVector(0, 0, 130) - A; const double T = FVector::DotProduct(C, D); if (T < 0 || T > L - 300) continue; const FVector P = C - D * T; if (std::hypot(P.X, P.Y) < U.HalfW + 80 && std::abs(P.Z) < 190) return false; }
	return true;
}
/** How good a place this is for the shot; -99: useless. Lens: how wide the lens is, widened if the losses need it. */
double FFLDirector::Rate(const FFLReplay& Now, const FShot& S, const FMark& X, const FVector& E, float& Lens, bool& bFits) const
{
	const double Above = E.Z - Land->Ground(E.X, E.Y); bFits = true; if (Above < 35 || (Above < 700 && !Land->Clear(E.X, E.Y, 90)) || Land->Leafy(E)) return -99;
	for (size_t I = 0; I < Now.Movers.size(); I++) { const FFLMover& U = Now.Movers[I]; if (U.bOut || Above > 420) continue; const FVector C = U.At + U.D * U.Speed * 1.5; if (Flat(U.At, E) < U.HalfL + 120 || Flat(C, E) < U.HalfL + 120) return -99; if (!bRide && Ahead && U.Drive == EFLDrive::Ground && Flat(U.At, E) < 14000) for (float T = S.From + .5f; T < S.To; T += .5f) { FVector P; if (Ahead->Where((int32)I, T, P) && Flat(P, E) < U.HalfL + 150) return -99; } }
	for (const FFLSoldier& U : Now.Men) if (U.bShow && Above < 260 && Flat(U.At, E) < 130) return -99;
	if (S.Kind == EShot::Fall && !Land->Sees(E, S.Mark + FVector(0, 0, 250))) return -99;
	if (!Seen(Now, E, X.P, S.Mover)) return -99; double R = 1; if (!S.Mark.IsNearlyZero() && S.Kind != EShot::Wide && Flat(S.Mark, X.P) > 900 && !Land->Sees(E, S.Mark + FVector(0, 0, 200))) R -= .12;
	const double F = Lens > 0 ? Lens : 20; const FVector Aside = E - X.P; FVector P;
	// how it goes on: the subject stays in sight, and the camera does not have to swing round to follow it
	if (Ahead && S.Mover >= 0 && S.Kind != EShot::Wide)
	{
		const FVector Up = X.P - Now.Movers[S.Mover].At; int32 N = 0, Hid = 0; double Most = 0; FVector Was = FVector::ZeroVector;
		for (float T = S.From; T < S.To; T += .5f) { if (!Ahead->Where(S.Mover, T, P)) break; P += Up; const FVector Eye1 = bRide ? P + Aside : E, V = P - Eye1; N++; if (N % 2 && !Land->Sees(Eye1, P)) Hid++; const FVector D = V.GetSafeNormal(); if (!Was.IsNearlyZero()) Most = std::max(Most, FMath::RadiansToDegrees(std::acos(std::clamp(FVector::DotProduct(D, Was), -1., 1.))) * 2); Was = D; }
		if (N) R -= 1.6 * Hid / (N * .5 + .5); const double Easy = X.bAir ? 15 : std::min(14., F * .35); if (Most > Easy) R -= (Most - Easy) * (X.bAir ? .035 : .06);
	}
	else if (X.V.Size() > 200 && !Seen(Now, E + (bRide ? X.V * 2. : FVector::ZeroVector), X.P + X.V * 2., S.Mover)) R -= .5;
	// every loss while the shot runs has to be seen
	if (!S.Loss.empty())
	{
		FVector Mean = FVector::ZeroVector, Was = FVector::ZeroVector; std::vector<FVector> Dirs; float When = 0; for (const FLoss& L : S.Loss)
		{
			FVector From = E; if (bRide && Ahead && Ahead->Where(S.Mover, L.When, P)) From = P + (X.P - Now.Movers[S.Mover].At) + Aside; const FVector To = L.At + FVector(0, 0, 150); FVector Next; const bool bNext = Ahead && Ahead->Where(L.Mover, L.When + .6f, Next); if (bRide) Next = L.At; if (!Land->Sees(From, To) || !Land->Sees(From, L.At + FVector(0, 0, 60)) || (bNext && !Land->Sees(From, Next + FVector(0, 0, 150)))) R -= 3; else if (!bRide) for (const FFLMover& U : Now.Movers) { if (U.bOut || (int32)(&U - &Now.Movers[0]) == L.Mover || (U.Drive != EFLDrive::Ground && U.Drive != EFLDrive::Fixed)) continue; const FVector A = To - From, C = U.At + FVector(0, 0, 130) - From; const double Len = A.Size(), T = FVector::DotProduct(C, A) / std::max(1., Len); if (T < 0 || T > Len - 300) continue; const FVector Q = C - A * (T / Len); if (std::hypot(Q.X, Q.Y) < U.HalfW + 60 && std::abs(Q.Z) < 170) { R -= 1.2; break; } }
			const FVector D = (To - From).GetSafeNormal(); if (!Was.IsNearlyZero()) { const double Turn2 = FMath::RadiansToDegrees(std::acos(std::clamp(FVector::DotProduct(D, Was), -1., 1.))) / std::max(.4f, L.When - When - .3f); if (Turn2 > 16) R -= (Turn2 - 16) * .05; } Was = D; When = L.When; Dirs.push_back(D); Mean += D;
		}
		Mean = Mean.GetSafeNormal(); double Out = 0; for (const FVector& D : Dirs) Out = std::max(Out, FMath::RadiansToDegrees(std::acos(std::clamp(FVector::DotProduct(D, Mean), -1., 1.)))); const double Need = Out * 2 / .66; if (Need > 56) bFits = false; else if (S.Loss.size() > 1) { if (Lens <= 0) Lens = (float)std::clamp(std::max(Need, 9.), 9., 50.); else Lens = std::max(Lens, (float)Need); }
	}
	const FVector V = (X.P - E).GetSafeNormal(); const double L = FVector::DotProduct(V, Sun.GetSafeNormal()); R += .35 * (1 - std::abs(L)) + (L < 0 ? .12 : 0); if (!LastEye.IsNearlyZero() && Flat(LastEye, E) < 700) R -= .3; if (!bRide && (Land->Flats(E) || (S.Kind == EShot::Fall && (std::abs(E.X) > 98000 || std::abs(E.Y) > 62000)))) R -= .9; if (Above < 900 && !Land->Clear(E.X, E.Y, 330)) R -= .7;
	if (!bRide && Above < 900) R -= std::min(.9, .22 * Land->Barred(E, V, Lens > 0 ? Lens : 35));   // nothing may stand across the picture right before the lens
	return R;
}
void FFLDirector::Rehearse(FFLReplay& Now, const FFLReplay& Played)
{
	Ahead = &Played; Shot = -1; for (size_t I = 0; I < Shots.size(); I++) { while (Now.Clock < Shots[I].From && !Now.Over()) Now.Step(1 / 24.f); Shot = (int32)I; if (!There(Now, Shots[I])) { Shots[I].Kind = EShot::Wide; Shots[I].Size = 1; Shots[I].Mover = Shots[I].Man = Shots[I].Group = -1; Shots[I].bSlow = false; } Set(Now, Shots[I]); FShot& S = Shots[I]; S.Eye = Eye; S.Off = Off; S.Drift = Drift; S.Lens = Fov; S.bRide = bRide; S.bPlaced = true; }
	Ahead = nullptr; Shot = -1; LastEye = FVector::ZeroVector;
}
void FFLDirector::Set(const FFLReplay& Now, const FShot& Given)
{
	FShot S = Given; if (S.Kind == EShot::Wide && S.Size < 1.5f)   // a wide view of wherever most is going on
	{
		std::vector<FVector> At; for (const FFLMover& U : Now.Movers) if (!U.bOut && U.Pose.bShow && (U.Drive == EFLDrive::Ground || U.bDown)) At.push_back(U.At); for (const FFLSoldier& U : Now.Men) if (U.bShow) At.push_back(U.At); double Most = -1;
		for (int32 T = 0; T < 6 && !At.empty(); T++) { const FVector C = At[Rnd.RandRange(0, (int32)At.size() - 1)]; double N = Rnd.FRandRange(0.f, 6.f); FVector Sum = FVector::ZeroVector; int32 K = 0; for (const FVector& P : At) if (Flat(P, C) < 170 * M) { N++; Sum += P; K++; } if (N > Most) { Most = N; S.Mark = Sum / K; } }
		Shots[Shot].Mark = S.Mark;
	}
	if (S.bPlaced) { const FMark Q = Subject(Now, S); Age = 0; bRide = S.bRide; Off = S.Off; Drift = S.Drift; Fov = S.Lens; Eye = bRide ? Q.P + Off : S.Eye; Look = Q.P; bFirst = true; return; }
	const FMark X = Subject(Now, S); Age = 0; bRide = false; Drift = FVector::ZeroVector; LastEye = Eye; double Best = -50; bool bFit = true; FVector At = X.P + FVector(-1500, 600, 700); float Lens = 40; const double Facing = YawOf(X.D); FVector Hold = At - X.P; bool bRode = false;
	auto Try = [&](const FVector& E, float F, bool bR) { bRide = bR; bool bAll = true; double R = Rate(Now, S, X, E, F, bAll); if (R > -50) R += Rnd.FRandRange(0.f, .55f) - (bAll ? 0 : .5); if (R > Best) { Best = R; bFit = bAll; At = E; Lens = F; Hold = E - X.P; bRode = bR; } };
	auto Around = [&](double Deg, double Dist, double Up) { const FVector P = X.P + Way(Deg) * Dist * M; return FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + Up * M); }; auto R = [&](double A, double B) { return (double)Rnd.FRandRange((float)A, (float)B); }; const double Hand = Rnd.RandRange(0, 1) ? 1 : -1;
	const double Vast = std::max(1., X.Long / 750 * .85); const int32 Tries = Ahead ? (S.Loss.empty() ? 120 : 400) : 56;
	for (int32 I = 0; I < Tries && (Best < 1.45 || I < 24); I++)
	{
		if (S.Loss.size() > 1 && I % 3 == 2) { const FLoss &A = S.Loss.front(), &B = S.Loss.back(); if (Flat(A.At, B.At) > 6000 && !X.bAir) { const bool bTurn = Rnd.RandRange(0, 1) == 1; const FVector N = bTurn ? A.At : B.At, D = N - (bTurn ? B.At : A.At); const FVector P = N + Way(YawOf(D) + Hand * R(6, 24)) * R(22, 48) * M; Try(FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + R(2.5, 9) * M), (float)R(38, 50), false); continue; } }   // over the shoulder of the one towards the other
		const double Rise = I < 80 || I % 2 ? 0 : R(5, 34), W = I < 36 ? 1 : 1 + .3 * (I / 30 % 5), Sd = I % 4 ? Hand : -Hand; const bool bMoves = X.V.Size() > 250;
		switch (S.Kind)
		{
		case EShot::Tank: case EShot::Move: { const int32 K = Rnd.RandRange(0, 3); if (K == 0) Try(Around(Facing + Sd * R(150, 172), R(9, 13) * W, R(3, 4.4)), 46, bMoves); else Try(Around(Facing + Sd * (K == 1 ? R(18, 48) : R(70, 118)), R(10, 19) * W, R(.6, 2.6)), (float)R(34, 48), bMoves && I % 3); break; }
		case EShot::MoveLow: Try(Around(Facing + Sd * R(14, 60), R(9, 16) * W + X.V.Size() / M * 1.6, R(.45, .9)), (float)R(32, 44), false); break;   // it drives past
		case EShot::TankFar: Try(Around(Facing + Sd * R(10, 75), R(55, 105) * W, R(1.2, 6)), 0, false); break;
		case EShot::Men: Try(Around(Facing + Sd * R(35, 125), R(3.4, 6.5) * W, R(.7, 1.6)), (float)R(34, 46), bMoves); break;
		case EShot::MenBack: Try(Around(Facing + Sd * R(145, 176), R(3.2, 5.5) * W, R(1.3, 2.0)), (float)R(42, 55), bMoves); break;
		case EShot::Chase: if (X.bAir) { const FVector Rt(-X.D.Y, X.D.X, 0); Try(X.P - X.D * R(19, 30) * Vast * M + Rt * Sd * R(2, 11) * M + FVector(0, 0, R(2, 7) * M), (float)R(48, 62), true); } else Try(Around(Facing + 160 * Sd, 14, 4), 48, bMoves); break;
		case EShot::Wing: if (X.bAir) { const FVector Rt(-X.D.Y, X.D.X, 0); Try(X.P + X.D * R(-3, 13) * Vast * M + Rt * Sd * R(20, 31) * Vast * M + FVector(0, 0, R(-3, 6) * Vast * M), (float)R(44, 58), true); } else Try(Around(Facing + 90 * Sd, 14, 2), 45, bMoves); break;
		case EShot::SkyUp: { const FVector P = X.P + X.V * R(1.2, 3.4) + FVector(-X.D.Y, X.D.X, 0) * Sd * R(50, 240) * M; Try(FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + R(1.4, 2.2) * M), 0, false); break; }
		case EShot::Hit: { const double From = YawOf(S.Source.IsNearlyZero() ? X.D : S.Source - X.P), Far = (S.Size > 1.8f ? 1.9 : S.Man >= 0 ? .75 : 1.) * W * (Now.Groups.size() && S.Group >= 0 && Now.Groups[S.Group].bHQ ? 1.7 : 1.); Try(Around(From + Sd * R(35, 140), R(19, 34) * Far * (S.Loss.size() > 1 ? 1.5 : 1.), (S.Loss.size() > 1 ? R(2, 9) : R(.9, 5.5)) + Rise), (float)(S.Loss.size() > 1 ? R(40, 50) : R(34, 46)), false); break; }
		case EShot::HitFar: { const double From = YawOf(S.Source.IsNearlyZero() ? X.D : S.Source - X.P); Try(Around(From + Sd * R(20, 150), R(75, 150) * W, R(2, 14) + Rise), 0, false); break; }
		case EShot::Fall: { const FVector C = S.Mark, In = (C - X.P).GetSafeNormal2D(); const double A = YawOf(In) + Sd * R(20, 130); const FVector P = C + Way(A) * R(65, 120) * W * M; Try(FVector(P.X, P.Y, Land->Ground(P.X, P.Y) + (R(1.5, 7) + Rise) * M), 0, false); break; }
		default: { const double Sg = Rnd.RandRange(0, 1) ? 1 : -1; const FVector C = X.P, P = C + FVector(Sg * R(150, 420) * M, R(-260, 260) * M, 0); Try(FVector(P.X, P.Y, std::max(Land->Ground(P.X, P.Y), Land->Ground(C.X, C.Y)) + R(22, 85) * M), (float)R(38, 52), false); break; }
		}
	}
	if (Best <= -50) { const FVector P = X.P + Way(Facing + 140 * Hand) * 34 * M; At = FVector(P.X, P.Y, std::max(Land->Ground(P.X, P.Y), X.P.Z) + 9 * M); if (Land->Leafy(At)) At.Z = std::max(At.Z, Land->Ground(P.X, P.Y) + 27 * M); Lens = 44; Hold = At - X.P; bRode = X.bAir; }   // nowhere good: from a little above
	Shots[Shot].bFits = bFit; Eye = At; Off = Hold; Fov = Lens; bRide = bRode; Look = X.P; bFirst = true;
	const FVector V = (Look - Eye).GetSafeNormal2D(), Rt(-V.Y, V.X, 0); const int32 K = Rnd.RandRange(0, 3); const double Sp = S.Kind == EShot::Wide ? 420 : S.Kind == EShot::Men || S.Kind == EShot::MenBack ? 22 : 45; Drift = K == 0 ? V * Sp : K == 1 ? Rt * Sp : K == 2 ? Rt * -Sp : S.Kind == EShot::Wide ? FVector(0, 0, 260) : V * -Sp * .6;
}
void FFLDirector::Shake(const FFLReplay& Now, float Dt, FFLLens& Out, double Hand)
{
	if (Heard > Now.Cues.size()) Heard = 0; for (; Heard < Now.Cues.size(); Heard++) { const FFLReplay::FCue& C = Now.Cues[Heard]; const bool bBig = C.Kind == FFLReplay::ECue::Hit || C.Kind == FFLReplay::ECue::HQHit || C.Kind == FFLReplay::ECue::Down || C.Kind == FFLReplay::ECue::Fire; if (!bBig || Now.Clock - C.When > .5f) continue; const double D = FVector::Dist(C.At, Out.Eye) / M; Jolt = std::min(1.5f, Jolt + (float)(C.Size * (C.Kind == FFLReplay::ECue::Fire ? 5 : 24) / (D + 12))); }
	Time += Dt; Jolt *= std::exp(-Dt * 3.4f); const double T = Time, H = Hand * Out.Fov / 45, J = Jolt * Out.Fov / 45 * (Out.Fov < 25 ? 1.4 : 1); const FVector V = Out.Look - Out.Eye; const double L = V.Size(); if (L < 1) return; const FVector F = V / L, Rt = FVector(-F.Y, F.X, 0).GetSafeNormal(), Up = FVector::CrossProduct(F, Rt);
	const double A = H * (std::sin(T * 1.1) * .5 + std::sin(T * 2.7 + 1) * .3 + std::sin(T * 5.3 + 2) * .12) + J * std::sin(T * 31) * .5, B = H * (std::sin(T * 1.4 + 3) * .5 + std::sin(T * 3.1) * .25 + std::sin(T * 6.1 + 1) * .12) + J * std::sin(T * 25 + 1) * .7;
	Out.Look = Out.Eye + (F + Rt * FMath::DegreesToRadians(A) + Up * FMath::DegreesToRadians(B)) * L; Out.Roll = (float)(H * std::sin(T * .8) * .6 + J * std::sin(T * 21) * .4);
}
void FFLDirector::Film(const FFLReplay& Now, float Dt, FFLLens& Out)
{
	if (Shots.empty() || !Land) return; int32 At = Shot; if (At < 0 || Now.Clock < Shots[At].From || Now.Clock >= Shots[At].To) { At = 0; while (At + 1 < (int32)Shots.size() && Shots[At + 1].From <= Now.Clock) At++; }
	Out.bCut = At != Shot; if (Out.bCut) { Shot = At; Set(Now, Shots[At]); }
	const FShot& S = Shots[Shot]; Age += Dt; FMark X = Subject(Now, S); if (Out.bCut) bHeld = false; else if (!bHeld && FVector::Dist(X.P, Held) > 25 * M + X.V.Size() * .4) bHeld = true; if (bHeld) { X.P = Held; X.V = FVector::ZeroVector; X.bAir = false; } else Held = X.P;   // gone from one moment to the next: the camera stays where it was
	const bool bWide = S.Kind == EShot::Wide, bMan = S.Kind == EShot::Men || S.Kind == EShot::MenBack;
	if (bRide) { const FVector Goal = X.P + Off, To = Goal; if (bFirst) Eye = To; else Eye = X.bAir ? To + FVector(std::sin(Age * .9) * 60, std::cos(Age * .7) * 60, std::sin(Age * 1.2) * 40) : FMath::Lerp(Eye, To, std::min(1.f, Dt * 5)) + X.V * Dt * .8; Off += Drift * Dt * .5; }
	else Eye += Drift * Dt;
	const double Floor = Land->Ground(Eye.X, Eye.Y) + (X.bAir && bRide ? 500 : bMan ? 45 : 40); if (Eye.Z < Floor) Eye.Z = Floor; if (bRide && !X.bAir && !Land->Clear(Eye.X, Eye.Y, 60)) Eye.Z += 260 * Dt;
	// a little room in front of whatever is moving, and a hit is kept in the middle
	const double Dist = std::max(100., FVector::Dist(Eye, X.P)); FVector Want = X.P; if (!bWide && S.Kind != EShot::Hit && S.Kind != EShot::HitFar && S.Kind != EShot::Fall) Want += X.D * std::min(Dist * .13, X.Long * 1.2 + 80); if (S.Kind == EShot::Tank || S.Kind == EShot::Chase) Want.Z += X.Tall * .15; if (S.Kind == EShot::Hit && S.Mover >= 0) Want.Z += 90; 
	if (S.Loss.size() > (bRide ? 0u : 1u) || (S.Loss.size() == 1 && S.Loss[0].Mover != S.Mover))   // several are lost: all of them in one picture, or from one to the next in good time
	{
		if (!bRide || S.Loss.size() > 1 || S.Loss[0].Mover != S.Mover)
		{
			auto Spot = [&](size_t I) { if (S.Loss[I].Mover == S.Mover) return X.P; if (S.Loss[I].Mover < 0 || S.Loss[I].Mover >= (int32)Now.Movers.size()) return S.Loss[I].At + FVector(0, 0, 150); const FFLMover& U = Now.Movers[S.Loss[I].Mover]; return bRide && !U.bOut && (U.Drive == EFLDrive::Jet || U.Drive == EFLDrive::Heli) ? U.At - U.Vel * Behind : S.Loss[I].At + FVector(0, 0, 150); }; FVector To = Spot(0); if (S.bFits && !bRide) { FVector Sum = FVector::ZeroVector; for (size_t I = 0; I < S.Loss.size(); I++) Sum += (Spot(I) - Eye).GetSafeNormal(); To = Eye + Sum.GetSafeNormal() * FVector::Dist(To, Eye); }
			else for (size_t I = 0; I + 1 < S.Loss.size(); I++) { const float A = S.Loss[I].When + .3f, B = std::max(A + .3f, S.Loss[I + 1].When - .05f), T = std::clamp((Now.Clock - A) / (B - A), 0.f, 1.f); To = FMath::Lerp(To, Spot(I + 1), T * T * (3 - 2 * T)); }
			const float In = S.Kind == EShot::Hit || S.Kind == EShot::HitFar ? 1.f : std::clamp((Now.Clock - S.Loss[0].When + 1.4f) / 1.2f, 0.f, 1.f); Want = FMath::Lerp(Want, To, In * In * (3 - 2 * In));
		}
	}
	if (bWide) Want = Look + FVector::ZeroVector; else if (S.Kind == EShot::Fall && X.bAir) { const float Left = S.Key - Now.Clock; if (Left < 1.2f && Left > 0) Want = FMath::Lerp(X.P, S.Mark, .25f * (1 - Left / 1.2f)); }
	// the camera is a heavy thing on a head that turns smoothly: it follows without lagging behind, never jerks and never whips round
	{
		const FVector To = (Want - Eye).GetSafeNormal(); if (bFirst) { LookD = WantD = To; LookV = FVector::ZeroVector; if (Dt > 0 && X.V.Size() > 1 && !bRide && !bWide && S.Loss.size() < 2) LookV = X.V - LookD * FVector::DotProduct(X.V, LookD), LookV = LookV / Dist; }
		else if (Dt > 1e-4f)
		{
			const double Most = FMath::DegreesToRadians(X.bAir || S.Kind == EShot::Fall ? 42. : 26.), K = X.bAir ? 8 : 4.5; FVector Go = (To - WantD) / Dt; if (Go.Size() > Most) Go = Go * (Most / Go.Size()); const int32 N = 1 + (int32)(Dt / .02f); const double H = Dt / N;
			for (int32 I = 0; I < N; I++) { LookV += ((To - LookD) * K * K + (Go - LookV) * 2 * K) * H; if (LookV.Size() > Most) LookV = LookV * (Most / LookV.Size()); LookD = (LookD + LookV * H).GetSafeNormal(); } WantD = To;
		}
		Look = Eye + LookD * std::max(100., FVector::Dist(Want, Eye));
	}
	bFirst = false;
	float F = Fov; if (F <= 0) F = ZoomFor(S.Kind == EShot::SkyUp ? 48 * M : S.Kind == EShot::Fall ? (X.bAir ? 60 : 46) * M : S.Kind == EShot::HitFar ? 27 * M : 17 * M, Dist, 7, 50); else if (!bWide && !X.bAir) F *= 1 - std::min(.10f, Age * .013f); if (Out.bCut || Fov > 0) Out.Fov = F; else Out.Fov = FMath::Lerp(Out.Fov, F, std::min(1.f, Dt * 4));
	Out.Eye = Eye; Out.Look = Look; Out.Focus = (float)(bWide ? 60000 : Dist); Out.Stop = bWide ? 16 : bMan ? 2.8f : Fov <= 0 ? 5.6f : 4; Out.Roll = 0; Shake(Now, Dt, Out, bWide ? .05 : bMan ? .42 : X.bAir ? .30 : Fov <= 0 ? .28 : .16);
}

// ---------- from above ----------
void FFLDirector::EnterCommand(const FFLReplay& Now, const FFLLens& W)
{
	 const FVector D = W.Look - W.Eye; FVector P = W.Look; if (D.Z < -1 && std::abs(D.Z) > D.Size() * .05) P = W.Eye + D * ((W.Eye.Z - 1000) / -D.Z); Over = FVector(std::clamp(P.X, -950 * M, 950 * M), std::clamp(P.Y, -600 * M, 600 * M), 0); OverV = FVector::ZeroVector; High = HighTo = 15000; Turn = 0;
	double Best = 1e18; FVector To = Over; for (const FFLMover& U : Now.Movers) if (!U.bOut && !U.bDead && U.Drive == EFLDrive::Ground && Flat(U.At, Over) < Best) { Best = Flat(U.At, Over); To = U.At; } for (const FFLSoldier& U : Now.Men) if (U.bShow && !U.bDead && Flat(U.At, Over) < Best) { Best = Flat(U.At, Over); To = U.At; }
	if (Best > 60 * M && Best < 1e17) Over = FVector(std::clamp(To.X, -950 * M, 950 * M), std::clamp(To.Y, -600 * M, 600 * M), 0);   // never an empty field: begins with whoever is nearest
}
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
	if (Tail >= 0) { if (Now.Movers[Tail].bOut) Tail = -1; else { const FVector P = Now.Movers[Tail].At - (Now.Movers[Tail].Drive == EFLDrive::Ground ? Now.Movers[Tail].D * Now.Movers[Tail].Speed : Now.Movers[Tail].Vel) * Behind; To += P - TailWas; TailWas = P; } } if (TailMan >= 0) { const FVector P = Now.Men[TailMan].At - Now.Men[TailMan].Vel * Behind; To += P - TailWas; TailWas = P; }
	To.X = std::clamp(To.X, -1450 * M, 1450 * M); To.Y = std::clamp(To.Y, -1450 * M, 1450 * M); To.Z = std::clamp(To.Z, Land->Ground(To.X, To.Y) + 60, 700 * M); const double Over2 = To.Z - Land->Ground(To.X, To.Y); if (Over2 < 700 && !Land->Clear(To.X, To.Y, 45) && Land->Clear(FreeAt.X, FreeAt.Y, 45)) { FreeV = FVector::ZeroVector; To = FVector(FreeAt.X, FreeAt.Y, To.Z); }   // not through a wall
	FreeAt = To; Out.Eye = FreeAt; Out.Look = FreeAt + F * 3000; Out.Fov = (float)Zoom; Out.Roll = 0; Out.Focus = 60000; Out.Stop = 22; Out.bCut = false;
}
