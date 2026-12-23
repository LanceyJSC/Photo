#include "FLFight.h"

namespace
{
constexpr double Half = 900;               // each side stands this far from the middle of the stage: 72 m between them
const FVector Middle(0, 262, 0);           // open ground on the player's side of the trenches
constexpr float High = 700, Hover = 300;   // how high jets and helicopters fly
float Soft(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
bool Flies(EFLMove M) { return M == EFLMove::Hover || M == EFLMove::Pass; }
constexpr double Fall = 245;                // gravity at this scale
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
	Battery = BatteryOf(B.Nation); BatteryRig = FFLRigData::For(Battery.Model);
	const FSide* In[2] = {&A, &B};
	for (int32 I = 0; I < 2; I++)
	{
		Models.Add(In[I]->Model); FState& X = S[I]; X.K = In[I]->K; X.bHQ = In[I]->bHQ; X.bDies = In[I]->bDies; X.Damage = In[I]->Damage; if (!X.bHQ) { if (!FFLRigData::IsSquad(X.K.Model)) X.Rig = FFLRigData::For(X.K.Model); }
		const bool bOnLeft = (I == 0) == bLeft; X.Dir = FVector(bOnLeft ? 1 : -1, 0, 0); X.Base = Middle - X.Dir * Half; X.Swing = Rnd.RandRange(0, 1) ? 34.f : -26.f;
	}
	auto FireTime = [this](int32 I) { return Pre(I) + (S[I].K.Shots - 1) * S[I].K.Gap + .38f + After(I); };
	auto HitTime = [this](int32 Victim, bool bBattery = false, bool bFinal = true) { const FState& V = S[Victim]; const FFLFighter& G = bBattery ? Battery : S[1 - Victim].K; if (bPin && !bBattery) return 2.5f; return FlightTime(G.Round) + .1f + (G.Shots - 1) * G.Gap * .8f + (!bFinal ? .95f : V.bHQ && V.bDies ? 3.2f : V.bDies ? (V.K.Move == EFLMove::Pass || V.K.Move == EFLMove::Hover ? 2.5f : V.K.Move == EFLMove::Foot ? 2.0f : FFLDoom::Tosses(V.K.Model) ? 5.2f : 4.2f) : 1.05f); };
	Shots.Add({EShot::Dive, 0, bQuick ? .35f : .50f});
	if (!bQuick) Shots.Add({EShot::Advance, 0, S[0].K.Move == EFLMove::Foot ? 1.9f : S[0].K.Move == EFLMove::Pass ? 1.4f : 1.75f});
	if (!bQuick && S[0].K.Move != EFLMove::Pass && (S[1].bHQ || S[1].K.Move != EFLMove::Pass)) Shots.Add({EShot::Wide, 0, 1.5f});
	if (bAirDefence) { Models.Add(Battery.Model); Shots.Add({EShot::Launch, 0, bQuick ? 1.3f : 1.75f}); Shots.Add({EShot::Impact, 0, HitTime(0, true, bStopped || !bReturn), true, bStopped || !bReturn}); }
	if (!bAirDefence || !bStopped)
	{
		// a defender that is about to be destroyed gets its shot off first
		const bool bTrade = bReturn && S[1].bDies; Shots.Add({EShot::Fire, 0, FireTime(0)}); if (!bTrade) Shots.Add({EShot::Impact, 1, HitTime(1)});
		if (bReturn) { Shots.Add({EShot::Fire, 1, FireTime(1)}); Shots.Add({EShot::Impact, 0, HitTime(0)}); }
		if (bTrade) Shots.Add({EShot::Impact, 1, HitTime(1)});
	}
	Shots.Add({EShot::Home, 1, 1.35f}); Own = Models.Num(); Field.Begin(Stage, bLeft ? A.Nation : B.Nation, bLeft ? B.Nation : A.Nation, Models, Seed + 1); Enter();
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
		for (int32 I = 0; I < N; I++) { FFlying F; F.Model = Sh.bBattery ? FString(Battery.Weapon) : RoundOf(1 - Sh.Who); F.Scale = Gun.Scale; F.Age = -.1f - I * Every; F.Time = Fly; F.Victim = Sh.Who; Air.Add(F); }
	}
}

