#include "FLOrder.h"

namespace
{
float Smooth(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3 - 2 * T); }
FQuat Spin(double X, double Y, double Z, float Degrees) { return FQuat(FVector(X, Y, Z), FMath::DegreesToRadians(Degrees)); }
FQuat Facing(const FVector& D) { return FRotationMatrix::MakeFromXZ(D, FVector::UpVector).ToQuat(); }
/** Drives at V, then brakes over Brake seconds to stop on the mark at time Stop + Brake. */
float ShortOf(float T, float V, float Stop, float Brake, float& Speed)
{
	if (T < Stop) { Speed = V; return V * (Stop - T) + V * Brake * .5f; }
	const float L = Stop + Brake - T; if (L <= 0) { Speed = 0; return 0; }
	Speed = V * L / Brake; return V * L * L / (2 * Brake);
}
float Settle(float T, float Stop, float Brake) { const float Rest = T - Stop - Brake; return Rest < 0 ? (T > Stop ? Smooth((T - Stop) / .22f) : 0) : FMath::Exp(-5 * Rest) * FMath::Cos(11 * Rest); }
}

int32 FFLOrder::Add(const FString& Model, float Scale) { FFLFight::FSide S; S.K = {TEXT(""), TEXT(""), TEXT(""), FFLRigData::IsSquad(Model) ? EFLMove::Foot : EFLMove::Ground, 1, 0.f, 0.f}; S.K.Scale = Scale; S.Model = Model; return Add(S); }
int32 FFLOrder::Add(const FFLFight::FSide& S)
{
	FActor A; A.K = S.K; A.bHQ = S.bHQ; A.bDies = S.bDies; if (!A.bHQ && !FFLRigData::IsSquad(S.Model)) A.Rig = FFLRigData::For(S.Model); A.D = D; Actors.Add(A);
	FFLPose P; P.Scale = A.bHQ ? 1.f : A.K.Scale; Poses.Add(P); Models.Add(S.Model); return Actors.Num() - 1;
}

