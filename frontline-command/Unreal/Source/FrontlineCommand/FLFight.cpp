#include "FLFight.h"

namespace
{
constexpr double Half = 900;               // each side stands this far from the middle of the stage: 72 m between them
const FVector Middle(0, 262, 0);           // open ground on the player's side of the trenches
constexpr float High = 700, Hover = 300;   // how high jets and helicopters fly
float Soft(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
bool Flies(EFLMove M) { return M == EFLMove::Hover || M == EFLMove::Pass; }
FQuat Turn(double X, double Y, double Z, float Degrees) { return FQuat(FVector(X, Y, Z), FMath::DegreesToRadians(Degrees)); }
}

void FLStand(const IFLStage& Stage, const FVector& At, const FVector& D, double R, double Q, double Lift, FVector& Pos, float& Slope, float& Lean)
{
	const double F = Stage.Ground(At.X + D.X * R, At.Y), B = Stage.Ground(At.X - D.X * R, At.Y), L = Stage.Ground(At.X, At.Y - Q), O = Stage.Ground(At.X, At.Y + Q);
	Pos = FVector(At.X, At.Y, FMath::Max((F + B) * .5, (L + O) * .5) + Lift); Slope = FMath::RadiansToDegrees(FMath::Atan2(B - F, 2 * R)); Lean = FMath::RadiansToDegrees(FMath::Atan2((O - L) * D.X, 2 * Q));
}

float FFLFight::Pre(int32 I) const { const float Wait = S[I].K.Move == EFLMove::Foot ? .40f : S[I].K.Move == EFLMove::Ground ? .75f : .55f; return I == 0 ? Wait : Wait * .7f; }
float FFLFight::FlightTime(EFLRound R) const { return R == EFLRound::Missile ? .42f : R == EFLRound::Bomb ? .60f : .14f; }

void FFLFight::Begin(IFLStage* InStage, const FSide& A, const FSide& B, bool bLeft, bool bAirDefence, bool bStopped, bool bReturn, bool bPins, bool bQuick, const FVector& CardA, const FVector& CardB, const FVector& Home, const FVector& HomeAt, float InHomeFov, int32 Seed)
{
	*this = FFLFight(); Stage = InStage; Rnd = FRandomStream(Seed); CardPos[0] = CardA; CardPos[1] = CardB; HomePos = Home; HomeLook = HomeAt; HomeFov = InHomeFov; View = Rnd.RandRange(0, 1); bPin = bPins;
	Battery = {TEXT("Launcher"), TEXT("rpg_fire"), TEXT(""), EFLMove::Ground, 1, 0.f, FVector(100, 0, 330), 1.f, EFLRound::Missile, 1.15f};
	const FSide* In[2] = {&A, &B};
	for (int32 I = 0; I < 2; I++)
	{
		Models.Add(In[I]->Model); FState& X = S[I]; X.K = In[I]->K; X.bHQ = In[I]->bHQ; X.bDies = In[I]->bDies; X.Damage = In[I]->Damage; if (!X.bHQ) X.Rig = FFLRigData::For(X.K.Model);
		const bool bOnLeft = (I == 0) == bLeft; X.Dir = FVector(bOnLeft ? 1 : -1, 0, 0); X.Base = Middle - X.Dir * Half; X.Swing = Rnd.RandRange(0, 1) ? 34.f : -26.f;
	}
	auto FireTime = [this](int32 I) { return Pre(I) + (S[I].K.Shots - 1) * S[I].K.Gap + .38f; };
	auto HitTime = [this](int32 Victim, bool bBattery = false, bool bFinal = true) { const FState& V = S[Victim]; const FFLFighter& G = bBattery ? Battery : S[1 - Victim].K; if (bPin && !bBattery) return 2.5f; return FlightTime(G.Round) + .1f + (G.Shots - 1) * G.Gap * .8f + (!bFinal ? .95f : V.bHQ && V.bDies ? 3.2f : V.bDies ? (V.K.Move == EFLMove::Pass || V.K.Move == EFLMove::Hover ? 2.5f : 2.0f) : 1.05f); };
	Shots.Add({EShot::Dive, 0, bQuick ? .35f : .50f});
	if (!bQuick) Shots.Add({EShot::Advance, 0, S[0].K.Move == EFLMove::Foot ? 1.1f : S[0].K.Move == EFLMove::Pass ? 1.4f : 1.75f});
	if (!bQuick && S[0].K.Move != EFLMove::Pass && (S[1].bHQ || S[1].K.Move != EFLMove::Pass)) Shots.Add({EShot::Wide, 0, 1.5f});
	if (bAirDefence) { Models.Add(Battery.Model); Shots.Add({EShot::Launch, 0, bQuick ? 1.0f : 1.35f}); Shots.Add({EShot::Impact, 0, HitTime(0, true, bStopped || !bReturn), true, bStopped || !bReturn}); }
	if (!bAirDefence || !bStopped)
	{
		// a defender that is about to be destroyed gets its shot off first
		const bool bTrade = bReturn && S[1].bDies; Shots.Add({EShot::Fire, 0, FireTime(0)}); if (!bTrade) Shots.Add({EShot::Impact, 1, HitTime(1)});
		if (bReturn) { Shots.Add({EShot::Fire, 1, FireTime(1)}); Shots.Add({EShot::Impact, 0, HitTime(0)}); }
		if (bTrade) Shots.Add({EShot::Impact, 1, HitTime(1)});
	}
	Shots.Add({EShot::Home, 1, 1.35f}); Enter();
}
void FFLFight::Skip() { if (Now() == EShot::Home) return; Index = Shots.Num() - 1; T = 0; Enter(); }

void FFLFight::Enter()
{
	const FShot& Sh = Shots[Index]; FState& W = S[Sh.Who]; T = 0; Puff = 0; Rounds.Empty(); Air.Empty(); bTable = Sh.Kind == EShot::Dive || Sh.Kind == EShot::Home;
	if (Sh.Kind == EShot::Advance || (Sh.Kind == EShot::Fire && Sh.Who == 0 && Index == 1)) Stage->Engine(W.K.Engine, Flies(W.K.Move) ? .8f : .6f);
	if (Sh.Kind == EShot::Fire) W.Fired = 0;
	Still = Sh.Kind == EShot::Fire ? Pre(Sh.Who) + .08f : Sh.Kind == EShot::Launch ? .64f : .62f;
	Gun = Sh.bBattery || Sh.Kind == EShot::Launch ? Battery : Sh.Kind == EShot::Impact ? S[1 - Sh.Who].K : W.K;   // whose rounds are in the air
	if (Sh.Kind == EShot::Launch) S[1].Fired = 0;
	if (Sh.Kind == EShot::Home) { Stage->Engine(FString(), 0); if (!bResults) { bResults = true; Stage->Results(); } }
	if (Sh.Kind == EShot::Impact)   // everything the shooter just fired arrives here
	{
		const bool bAround = bPin && !Sh.bBattery; const int32 N = bAround ? 5 : Gun.Shots; const float Fly = FlightTime(Gun.Round), Every = bAround ? .27f : Gun.Gap * .8f; W.Hits = 0;
		for (int32 I = 0; I < N; I++) Air.Add({FVector::ZeroVector, FVector::ZeroVector, -.1f - I * Every, Fly, Gun.Round == EFLRound::Bomb, false, Sh.Who});
	}
}

FVector FFLFight::Aim(int32 I) const { const FState& X = S[I]; return Pose[I].Pos + FVector(0, 0, X.bHQ ? 70 : X.K.Move == EFLMove::Ground ? 42 : X.K.Move == EFLMove::Foot ? 14 : 0); }
FVector FFLFight::MuzzleOf(int32 I) const
{
	const FState& X = S[I]; const FFLPose& P = Pose[I]; FVector M = X.Rig.bRigged ? X.Rig.Muzzle : X.K.Muzzle;
	if (X.Rig.bRigged) M = X.Rig.Pivot + Turn(0, 0, 1, P.Turret) * (M - X.Rig.Pivot);
	return FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(M);
}

// ---------- vehicles ----------
void FFLFight::Move(float Dt)
{
	const FShot& Sh = Shots[Index];
	for (int32 I = 0; I < 2; I++)
	{
		FState& X = S[I]; FFLPose& P = Pose[I]; const bool bMine = Sh.Who == I; X.FireAge += Dt; X.HitAge += Dt; if (X.bDead) X.DeadAge += Dt;
		const FVector D = X.Dir; const float Age = X.FireAge, Hit = X.HitAge, Dead = X.bDead ? X.DeadAge : 0; P.Scale = X.bHQ ? 1.f : X.K.Scale; P.bShow = !bTable;
		const FQuat Face = X.bHQ ? FQuat::Identity : FRotationMatrix::MakeFromXZ(D, FVector::UpVector).ToQuat();
		const float Jolt = X.K.Round == EFLRound::Shell ? 1.f : X.K.Round == EFLRound::Missile ? .35f : .10f;
		// arriving: steady speed, then braking to a halt on the mark
		const float V = X.K.Move == EFLMove::Hover ? 460.f : 300.f, Stop = .80f, Brake = .55f; float Back = 0, Speed = 0;
		if (Sh.Kind == EShot::Advance && bMine)
		{
			if (T < Stop) { Speed = V; Back = V * (Stop - T) + V * Brake * .5f; } else if (T < Stop + Brake) { const float L = Stop + Brake - T; Speed = V * L / Brake; Back = V * L * L / (2 * Brake); }
		}
		const float Rest = Sh.Kind == EShot::Advance && bMine ? T - Stop - Brake : 9.f, Dip = Rest < 0 ? (T > Stop ? Soft((T - Stop) / .22f) : 0) : FMath::Exp(-5 * Rest) * FMath::Cos(11 * Rest);
		if (X.bHQ) { P.Pos = X.Base + FVector(0, 0, Stage->Ground(X.Base.X, X.Base.Y) - 8); P.Rot = Face; P.Char = FMath::Clamp(Dead * .5f, 0.f, .9f); if (X.bDead) { P.Pos.Z -= 26 * Soft((Dead - .9f) / 1.6f); P.Rot = Turn(1, 0, 0, 5 * Soft((Dead - .9f) / 1.6f)) * Face; } continue; }
		if (X.K.Move == EFLMove::Ground || X.K.Move == EFLMove::Foot)
		{
			const bool bFoot = X.K.Move == EFLMove::Foot; const FVector At = X.Base - D * (bFoot ? 0 : Back); const double R = bFoot ? 26 : 70, Q = bFoot ? 26 : 36;
			float Slope, Lean; FLStand(*Stage, At, D, R, Q, bFoot ? -1.0 : 1.2, P.Pos, Slope, Lean);
			const float Shiver = bFoot ? 0 : (Speed > 1 ? .5f : .05f) * FMath::Sin(Clock * 31) * (Dead > 0 ? 0 : 1);
			const float Rock = bFoot ? 0 : Dip * 2.6f - 3.6f * Jolt * FMath::Exp(-4.2f * Age) * FMath::Sin(11 * Age) + 3.2f * FMath::Exp(-4.f * Hit) * FMath::Sin(13 * Hit);
			P.Rot = Face * Turn(0, 1, 0, Slope + Rock + Shiver) * Turn(1, 0, 0, -Lean + 2.f * FMath::Exp(-4.f * Hit) * FMath::Sin(15 * Hit));
			P.Pos -= D * (bFoot ? .4 : 7.0) * Jolt * FMath::Exp(-5.f * Age) * (Age < 90 ? 1 : 0) * FMath::Min(1.f, Age * 25);
			P.Travel = -Back; const float Kick = X.K.Shots > 1 ? 9.f : 46.f; P.Recoil = Age < 5 ? Kick * FMath::Min(1.f, Age * 40) * FMath::Exp((X.K.Shots > 1 ? -28.f : -5.5f) * Age) : 0;
			// the turret looks for its target while the hull arrives, then swings on to it
			const bool bAiming = Sh.Kind == EShot::Fire && bMine, bAimed = X.Fired > 0; P.Turret = bFoot ? 0 : bAimed ? 0 : X.Swing * (bAiming ? 1 - Soft(T / (Pre(I) * .85f)) : 1.f);
			if (X.bDead && !bFoot)
			{
				P.Char = FMath::Clamp(Dead * 3, 0.f, 1.f);
				if (X.Rig.bRigged && X.K.Round == EFLRound::Shell) { const float Land = 1.02f, G = FMath::Min(Dead, Land); P.Pop = FVector(-95 * G, 60 * G, FMath::Max(0.f, 560 * G - 520 * G * G)); P.Tumble = 34 * G * (1 + .6f * FMath::Sin(G * 3)); P.Turret = 70 * G; }
			}
			if (X.bDead && bFoot) P.Char = FMath::Clamp(Dead * 4, 0.f, 1.f);
			if (Speed > 40 && Puff > .05f) for (int32 E = -1; E <= 1; E += 2) Stage->Dust(From(P.Pos, D, -84, E * 37, 5), -D * 46 + FVector(0, 0, 20), .9f * Speed / V);
		}
		else if (X.K.Move == EFLMove::Hover)
		{
			const float Bob = 4 * FMath::Sin(Clock * 1.7f + I); P.Pos = X.Base - D * Back; P.Pos.Z = Hover + Bob + Back * .10f; P.Rotor += Dt * 1700;
			const float Nose = 11 * Speed / V - 9 * Dip + 1.5f * FMath::Sin(Clock * 1.1f); P.Rot = Face * Turn(0, 1, 0, Nose + 2.5f * FMath::Exp(-4.f * Hit) * FMath::Sin(13 * Hit)) * Turn(1, 0, 0, 2.5f * FMath::Sin(Clock * .9f));
			if (X.bDead)   // spins down and crashes
			{
				const float Low = Stage->Ground(P.Pos.X + D.X * 90, P.Pos.Y) + 24, Z = Hover - 260 * Dead * Dead; P.Pos += D * 90 * FMath::Min(1.f, Dead); P.Pos.Z = FMath::Max(Low, Z); P.Char = FMath::Clamp(Dead * 2, 0.f, 1.f); const float Q = X.bCrashed ? X.Fall.X : Dead;
				P.Rot = Face * Turn(0, 0, 1, 330 * Q) * Turn(0, 1, 0, 24 * Q) * Turn(1, 0, 0, 20 * Q); if (Z <= Low && !X.bCrashed) { X.bCrashed = true; X.Fall.X = Dead; Stage->Explosion(P.Pos, 1.7f); Stage->Sound(TEXT("explosion"), 1.f, .75f); }
			}
			else if (Puff > .05f) { const double A = Rnd.FRandRange(0, 6.28f), G = Stage->Ground(P.Pos.X, P.Pos.Y); const FVector O(FMath::Cos(A), FMath::Sin(A), 0); Stage->Dust(FVector(P.Pos.X, P.Pos.Y, G + 6) + O * 60, O * 150 + FVector(0, 0, 14), 1.1f); }
		}
		else
		{
			// aircraft never stop: each shot catches them somewhere along a pass
			const float K = X.K.Speed; double Along = 0; float Alt = High, Bank = 0; bool bSee = !bTable;
			if (Sh.Kind == EShot::Advance && bMine) { Along = (T - .75f) * 2500 * K; Alt = 340 * FMath::Sqrt(X.K.Size) + 60 * T; Bank = -14 * Soft(T - .7f); }
			else if (Sh.Kind == EShot::Fire && bMine) { Along = -500 + T * 620 * K; Bank = 9 * FMath::Sin(T * 1.3f); }
			else if (Sh.Kind == EShot::Fire) { Along = -160 + T * 120; }
			else if (bMine) { Along = -140 + T * 420 * K; Bank = 5; }
			else { Along = Half * 2 + (T - 1.25f) * 2300 * K; Alt = 520; bSee = !bTable && T > .5f; Bank = 16; }
			P.bShow = bSee; P.Pos = X.Base + D * Along + FVector(0, bMine || Sh.Kind == EShot::Fire ? 0 : -60, Alt); P.Rot = Face * Turn(1, 0, 0, Bank) * Turn(0, 1, 0, 2 * FMath::Exp(-4.f * Hit) * FMath::Sin(17 * Hit));
			if (X.bDead) { P.Pos.Z -= 85 * Dead * Dead; P.Rot = P.Rot * Turn(0, 1, 0, 11 * Dead) * Turn(1, 0, 0, 75 * Dead * Dead); P.Char = FMath::Clamp(Dead, 0.f, .9f); if (Dead > 1.75f && !X.bCrashed) { X.bCrashed = true; Stage->Explosion(P.Pos, 2.2f); Stage->Sound(TEXT("explosion"), 1.f, .8f); } if (X.bCrashed) P.bShow = false; }
		}
		if (P.bShow && X.bDead && Puff > .05f && !X.bCrashed) Stage->Burn(P.Pos + FVector(0, 0, Flies(X.K.Move) ? 0 : X.K.Move == EFLMove::Foot ? 8 : 34), X.K.Move == EFLMove::Foot ? .45f : 1.f);
		else if (P.bShow && X.bCrashed && X.K.Move == EFLMove::Hover && Puff > .05f) Stage->Burn(P.Pos, 1.f);
	}
	if (Sh.Kind == EShot::Launch)   // the battery stands well behind the defender
	{
		FFLPose& P = Pose[2]; const FVector D = S[1].Dir; float Slope, Lean; FLStand(*Stage, S[1].Base - D * 60, D, 70, 36, 1.2, P.Pos, Slope, Lean); P.Scale = Battery.Scale; const float Age = S[1].Fired ? T - .45f : 9.f;
		P.Rot = FRotationMatrix::MakeFromXZ(D, FVector::UpVector).ToQuat() * Turn(0, 1, 0, Slope - 1.8f * FMath::Exp(-4.f * Age) * FMath::Sin(11 * Age)) * Turn(1, 0, 0, -Lean); P.bShow = true; Pose[0].bShow = Pose[1].bShow = false;
		if (!S[1].Fired && T >= .45f)
		{
			S[1].Fired = 1; const FVector M = FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(Battery.Muzzle), Up = (D * .85 + FVector(0, 0, .53)).GetSafeNormal();
			Stage->Muzzle(M, Up, 1.1f); Stage->Sound(Battery.Fire, 1.f, .85f); Air.Add({M, M + Up * 1500, 0.f, .85f, false, true, 0}); for (int32 A = 0; A < 10; A++) { const double R = A * PI / 5; Stage->Dust(P.Pos - D * 60 + FVector(0, 0, 8), FVector(FMath::Cos(R), FMath::Sin(R), .2) * 120, 1.4f); }
		}
	}
	else Pose[2].bShow = false;
	for (int32 I = 0; I < 2; I++) if (S[I].bHQ && S[I].bDead && !bTable && Puff > .05f) Stage->Burn(Pose[I].Pos + FVector(Rnd.FRandRange(-60, 60), Rnd.FRandRange(-30, 30), 80), 1.4f);
}

// ---------- shooting ----------
void FFLFight::Shoot(int32 I, int32 N)
{
	FState& X = S[I]; const int32 O = 1 - I; X.FireAge = 0; const FVector M = MuzzleOf(I) + (X.K.Round == EFLRound::Missile && X.K.Shots > 1 ? FVector(0, (N - 1) * 9, (N % 2) * 8) : FVector::ZeroVector), To = Aim(O) + FVector(Rnd.FRandRange(-16, 16), Rnd.FRandRange(-22, 22), Rnd.FRandRange(-10, 14)), D = (To - M).GetSafeNormal();
	if (X.K.Round == EFLRound::Shell || X.K.Round == EFLRound::Bullet) { const bool bArc = FCString::Strcmp(X.K.Model, TEXT("Howitzer")) == 0; const FVector Out = bArc ? (X.Dir * .914 + FVector(0, 0, .407)) : D; Stage->Muzzle(M, Out, X.K.Flash); Stage->Tracer(M, bArc ? M + Out * 1400 : To, bArc ? .3f : .22f, X.K.Flash); if (X.K.Round == EFLRound::Shell) for (int32 A = 0; A < 14; A++) { const double R = A * PI / 7; const FVector V(FMath::Cos(R), FMath::Sin(R), 0); const FVector G = FVector(M.X, M.Y, 0) - X.Dir * 40 + V * 24; Stage->Dust(FVector(G.X, G.Y, Stage->Ground(G.X, G.Y) + 6), V * 130 + FVector(0, 0, 12), .9f); } }
	else
	{
		const bool bBomb = X.K.Round == EFLRound::Bomb, bJet = X.K.Move == EFLMove::Pass; if (!bBomb) Stage->Muzzle(M, X.Dir, X.K.Flash * (bJet ? .5f : 1.f));
		Air.Add({M, bBomb ? M + X.Dir * 260 - FVector(0, 0, 330) : bJet ? M + X.Dir * 2300 - FVector(0, 0, 330) : M + X.Dir * 900 + FVector(0, 0, X.K.Move == EFLMove::Foot ? 170 : 640), 0.f, bBomb ? .9f : .75f, bBomb, true, O});
	}
	if (N == 0 || X.K.Gap > .15f) Stage->Sound(X.K.Fire, X.K.Move == EFLMove::Foot ? .8f : 1.f, 1.f);   // machine gun recordings already hold the whole burst
}
void FFLFight::Strike(int32 I, int32 N, int32 Total)
{
	FState& X = S[I]; const FFLFighter& A = Gun; const bool bLast = N == Total - 1; FVector P = Aim(I) + FVector(Rnd.FRandRange(-20, 20), Rnd.FRandRange(0, 26), Rnd.FRandRange(-12, 14));
	if (bPin && !Shots[Index].bBattery)   // shells falling all round: loud and close, but nothing is hit
	{
		const double Q = N * 2.4 + 1.1; P = S[I].Base + FVector(FMath::Cos(Q) * 150, FMath::Sin(Q) * 105, 0); P.Z = Stage->Ground(P.X, P.Y) + 14; Stage->Explosion(P, .95f); Stage->Sound(TEXT("explosion"), .85f, 1.05f); X.HitAge = .10f; X.Hits = N + 1;
		for (int32 E = 0; E < 8; E++) { const double R = E * PI / 4; Stage->Dust(P, FVector(FMath::Cos(R), FMath::Sin(R), .5) * 95, 1.3f); }
		return;
	}
	if (A.Round == EFLRound::Bullet) { Stage->Spark(P, A.Move == EFLMove::Foot ? .7f : 1.1f); if (N % 2 == 0) X.HitAge = .06f; if (N == 0) Stage->Sound(TEXT("explosion_grenade"), .5f, 1.2f); if (bLast) { Stage->Explosion(P, .6f); Stage->Sound(TEXT("explosion"), .7f, 1.1f); } }
	else { Stage->Explosion(P, (A.Round == EFLRound::Shell ? 1.05f : 1.25f) * (X.K.Move == EFLMove::Foot && !X.bHQ ? .7f : 1.f)); X.HitAge = 0; Stage->Sound(TEXT("explosion"), 1.f, 1.f); }
	X.Hits = N + 1;
}

// ---------- the camera ----------
void FFLFight::Film(float Dt)
{
	const FShot& Sh = Shots[Index]; const int32 I = Sh.Who; const FState& X = S[I]; const FFLPose& P = Pose[I]; const FVector D = X.Dir; const double Z = X.K.Size; const float Len = Sh.Len, U = T / Len; Bars = bTable ? 0.f : 1.f; Fov = 46;
	const FVector Ground = FVector(X.Base.X, X.Base.Y, 0) + FVector(0, 0, Stage->Ground(X.Base.X, X.Base.Y)); const EFLMove M = X.bHQ ? EFLMove::Ground : X.K.Move;
	switch (Sh.Kind)
	{
	case EShot::Dive: { const float E = FMath::Square(U); Cam = FMath::Lerp(HomePos, CardPos[0] + FVector(0, 120, 135), E); Look = FMath::Lerp(HomeLook, CardPos[0], FMath::Min(1.f, E * 1.6f)); Fov = FMath::Lerp(HomeFov, 48.f, E); Bars = Soft(U); break; }
	case EShot::Home: { const float E = Soft((T - .45f) / (Len - .45f)); const FVector C = CardPos[1]; Cam = FMath::Lerp(C + FVector(0, 330, 370) - FVector(0, 18, 22) * T, HomePos, E); Look = FMath::Lerp(C, HomeLook, E); Fov = FMath::Lerp(50.f, HomeFov, E); Bars = 1 - Soft(U * 2); break; }
	case EShot::Advance:
		if (M == EFLMove::Ground) { Cam = From(Ground, D, 330 * Z, 300 * Z, 24 + 6 * U); Look = From(P.Pos, D, 40, 0, 40); Fov = 40 - 3 * U; }
		else if (M == EFLMove::Foot) { Cam = From(Ground, D, -170 + 34 * U, 78 - 8 * U, 50 - 6 * U); Look = From(Ground, D, 420, -20, 20); Fov = 42; }
		else if (M == EFLMove::Hover) { Cam = From(Ground, D, 420, 330, 28 + 14 * U); Look = From(P.Pos, D, 0, 0, -20); Fov = 48 - 4 * U; }
		else { Cam = From(Ground, D, 60, 120, 26); Look = P.Pos - FVector(0, 0, 90); Fov = 62; }
		break;
	case EShot::Wide:   // from behind the attacker, looking across the whole field at the other side
	{
		const bool bFoot = M == EFLMove::Foot, bUp = M == EFLMove::Hover; const FVector To = Aim(1); Cam = From(P.Pos, D, (bFoot ? -250 : bUp ? -760 : -640 * Z) + 60 * U, bFoot ? 84 : 250, bFoot ? 62 : bUp ? 130 : 128 * Z); Look = FMath::Lerp(P.Pos + FVector(0, 0, 30), To, bFoot ? .16 : .30); Fov = 38; break;
	}
	case EShot::Fire:
	{
		const float Punch = X.FireAge < 2 ? 5 * X.K.Flash * FMath::Exp(-7 * X.FireAge) : 0; const FVector To = Aim(1 - I);
		if (M == EFLMove::Ground) { if (View == 0) { Cam = From(P.Pos, D, (-460 + 30 * U) * Z, 150 * Z, 112 * Z); Look = FMath::Lerp(From(P.Pos, D, 90, 0, 56), To, Flies(S[1 - I].K.Move) && !S[1 - I].bHQ ? .20 : .55); Fov = 30; } else { Cam = From(P.Pos, D, (400 - 18 * U) * Z, 215 * Z, 24 * Z); Look = From(P.Pos, D, 30, 0, X.K.Round == EFLRound::Missile ? 78 : 52); Fov = 40; } }
		else if (M == EFLMove::Foot) { if (View == 0) { Cam = From(P.Pos, D, -130 + 8 * U, 46, 46); Look = From(P.Pos, D, 600, -10, 26); Fov = 38; } else { Cam = From(P.Pos, D, 150, 84, 24); Look = From(P.Pos, D, 6, 0, 20); Fov = 38; } }
		else if (M == EFLMove::Hover) { if (View == 0) { Cam = From(P.Pos, D, -640 + 30 * U, 230, 96); Look = FMath::Lerp(P.Pos, To, .35); Fov = 38; } else { Cam = From(P.Pos, D, 380, 250, -110); Look = From(P.Pos, D, 10, 0, -6); Fov = 42; } }
		else { if (View == 0) { Cam = From(P.Pos, D, -250 * Z + 40 * U, 95 * Z, 48 * Z); Look = From(P.Pos, D, 330, 0, X.K.Round == EFLRound::Bomb ? -130 : -40); } else { Cam = From(P.Pos, D, 190 * Z, 145 * Z, -34 * Z); Look = From(P.Pos, D, 0, 0, -12); } Fov = 54; }
		Fov += Punch; break;
	}
	case EShot::Launch:
	{
		const FVector G = S[1].Dir; Cam = From(FVector(Pose[2].Pos), G, 285, 185, 34 + 10 * U); const FVector Tube = From(FVector(Pose[2].Pos), G, 8, 0, 66); Look = Rounds.Num() ? FMath::Lerp(Tube, Rounds[0].Pos, FMath::Clamp((T - .45f) * 3.f, 0.f, .95f)) : Tube; Fov = 62; break;
	}
	case EShot::Impact:
		if (X.bHQ) { Cam = From(Ground, D, 430 + 16 * U, 320, 44 + 20 * U); Look = From(Ground, D, 0, 0, 84); Fov = 46; }
		else if (M == EFLMove::Ground) { if (View == 0) { Cam = From(Ground, D, 330 * Z, (300 - 20 * U) * Z, 26 + 8 * U); Look = From(P.Pos, D, 6, 0, 52 + 12 * U); Fov = 40; } else { Cam = From(Ground, D, (-430 + 20 * U) * Z, 190 * Z, 104 * Z); Look = From(P.Pos, D, 160, 0, 40); Fov = 36; } }
		else if (M == EFLMove::Foot) { Cam = From(Ground, D, 190, 180 - 10 * U, 32 + 6 * U); Look = From(Ground, D, 0, 0, 26); Fov = 40; }
		else if (M == EFLMove::Hover) { Cam = From(X.Base + FVector(0, 0, Hover), D, 330, 330, -180 + 16 * U); Look = P.Pos; Fov = 46; }
		else { Cam = From(X.Base + D * (-140 + T * 420 * X.K.Speed) + FVector(0, 0, High), D, 60 * Z, 215 * Z, 34); Look = FMath::Lerp(X.Base + D * (-140 + T * 420 * X.K.Speed) + FVector(0, 0, High), P.Pos, .8); Fov = 52; }
		break;
	}
	if (bTable) { Fade = Sh.Kind == EShot::Dive ? FMath::Clamp((T - Len + .13f) / .12f, 0.f, 1.f) : FMath::Clamp(1 - T / .16f, 0.f, 1.f); return; }
	Cam.Z = FMath::Max(Cam.Z, (double)Stage->Ground(Cam.X, Cam.Y) + 13); Cam += FVector(FMath::PerlinNoise1D(Clock * .9f), FMath::PerlinNoise1D(Clock * 1.1f + 7), FMath::PerlinNoise1D(Clock * 1.3f + 3)) * 3;   // hand held
	const bool bFirst = Shots[Index - 1].Kind == EShot::Dive, bLast = Shots[Index + 1].Kind == EShot::Home; Fade = FMath::Max(bFirst ? FMath::Clamp(1 - T / .16f, 0.f, 1.f) : 0.f, bLast ? FMath::Clamp((T - Len + .14f) / .13f, 0.f, 1.f) : 0.f);
}

bool FFLFight::Step(float Dt)
{
	T += Dt; Clock += Dt; Puff += Dt;
	if (T >= Shots[Index].Len) { if (Index + 1 >= Shots.Num()) { Slow = 1; Fade = 0; Bars = 0; return true; } Index++; Enter(); }
	Shot = Index;
	Move(Dt); const FShot Sh = Shots[Index]; FState& W = S[Sh.Who];
	if (Sh.Kind == EShot::Fire) while (W.Fired < W.K.Shots && T >= Pre(Sh.Who) + W.Fired * W.K.Gap) { Shoot(Sh.Who, W.Fired); W.Fired++; }
	Rounds.Empty();
	for (FFlying& F : Air)
	{
		F.Age += Dt; if (F.Age < 0 || F.Age > F.Time + .05f) continue;
		if (Sh.Kind == EShot::Impact && !F.bHit)   // incoming rounds follow their target, which may be moving
		{
			const FFLFighter& A = Gun; const FVector D = S[F.Victim].Dir; F.To = Aim(F.Victim); const bool bLob = A.Move == EFLMove::Pass || FCString::Strcmp(A.Model, TEXT("Howitzer")) == 0 || FCString::Strcmp(A.Model, TEXT("Launcher")) == 0;
			F.From = F.To + (Sh.bBattery ? D * 520 - FVector(0, 0, 430) : F.bBomb ? D * 190 + FVector(0, 0, 640) : D * 1700 + FVector(0, 0, A.Round == EFLRound::Missile ? (bLob ? 520 : 60) : bLob ? 620 : 24));
			if (A.Round == EFLRound::Shell || A.Round == EFLRound::Bullet) { if (F.Age - Dt < 0) Stage->Tracer(F.From, F.To, F.Time, A.Flash); }
		}
		const bool bSolid = Gun.Round == EFLRound::Missile || F.bBomb; const float A = FMath::Min(1.f, F.Age / F.Time);
		if (bSolid && A < 1) { FRound R; const float E = F.bBomb || Sh.Kind == EShot::Impact ? A : A * A * .8f + A * .2f; R.Pos = FMath::Lerp(F.From, F.To, E); if (F.bBomb) R.Pos.Z = FMath::Lerp(F.From.Z, F.To.Z, A * A); R.Dir = (F.To - F.From + (F.bBomb ? FVector(0, 0, 330 * (1 - A)) : FVector::ZeroVector)).GetSafeNormal(); R.bBomb = F.bBomb; if (Gun.Move == EFLMove::Foot) R.Scale = .09f; Rounds.Add(R); if (!F.bBomb) { Stage->Trail(R.Pos - R.Dir * 40, 1.f); Stage->Trail(R.Pos - R.Dir * 75, 1.f); } }
		if (Sh.Kind == EShot::Impact && !F.bHit && A >= 1) { F.bHit = true; int32 N = W.Hits; Strike(F.Victim, N, Air.Num()); }
	}
	if (Sh.Kind == EShot::Impact && W.bDies && Sh.bFinal && W.Hits >= Air.Num() && Air.Num())   // the killing blow: a beat later it goes up
	{
		if (!W.bDead && W.HitAge > .22f) { W.bDead = true; W.DeadAge = 0; Stage->Explosion(Aim(Sh.Who), W.K.Move == EFLMove::Foot && !W.bHQ ? .75f : 1.9f); Stage->Sound(TEXT("explosion"), 1.f, .8f); }
		if (W.bHQ && W.bDead) { const int32 N = FMath::Min(4, (int32)(W.DeadAge / .42f)); if (N > W.Fired) { W.Fired = N; Stage->Explosion(Aim(Sh.Who) + FVector(Rnd.FRandRange(-75, 75), Rnd.FRandRange(-20, 50), Rnd.FRandRange(-40, 40)), 1.7f); Stage->Sound(TEXT("explosion"), 1.f, .75f); } }
	}
	Slow = Sh.Kind == EShot::Impact && W.bDead && W.DeadAge < .42f ? .38f : 1.f;   // a moment of slow motion as it blows
	if (Puff > .05f) Puff = 0;
	Film(Dt); return false;
}