/** Where the machine gun sticks out of each nation's headquarters (see Blender/command.py). */
static FVector FLPostGun(const FString& Model) { return Model == TEXT("HQ_us") ? FVector(34, 70, 20) : Model == TEXT("HQ_uk") ? FVector(-52, 63, 76) : Model == TEXT("HQ_ru") ? FVector(-57, 47, 30) : FVector(-57, 60, 38); }
FVector FFLFight::Aim(int32 I) const { const FState& X = S[I]; return Pose[I].Pos + FVector(0, 0, X.bHQ ? 70 : X.K.Move == EFLMove::Ground ? 42 : X.K.Move == EFLMove::Foot ? 14 : 0); }
FVector FFLFight::MuzzleOf(int32 I, int32 N) const
{
	const FState& X = S[I]; const FFLPose& P = Pose[I]; if (X.K.Move == EFLMove::Foot) return X.bHQ ? P.Pos + P.Rot * FLPostGun(Models[I]) : FLSquadTip(P, X.K.Model, N);
	const FVector M = X.Rig.Tubes.Num() ? X.Rig.Tubes[N % X.Rig.Tubes.Num()] : X.Rig.Muzzle, C(0, 0, 90); return FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(C + P.Body * (X.Rig.Pivot + Turn(0, 0, 1, P.Turret) * (M - X.Rig.Pivot) - C));
}
/** How long the camera stays on what was just fired. */
float FFLFight::After(int32 I) const { const FFLFighter& K = S[I].K; return K.Round == EFLRound::Bomb ? .55f : K.Round != EFLRound::Missile ? 0.f : K.Launch == EFLLaunch::Drop ? .95f : K.Launch == EFLLaunch::Dive ? .9f : .45f; }
/** The model of what this side fires. */
FString FFLFight::RoundOf(int32 I) const { const FState& X = S[I]; if (*X.K.Weapon || !X.Rig.Stores.Num()) return X.K.Weapon; return FString::Printf(TEXT("%s_Store%d"), X.K.Model, FMath::Min(1, X.Rig.Stores.Last().Kind)); }