void FFLOrder::Begin(IFLStage* InStage, EFLScene InKind, const TArray<FFLFight::FSide>& Cast, const FString& Nation, const FString& Enemy, bool bLeft, bool bQuick, const FVector& CardAt, const FVector& Home, const FVector& HomeAt, float InHomeFov, int32 Seed)
{
	*this = FFLOrder(); Stage = InStage; Kind = InKind; Rnd = FRandomStream(Seed); D = FVector(bLeft ? 1 : -1, 0, 0); CardPos = CardAt; HomePos = Home; HomeLook = HomeAt; HomeFov = InHomeFov;
	for (const FFLFight::FSide& S : Cast) Add(S);
	First = Cast.Num(); float A = 0, B = 0, C = 0;   // lengths of the shots
	const bool bBig = Cast.Num() && Cast[0].bDies; const float Hit = bBig ? (Cast[0].bHQ ? 3.9f : 4.9f) : 2.0f;
	switch (Kind)
	{
	case EFLScene::Convoy: for (int32 I = 0; I < 3; I++) Add(TEXT("Truck")); A = 2.1f; B = 2.0f; break;
	case EFLScene::Muster: for (int32 I = 0; I < 3; I++) Add(TEXT("Truck")); for (int32 I = 0; I < 2; I++) Add(FString(TEXT("Squad_")) + Nation); A = 2.1f; B = 2.2f; break;
	case EFLScene::AirDrop: for (int32 I = 0; I < 5; I++) Add(TEXT("Crate"), .16f); Add(Nation == TEXT("uk") ? TEXT("ApacheUK") : Nation == TEXT("ru") ? TEXT("Ka52") : Nation == TEXT("cn") ? TEXT("Z10") : TEXT("Apache")); A = 2.2f; B = 2.1f; break;
	case EFLScene::Recon: Add(Nation == TEXT("cn") ? TEXT("WingLoong") : TEXT("Reaper")); A = 1.7f; B = 1.9f; break;
	case EFLScene::Fortify: for (int32 I = 0; I < 5; I++) Add(TEXT("Barrier")); A = 3.0f; B = 1.4f; break;
	case EFLScene::Support: A = 2.6f; break;
	case EFLScene::Cruise: Weapon = TEXT("Tomahawk"); Add(TEXT("Patriot")); A = 1.7f; B = 1.7f; C = Hit; break;
	case EFLScene::AirLaunch: Weapon = TEXT("StormShadow"); Add(TEXT("Typhoon")); A = 1.7f; B = 1.7f; C = Hit; break;
	case EFLScene::Ballistic: Weapon = Nation == TEXT("ru") ? TEXT("Iskander") : TEXT("PHL370"); Add(Nation == TEXT("ru") ? TEXT("S400") : TEXT("PHL16")); A = 1.8f; B = 1.0f; C = Hit; break;
	case EFLScene::Barrage: Weapon = Nation == TEXT("ru") ? TEXT("Tos220") : TEXT("Gmlrs"); Add(Nation == TEXT("ru") ? TEXT("Tos") : Nation == TEXT("cn") ? TEXT("PHL16") : Nation == TEXT("uk") ? TEXT("M270") : TEXT("Himars")); A = 1.9f; B = 4.6f; break;
	case EFLScene::Mine: A = 1.55f; B = bBig ? 4.6f : 1.0f; break;
	}
	Parts.Add({EPart::Dive, bQuick ? .35f : .5f}); const bool bCut = bQuick && B > 0 && Kind != EFLScene::Mine;   // short scenes go straight to the point
	if (!bCut) Parts.Add({EPart::First, A});
	if (B > 0 && !(bCut && C > 0)) Parts.Add({EPart::Second, B});
	if (C > 0) Parts.Add({EPart::Third, C});
	Parts.Add({EPart::Home, 1.35f});
	// where everyone stands
	for (int32 I = 0; I < First; I++)
	{
		FActor& X = Actors[I]; const bool bFriend = Kind == EFLScene::Support || Kind == EFLScene::Fortify; X.D = bFriend ? D : -D; X.At = Middle() + D * (bFriend ? 0 : 300);
		if (Kind == EFLScene::Barrage) X.At = Middle() + D * ((I - (First - 1) * .5) * 245) + FVector(0, I % 2 ? -48 : 34, 0);
		if (Kind == EFLScene::Support) X.At = Middle() + FVector(0, I == 0 ? 74 : -58, 0) + D * (I == 0 ? 60 : 0);
		if (Kind == EFLScene::Mine) X.At = Middle();
	}
	if (Kind == EFLScene::Barrage) { for (int32 I = 0; I < First; I++) Falls.Add(Actors[I].At); while (Falls.Num() < 12) Falls.Add(Middle() + D * Rnd.FRandRange(-620, 620) + FVector(0, Rnd.FRandRange(-190, 120), 0)); }
	Field.Begin(Stage, bLeft ? Nation : Enemy, bLeft ? Enemy : Nation, Models, Seed + 1); Enter();
}
void FFLOrder::Skip() { if (Parts[Shot].Kind == EPart::Home) return; Shot = Parts.Num() - 1; T = 0; Enter(); }
void FFLOrder::Enter()
{
	Delta = 0; Puff = 0; Still = Parts[Shot].Len * .55f; const EPart K = Parts[Shot].Kind; bTable = K == EPart::Dive || K == EPart::Home;
	if (Shot == 1)
	{
		const TCHAR* Loop = Kind == EFLScene::AirDrop ? TEXT("heli_oh58_loop") : Kind == EFLScene::AirLaunch ? TEXT("jet_f35c_pass") : Kind == EFLScene::Support || Kind == EFLScene::Mine ? Actors[0].K.Engine : Kind == EFLScene::Fortify || Kind == EFLScene::Recon ? TEXT("") : TEXT("engine_leopard2"); Stage->Engine(Loop, .6f);
	}
	if (K == EPart::Home) { Stage->Engine(FString(), 0); if (!bResults) { bResults = true; Stage->Results(); } }
}

