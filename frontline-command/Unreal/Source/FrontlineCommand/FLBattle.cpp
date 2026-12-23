#include "FLBattle.h"
#include "FLFight.h"

bool FFLBattle::bBusy = true;

void FLSquad(const IFLStage& Stage, FFLPose& P, bool bTeam, const FVector& Centre, const FVector& D, float Back, float Clock, float Hit, float Dead, int32 Lost)
{
	static const float Ahead[] = {24, -8, -34, -78, -92, -62}, Near[] = {-8, 56, -68, 20, -44, 92}, TeamAhead[] = {24, -24, -36, -86}, TeamNear[] = {0, 58, -62, 8}; static const int32 Way[] = {Kneel, Aim, Prone, Aim, Kneel, Crouch}, TeamWay[] = {Kneel, Crouch, Prone, Aim};
	P.Pos = FVector(Centre.X, Centre.Y, Stage.Ground(Centre.X, Centre.Y)); P.Rot = FRotationMatrix::MakeFromXZ(D, FVector::UpVector).ToQuat(); const FVector Side = FVector(0, D.X, 0); P.Men.SetNum(bTeam ? 4 : 6);
	for (int32 I = 0; I < P.Men.Num(); I++)
	{
		const float Left = FMath::Max(0.f, Back - I * 9.f); FVector W = Centre + D * ((bTeam ? TeamAhead : Ahead)[I] - Left) + FVector(0, (bTeam ? TeamNear : Near)[I], 0); FFLMan& M = P.Men[I]; M.Yaw = (I * 37 % 13 - 6) * 1.2f;
		const bool bOut = Dead > I * .07f && Dead > 0; const bool bShot = I >= P.Men.Num() - Lost && Hit < 90;
		if (bOut || bShot) { M.Frame = Down; M.Yaw = I * 71.f - 160; if (bOut) W += FVector((I * 29 % 17 - 8) * 1.6, (I * 53 % 19 - 9) * 1.4, 0) * FMath::Min(1.f, (Dead - I * .07f) * 5); }
		else if (Left > 1) M.Frame = (int32)(FMath::Fmod(Clock * 1.9f + I * .37f, 1.f) * 8) % 8;
		else if (Hit < 1.1f && !(bTeam && I == 0)) M.Frame = I % 2 ? Crouch : Prone;   // heads down
		else M.Frame = (bTeam ? TeamWay : Way)[I];
		const FVector O = W - P.Pos; M.At = FVector(FVector::DotProduct(O, D), FVector::DotProduct(O, Side), Stage.Ground(W.X, W.Y) - P.Pos.Z - 1) * (1 / P.Scale);
	}
}
FVector FLSquadTip(const FFLPose& P, const FString& Model, int32 Man)
{
	if (!P.Men.Num()) return P.Pos; const FFLMan& M = P.Men[Man % P.Men.Num()]; const FVector Tip = Man == 0 && Model.StartsWith(TEXT("Team_")) ? LauncherTip(Model) : RifleTip(M.Frame);
	return FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(M.At + FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(M.Yaw)) * Tip);
}