// ---------- vehicles ----------
void FFLFight::Move(float Dt)
{
	const FShot& Sh = Shots[Index];
	for (int32 I = 0; I < 2; I++)
	{
		FState& X = S[I]; FFLPose& P = Pose[I]; const bool bMine = Sh.Who == I; X.FireAge += Dt; X.HitAge += Dt; if (X.bDead) X.DeadAge += Dt;
		const FVector D = X.Dir; const float Age = X.FireAge, Hit = X.HitAge, Dead = X.bDead ? X.DeadAge : 0; P.Scale = X.bHQ ? 1.f : X.K.Scale; P.bShow = !bTable; P.Body = FQuat::Identity; P.bDoors = false; P.Gone = X.Gone;
		const FQuat Face = X.bHQ ? Turn(0, 0, 1, D.X > 0 ? -55 : 55) : FRotationMatrix::MakeFromXZ(D, FVector::UpVector).ToQuat();
		const float Jolt = X.K.Round == EFLRound::Shell ? 1.f : X.K.Round == EFLRound::Missile ? .35f : .10f;
		// arriving: steady speed, then braking to a halt on the mark
		const float V = X.K.Move == EFLMove::Hover ? 460.f : 300.f, Stop = .75f, Brake = .75f; float Back = 0, Speed = 0;
		if (Sh.Kind == EShot::Advance && bMine)
		{
			if (T < Stop) { Speed = V; Back = V * (Stop - T) + V * Brake * .5f; } else if (T < Stop + Brake) { const float L = Stop + Brake - T; Speed = V * L / Brake; Back = V * L * L / (2 * Brake); }
		}
		const float Rest = Sh.Kind == EShot::Advance && bMine ? T - Stop - Brake : 9.f, Dip = Rest < 0 ? (T > Stop ? Soft((T - Stop) / .22f) : 0) : FMath::Exp(-5 * Rest) * FMath::Cos(11 * Rest);
		if (X.bHQ) { P.Pos = X.Base + FVector(0, 0, Stage->Ground(X.Base.X, X.Base.Y) - 8); P.Rot = Face; P.Char = FMath::Clamp(Dead * .5f, 0.f, .9f); if (X.bDead) { P.Pos.Z -= 26 * Soft((Dead - .9f) / 1.6f); P.Rot = Turn(1, 0, 0, 5 * Soft((Dead - .9f) / 1.6f)) * Face; } continue; }
		if (X.K.Move == EFLMove::Foot)
		{
			const float Run = Sh.Kind == EShot::Advance && bMine ? FMath::Max(0.f, 1.15f - T) * 95 : 0; FLSquad(*Stage, P, FString(X.K.Model).StartsWith(TEXT("Team_")), X.Base, D, Run, Clock + I * 3, Hit, X.bDead ? FMath::Max(Dead, .001f) : 0.f, X.Damage > 0 ? 1 : 0);
			if (Run > 0 && Puff > .05f) { const FFLMan& M = P.Men[Rnd.RandRange(0, P.Men.Num() - 1)]; Stage->Dust(FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(M.At) + FVector(0, 0, 2), FVector(0, 0, 10) - D * 12, .28f); }
		}
		else if (X.K.Move == EFLMove::Ground)
		{
			// swings on to its line while it arrives, so it steers like a vehicle and does not slide in like a piece on a board
			auto Curve = [&](float Q) { return -58.0 * Soft((Q - 30) / 330) * (I ? 1 : -1) * D.X; }; const double Bend = Curve(Back), Yaw = (Curve(Back) - Curve(Back + 4)) / 4;
			const FVector At = X.Base - D * Back + FVector(0, Bend, 0); float Slope, Lean; FLStand(*Stage, At, D, 70, 36, 1.2, P.Pos, Slope, Lean);
			// wheels and tracks keep to the ground; the hull rocks on its springs when it brakes, fires, is hit or crosses rough ground
			const float Rough = Speed > 1 && Dead <= 0 ? Speed / V * (.7f * FMath::Sin(Clock * 7.3f + I) + .45f * FMath::Sin(Clock * 12.1f)) : 0, Idle = Dead > 0 ? 0 : .05f * FMath::Sin(Clock * 31);
			const float Rock = Rough + Idle + Dip * 3.4f - 4.6f * Jolt * FMath::Exp(-3.6f * Age) * FMath::Sin(9 * Age) + 3.6f * FMath::Exp(-4.f * Hit) * FMath::Sin(13 * Hit), Roll = 2.2f * FMath::Exp(-4.f * Hit) * FMath::Sin(15 * Hit) + (Speed > 1 ? FMath::Clamp((float)Yaw * 9, -2.f, 2.f) + .5f * FMath::Sin(Clock * 5.1f) : 0);
			P.Rot = FRotationMatrix::MakeFromXZ((D + FVector(0, Yaw, 0)).GetSafeNormal(), FVector::UpVector).ToQuat() * Turn(0, 1, 0, Slope) * Turn(1, 0, 0, -Lean); P.Body = Turn(0, 1, 0, Rock) * Turn(1, 0, 0, Roll);
			P.Pos -= D * 6.0 * Jolt * FMath::Exp(-5.f * Age) * (Age < 90 ? 1 : 0) * FMath::Min(1.f, Age * 25);
			P.Travel = -Back; const float Kick = X.K.Shots > 1 ? 9.f : 24.f; P.Recoil = X.K.Round != EFLRound::Missile && Age < 5 ? Kick * FMath::Min(1.f, Age * 40) * FMath::Exp((X.K.Shots > 1 ? -28.f : -4.5f) * Age) : 0;
			// the turret looks for its target while the hull arrives, then swings on to it
			const bool bAiming = Sh.Kind == EShot::Fire && bMine, bAimed = X.Fired > 0; P.Turret = bAimed ? 0 : X.Swing * (X.K.bArc ? .4f : 1.f) * (bAiming ? 1 - Soft(T / (Pre(I) * .85f)) : 1.f);
			if (X.bDead)
			{
				if (!X.Doom.bOn) X.Doom.Begin(X.K.Model, X.Rig, Rnd.RandRange(1, 9999));
				X.Doom.Step(*Stage, *Stage, P, X.Rig, Dt, Puff > .05f);
			}
			if (Speed > 30 && Puff > .05f) for (int32 E = -1; E <= 1; E += 2) Stage->Dust(From(P.Pos, D, -84, E * 37, 5), -D * 46 + FVector(0, 0, 20), 1.1f * Speed / V);
			if (!X.bDead && Puff > .05f && (I ? 1 : 0) == Rnd.RandRange(0, 2)) Stage->Dust(From(P.Pos, D, -86, 18, 46), D * -26 + FVector(0, 0, 30), Speed > 1 ? .42f : .17f);   // exhaust
		}
		else if (X.K.Move == EFLMove::Hover)
		{
			const float Bob = 4 * FMath::Sin(Clock * 1.7f + I); P.Pos = X.Base - D * Back; P.Pos.Z = Hover + Bob + Back * .10f; P.Rotor += Dt * 1700;
			const float Nose = 11 * Speed / V - 9 * Dip + 1.5f * FMath::Sin(Clock * 1.1f); P.Rot = Face * Turn(0, 1, 0, Nose + 2.5f * FMath::Exp(-4.f * Hit) * FMath::Sin(13 * Hit)) * Turn(1, 0, 0, 2.5f * FMath::Sin(Clock * .9f));
			if (X.bDead)   // spins down and crashes
			{
				const float Low = Stage->Ground(P.Pos.X + D.X * 90, P.Pos.Y) + 24, Z = Hover - 260 * Dead * Dead; P.Pos += D * 90 * FMath::Min(1.f, Dead); P.Pos.Z = FMath::Max(Low, Z); P.Char = FMath::Clamp(Dead * 2, 0.f, 1.f); const float Q = X.bCrashed ? X.Fall.X : Dead;
				P.Rot = Face * Turn(0, 0, 1, 330 * Q) * Turn(0, 1, 0, 24 * Q) * Turn(1, 0, 0, 20 * Q); if (Z <= Low && !X.bCrashed) { X.bCrashed = true; X.Fall.X = Dead; Stage->Wreck(P.Pos, 1.4f); Stage->Explosion(P.Pos, 1.7f); Stage->Sound(TEXT("explosion"), 1.f, .75f); }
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
			const bool bFires = Sh.Kind == EShot::Fire && bMine; if (bFires) { P.bDoors = T > Pre(I) - .30f; const float Off = X.Fired >= X.K.Shots ? Age - .75f : 0; if (Off > 0 && X.K.Launch != EFLLaunch::Dive) { Bank += 34 * Soft(Off / .9f); Alt += 70 * Off * Off; } if (X.K.Launch == EFLLaunch::Dive && X.Fired) bSee = false; }   // breaks away once its weapons are clear
			P.Rotor += Dt * 620;
			P.bShow = bSee; P.Pos = X.Base + D * Along + FVector(0, bMine || Sh.Kind == EShot::Fire ? 0 : -60, Alt); P.Rot = Face * Turn(1, 0, 0, Bank) * Turn(0, 1, 0, 2 * FMath::Exp(-4.f * Hit) * FMath::Sin(17 * Hit));
			if (X.bDead) { P.Pos.Z -= 85 * Dead * Dead; P.Rot = P.Rot * Turn(0, 1, 0, 11 * Dead) * Turn(1, 0, 0, 75 * Dead * Dead); P.Char = FMath::Clamp(Dead, 0.f, .9f); if (Dead > 1.75f && !X.bCrashed) { X.bCrashed = true; Stage->Wreck(P.Pos, 2.0f); Stage->Explosion(P.Pos, 2.2f); Stage->Sound(TEXT("explosion"), 1.f, .8f); } if (X.bCrashed) P.bShow = false; }
		}
		if (P.bShow && X.bDead && Puff > .05f && !X.bCrashed && Flies(X.K.Move)) Stage->Burn(P.Pos, 1.f);
		else if (P.bShow && X.bCrashed && X.K.Move == EFLMove::Hover && Puff > .05f) Stage->Burn(P.Pos, 1.f);
	}
	if (Sh.Kind == EShot::Launch)   // the battery stands well behind the defender
	{
		FFLPose& P = Pose[2]; const FVector D = S[1].Dir; float Slope, Lean; FLStand(*Stage, S[1].Base - D * 60, D, 70, 36, 1.2, P.Pos, Slope, Lean); P.Scale = Battery.Scale; P.Travel = 0; const float Age = S[1].Fired ? T - .45f : 9.f;
		P.Rot = FRotationMatrix::MakeFromXZ(D, FVector::UpVector).ToQuat() * Turn(0, 1, 0, Slope - 1.8f * FMath::Exp(-4.f * Age) * FMath::Sin(11 * Age)) * Turn(1, 0, 0, -Lean); P.bShow = true; Pose[0].bShow = Pose[1].bShow = false;
		if (!S[1].Fired && T >= .45f)
		{
			S[1].Fired = 1; const FFLRigData& R = BatteryRig; const FTransform X(P.Rot, P.Pos, FVector(P.Scale)); const FVector M = X.TransformPosition(R.Tubes.Num() ? R.Tubes[0] : R.Muzzle), Up = P.Rot * R.Gun; const bool bCold = Battery.Launch == EFLLaunch::Cold;
			// Patriot leaves with its motor burning; the others are thrown out of a standing tube by gas, tip over and only then light
			FFlying F; F.Model = Battery.Weapon; F.Scale = Battery.Scale; F.bOut = true; F.Pos = M - Up * (bCold ? 60 : 20); F.Dir = Up; F.Vel = Up * (bCold ? 330 : 420); F.Light = bCold ? .55f : 0; F.Goal = (D * (bCold ? .62 : .8) + FVector(0, 0, .6)).GetSafeNormal(); F.Steer = bCold ? 2.4f : .5f; F.Push = 1900; F.Smoke = 1.5f; Air.Add(F);
			Stage->Muzzle(M, Up, bCold ? .45f : .58f); Stage->Sound(bCold ? TEXT("mortar_fire") : TEXT("rpg_fire"), 1.f, bCold ? .7f : .85f); for (int32 A = 0; A < 12; A++) { const double Q = A * PI / 6; Stage->Dust(P.Pos - D * 60 + FVector(0, 0, 8), FVector(FMath::Cos(Q), FMath::Sin(Q), .2) * 120, bCold ? .9f : 1.5f); }
		}
	}
	else Pose[2].bShow = false;
	for (int32 I = 0; I < 2; I++) if (S[I].bHQ && S[I].bDead && !bTable && Puff > .05f) Stage->Burn(Pose[I].Pos + FVector(Rnd.FRandRange(-60, 60), Rnd.FRandRange(-30, 30), 80), 1.4f);
}

// ---------- shooting ----------
/** A bomb or missile at the moment it leaves: from the wing, bay, tube or shoulder it was really on. */
FFLFight::FFlying FFLFight::Release(int32 I, int32 N)
{
	FState& X = S[I]; const FFLPose& P = Pose[I]; const FFLFighter& K = X.K; const FTransform Q(P.Rot, P.Pos, FVector(P.Scale)); const FVector D = X.Dir, Mark = Aim(1 - I); FFlying F; F.bOut = true; F.Victim = 1 - I; F.Scale = K.Scale; F.Model = RoundOf(I); F.Dir = P.Rot * FVector::ForwardVector; F.Goal = F.Dir;
	if (K.Launch == EFLLaunch::Dive) { F.Pos = P.Pos; F.Vel = D * 620 * K.Speed; F.Dir = D; F.Light = -1; F.Goal = (D * .60 - FVector(0, 0, .80)).GetSafeNormal(); F.Steer = 2.1f; F.Smoke = 0; return F; }   // the drone itself goes down on the target
	if (K.Move == EFLMove::Pass || K.Move == EFLMove::Hover)
	{
		const FFLRigData& R = X.Rig; FVector At = R.Muzzle;
		if (R.Bays.Num()) At = R.Bays[N % R.Bays.Num()];
		else   // the next weapon on the side of the camera, inner pylons first
		{
			int32 Best = -1; float Score = -1e9f; for (int32 J = 0; J < R.Stores.Num(); J++) { if (X.Gone & (1u << J)) continue; const float V = R.Stores[J].At.Y * D.X * .01f + R.Stores[J].Kind * 20 * (N % 2 ? -1 : 1) + (N % 2 ? -R.Stores[J].At.Y * D.X * .02f : 0); if (V > Score) { Score = V; Best = J; } }
			if (Best >= 0) { X.Gone |= 1u << Best; At = R.Stores[Best].At; F.Model = FString::Printf(TEXT("%s_Store%d"), K.Model, R.Stores[Best].Kind); }
		}
		F.Pos = Q.TransformPosition(At); F.Vel = D * (K.Move == EFLMove::Pass ? 620 * K.Speed : 0) - FVector(0, 0, K.Launch == EFLLaunch::Drop ? 34 : 0);
		F.Light = K.Round == EFLRound::Bomb ? -1 : K.Launch == EFLLaunch::Drop ? .42f : 0; const bool bAtAir = Flies(S[1 - I].K.Move) && !S[1 - I].bHQ; F.Goal = (D - FVector(0, 0, bAtAir ? 0 : .30)).GetSafeNormal(); F.Steer = .9f; F.Push = K.Launch == EFLLaunch::Rail ? 1500 : 2100; F.Smoke = K.Scale < .2f ? 1.5f : 1.f; return F;
	}
	F.Pos = MuzzleOf(I, N);
	if (K.Move == EFLMove::Foot) { F.Dir = K.bArc ? (D * .94 + FVector(0, 0, .34)).GetSafeNormal() : (Mark - F.Pos).GetSafeNormal(); F.Vel = F.Dir * (K.bArc ? 270 : 620); F.Light = K.bArc ? .24f : .08f; F.Goal = K.bArc ? (D * .75 + FVector(0, 0, .66)).GetSafeNormal() : F.Dir; F.Steer = 2.5f; F.Smoke = .55f; F.Push = 2000; return F; }
	F.Dir = P.Rot * (P.Body * (Turn(0, 0, 1, P.Turret) * X.Rig.Gun)); F.Pos -= F.Dir * 30; F.Vel = F.Dir * 380; F.Goal = F.Dir; F.Smoke = 1.35f; F.Push = 2600; return F;
}
/** One step of a round flying by itself. */
void FFLFight::Fly(FFlying& F, float Dt)
{
	const bool bBurns = F.Light >= 0 && F.Age >= F.Light; const bool bDives = F.Light < 0 && F.Steer > 0;
	if (!bBurns && !bDives) { F.Vel.Z -= Fall * Dt; if (F.Light < 0) F.Dir = FMath::Lerp(F.Dir, F.Vel.GetSafeNormal(), FMath::Min(1.f, 1.6f * Dt)).GetSafeNormal(); else if (F.Dir.Z > .8 && F.Age > .25f) F.Dir = FMath::Lerp(F.Dir, F.Goal, FMath::Min(1.f, F.Steer * Dt)).GetSafeNormal(); }   // a bomb's nose drops the way it falls
	else
	{
		if (bBurns && !F.bLit) { F.bLit = true; if (F.Light > 0) { Stage->Muzzle(F.Pos - F.Dir * 40, -F.Dir, .5f * F.Smoke); Stage->Sound(TEXT("rpg_fire"), .9f, 1.f); } }
		F.Dir = FMath::Lerp(F.Dir, F.Goal, FMath::Min(1.f, F.Steer * Dt)).GetSafeNormal(); const double V = FMath::Max(120.0, FVector::DotProduct(F.Vel, F.Dir)) + (bDives ? 260 : F.Push) * Dt; F.Vel = FMath::Lerp(F.Vel, F.Dir * V, FMath::Min(1.f, 9 * Dt)); if (bDives) F.Vel = F.Dir * V;
	}
	F.Pos += F.Vel * Dt; if (!F.bLit) return;
	const FVector Tail = F.Pos - F.Dir * (F.Smoke < 1 ? 14 : 44); Stage->Flame(Tail, F.Dir, F.Smoke); F.Run += F.Vel.Size() * Dt; const float Every = 12 * F.Smoke; int32 Most = 10; while (F.Run > Every && Most--) { F.Run -= Every; Stage->Trail(Tail - F.Dir * F.Run, F.Smoke); }
}
void FFLFight::Shoot(int32 I, int32 N)
{
	FState& X = S[I]; const int32 O = 1 - I; X.FireAge = 0; const FVector M = MuzzleOf(I, N), To = Aim(O) + FVector(Rnd.FRandRange(-16, 16), Rnd.FRandRange(-22, 22), Rnd.FRandRange(-10, 14)), D = (To - M).GetSafeNormal(); const bool bFoot = X.K.Move == EFLMove::Foot;
	if (X.K.Round == EFLRound::Shell || X.K.Round == EFLRound::Bullet)
	{
		const FFLPose& P = Pose[I]; const FVector Out = X.K.bArc ? P.Rot * (P.Body * (Turn(0, 0, 1, P.Turret) * X.Rig.Gun)) : D; Stage->Muzzle(M, Out, X.K.Flash); Stage->Tracer(M, X.K.bArc ? M + Out * 1700 : To, X.K.bArc ? .3f : .22f, X.K.Flash);
		if (X.K.Round == EFLRound::Shell) for (int32 A = 0; A < 16; A++) { const double R = A * PI / 8; const FVector V(FMath::Cos(R), FMath::Sin(R), 0), G = FVector(M.X, M.Y, 0) - X.Dir * 40 + V * 24; Stage->Dust(FVector(G.X, G.Y, Stage->Ground(G.X, G.Y) + 6), V * 130 + FVector(0, 0, 12), 1.f); }   // the blast lifts the dust under the barrel
	}
	else
	{
		const FFlying F = Release(I, N); Air.Add(F); const bool bTube = X.K.Move == EFLMove::Ground;
		if (bTube || bFoot)   // flame out of the front, and a cloud of dust out of the back
		{
			Stage->Muzzle(M, F.Dir, bFoot ? .35f : .55f); const FVector B = bFoot ? M - F.Dir * 62 : FVector(Pose[I].Pos) - X.Dir * 84 + FVector(0, 0, 40); for (int32 A = 0; A < (bFoot ? 6 : 12); A++) Stage->Dust(B, FVector(-X.Dir.X * Rnd.FRandRange(90, 260), Rnd.FRandRange(-90, 90), Rnd.FRandRange(-10, 60)) * (bFoot ? .6 : 1), bFoot ? .5f : 1.7f);
		}
		else if (F.Light == 0) Stage->Muzzle(F.Pos - F.Dir * 24, -F.Dir, .3f);
		if (F.Light > .1f && !bFoot) return;   // its motor is heard when it lights
	}
	if (*X.K.Fire && (N == 0 || (X.K.Gap > .15f && !bFoot))) Stage->Sound(X.K.Fire, bFoot ? .8f : 1.f, 1.f);   // small arms recordings already hold the whole burst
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
	else { Stage->Explosion(P, (A.Round == EFLRound::Shell ? 1.05f : 1.25f) * (X.K.Move == EFLMove::Foot && !X.bHQ ? .8f : 1.f)); X.HitAge = 0; Stage->Sound(TEXT("explosion"), 1.f, 1.f); }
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
		else if (M == EFLMove::Foot) { Cam = From(Ground, D, 230 - 30 * U, 200 - 20 * U, 30 + 8 * U); Look = From(Ground, D, -40 + 20 * U, 6, 24); Fov = 44; }
		else if (M == EFLMove::Hover) { Cam = From(Ground, D, 420, 330, 28 + 14 * U); Look = From(P.Pos, D, 0, 0, 0); Fov = 58 - 4 * U; }
		else { Cam = From(Ground, D, 60, 120, 26); Look = P.Pos - FVector(0, 0, 90); Fov = 62; }
		break;
	case EShot::Wide:   // from behind the attacker, looking across the whole field at the other side
	{
		const bool bFoot = M == EFLMove::Foot, bUp = M == EFLMove::Hover; const FVector To = Aim(1); Cam = From(P.Pos, D, (bFoot ? -250 : bUp ? -760 : -640 * Z) + 60 * U, bFoot ? 84 : 250, bFoot ? 62 : bUp ? 130 : 128 * Z); Look = FMath::Lerp(P.Pos + FVector(0, 0, 30), To, bFoot ? .16 : .30); Fov = 38; break;
	}
	case EShot::Fire:
	{
		const float Punch = X.FireAge < 2 ? 5 * X.K.Flash * FMath::Exp(-7 * X.FireAge) : 0; const FVector To = Aim(1 - I);
		if (M == EFLMove::Ground) { if (View == 0) { Cam = From(P.Pos, D, (-460 + 30 * U) * Z, 150 * Z, 112 * Z); Look = FMath::Lerp(From(P.Pos, D, 90, 0, 56), To, Flies(S[1 - I].K.Move) && !S[1 - I].bHQ ? .20 : .55); Fov = 30; } else { Cam = From(P.Pos, D, (400 - 18 * U) * Z, 215 * Z, 24 * Z); const bool bHigh = X.K.bArc && X.K.Round == EFLRound::Shell; Look = From(P.Pos, D, bHigh ? 60 : 30, 0, X.K.Round == EFLRound::Missile ? 78 : bHigh ? 92 : 52); Fov = bHigh ? 54 : 44; } }
		else if (M == EFLMove::Foot) { if (View == 0) { Cam = From(P.Pos, D, -215 + 14 * U, 128, 64); Look = From(P.Pos, D, 330, -20, 22); Fov = 40; } else { Cam = From(P.Pos, D, 190 - 14 * U, 175, 30); Look = From(P.Pos, D, -14, 12, 24); Fov = 44; } if (Air.Num()) Look = FMath::Lerp(Look, Air[0].Pos, .25 * Soft((X.FireAge - .1f) * 3)); }
		else if (M == EFLMove::Hover) { if (View == 0) { Cam = From(P.Pos, D, -640 + 30 * U, 230, 96); Look = FMath::Lerp(P.Pos, To, .35); Fov = 38; } else { Cam = From(P.Pos, D, 380, 250, -110); Look = From(P.Pos, D, 10, 0, 10); Fov = 54; } }
		else   // beside and a little below, to see the weapon leave, fall clear and light
		{
			const double Ride = X.Fired ? FMath::Min(1.0, X.FireAge * 1.2) : 0; const bool bBomb = X.K.Round == EFLRound::Bomb; if (View == 0) { Cam = From(P.Pos, D, (-190 + 60 * U) * Z, 205 * Z, (bBomb ? -62 : -40) * Z); Look = From(P.Pos, D, 55 * Z, 20, bBomb ? -40 : -14); } else { Cam = From(P.Pos, D, (225 - 30 * U) * Z, 175 * Z, (bBomb ? -70 : -52) * Z); Look = From(P.Pos, D, 0, 20, bBomb ? -50 : -14); }
			if (X.K.Launch == EFLLaunch::Dive && Air.Num()) { Cam = From(X.Base + FVector(0, 0, High), D, -90, 130, 26); Look = FMath::Lerp(P.Pos, Air[0].Pos, FMath::Min(1.f, X.FireAge * 6)); }
			else if (Air.Num()) Look = FMath::Lerp(Look, Air[0].Pos, bBomb ? .45 * Ride : .35 * Ride);
			Fov = 54;
		}
		Fov += Punch; break;
	}
	case EShot::Launch:
	{
		const FVector G = S[1].Dir; const double Q = Battery.Size; Cam = From(FVector(Pose[2].Pos), G, 285 * Q, 215 * Q, 30 + 10 * U); const FVector Tube = From(FVector(Pose[2].Pos), G, 8, 0, 70 * Q); Look = Rounds.Num() ? FMath::Lerp(Tube, Rounds[0].Pos, FMath::Clamp((T - .45f) * 3.f, 0.f, .95f)) : Tube; Fov = 62; break;
	}
	case EShot::Impact:
		if (X.bHQ) { Cam = From(Ground, D, 430 + 16 * U, 320, 44 + 20 * U); Look = From(Ground, D, 0, 0, 84); Fov = 46; }
		else if (M == EFLMove::Ground) { if (View == 0) { Cam = From(Ground, D, 330 * Z, (300 - 20 * U) * Z, 26 + 8 * U); Look = From(P.Pos, D, 6, 0, 52 + 12 * U); Fov = 40; } else { Cam = From(Ground, D, (-430 + 20 * U) * Z, 190 * Z, 104 * Z); Look = From(P.Pos, D, 160, 0, 40); Fov = 36; } }
		else if (M == EFLMove::Foot) { Cam = From(Ground, D, 215, 205 - 10 * U, 34 + 8 * U); Look = From(Ground, D, -24, 8, 22); Fov = 44; }
		else if (M == EFLMove::Hover) { Cam = From(X.Base + FVector(0, 0, Hover), D, 330, 330, -180 + 16 * U); Look = P.Pos; Fov = 54; }
		else { Cam = From(X.Base + D * (-140 + T * 420 * X.K.Speed) + FVector(0, 0, High), D, 150 * Z, 350 * Z, 46); Look = FMath::Lerp(X.Base + D * (-140 + T * 420 * X.K.Speed) + FVector(0, 0, High), P.Pos, .8); Fov = 52; }
		break;
	}
	if (Sh.Kind == EShot::Impact && X.Doom.bOn && !bTable)   // pull back as it burns, and follow the turret up and down again
	{
		const float Q = Soft(X.Doom.Age / X.Doom.Blow), After = X.Doom.Age - X.Doom.Blow; const FVector Eye = From(Ground, D, (560 - 14 * T) * Z, 430 * Z, 34); FVector At = From(P.Pos, D, -10, 0, 74);
		if (X.Doom.bToss && After > 0) { const FVector R = X.Doom.Turret(P, X.Rig); Follow = FMath::Lerp(Follow, FMath::Lerp(At, R, .62), FMath::Min(1.f, 7 * Dt)); At = Follow; } else Follow = At;
		Cam = FMath::Lerp(Cam, Eye, Q); Look = FMath::Lerp(Look, At, Q); Fov = FMath::Lerp(Fov, 38.f, Q);
	}
	else if (!bTable && !Flies(M) && Sh.Kind != EShot::Launch)   // a longer lens from further off: the country behind looms large and nothing looks like a model on a table
	{
		constexpr double Longer = 1.4; const double Up = Cam.Z; Cam = Look + (Cam - Look) * Longer; Cam.Z = FMath::Lerp(Up, Cam.Z, .35); Fov = FMath::RadiansToDegrees(2 * FMath::Atan2(FMath::Sin(FMath::DegreesToRadians(Fov * .5f)) / FMath::Cos(FMath::DegreesToRadians(Fov * .5f)), (float)Longer));
	}
	if (bTable) { Fade = Sh.Kind == EShot::Dive ? FMath::Clamp((T - Len + .13f) / .12f, 0.f, 1.f) : FMath::Clamp(1 - T / .16f, 0.f, 1.f); return; }
	Cam.Z = FMath::Max(Cam.Z, (double)Stage->Ground(Cam.X, Cam.Y) + (X.bHQ && (Sh.Kind == EShot::Fire || Sh.Kind == EShot::Impact) ? 78 : 13));   // above the tall grass when a headquarters is in view
	Cam += FVector(FMath::PerlinNoise1D(Clock * .9f), FMath::PerlinNoise1D(Clock * 1.1f + 7), FMath::PerlinNoise1D(Clock * 1.3f + 3)) * 3;   // hand held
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
		F.Age += Dt; auto Show = [&](const FVector& Pos, const FVector& Dir) { FRound R; R.Model = F.Model; R.Pos = Pos; R.Dir = Dir; R.Scale = F.Scale; Rounds.Add(R); };
		if (F.bOut) { Fly(F, Dt); if (F.Pos.Z > Stage->Ground(F.Pos.X, F.Pos.Y)) Show(F.Pos, F.Dir); continue; }
		if (F.Age < 0 || F.Age > F.Time + .05f || Sh.Kind != EShot::Impact || F.bHit) continue;
		// incoming rounds follow their target, which may be moving
		const FFLFighter& A = Gun; const FVector D = S[F.Victim].Dir; F.To = Aim(F.Victim); const bool bMissile = A.Round == EFLRound::Missile, bAir = A.Move == EFLMove::Pass && !(Flies(S[F.Victim].K.Move) && !S[F.Victim].bHQ);
		F.From = F.To + (Sh.bBattery ? D * 520 - FVector(0, 0, 430) : A.Round == EFLRound::Bomb ? D * 190 + FVector(0, 0, 640) : bMissile && A.bArc ? D * (A.Move == EFLMove::Foot ? 520 : 900) + FVector(0, 0, A.Move == EFLMove::Foot ? 760 : 900) : A.bArc ? D * 1100 + FVector(0, 0, 900) : bMissile ? D * 1700 + FVector(0, 0, bAir ? 560 : A.Move == EFLMove::Pass ? 60 : 24) : D * 1700 + FVector(0, 0, 24));
		if (A.Round == EFLRound::Shell || A.Round == EFLRound::Bullet) { if (F.Age - Dt < 0) Stage->Tracer(F.From, F.To, F.Time, A.Flash); }
		else if (F.Age < F.Time) { const float U = F.Age / F.Time; const FVector Way = (F.To - F.From).GetSafeNormal(), P = FMath::Lerp(F.From, F.To, U); Show(P, Way); if (bMissile && A.Launch != EFLLaunch::Dive) { F.Run += FVector::Dist(F.From, F.To) / F.Time * Dt; int32 Most = 10; while (F.Run > 14 && Most--) { F.Run -= 14; Stage->Trail(P - Way * (40 + F.Run), .8f); } } }
		if (F.Age >= F.Time) { F.bHit = true; Strike(F.Victim, W.Hits, Air.Num()); }
	}
	if (Sh.Kind == EShot::Impact && W.bDies && Sh.bFinal && W.Hits >= Air.Num() && Air.Num())   // the killing blow: a beat later it goes up
	{
		if (!W.bDead && W.HitAge > .22f) { W.bDead = true; W.DeadAge = 0; if (W.bHQ || W.K.Move != EFLMove::Ground) { if (W.bHQ || W.K.Move != EFLMove::Foot) Stage->Wreck(Aim(Sh.Who), W.bHQ ? 1.8f : 1.3f); Stage->Explosion(Aim(Sh.Who), W.K.Move == EFLMove::Foot && !W.bHQ ? .75f : 1.9f); Stage->Sound(TEXT("explosion"), 1.f, .8f); } }
		if (W.bHQ && W.bDead) { const int32 N = FMath::Min(4, (int32)(W.DeadAge / .42f)); if (N > W.Fired) { W.Fired = N; Stage->Explosion(Aim(Sh.Who) + FVector(Rnd.FRandRange(-75, 75), Rnd.FRandRange(-20, 50), Rnd.FRandRange(-40, 40)), 1.7f); Stage->Sound(TEXT("explosion"), 1.f, .75f); } }
	}
	for (int32 I = 0; I < 2; I++) if (S[I].Doom.bOn && !bTable) Debris(S[I].Doom, S[I].K.Scale);
	Slow = Sh.Kind != EShot::Impact || !W.bDead ? 1.f : W.Doom.bOn ? W.Doom.Slow() : W.DeadAge < .42f ? .38f : 1.f;   // a moment of slow motion as it blows
	if (Puff > .05f) Puff = 0;
	Field.Step(Dt, !bTable); Film(Dt); return false;
}