// ---------- building blocks ----------
void FFLOrder::Drive(int32 I, const FVector& Mark, double Back, float Speed, float Rock)
{
	FActor& X = Actors[I]; FFLPose& P = Poses[I]; float Slope, Lean; const FVector At = Mark - X.D * Back; const bool bFoot = X.K.Move == EFLMove::Foot;
	if (bFoot) { FLSquad(*Stage, P, Models[I].StartsWith(TEXT("Team_")), Mark, X.D, Back, Clock + I, X.HitAge, X.bDead ? FMath::Max(X.DeadAge, .001f) : 0.f, 0); P.bShow = true; return; }
	if (X.K.Move == EFLMove::Hover || X.K.Move == EFLMove::Pass)   // aircraft caught on the ground
	{
		FLStand(*Stage, At, X.D, 60, 30, X.K.Move == EFLMove::Hover ? 0 : 130 * X.K.Scale, P.Pos, Slope, Lean); P.Rot = Facing(X.D) * Spin(0, 1, 0, Slope) * Spin(1, 0, 0, -Lean);
	}
	else
	{
		FLStand(*Stage, At, X.D, 70, 36, 1.2, P.Pos, Slope, Lean); const float Shake = Speed > 1 ? .5f * FMath::Sin(Clock * 31 + I * 2) : 0;
		P.Rot = Facing(X.D) * Spin(0, 1, 0, Slope) * Spin(1, 0, 0, -Lean); P.Body = Spin(0, 1, 0, Rock + Shake + 3.2f * FMath::Exp(-4.f * X.HitAge) * FMath::Sin(13 * X.HitAge)) * Spin(1, 0, 0, 2.f * FMath::Exp(-4.f * X.HitAge) * FMath::Sin(15 * X.HitAge)); P.Travel = -Back;
		if (Speed > 40 && bPuff) for (int32 E = -1; E <= 1; E += 2) Stage->Dust(P.Pos - X.D * 84 + FVector(0, E * 33, 5), -X.D * 46 + FVector(0, 0, 20), 1.0f);
	}
	P.bShow = true;
}
void FFLOrder::Stand(int32 I)
{
	FActor& X = Actors[I]; FFLPose& P = Poses[I]; X.HitAge += Delta; if (X.bDead) X.DeadAge += Delta;
	if (X.bHQ)
	{
		const float Sink = X.bDead ? Smooth((X.DeadAge - .9f) / 1.6f) : 0; P.bShow = true; P.Pos = X.At + FVector(0, 0, G(X.At.X, X.At.Y) - 8 - 26 * Sink); P.Rot = Spin(1, 0, 0, 5 * Sink) * Spin(0, 0, 1, X.D.X > 0 ? -55 : 55); P.Char = X.bDead ? FMath::Clamp(X.DeadAge * .5f, 0.f, .9f) : 0;
		if (X.bDead) for (float W : {.45f, .9f, 1.35f, 1.8f}) if (X.DeadAge >= W && X.DeadAge - Delta < W) { Stage->Explosion(P.Pos + FVector(Rnd.FRandRange(-75, 75), Rnd.FRandRange(-20, 50), Rnd.FRandRange(40, 110)), 1.7f); Stage->Sound(TEXT("explosion"), 1.f, .75f); }
		if (X.bDead && bPuff) Stage->Burn(P.Pos + FVector(Rnd.FRandRange(-60, 60), Rnd.FRandRange(-30, 30), 80), 1.4f);
		return;
	}
	Drive(I, X.At, 0, 0); P.Turret = X.K.Move == EFLMove::Foot ? 0.f : 16.f; if (!X.bDead) return;
	Die(I);
}
void FFLOrder::Die(int32 I)
{
	FActor& X = Actors[I]; FFLPose& P = Poses[I]; if (X.K.Move == EFLMove::Foot) return;
	if (X.K.Move != EFLMove::Ground) { P.Char = FMath::Clamp(X.DeadAge * 3, 0.f, 1.f); if (bPuff) Stage->Burn(P.Pos + FVector(0, 0, 14), 1.2f); return; }
	if (!X.Doom.bOn) X.Doom.Begin(X.K.Model, X.Rig, Rnd.RandRange(1, 9999));
	X.Doom.Step(*Stage, *Stage, P, X.Rig, Delta, bPuff); Debris(X.Doom, X.K.Scale); Slow = FMath::Min(Slow, X.Doom.Slow());
}
void FFLOrder::Hurt(int32 I, float Size)
{
	FActor& X = Actors[I]; X.HitAge = 0; const FVector P = Poses[I].Pos + FVector(0, 0, X.bHQ ? 70 : 24); Stage->Explosion(P, Size); Stage->Sound(TEXT("explosion"), 1.f, .85f); if (X.bDies) { X.bDead = true; X.DeadAge = 0; if (X.bHQ || X.K.Move == EFLMove::Hover || X.K.Move == EFLMove::Pass) Stage->Wreck(P, X.bHQ ? 1.8f : 1.3f); }
}
void FFLOrder::Fly(const FVector& Pos, const FVector& Dir, float Smoke, float Burn)
{
	FRound R; R.Model = Weapon; R.Pos = Pos; R.Dir = Dir.GetSafeNormal(); Rounds.Add(R); const FVector Tail = Pos - R.Dir * 74; if (Burn > 0) Stage->Flame(Tail, R.Dir, Burn);
	if (Smoke > 0) for (int32 I = 0; I < 2; I++) Stage->Trail(Tail - R.Dir * (I * 34), Smoke);
}
void FFLOrder::Tube(int32 I, int32 N, FVector& Mouth, FVector& Out) const
{
	const FFLRigData& R = Actors[I].Rig; const FFLPose& P = Poses[I]; const FVector C(0, 0, 90), M = R.Tubes.Num() ? R.Tubes[N % R.Tubes.Num()] : R.Muzzle; Mouth = FTransform(P.Rot, P.Pos, FVector(P.Scale)).TransformPosition(C + P.Body * (M - C)); Out = P.Rot * (P.Body * R.Gun);
}

