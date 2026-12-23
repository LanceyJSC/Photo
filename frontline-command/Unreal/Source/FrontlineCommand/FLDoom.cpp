#include "FLDoom.h"
#include "FLFight.h"

namespace
{
constexpr double Middle = 185, Heavy = 980;   // the middle of a turret above the ground, and gravity, both in the vehicle's own size (centimetres)
constexpr double Pull = 245;                  // gravity at the table, where a vehicle is a quarter of life size; Big makes up for it on the life-size battlefield
const FVector Rest(-430, -330, 92);           // where a thrown turret ends up: behind the hull and beside it, upside down
float Ease(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
}

void FFLDoom::Begin(const FString& Model, const FFLRigData& Rig, int32 Seed) { *this = FFLDoom(); Rnd = FRandomStream(Seed); Name = Model; bOn = true; bToss = Rig.bTurret && Tosses(Model); Blow = bToss ? .95f : .55f; }
/** Puts the turret with its middle at Centre (measured from the hull), turned over by Tumble. */
void FFLDoom::Lay(FFLPose& P, const FFLRigData& Rig, const FVector& Centre, float Tumble, float Turn) { P.Tumble = Tumble; P.Turret = Turn; P.Pop = Centre - Rig.Pivot - FLRingTurn(P) * FVector(0, 0, Middle); }
FVector FFLDoom::Turret(const FFLPose& P, const FFLRigData& Rig) const { return FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(Rig.Pivot + P.Pop + FLRingTurn(P) * FVector(0, 0, Middle)); }
void FFLDoom::Cold(FFLPose& P, const FFLRigData& Rig, bool bToss)
{
	P.Char = 1; P.Body = FQuat(FVector(1, 0, 0), .05) * FQuat(FVector(0, 1, 0), .03); if (!Rig.bTurret) return;
	if (bToss) Lay(P, Rig, Rest, 168, 70); else { P.Turret = 24; P.Recoil = 0; P.Pop = FVector(-24, 18, -6); P.Tumble = 4; }
}
void FFLDoom::Step(const IFLStage& Ground, IFLStage& Stage, FFLPose& P, const FFLRigData& Rig, float Dt, bool bPuff)
{
	if (!bOn) return;
	const float Was = Age; Age += Dt; const double Big = P.Scale / .25; const FTransform At(P.Rot, P.Pos, FVector(P.Scale)); auto World = [&](const FVector& V) { return At.TransformPosition(V); }; const FVector Up = P.Rot * FVector(0, 0, 1), Fore = P.Rot * FVector(1, 0, 0);
	const FVector Ring = World(Rig.Pivot + FVector(0, 0, 165)), Bustle = World(Rig.Pivot + FVector(-190, 0, 230)), Deck = World(FVector(-230, 0, 130)); const float After = Age - Blow;
	P.Char = FMath::Clamp(Age / Blow * .75f, 0.f, 1.f); P.Body = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(1.6f * Ease(After * 2) + (After > 0 ? 7 * FMath::Exp(-4 * After) * FMath::Sin(13 * After) : .5f * FMath::Sin(Age * 37)))) * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(3.5f * Ease(After)));   // jumps, then settles on broken springs
	if (After < 0)
	{
		if (bPuff) { const float K = .35f + .75f * Age / Blow; if (bToss) { Stage.Jet(Ring, (Up + Fore * .08).GetSafeNormal(), K); Stage.Jet(World(FVector(230, 20, 140)), (Up + Fore * .35).GetSafeNormal(), K * .55f); } else Stage.Jet(Bustle, (Up - Fore * .22).GetSafeNormal(), K * .9f); }
		if (Was == 0) Stage.Sound(TEXT("rpg_fire"), .9f, .55f);   // the roar of burning propellant
		return;
	}
	if (!bBlown)
	{
		bBlown = true; Stage.Wreck(Ring, bToss ? 1.6f : 1.2f); Stage.Explosion(Ring, bToss ? 2.1f : 1.5f); Stage.Sound(TEXT("explosion"), 1.f, .7f);
		auto Tear = [&](const FString& Part, const FVector& From, float Low, float Force) { FLoose L; L.Model = Part; L.Pos = World(From); FVector V = (From - FVector(0, 0, 60)).GetSafeNormal() + Rnd.VRand() * .5; V.Z = FMath::Abs(V.Z) + .7; L.Vel = P.Rot * V * Rnd.FRandRange(.55f, 1.f) * Force * Big; L.Axis = Rnd.VRand(); L.Spin = Rnd.FRandRange(240, 760); L.Low = Low * P.Scale; Loose.Add(L); };
		const int32 Wheels = FMath::Min(4, Rig.Wheels.Num()); for (int32 I = 0; I < Wheels; I++) { const FFLRigData::FWheel& W = Rig.Wheels[Rnd.RandRange(0, Rig.Wheels.Num() - 1)]; Tear(FString::Printf(TEXT("%s_Wheel%d"), *Name, W.Kind), W.At, 14, 190); }
		if (Rig.Tracks.Num()) for (int32 I = 0; I < 16; I++) { const FFLRigData::FTrack& T = Rig.Tracks[I % Rig.Tracks.Num()]; Tear(Name + TEXT("_Link"), T.Path[Rnd.RandRange(0, T.Path.Num() - 1)], 4, 260); }
	}
	if (Rig.bTurret && bToss)
	{
		const double V = 1180, From = Middle, Long = (V + FMath::Sqrt(V * V + 2 * Heavy * (From - Rest.Z))) / Heavy, T = FMath::Min((double)After, Long), U = T / Long; const FVector C(Rest.X * U, Rest.Y * U, From + V * T - .5 * Heavy * T * T); Lay(P, Rig, C, 528 * U, 70 * U);
		if (After >= Long && !bLanded) { bLanded = true; const FVector L = Turret(P, Rig); Stage.Sound(TEXT("mortar_impact"), .9f, .6f); for (int32 I = 0; I < 14; I++) { const double A = I * PI / 7; Stage.Dust(FVector(L.X, L.Y, Ground.Ground(L.X, L.Y) + 6), FVector(FMath::Cos(A), FMath::Sin(A), .25) * 110 * Big, 1.5f); } }
	}
	else if (Rig.bTurret) { const float K = Ease(After * 1.6f); P.Turret = 24 * K; P.Pop = FVector(-24, 18, -6) * K + FVector(0, 0, After < .5f ? 60 * After * (1 - 2 * After) : 0); P.Tumble = 4 * K; }
	else P.Recoil = 0;
	if (bPuff)
	{
		Stage.Burn(bToss ? World(Rig.Pivot + FVector(0, 0, 120)) : World(FVector(-40, 0, 130)), 1.25f); if (After > .3f) Stage.Burn(Deck + Fore * -20, .8f);
		if (!bToss && After < 2.4f) Stage.Jet(Bustle, (Up - Fore * .22).GetSafeNormal(), 1.05f - .25f * After);
	}
	for (FLoose& L : Loose)
	{
		if (L.bRest) continue;
		L.Vel.Z -= Pull * Big * Dt; L.Pos += L.Vel * Dt; L.Turn += L.Spin * Dt; const double Floor = Ground.Ground(L.Pos.X, L.Pos.Y) + L.Low;
		if (L.Pos.Z < Floor && L.Vel.Z < 0) { L.Pos.Z = Floor; if (L.Vel.Z > -45 * Big) L.bRest = true; L.Vel = FVector(L.Vel.X * .5, L.Vel.Y * .5, L.Vel.Z * -.32); L.Spin *= .45f; }
	}
}