FVector FFLBattle::Land(double X, double Y) const { return FVector(X, Y, Stage->Ground(X, Y)); }
void FFLBattle::Add(TArray<FString>& Models, const FFLFighter& K, const FVector& At, const FVector& D, float Speed, float Stop, bool bWreck)
{
	FUnit U; U.Model = K.Model; U.K = K; if (!FFLRigData::IsSquad(U.Model)) U.Rig = FFLRigData::For(U.Model); U.At = At; U.D = D; U.Speed = Speed; U.Stop = Stop; U.bWreck = bWreck; U.Next = Rnd.FRandRange(.5f, 3.f); U.Pose.Scale = K.Scale; Units.Add(U); Models.Add(U.Model);
}
void FFLBattle::Begin(IFLStage* InStage, const FString& Left, const FString& Right, TArray<FString>& Models, int32 Seed)
{
	Stage = InStage; Rnd = FRandomStream(Seed); if (!bBusy) return; bool bGunship = false;
	for (int32 S = 0; S < 2; S++)
	{
		const FVector D(S ? -1 : 1, 0, 0); FL::FCard C{}; const FString Code = S ? Right : Left; for (int32 N = 0; N < 4; N++) if (Code == NationCode((FL::ENation)N)) C.Nation = (FL::ENation)N;
		static const TCHAR* Light[] = {TEXT("Bradley"), TEXT("Warrior"), TEXT("BMP3"), TEXT("ZBD04")}; const FFLFighter Ifv = FLKinds::Autocannon(Light[(int32)C.Nation]);
		auto At = [&](double Back, double Deep) { return FVector(D.X * -(Back + Rnd.FRandRange(-45, 45)), -(Deep + Rnd.FRandRange(-22, 22)), 0); };
		C.Art = ""; C.Type = FL::EType::Tank; const FFLFighter Tank = FighterFor(C);
		const double Lead = Rnd.FRandRange(820, 1020); const float Pace = Rnd.FRandRange(55, 80);
		for (int32 I = 0; I < 3; I++) Add(Models, Tank, At(Lead + I * 190, 390 + I * 185), D, Pace, 420 + I * 150);   // a platoon in echelon: each tank behind and outside the one before
		for (int32 I = 0; I < 2; I++) Add(Models, Ifv, At(Rnd.FRandRange(600, 760) + I * 230, 860 + I * 190), D, Rnd.FRandRange(60, 90), 260 + I * 210);
		C.Type = FL::EType::Infantry; const FFLFighter Foot = FighterFor(C); Add(Models, Foot, FVector(D.X * -Rnd.FRandRange(560, 760), -Rnd.FRandRange(195, 235), 0), D, 95, Rnd.FRandRange(380, 480)); Add(Models, Foot, At(860, 520), D, 90, 560);
		C.Type = FL::EType::Artillery; for (int32 I = 0; I < 2; I++) Add(Models, FighterFor(C), FVector(D.X * -(1180 + I * 210), -(1330 + I * 120), 0), D, 0, 0);   // a battery firing over everyone's heads
		if (S == 0) { FFLFighter Lorry = Ifv; Lorry.Model = TEXT("Truck"); Lorry.Shots = 0; for (int32 I = 0; I < 3; I++) Add(Models, Lorry, FVector(D.X * -(700 + I * 210), -1190, 0), D, 70, 250 + I * 210); }   // supplies coming up in a column
		if (S == Rnd.RandRange(0, 1) || S == 1 && !bGunship) { bGunship = true; C.Type = FL::EType::Bomber; Add(Models, FighterFor(C), FVector(D.X * -Rnd.FRandRange(900, 1300), -Rnd.FRandRange(620, 860), 0), D, Rnd.FRandRange(150, 200), Rnd.FRandRange(240, 420)); }
		// what earlier attacks left behind
		const double A = Rnd.FRandRange(-.9, .9), B = Rnd.FRandRange(-2.4, 2.4); Add(Models, Tank, FVector(D.X * -Rnd.FRandRange(60, 260), -Rnd.FRandRange(500, 580), 0), FVector(FMath::Cos(A) * D.X, FMath::Sin(A), 0), 0, 0, true); Add(Models, Ifv, FVector(D.X * -Rnd.FRandRange(320, 620), -Rnd.FRandRange(1000, 1120), 0), FVector(FMath::Cos(B), FMath::Sin(B), 0), 0, 0, true);
	}
}
void FFLBattle::Step(float Dt, bool bShow)
{
	Clock += Dt; Smoke += Dt; const bool bSmoke = Smoke > .10f; if (bSmoke) Smoke = 0;
	for (int32 I = 0; I < Units.Num(); I++)
	{
		FUnit& U = Units[I]; FFLPose& P = U.Pose; P.bShow = bShow; U.Fired += Dt; const bool bSquad = U.K.Move == EFLMove::Foot;
		const double Left = FMath::Max(0.0, FMath::Abs(U.At.X) * (U.At.X * U.D.X < 0 ? 1 : -1) - U.Stop); const float V = U.bWreck ? 0 : U.Speed * FMath::Min(1.0, Left / (bSquad ? 1 : 90)); U.At += U.D * V * Dt;
		if (!bShow) continue;
		if (bSquad) { P.Scale = U.K.Scale; FLSquad(*Stage, P, false, U.At, U.D, Left, Clock + I, 99, 0, 0); }
		else if (U.K.Move == EFLMove::Hover)
		{
			// comes in low with its nose down, then hangs there with its nose up a little, firing past the tanks
			P.Pos = U.At + FVector(0, 0, FMath::Max(0.f, Stage->Ground(U.At.X, U.At.Y)) + 235 + 5 * FMath::Sin(Clock * 1.3f + I)); P.Rotor += Dt * 1700;
			P.Rot = FRotationMatrix::MakeFromXZ(U.D, FVector::UpVector).ToQuat() * FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(.07f * V + 2 * FMath::Sin(Clock * .9f))) * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(3 * FMath::Sin(Clock * .7f)));
			if (V > 60 || Clock < U.Next) continue;
			U.Next = Clock + Rnd.FRandRange(2.2f, 4.f); const FVector To = Land(U.At.X + U.D.X * Rnd.FRandRange(600, 1000), U.At.Y - Rnd.FRandRange(-60, 200)); for (int32 N = 0; N < 9; N++) Bursts.Add({P.Pos + U.D * 60 - FVector(0, 0, 28), To + FVector(N * 11 * U.D.X, Rnd.FRandRange(-18, 18), 0), Clock + N * .09f}); continue;
		}
		else
		{
			float Slope, Lean; FLStand(*Stage, U.At, FVector(U.D.X < 0 ? -1 : 1, 0, 0), 70, 36, 1.2, P.Pos, Slope, Lean); P.Rot = FRotationMatrix::MakeFromXZ(U.D, FVector::UpVector).ToQuat() * FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Slope)) * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(-Lean));
			P.Body = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(.5f * FMath::Sin(Clock * 9 + I) * V / 60 - 3 * FMath::Exp(-4 * U.Fired) * FMath::Sin(11 * U.Fired))); if (U.At.Y > -600) P.Travel += V * Dt; P.Recoil = U.Fired < 2 ? 20 * FMath::Exp(-5.5f * U.Fired) : 0;
			if (U.bWreck) { FFLDoom::Cold(P, U.Rig, FFLDoom::Tosses(U.Model)); if (bSmoke) Stage->Burn(P.Pos + FVector(0, 0, 26), U.At.Y < -900 ? 1.7f : 1.25f); continue; }
			if (bSmoke && V > 20) Stage->Dust(P.Pos - U.D * 80 + FVector(0, 0, 8), -U.D * 30 + FVector(0, 0, 18), 1.1f);
		}
		if (!U.K.Shots || V > 25 && !bSquad || bSquad && Left > 0 || Clock < U.Next) continue;
		// halted: fire across the field
		U.Next = Clock + Rnd.FRandRange(1.6f, 3.6f); const FVector To = Land(U.D.X * Rnd.FRandRange(650, 1300), U.At.Y - Rnd.FRandRange(-60, 420)) + FVector(0, 0, 25);
		if (bSquad) { for (int32 N = 0; N < 6; N++) { const FVector M = FLSquadTip(P, U.Model, N); if (P.Men[N].Frame != Crouch) Bursts.Add({M, To + FVector(0, Rnd.FRandRange(-60, 60), 0), Clock + N * .13f}); } continue; }
		if (U.K.Round == EFLRound::Bullet) { for (int32 N = 0; N < 4; N++) Bursts.Add({P.Pos + U.D * 80 + FVector(0, 0, 58), To, Clock + N * .17f}); continue; }
		if (U.K.bArc)   // a howitzer: barrel up, a flash and a cloud of smoke, and nothing to see of the shell
		{
			U.Fired = 0; U.Next = Clock + Rnd.FRandRange(2.4f, 5.f); const FVector A = FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(U.Rig.Muzzle); Stage->Muzzle(A, (U.D + FVector(0, 0, .6)).GetSafeNormal(), 1.3f); Stage->Dust(P.Pos + U.D * 60 + FVector(0, 0, 10), U.D * 22 + FVector(0, 0, 14), 1.8f); Stage->Sound(TEXT("gun_howitzer_1"), .10f, .8f); continue;
		}
		U.Fired = 0; FVector M = FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(U.Rig.Muzzle); Stage->Muzzle(M, U.D, .8f); Stage->Tracer(M, To, .24f, .8f); Stage->Far(To, 1.1f); Stage->Sound(TEXT("explosion"), .16f, .75f);
	}
	if (!bShow || !Units.Num()) { Bursts.Empty(); return; }
	for (int32 I = 0; I < Bursts.Num(); I++) if (Bursts[I].When <= Clock) { const FBurst B = Bursts[I]; Bursts.RemoveAt(I--); const FVector D = (B.To - B.From).GetSafeNormal(); Stage->Muzzle(B.From, D, .12f); Stage->Tracer(B.From, B.To, FVector::Dist(B.From, B.To) / 5200, .45f); }
	if ((Fight -= Dt) < 0)   // small arms across the far side of the field
	{
		Fight = Rnd.FRandRange(.25f, .9f); const double S = Rnd.RandRange(0, 1) ? 1 : -1, Y = -Rnd.FRandRange(500, 1300); const FVector A = Land(-S * Rnd.FRandRange(500, 1300), Y) + FVector(0, 0, 32), B = Land(S * Rnd.FRandRange(300, 1200), Y - Rnd.FRandRange(-200, 200)) + FVector(0, 0, Rnd.FRandRange(20, 70));
		for (int32 N = 0; N < 5; N++) Bursts.Add({A, B + FVector(0, 0, Rnd.FRandRange(-15, 15)), Clock + N * .09f});
	}
	if ((Boom -= Dt) < 0)   // shells land in salvoes of three to five that walk across the field, now and then a far heavier one on the horizon
	{
		if (Salvo-- <= 0) { Salvo = Rnd.RandRange(2, 4); Walk = FVector(Rnd.FRandRange(-1500, 1500), -Rnd.FRandRange(700, 1900), 0); Way = FVector(Rnd.FRandRange(-190, 190), Rnd.FRandRange(-90, 90), 0); Heavy = Rnd.FRandRange(1.f, 2.1f); }
		Stage->Far(Land(Walk.X, Walk.Y), Heavy * Rnd.FRandRange(.8f, 1.15f)); Walk += Way + FVector(Rnd.FRandRange(-50, 50), Rnd.FRandRange(-40, 40), 0); Walk.Y = FMath::Min(Walk.Y, -620.0);
		Stage->Sound(TEXT("explosion"), Rnd.FRandRange(.06f, .16f), Rnd.FRandRange(.55f, .75f)); Boom = Salvo > 0 ? Rnd.FRandRange(.16f, .42f) : Rnd.FRandRange(.6f, 1.4f);
	}
}