// ---------- the scenes ----------
void FFLOrder::Play()
{
	switch (Kind)
	{
	case EFLScene::Convoy: case EFLScene::Muster: PlayLorries(); break;
	case EFLScene::AirDrop: PlayAirDrop(); break;
	case EFLScene::Recon: PlayRecon(); break;
	case EFLScene::Fortify: PlayFortify(); break;
	case EFLScene::Support: PlaySupport(); break;
	case EFLScene::Cruise: case EFLScene::AirLaunch: case EFLScene::Ballistic: PlayMissile(); break;
	case EFLScene::Barrage: PlayBarrage(); break;
	case EFLScene::Mine: PlayMine(); break;
	}
}
void FFLOrder::PlayLorries()
{
	const float U = T / Parts[Shot].Len; float Speed;
	if (Parts[Shot].Kind == EPart::First)   // past the camera at the side of the track
	{
		for (int32 I = 0; I < 3; I++) Drive(I, Middle(), 420 - 300 * T + I * 265, 300);
		Cam = P3(130 - 20 * U, 175, 30); Look = P3(FMath::Clamp(-420 + 300 * T, -380.f, 120.f), 0, 34); Fov = 56 - 6 * U; return;
	}
	for (int32 I = 0; I < 3; I++) { const float Stop = .45f + I * .18f, Back = ShortOf(T, 260, Stop, .6f, Speed); Drive(I, Middle() + D * (210 - I * 235) + FVector(0, I == 1 ? -14 : 8, 0), Back, Speed, 2.4f * Settle(T, Stop, .6f)); }
	for (int32 I = 3; I < Actors.Num(); I++) Drive(I, Middle() + D * (I == 3 ? 300 : 120) + FVector(0, I == 3 ? 105 : 125, 0), FMath::Max(0.f, 1.7f - T) * 95, 0);   // the reserves run up and take positions
	if (At(1.3f)) Stage->Sound(TEXT("mortar_impact"), .25f, 1.4f);
	if (Kind == EFLScene::Muster) { Cam = P3(470 - 30 * U, 235 - 20 * U, 74); Look = P3(120, 40, 22); Fov = 48; }
	else { Cam = P3(400 - 60 * U, 300, 120 + 16 * U); Look = P3(10, 0, 30); Fov = 50; }
}
void FFLOrder::PlayAirDrop()
{
	const float U = T / Parts[Shot].Len; const bool bUp = Parts[Shot].Kind == EPart::First; FFLPose& H = Poses[5];
	for (int32 I = 0; I < 5; I++)   // swinging under their parachutes
	{
		FFLPose& P = Poses[I]; const double X = -190 + I * 105, Y = (I % 2 ? -85 : 45) + I * 6, Land = .55 + I * .27, Rate = 150; const FVector Spot = Middle() + D * X + FVector(0, Y, 0); const float Z = G(Spot.X, Spot.Y);
		const double Up = bUp ? 300 + I * 34 + (Parts[Shot].Len - T) * 95 : FMath::Max(0.0, (Land - T) * Rate); const bool bDown = !bUp && T >= Land; const float Sway = bDown ? 0 : 1;
		P.bShow = true; P.Pos = FVector(Spot.X, Spot.Y, Z + Up); P.Rot = Facing(D) * Spin(0, 0, 1, I * 37.f) * Spin(1, 0, 0, Sway * 6 * FMath::Sin(Clock * 1.6f + I * 1.9f)) * Spin(0, 1, 0, Sway * 5 * FMath::Cos(Clock * 1.3f + I));
		if (!bUp && At(Land)) { Stage->Sound(TEXT("mortar_impact"), .35f, .9f); for (int32 A = 0; A < 8; A++) { const double R = A * PI / 4; Stage->Dust(P.Pos + FVector(0, 0, 5), FVector(FMath::Cos(R), FMath::Sin(R), .25) * 75, .9f); } }
	}
	H.bShow = bUp; H.Rotor += Delta * 1700; H.Pos = P3(-560 + 520 * T, -170, 430); H.Rot = Facing(D) * Spin(0, 1, 0, 9) * Spin(1, 0, 0, 4 * FMath::Sin(Clock));
	if (bUp) { Cam = P3(30, 285, 24); Look = P3(0, -30, 330 - 50 * U); Fov = 66; } else { Cam = P3(235 - 25 * U, 235, 62); Look = P3(0, -10, 58 - 26 * U); Fov = 58; }
}
void FFLOrder::PlayRecon()
{
	FFLPose& P = Poses[First]; const float U = T / Parts[Shot].Len; P.bShow = true; P.Pos = P3(-240 + 150 * T, 0, 0); P.Pos.Z = 430; P.Rotor = Clock * 620; P.Rot = Facing(D) * Spin(1, 0, 0, 7 * FMath::Sin(Clock * .8f));
	if (Parts[Shot].Kind == EPart::First) { Cam = P.Pos + D * 260 + FVector(0, 300, -35 + 20 * U); Look = P.Pos; Fov = 52; }
	else { P.bShow = false; Cam = P.Pos + FVector(0, 260, 190); Look = P3(-60 + 190 * T, -190, 0); Fov = 40 - 8 * Smooth(U); }   // what its camera sees, closing in
}
void FFLOrder::PlayFortify()
{
	const FVector B = Middle(); const float U = T / Parts[Shot].Len; const bool bBuild = Parts[Shot].Kind == EPart::First; if (Actors[0].bHQ) { Actors[0].At = B; Stand(0); }
	for (int32 I = 0; I < 5; I++)   // set down one after another in an arc between the headquarters and the enemy
	{
		const double A = FMath::DegreesToRadians(-28.0 + I * 32.0); const FVector Out = D * FMath::Cos(A) + FVector(0, FMath::Sin(A), 0), S = B + Out * 205; const float When = .30f + I * .46f, Age = bBuild ? T - When : 9.f; FFLPose& P = Poses[First + I];
		const float Up = Age < 0 ? 85 * Age * Age * 14 : 0; P.bShow = Age > -.32f; P.Pos = FVector(S.X, S.Y, G(S.X, S.Y) - 2 + Up + (Age > 0 ? 3 * FMath::Exp(-9 * Age) * FMath::Abs(FMath::Sin(22 * Age)) : 0)); P.Rot = Facing(FVector(-Out.Y, Out.X, 0));
		if (bBuild && At(When)) { Stage->Sound(TEXT("mortar_impact"), .55f, .75f); for (int32 Q = 0; Q < 10; Q++) { const double R = Q * PI / 5; Stage->Dust(P.Pos + FVector(0, 0, 5), FVector(FMath::Cos(R), FMath::Sin(R), .2) * 85, 1.f); } }
	}
	if (bBuild) { Cam = P3(400 - 45 * U, 400, 165); Look = P3(35, 20, 45); Fov = 52; } else { Cam = P3(330, 300 - 30 * U, 135 + 10 * U); Look = P3(0, 0, 62); Fov = 50; }
}
void FFLOrder::PlaySupport()
{
	float Speed; const float U = T / Parts[Shot].Len, Back = ShortOf(T, 290, .95f, .55f, Speed); if (Actors.Num() > 1) Stand(1);
	Drive(0, Actors[0].At, Back, Speed, 2.6f * Settle(T, .95f, .55f)); Poses[0].Turret = 30 * (1 - Smooth((T - 1.3f) / .8f));
	Cam = P3(320 - 25 * U, 270, 62 + 10 * U); Look = P3(FMath::Clamp(40 - Back * .6, -190.0, 40.0), 0, 34); Fov = 50;
}
void FFLOrder::PlayMissile()
{
	const EPart K = Parts[Shot].Kind; const float U = T / Parts[Shot].Len; const int32 L = First; const bool bFall = Kind == EFLScene::Ballistic;
	if (K == EPart::First && Kind == EFLScene::AirLaunch)   // dropped, falls clear, then its engine lights
	{
		FFLPose& J = Poses[L]; J.bShow = true; J.Pos = P3(-420 + 560 * T, 0, 0); J.Pos.Z = 470; J.Rot = Facing(D) * Spin(1, 0, 0, T > .7f ? -26 * Smooth((T - .7f) / .9f) : 0);
		if (T > .4f) { const float A = T - .4f, Lit = FMath::Max(0.f, A - .45f); const FVector M = P3(-420 + 560 * T + 700 * Lit * Lit, 0, 0); J.Gone = 0; const float Drop = FMath::Min(A, .55f); Fly(FVector(M.X, M.Y, 436 - 30 * A - 122 * Drop * Drop), D, Lit > 0 ? 1.1f : 0, Lit > 0 ? 1.f : 0); }
		if (At(.85f)) Stage->Sound(TEXT("rpg_fire"), .9f, .8f);
		Cam = FVector(J.Pos.X, J.Pos.Y, J.Pos.Z) + D * 190 + FVector(0, 320, -60); Look = J.Pos + D * (40 + 60 * U) - FVector(0, 0, 25); Fov = 56; return;
	}
	if (K == EPart::First)   // from its launcher
	{
		Actors[L].D = D; Actors[L].At = Middle() - D * 120; const float Age = T - .5f; Actors[L].HitAge = Age > 0 ? Age : 99; Drive(L, Actors[L].At, 0, 0); FFLPose& P = Poses[L]; FVector M, Up; Tube(L, 0, M, Up);
		if (At(.5f)) { Stage->Muzzle(M, Up, .58f); Stage->Sound(TEXT("rpg_fire"), 1.f, .7f); }
		if (Age > 0 && Age < .55f && bPuff) for (int32 Q = 0; Q < 4; Q++) Stage->Dust(P.Pos - D * 70 + FVector(0, 0, 10), FVector(Rnd.FRandRange(-1, 1), Rnd.FRandRange(-1, 1), .25) * 130, 1.7f);
		FVector Eye = M; if (Age > 0) { const FVector Way = FMath::Lerp(Up, (D * .7 + FVector(0, 0, .7)).GetSafeNormal(), FMath::Min(1.f, Age * .6f)).GetSafeNormal(); Eye = M + FMath::Lerp(Up, Way, .5) * (90 * Age + 520 * Age * Age); Fly(Eye, Way, 1.7f, 1.8f); }
		Cam = P3(300, 330, 34 + 16 * U); Look = FMath::Lerp(P3(-90, 0, 84), Eye, Age > 0 ? FMath::Min(.75f, Age * 1.4f) : 0.f); Fov = 58; return;
	}
	if (K == EPart::Second)
	{
		if (bFall) { const FVector To = P3(300, 0, 0), From = To + FVector(D.X * -420, -260, 1900), P = FMath::Lerp(From, To, .15 + .80 * U * U); Fly(P, To - From, 1.3f); Cam = P3(390, 210, 26); Look = P; Fov = 58; if (At(.1f)) Stage->Sound(TEXT("jet_f16_takeoff"), .5f, 1.6f); return; }
		// hugging the ground
		const double X = -950 + 780 * T; const FVector P = P3(X, 0, 0); const double H = FMath::Max(G(P.X, P.Y), G(P.X + D.X * 130, P.Y)) + 95 + 5 * FMath::Sin(Clock * 3); const FVector M(P.X, P.Y, H); Fly(M, D + FVector(0, 0, .04 * FMath::Cos(Clock * 3)), 0, .45f);
		Cam = M - D * (300 - 70 * U) + FVector(0, 150 - 30 * U, 60); Look = M + D * 130 - FVector(0, 0, 12); Fov = 60 + 6 * U; if (At(.1f)) Stage->Sound(TEXT("jet_f35_pass"), .5f, 1.3f); return;
	}
	Stand(0); const FVector To = Poses[0].Pos + FVector(0, 0, Actors[0].bHQ ? 70 : 24), From = To + (bFall ? FVector(D.X * -200, -120, 900) : D * -900 + FVector(0, 0, 90)); const float Z = Actors[0].bHQ ? 1.f : Actors[0].K.Size, Hit = .42f;
	if (T < Hit) Fly(FMath::Lerp(From, To, T / Hit), To - From, 1.2f);
	if (At(Hit)) Hurt(0, bFall ? 2.5f : 2.1f);
	Slow = Actors[0].bDead && Actors[0].DeadAge < .42f ? .38f : 1.f;
	if (Actors[0].bHQ) { Cam = P3(300 - 215, 330, 82 + 14 * U); Look = P3(300, 0, 70); Fov = 48; } else { Cam = P3(300 - 185 * Z, (215 - 18 * U) * Z, 58 + 12 * U); Look = P3(300, 0, 32 + 14 * U); Fov = 50; }
}
void FFLOrder::PlayBarrage()
{
	const float U = T / Parts[Shot].Len; const int32 L = First;
	if (Parts[Shot].Kind == EPart::First)
	{
		Actors[L].D = D; Actors[L].At = Middle() - D * 120; Drive(L, Actors[L].At, 0, 0, -.8f * FMath::Abs(FMath::Sin(T * 21)) * (T > .4f ? 1 : 0)); const FFLPose& P = Poses[L];
		for (int32 I = 0; I < 9; I++) { const float When = .4f + I * .13f, Age = T - When; FVector O, Up; Tube(L, I, O, Up); if (At(When)) { Stage->Muzzle(O, Up, .5f); Stage->Dust(P.Pos - D * 70 + FVector(0, 0, 14), -D * 120 + FVector(0, 0, 26), 1.6f); if (I % 2 == 0) Stage->Sound(TEXT("rpg_fire"), .8f, 1.f); } if (Age > 0 && Age < .8f) Fly(O + Up * (400 * Age + 1300 * Age * Age - 40), Up, .9f, 1.f); }
		Cam = P3(225, 290, 32 + 14 * U); Look = P3(-60 + 40 * U, 0, 92 + 40 * U); Fov = 58; return;
	}
	for (int32 I = 0; I < First; I++) Stand(I);
	for (int32 I = 0; I < Falls.Num(); I++)
	{
		const float When = .45f + (I * 5 % 12) * .13f; const FVector& F = Falls[I]; const FVector To(F.X, F.Y, G(F.X, F.Y) + 12), From = To + D * -420 + FVector(0, 0, 640);
		if (T > When - .32f && T < When) Fly(FMath::Lerp(From, To, (T - When + .32f) / .32f), To - From, .7f);
		if (!At(When)) continue;
		if (I < First) Hurt(I, 1.25f); else { Stage->Explosion(To, 1.f); if (I % 2) Stage->Sound(TEXT("explosion"), .8f, 1.05f); for (int32 Q = 0; Q < 6; Q++) { const double R = Q * PI / 3; Stage->Dust(To, FVector(FMath::Cos(R), FMath::Sin(R), .5) * 90, 1.2f); } }
	}
	Cam = P3(-520 + 70 * U, 470, 170); Look = P3(-20 + 40 * U, -30, 30); Fov = 56;
}
void FFLOrder::PlayMine()
{
	FActor& X = Actors[0]; const bool bBlast = Parts[Shot].Kind == EPart::Second; const float U = T / Parts[Shot].Len; const FVector Mark = Middle(); const bool bFoot = X.K.Move == EFLMove::Foot; X.HitAge += Delta; if (X.bDead) X.DeadAge += Delta;
	if (!bBlast)
	{
		X.HitAge = 99; Drive(0, Mark, bFoot ? 0 : 260 * (Parts[Shot].Len - T), bFoot ? 0 : 260); Poses[0].Turret = 12;
		Cam = P3(-30 - 20 * U, 250, 44); Look = P3(FMath::Clamp(260 - 200 * U, 40.f, 260.f), 0, 22); Fov = 54;   // low, just beside the place it is about to reach
		return;
	}
	if (At(.02f)) { const FVector P = P3(-46, bFoot ? 34 : 0, 8); Stage->Explosion(P, 1.6f); Stage->Sound(TEXT("explosion"), 1.f, .7f); for (int32 Q = 0; Q < 12; Q++) { const double R = Q * PI / 6; Stage->Dust(P, FVector(FMath::Cos(R), FMath::Sin(R), 1.1) * 110, 1.6f); } X.HitAge = 0; if (X.bDies) { X.bDead = true; X.DeadAge = 0; } }
	Drive(0, Mark, 0, 0, bFoot ? 0 : -9 * FMath::Exp(-3.5f * T) * FMath::Cos(9 * T)); Poses[0].Pos.Z += bFoot ? 0 : FMath::Max(0.f, 90 * T - 240 * T * T);
	Slow = T < .35f ? .4f : 1.f; if (X.bDead) Die(0); Cam = P3(-170, 235 - 12 * U, 52 + 8 * U); Look = P3(10, 0, 34); Fov = 50;
}

