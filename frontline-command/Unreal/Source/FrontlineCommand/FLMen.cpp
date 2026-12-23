#include "FLMen.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include <algorithm>
#include <cmath>
#include <string>

// Everything here is worked out in metres with x forward, y left and z up, as the recordings are, and turned into Unreal's axes at the very end.
namespace
{
	constexpr int32 N = 18; constexpr int32 Parent[N] = {-1, 0, 1, 2, 2, 4, 5, 6, 2, 8, 9, 10, 0, 12, 13, 0, 15, 16};
	enum { Pelvis, Belly, Chest, Head, UArmL, FArmL, HandL, FingL, UArmR, FArmR, HandR, FingR, ThighL, ShinL, FootL, ThighR, ShinR, FootR };
	FQuat Mix(const FQuat& A, const FQuat& B, double T) { const double S = (A.X * B.X + A.Y * B.Y + A.Z * B.Z + A.W * B.W < 0 ? -1 : 1) * T, R = 1 - T; const double X = A.X * R + B.X * S, Y = A.Y * R + B.Y * S, Z = A.Z * R + B.Z * S, W = A.W * R + B.W * S, L = 1 / std::max(1e-9, std::sqrt(X * X + Y * Y + Z * Z + W * W)); return FQuat(X * L, Y * L, Z * L, W * L); }
	FQuat Axis(double X, double Y, double Z, double Deg) { return FQuat(FVector(X, Y, Z), Deg * .017453292519943295); }
	/** Turned to the left, then leaning forward, then rolled. */
	FQuat Tip3(double Yaw, double Pitch, double Roll) { return Axis(0, 0, 1, Yaw) * Axis(0, 1, 0, Pitch) * Axis(1, 0, 0, Roll); }
	FVector Unit(const FVector& V) { return V / std::max(1e-9, V.Size()); }
	/** The turn that takes direction A, with B across it, to C with D across it. */
	FQuat Frame(FVector A, FVector B, FVector C, FVector D)
	{
		A = Unit(A); C = Unit(C); B = Unit(B - A * (A | B)); D = Unit(D - C * (C | D)); const double Dot = A | C; FQuat Q;
		if (Dot < -.9999) Q = FQuat(B, 3.14159265358979); else { const FVector X = A ^ C; const double W = 1 + Dot, L = 1 / std::sqrt(X.X * X.X + X.Y * X.Y + X.Z * X.Z + W * W); Q = FQuat(X.X * L, X.Y * L, X.Z * L, W * L); }
		const FVector M = Q.RotateVector(B); return FQuat(C, std::atan2((M ^ D) | C, M | D)) * Q;
	}
	/** Bends the limb a-b-c so that it runs from A to C with its middle joint towards Pole. */
	void Limb(const FVector& a, const FVector& b, const FVector& c, const FVector& A, const FVector& C, const FVector& Pole, FQuat& Q1, FQuat& Q2, FVector& B, FVector& E)
	{
		const double L1 = (b - a).Size(), L2 = (c - b).Size(); const FVector D = C - A; const double L = std::clamp(D.Size(), std::abs(L1 - L2) + .02, (L1 + L2) * .999); const FVector U = Unit(D); const double X = (L1 * L1 - L2 * L2 + L * L) / (2 * L), H = std::sqrt(std::max(0., L1 * L1 - X * X)); const FVector P = Unit(Pole - U * (Pole | U));
		B = A + U * X + P * H; E = A + U * L; const FVector R = (b - a) ^ (c - b), M = (B - A) ^ (E - B); Q1 = Frame(b - a, R, B - A, M); Q2 = Frame(c - b, R, E - B, M);
	}
	double Ease(double T) { T = std::clamp(T, 0., 1.); return T * T * (3 - 2 * T); }
	/** Slow unrepeating wander between -1 and 1. */
	double Drift(double T, int32 Seed) { const double S = Seed % 1000 * .7; return (std::sin(T * .91 + S) + std::sin(T * .57 + S * 1.7) + std::sin(T * .23 + S * 2.9)) / 3; }
}
const TCHAR* FFLMoves::Bone(int32 I) { static const TCHAR* Names[] = {TEXT("pelvis"), TEXT("belly"), TEXT("chest"), TEXT("head"), TEXT("uarmL"), TEXT("farmL"), TEXT("handL"), TEXT("fingL"), TEXT("uarmR"), TEXT("farmR"), TEXT("handR"), TEXT("fingR"), TEXT("thighL"), TEXT("shinL"), TEXT("footL"), TEXT("thighR"), TEXT("shinR"), TEXT("footR"), TEXT("rifle")}; return Names[I]; }
bool FFLMoves::Load()
{
	TArray<uint8> Raw; if (!FFileHelper::LoadFileToArray(Raw, *(FPaths::ProjectContentDir() / TEXT("Data/moves.bin"))) || Raw.Num() < 12) return false;
	const uint8* P = Raw.GetData(); int32 At = 4, Parts = 0, Count = 0; const int32 End = Raw.Num(); auto Get = [&](void* To, int32 Bytes) { if (At + Bytes > End) return false; FMemory::Memcpy(To, P + At, Bytes); At += Bytes; return true; };
	Get(&Parts, 4); Get(&Count, 4); if (P[0] != 'M' || P[1] != 'O' || P[2] != 'V' || P[3] != '1' || Parts != N || Count < 1 || Count > 200) return false;
	for (int32 I = 0; I < N + 5; I++) { float F[3]; if (!Get(F, 12)) return false; (I < N ? Rest[I] : I == N ? TipL : I == N + 1 ? TipR : I == N + 2 ? ToeL : I == N + 3 ? ToeR : Gun0) = FVector(F[0], F[1], F[2]); }
	Clips.clear();
	for (int32 C = 0; C < Count; C++)
	{
		char Name[17] = {0}; FClip K; if (!Get(Name, 16) || !Get(&K.Frames, 4) || !Get(&K.Rate, 4) || !Get(&K.Length, 4) || K.Frames < 1 || K.Frames > 5000) return false; const std::string S = Name;
		for (int32 F = 0; F < K.Frames; F++) { float V[3 + N * 4]; if (!Get(V, sizeof(V))) return false; K.H.push_back(FVector(V[0], V[1], V[2])); for (int32 I = 0; I < N; I++) K.Q.push_back(FQuat(V[3 + I * 4], V[4 + I * 4], V[5 + I * 4], V[6 + I * 4])); }
		for (const auto& W : std::initializer_list<std::pair<const char*, int32*>>{{"Run0", &Run0}, {"Run1", &Run1}, {"Stand", &Stand}, {"Ready", &Ready}, {"Kneel", &Kneel}, {"Tripod", &Tripod}, {"Prone", &Prone}, {"Crouch", &Crouch}, {"Hang", &Hang}, {"Fall0", &Fall[0]}, {"Fall1", &Fall[1]}, {"Fall2", &Fall[2]}, {"Fall3", &Fall[3]}}) if (S == W.first) *W.second = C;
		Clips.push_back(std::move(K));
	}
	return true;
}
void FFLMoves::Sample(const FClip& C, double Frame, bool bLoop, FBare& Out) const
{
	int32 A, B; double T; if (C.Frames < 2) { A = B = 0; T = 0; } else if (bLoop) { Frame = std::fmod(Frame, (double)C.Frames); if (Frame < 0) Frame += C.Frames; A = std::min((int32)Frame, C.Frames - 1); B = (A + 1) % C.Frames; T = Frame - A; } else { Frame = std::clamp(Frame, 0., C.Frames - 1.); A = std::min((int32)Frame, C.Frames - 2); B = A + 1; T = Frame - A; }
	for (int32 I = 0; I < N; I++) Out.Q[I] = Mix(C.Q[(size_t)A * N + I], C.Q[(size_t)B * N + I], T); Out.H = C.H[A] + (C.H[B] - C.H[A]) * T;
}
void FFLMoves::Joints(const FQuat* Q, const FVector& H, FVector* P) const { P[0] = H; for (int32 I = 1; I < N; I++) P[I] = P[Parent[I]] + Q[Parent[I]].RotateVector(Rest[I] - Rest[Parent[I]]); }
/** One thing a man can be doing, as he looks doing it. */
void FFLMoves::Layer(const FFLSoldier& S, EFLDo Do, float Since, double Clock, FBare& B) const
{
	const int32 Seed = S.Seed; const double Breath = std::sin(Clock * (Do == EFLDo::Run ? 3.2 : 1.7) + Seed % 97), Look = Drift(Clock, Seed); FVector Gun(.27, -.03, -.27); double GunYaw = 38, GunPitch = 14, GunRoll = 12, Tilt = 0, HeadYaw = 0, HeadPitch = 0, HeadRoll = 0, Lean = 0, Twist = 0; bool bShoulder = false, bLevel = true;
	const FVector To = S.Mark - S.At; const double Far = std::hypot(To.X, To.Y), Up = Far > 300 ? std::clamp(std::atan2(To.Z - 20, Far) * 57.2958, -20., 35.) : 0;
	auto Loop = [&](int32 Clip) { const FClip& C = Clips[Clip]; const double Span = C.Frames - 1, T = std::fmod(Clock * C.Rate * (.8 + Seed % 7 * .05) + Seed % 911, Span * 2); Sample(C, T > Span ? Span * 2 - T : T, false, B); };   // there and back, so it never jumps
	auto Shoulder = [&](double Drop) { bShoulder = true; Gun = FVector(.245, -.125, .005 - .10 * Drop); GunYaw = 1.2 * Drift(Clock * 2.1, Seed + 5) + 10 * Drop; GunPitch = -Up + .6 * Breath + .8 * Drift(Clock * 1.7, Seed + 9) + 26 * Drop; GunRoll = 0; HeadPitch = -Up * .8 + 4; HeadRoll = -10 * (1 - Drop); HeadYaw = -3 + 24 * Look * Drop; };
	const bool bFired = S.FireAge < 5; const double Rest01 = bFired ? 0 : Ease(.5 + .9 * Drift(Clock * .4, Seed + 31)) * Ease((S.FireAge - 5) / 1.5);     // between shots he lowers the weapon a little and looks about
	switch (Do)
	{
	case EFLDo::Run: { const FClip& C = Clips[Seed % 2 ? Run0 : Run1]; const double Phase = S.Stride / 100. / std::max(.5f, C.Length) + Seed % 17 / 17.; Sample(C, Phase * C.Frames, true, B); Lean = 7; const double Sw = std::sin(Phase * 6.2832); Gun = FVector(.26, -.03 + .015 * Sw, -.26 + .015 * std::cos(Phase * 12.566)); GunYaw = 38 + 5 * Sw; GunPitch = 16 + 3 * std::cos(Phase * 12.566); HeadPitch = 4; bLevel = false; break; }
	case EFLDo::Aim: case EFLDo::Fire: Loop(Ready); Lean = 6; Shoulder(Do == EFLDo::Aim ? .35 * Rest01 : 0); break;
	case EFLDo::Kneel: case EFLDo::KneelFire: Sample(Clips[S.bLauncher && S.Nation == 2 ? Tripod : Kneel], 0, false, B); B.H += FVector(.010 * Look, .012 * Drift(Clock * .8, Seed + 3), .004 * Breath); Twist = 5 * Drift(Clock * .7, Seed + 12); if (S.bLauncher) { Shoulder(0); Gun = S.Nation == 2 ? FVector(.40, -.06, -.255) : FVector(.27, -.135, .010); HeadRoll = -5; } else Shoulder(Do == EFLDo::Kneel ? .8 * Rest01 : 0); break;
	case EFLDo::Prone: case EFLDo::ProneFire: Sample(Clips[Prone], 0, false, B); B.H += FVector(0, .008 * Look, .003 * Breath); Shoulder(Do == EFLDo::Prone ? .15 * Rest01 : 0); Gun = FVector(.30, -.12, .03); GunPitch = std::max(-8., GunPitch); break;
	case EFLDo::Duck: Sample(Clips[Crouch], 0, false, B); B.H.Z -= .03; Lean = 8 + 2 * Breath; Gun = FVector(.28, -.07, -.19); GunYaw = 22; GunPitch = 22; HeadPitch = 26; HeadYaw = 14 * Drift(Clock * 2, Seed); break;
	case EFLDo::Chute: { Sample(Clips[Hang], 0, false, B); const FQuat Sway = Tip3(0, 7 * std::sin(Clock * .9 + Seed), 5 * std::sin(Clock * .7 + Seed * 2)); for (int32 I = 0; I < N; I++) B.Q[I] = Sway * B.Q[I]; for (int32 K : {ThighL, ThighR, ShinL, ShinR}) B.Q[K] = Tip3(0, 6 * Drift(Clock * 1.5, Seed + K), 0) * B.Q[K]; Gun = FVector(.17, -.06, -.34); GunYaw = 20; GunPitch = 70; B.Risers = 1; HeadPitch = 14; break; }
	case EFLDo::Fall: { const double Ahead = S.Blast.X * S.D.X + S.Blast.Y * S.D.Y; const int32 K = S.Blast.Size() > 100 ? 2 : Ahead < 0 ? 1 : Seed % 2 ? 0 : 3; const FClip& C = Clips[Fall[K]]; Sample(C, Since * C.Rate, false, B); B.H.X -= C.H[0].X; B.H.Y -= C.H[0].Y; break; }
	default: Loop(Stand); GunYaw = 32; GunPitch = 38; Gun = FVector(.24, -.06, -.24); HeadYaw = 34 * Look; HeadPitch = 3; break;
	}
	FVector P[N];
	if (Do != EFLDo::Fall)
	{
		if (Lean || Twist) { const FQuat L = Tip3(Twist, Lean, 0), Half = Tip3(Twist * .5, Lean * .5, 0); B.Q[Belly] = Half * B.Q[Belly]; B.Q[Chest] = L * B.Q[Chest]; }
		if (!(Lean || Twist) || bShoulder) B.Q[Chest] = Tip3(0, .8 * Breath, 0) * B.Q[Chest];
		const FQuat Face = Tip3(HeadYaw, HeadPitch, HeadRoll); B.Q[Head] = Do == EFLDo::Run ? Mix(B.Q[Head], Face, .6) : Face;
		if (S.FireAge < .16f && bShoulder) { const double K = std::exp(-S.FireAge * 22.); Gun.X -= .018 * K; GunPitch -= 1.6 * K; B.Q[Chest] = Tip3(0, -1.4 * K, 0) * B.Q[Chest]; B.Q[Head] = Tip3(0, -1. * K, 0) * B.Q[Head]; }
	}
	Joints(B.Q, B.H, P); const FVector Mid = (P[UArmL] + P[UArmR]) * .5, F = B.Q[Chest].RotateVector(FVector(1, 0, 0)); double Yaw = std::hypot(F.X, F.Y) > .3 ? std::atan2(F.Y, F.X) * 57.2958 : 0; if (Do == EFLDo::Chute) Yaw = 0;
	const FQuat Body = Axis(0, 0, 1, Yaw); B.Gun.At = Mid + Body.RotateVector(Gun); B.Gun.Turn = bShoulder ? Tip3(GunYaw, GunPitch, GunRoll) : Tip3(Yaw + GunYaw, GunPitch, GunRoll);
	if (bShoulder) { const FVector Sh = P[UArmR] + (P[UArmL] - P[UArmR]) * .22; B.Gun.At = B.Gun.Turn.RotateVector(FVector(.245, 0, 0)) + FVector(Sh.X, Sh.Y, Sh.Z) + FVector(0, 0, Gun.Z) + (S.bLauncher ? FVector(.02, 0, .01) : FVector::ZeroVector); if (Do == EFLDo::Prone || Do == EFLDo::ProneFire || (S.bLauncher && S.Nation == 2)) B.Gun.At = Mid + Body.RotateVector(Gun); }   // the butt stays in the shoulder wherever he points it
	B.Gun.Arms = 1;
	if (Do == EFLDo::Fall)
	{
		// he keeps hold for a moment, then the weapon drops beside him
		const FQuat G = B.Q[HandR] * Axis(0, 1, 0, 40); B.Gun.At = P[HandR] + G.RotateVector(FVector(.06, .01, .10)); B.Gun.Turn = G; B.Gun.Arms = (float)(1 - Ease(Since / .35)); const double T = Ease((Since - .35) / .5); const FClip& C = Clips[Fall[S.Blast.Size() > 100 ? 2 : S.Blast.X * S.D.X + S.Blast.Y * S.D.Y < 0 ? 1 : Seed % 2 ? 0 : 3]]; (void)C;
		const FVector Lie(B.H.X + .35, B.H.Y - .62, .035); B.Gun.At = B.Gun.At + (Lie - B.Gun.At) * T; B.Gun.At.Z = std::max(B.Gun.At.Z, .035); B.Gun.Turn = Mix(B.Gun.Turn, Tip3(20 + Seed % 120, 0, 88), T);
	}
}
void FFLMoves::Pose(const FFLSoldier& S, double Clock, FFLBody& Out) const
{
	if (Clips.empty()) return; FBare B; Layer(S, S.Do, S.bDead ? S.DeadAge : S.Since, Clock, B);
	const bool bLow = S.Do == EFLDo::Prone || S.Do == EFLDo::ProneFire || S.Old == EFLDo::Prone || S.Old == EFLDo::ProneFire; const double Span = S.Do == EFLDo::Fall ? .16 : bLow ? .85 : .42, Age = S.bDead ? S.DeadAge : S.Since;
	if (S.Old != S.Do && Age < Span)   // carry over from what he was doing before
	{
		FBare A; Layer(S, S.Old, S.OldSince + (float)Age, Clock, A); const double T = Ease(Age / Span); for (int32 I = 0; I < N; I++) B.Q[I] = Mix(A.Q[I], B.Q[I], T); B.H = A.H + (B.H - A.H) * T; B.Gun.At = A.Gun.At + (B.Gun.At - A.Gun.At) * T; B.Gun.Turn = Mix(A.Gun.Turn, B.Gun.Turn, T); B.Gun.Arms = (float)(A.Gun.Arms + (B.Gun.Arms - A.Gun.Arms) * T); B.Risers = (float)(A.Risers + (B.Risers - A.Risers) * T);
	}
	FVector P[N]; Joints(B.Q, B.H, P); const FQuat G = B.Gun.Turn; const FQuat Turned = Axis(0, 0, 1, std::atan2(B.Q[Chest].RotateVector(FVector(1, 0, 0)).Y, B.Q[Chest].RotateVector(FVector(1, 0, 0)).X) * 57.2958);
	if (B.Gun.Arms > .001f) for (int32 K = 0; K < 2; K++)
	{
		const int32 Up = K ? UArmR : UArmL, Fore = K ? FArmR : FArmL, Hand = K ? HandR : HandL, Fing = K ? FingR : FingL; const double Sd = K ? -1 : 1; const bool bProne = S.Do == EFLDo::Prone || S.Do == EFLDo::ProneFire;
		FVector Grip = B.Gun.At + G.RotateVector(K ? FVector(-.055, -.012, -.105) : S.bLauncher ? FVector(.16, .05, -.02) : FVector(.235, .045, -.045)), Way = G.RotateVector(K ? FVector(.55, .18, .80) : FVector(.62, -.45, .62)), Palm = G.RotateVector(FVector(0, -Sd, 0));
		if (B.Risers > 0) { const FVector Hold = P[Chest] + B.Q[Chest].RotateVector(FVector(.06, Sd * .20, .62)); Grip = Grip + (Hold - Grip) * B.Risers; Way = Unit(Way * (1 - B.Risers) + B.Q[Chest].RotateVector(FVector(.15, 0, 1)) * B.Risers); }
		FVector Pole = K ? FVector(-.2, -.7, -.7) : FVector(.1, .5, -.9); if (bProne) Pole = K ? FVector(-.5, -.8, -.8) : FVector(-.3, .8, -.8); FQuat Q1, Q2; FVector M, E; Limb(Rest[Up], Rest[Fore], Rest[Hand], P[Up], Grip, Turned.RotateVector(Pole), Q1, Q2, M, E);
		const FVector D0 = Rest[Fing] - Rest[Hand], Back(0, -Sd * .35, -1.); const FQuat H = Frame(D0, Back, Way, Palm), Curl = H * FQuat(Unit(D0 ^ Back), 82 * .0174533);
		const double T = B.Gun.Arms; B.Q[Up] = Mix(B.Q[Up], Q1, T); B.Q[Fore] = Mix(B.Q[Fore], Q2, T); B.Q[Hand] = Mix(B.Q[Hand], H, T); B.Q[Fing] = Mix(B.Q[Fing], Curl, T);
	}
	Joints(B.Q, B.H, P); double Low = 1; for (int32 I = 0; I < N; I++) Low = std::min(Low, P[I].Z - (I == Pelvis || I == Chest || I == Belly ? .10 : .045)); if (Low < 0 && S.Do != EFLDo::Chute) for (FVector& V : P) V.Z -= Low;   // never into the ground
	for (int32 I = 0; I < N; I++) { Out.Turn[I] = FQuat(-B.Q[I].X, B.Q[I].Y, -B.Q[I].Z, B.Q[I].W); Out.At[I] = FVector(P[I].X, -P[I].Y, P[I].Z) * 100; }
	Out.Turn[N] = FQuat(-G.X, G.Y, -G.Z, G.W); Out.At[N] = FVector(B.Gun.At.X, -B.Gun.At.Y, B.Gun.At.Z) * 100;
}