bool FFLOrder::Step(float Dt)
{
	T += Dt; Clock += Dt; Puff += Dt; Delta = Dt;
	if (T >= Parts[Shot].Len) { if (Shot + 1 >= Parts.Num()) { Slow = 1; Fade = Bars = 0; return true; } Shot++; T = Dt; Enter(); Delta = Dt; }
	bPuff = Puff > .05f; if (bPuff) Puff = 0;
	Rounds.Empty(); Slow = 1; for (FFLPose& P : Poses) P.bShow = false;
	const EPart K = Parts[Shot].Kind; const float Len = Parts[Shot].Len, U = T / Len; Bars = 1;
	if (K == EPart::Dive || K == EPart::Home) Field.Step(0, false);
	if (K == EPart::Dive) { const float E = U * U; Cam = FMath::Lerp(HomePos, CardPos + FVector(0, 120, 135), E); Look = FMath::Lerp(HomeLook, CardPos, FMath::Min(1.f, E * 1.6f)); Fov = FMath::Lerp(HomeFov, 48.f, E); Bars = Smooth(U); Fade = FMath::Clamp((T - Len + .13f) / .12f, 0.f, 1.f); return false; }
	if (K == EPart::Home) { const float E = Smooth((T - .45f) / (Len - .45f)); Cam = FMath::Lerp(CardPos + FVector(0, 330, 370) - FVector(0, 18, 22) * T, HomePos, E); Look = FMath::Lerp(CardPos, HomeLook, E); Fov = FMath::Lerp(50.f, HomeFov, E); Bars = 1 - Smooth(U * 2); Fade = FMath::Clamp(1 - T / .16f, 0.f, 1.f); return false; }
	Field.Step(Dt, true); Play(); Cam.Z = FMath::Max(Cam.Z, (double)G(Cam.X, Cam.Y) + 13); Cam += FVector(FMath::PerlinNoise1D(Clock * .9f), FMath::PerlinNoise1D(Clock * 1.1f + 7), FMath::PerlinNoise1D(Clock * 1.3f + 3)) * 3;
	Fade = FMath::Max(Shot == 1 ? FMath::Clamp(1 - T / .16f, 0.f, 1.f) : 0.f, Shot + 2 == Parts.Num() ? FMath::Clamp((T - Len + .14f) / .13f, 0.f, 1.f) : 0.f);
	return false;
}
