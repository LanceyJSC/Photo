#include "FLLand.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include <algorithm>
#include <cmath>
#include <queue>

bool FFLLand::Load(TArray<FFLThing>* Things)
{
	const FString Dir = FPaths::ProjectContentDir() / TEXT("Data"); TArray<uint8> Raw; if (!FFileHelper::LoadFileToArray(Raw, *(Dir / TEXT("theatre.bin"))) || Raw.Num() < 24) return false;
	const uint8* P = Raw.GetData(); float F[4]; FMemory::Memcpy(F, P, 16); X0 = F[0]; Y0 = F[1]; Step = F[2]; Low = F[3]; FMemory::Memcpy(&Gw, P + 16, 4); FMemory::Memcpy(&Gh, P + 20, 4);
	if (Gw < 2 || Gh < 2 || Step <= 0 || Raw.Num() < 24 + Gw * Gh * 2) { Gw = 0; return false; }
	High.resize((size_t)Gw * Gh); FMemory::Memcpy(High.data(), P + 24, High.size() * 2);
	Room.assign((size_t)W * H, 2500.f); Hedge.assign((size_t)W * H, 0); Boxes.clear(); Near.assign((W / 8 + 1) * (H / 8 + 1), {});
	TArray<uint8> Set; if (!FFileHelper::LoadFileToArray(Set, *(Dir / TEXT("theatre_things.bin"))) || Set.Num() < 4) return false;
	const uint8* Q = Set.GetData(); const int32 End = Set.Num(); int32 At = 4, Groups = 0; FMemory::Memcpy(&Groups, Q, 4);
	for (int32 G = 0; G < Groups && At + 28 <= End; G++)
	{
		char Name[17] = {0}; int32 Count = 0; float Hx = 0, Hy = 0; FMemory::Memcpy(Name, Q + At, 16); FMemory::Memcpy(&Count, Q + At + 16, 4); FMemory::Memcpy(&Hx, Q + At + 20, 4); FMemory::Memcpy(&Hy, Q + At + 24, 4); At += 28; if (Count < 0 || At + (int64_t)Count * 32 > End) return false;
		FFLThing T; T.Mesh = UTF8_TO_TCHAR(Name); const bool bHedge = std::string(Name).rfind("Hedge", 0) == 0, bHouse = Name[0] == 'V';
		for (int32 I = 0; I < Count; I++, At += 32)
		{
			float V[8]; FMemory::Memcpy(V, Q + At, 32); const FQuat R(V[3], V[4], V[5], V[6]); if (Things) T.At.Add(FTransform(R, FVector(V[0], V[1], V[2]), FVector(V[7])));
			if (std::abs(V[0]) > HalfX + 1500 || std::abs(V[1]) > HalfY + 1500) continue;
			if (bHedge) { const int32 Cx = (int32)((V[0] + HalfX) / Cell), Cy = (int32)((V[1] + HalfY) / Cell); if (Cx >= 0 && Cy >= 0 && Cx < W && Cy < H) Hedge[Cy * W + Cx] = 1; continue; }
			const bool bWood = std::string(Name).rfind("Wood", 0) == 0; if (Hx <= 0 && !bWood) continue; if (bWood) Hx = Hy = 0;   // the woods only hide things from the camera: no route leads through them (Tests/battle, tracks)
			const FVector X = R * FVector(1, 0, 0); const double L = std::max(1e-6, std::hypot(X.X, X.Y)); FBox B{V[0], V[1], (float)(X.X / L), (float)(X.Y / L), Hx * V[7], Hy * V[7], V[2] + (bHouse ? 900.f : Hx < 60 ? 700.f : 150.f)}; const int32 Id = (int32)Boxes.size(); Boxes.push_back(B); if (bWood || std::abs(Hx - 55) < 1) { Boxes.back().Crown = (bWood ? 110 : 150) * V[7]; Boxes.back().Foot = V[2]; }
			const double Reach = std::hypot(B.Hx, B.Hy) + 700; const double Sz = Cell * 8; for (int32 J = std::max(0, (int32)((B.Y - Reach + HalfY) / Sz)); J <= std::min(H / 8, (int32)((B.Y + Reach + HalfY) / Sz)); J++) for (int32 K = std::max(0, (int32)((B.X - Reach + HalfX) / Sz)); K <= std::min(W / 8, (int32)((B.X + Reach + HalfX) / Sz)); K++) Near[J * (W / 8 + 1) + K].push_back(Id);
			if (bWood) { Boxes[Id].Hx = Boxes[Id].Hy = -1e7f; continue; }
			for (int32 J = std::max(0, (int32)((B.Y - Reach + HalfY) / Cell)); J < std::min(H, (int32)((B.Y + Reach + HalfY) / Cell) + 1); J++) for (int32 K = std::max(0, (int32)((B.X - Reach + HalfX) / Cell)); K < std::min(W, (int32)((B.X + Reach + HalfX) / Cell) + 1); K++) { float& D = Room[J * W + K]; D = std::min(D, (float)Gap(B, (K + .5) * Cell - HalfX, (J + .5) * Cell - HalfY)); }
		}
		if (Things) Things->Add(T);
	}
	for (int32 J = 0; J < H; J++) for (int32 K = 0; K < W; K++) { const double X = (K + .5) * Cell - HalfX, Y = (J + .5) * Cell - HalfY, Z = Ground(X, Y), Sx = Ground(X + 150, Y) - Ground(X - 150, Y), Sy = Ground(X, Y + 150) - Ground(X, Y - 150); if (Z < River + 40 || std::hypot(Sx, Sy) > 300 * .62) Room[J * W + K] = 0; }
	Joined.assign(Room.size(), 0); int32 Mid = -1; for (int32 R = 0; R < 60 && Mid < 0; R++) for (int32 K = W / 2 - R; K <= W / 2 + R && Mid < 0; K++) if (Room[(H / 2) * W + K] > 600) Mid = (H / 2) * W + K;
	for (int32 Level = 1; Level <= 2 && Mid >= 0; Level++)
	{
		const float Need = Level == 1 ? 340.f : 560.f; std::vector<int32> Edge{Mid}; Joined[Mid] = (uint8_t)Level;
		while (!Edge.empty()) { const int32 C = Edge.back(); Edge.pop_back(); const int32 X = C % W, Y = C / W; for (const auto& D : {std::pair<int32, int32>{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) { const int32 Nx = X + D.first, Ny = Y + D.second; if (Nx < 0 || Ny < 0 || Nx >= W || Ny >= H) continue; const int32 N = Ny * W + Nx; if (Joined[N] >= Level || Room[N] < Need) continue; Joined[N] = (uint8_t)Level; Edge.push_back(N); } }
	}
	Cost.assign(Room.size(), 0); From.assign(Room.size(), -1); Seen.assign(Room.size(), 0); Shut.assign(Room.size(), 0); return true;
}
double FFLLand::Ground(double X, double Y) const
{
	if (Gw < 2) return 0;
	const double U = std::clamp((X - X0) / Step, 0.0, Gw - 1.001), V = std::clamp((Y - Y0) / Step, 0.0, Gh - 1.001); const int32 I = (int32)U, J = (int32)V; const double A = U - I, B = V - J; auto Q = [this](int32 C, int32 R) { return (double)High[(size_t)R * Gw + C]; };
	return Low + (Q(I, J) * (1 - A) + Q(I + 1, J) * A) * (1 - B) + (Q(I, J + 1) * (1 - A) + Q(I + 1, J + 1) * A) * B;
}
FVector FFLLand::Normal(double X, double Y, double R) const { return FVector(Ground(X - R, Y) - Ground(X + R, Y), Ground(X, Y - R) - Ground(X, Y + R), 2 * R).GetSafeNormal(); }
double FFLLand::Gap(const FBox& B, double X, double Y) { const double Dx = X - B.X, Dy = Y - B.Y, A = std::abs(Dx * B.C + Dy * B.S) - B.Hx, C = std::abs(-Dx * B.S + Dy * B.C) - B.Hy; return std::hypot(std::max(A, 0.), std::max(C, 0.)); }
bool FFLLand::Leafy(const FVector& P) const
{
	const double Up = P.Z - Ground(P.X, P.Y); if (Up > 2600) return false; const int32 K = (int32)((P.X + HalfX) / Cell), J = (int32)((P.Y + HalfY) / Cell); if (P.X < -HalfX || P.Y < -HalfY || K >= W || J >= H) return true;
	for (int32 B : Near[(J / 8) * (W / 8 + 1) + K / 8]) { const FBox& X = Boxes[B]; if (X.Crown > 0 && std::hypot(X.X - P.X, X.Y - P.Y) < X.Crown * 1.25 && Up > 170 && P.Z < X.Foot + X.Crown * 2.2) return true; }
	return false;
}
bool FFLLand::Flats(const FVector& P) const
{
	if (P.Z - Ground(P.X, P.Y) > 3000 || P.X < -HalfX || P.Y < -HalfY) return false; const int32 K = (int32)((P.X + HalfX) / Cell) / 8, J = (int32)((P.Y + HalfY) / Cell) / 8;
	for (int32 A = std::max(0, J - 2); A <= J + 2; A++) for (int32 B = std::max(0, K - 2); B <= K + 2 && B <= W / 8; B++) { const size_t At = (size_t)A * (W / 8 + 1) + B; if (At >= Near.size()) continue; for (int32 I : Near[At]) if (Boxes[I].Hx < -1e6 && std::hypot(Boxes[I].X - P.X, Boxes[I].Y - P.Y) < 2600) return true; }
	return false;
}
int32 FFLLand::Barred(const FVector& Eye, const FVector& Way, double Angle) const
{
	const double Mid = std::atan2(Way.Y, Way.X), Half = Angle * .5 * 3.14159265 / 180, Each = Half / 9; int32 N = 0;
	for (int32 I = -4; I <= 4; I++) { const double A = Mid + I * 2 * Each; for (double T = 200; T < 2600; T += 150) { const double X = Eye.X + std::cos(A) * T, Y = Eye.Y + std::sin(A) * T; if (Eye.Z - Ground(X, Y) < 900 && !Clear(X, Y, T * std::tan(Each))) { N++; break; } } }
	return N;
}
bool FFLLand::Clear(double X, double Y, double R) const
{
	const int32 K = (int32)((X + HalfX) / Cell), J = (int32)((Y + HalfY) / Cell); if (X < -HalfX || Y < -HalfY || K >= W || J >= H) return true;
	const float D = Room[J * W + K]; if (D > R + 150) return true; if (Ground(X, Y) < River + 20) return false;
	for (int32 I : Near[(J / 8) * (W / 8 + 1) + K / 8]) if (Gap(Boxes[I], X, Y) < R) return false;
	return true;
}
double FFLLand::Away(double X, double Y, double R, FVector& Push) const
{
	const int32 K = (int32)((X + HalfX) / Cell), J = (int32)((Y + HalfY) / Cell); if (X < -HalfX || Y < -HalfY || K >= W || J >= H) return R;
	double Best = R; if (Ground(X, Y) < River + 20) { const FVector N = Normal(X, Y, 300); Push += FVector(-N.X, -N.Y, 0).GetSafeNormal() * R; return 0; } if (Room[J * W + K] > R + 150) return R;
	for (int32 I : Near[(J / 8) * (W / 8 + 1) + K / 8])
	{
		const FBox& B = Boxes[I]; const double G = Gap(B, X, Y); if (G >= R) continue; Best = std::min(Best, G);
		const double Dx = X - B.X, Dy = Y - B.Y, A = Dx * B.C + Dy * B.S, C = -Dx * B.S + Dy * B.C; double Pa = A - std::clamp<double>(A, -B.Hx, B.Hx), Pc = C - std::clamp<double>(C, -B.Hy, B.Hy); if (G < .01) { if (B.Hx - std::abs(A) < B.Hy - std::abs(C)) Pa = A < 0 ? -1 : 1; else Pc = C < 0 ? -1 : 1; }
		Push += FVector(Pa * B.C - Pc * B.S, Pa * B.S + Pc * B.C, 0).GetSafeNormal() * (R - G);
	}
	return Best;
}
bool FFLLand::Line(const FVector& A, const FVector& B, double R) const
{
	const double L = FVector::Dist(FVector(A.X, A.Y, 0), FVector(B.X, B.Y, 0)); const int32 N = (int32)(L / 120) + 1;
	for (int32 I = 0; I <= N; I++) { const FVector P = A + (B - A) * ((double)I / N); const int32 K = (int32)((P.X + HalfX) / Cell), J = (int32)((P.Y + HalfY) / Cell); if (K < 0 || J < 0 || K >= W || J >= H) return false; const int32 C = J * W + K; if (Shut[C] || (Hedge[C] && I && I < N) || (Room[C] < R + 260 && !Clear(P.X, P.Y, R))) return false; }
	return true;
}
bool FFLLand::Path(const FVector& A, const FVector& B, double R, const std::vector<FDisc>& Others, std::vector<FVector>& Out) const
{
	Out.clear(); auto CellOf = [](const FVector& P) { return std::clamp((int32)((P.Y + HalfY) / Cell), 0, H - 1) * W + std::clamp((int32)((P.X + HalfX) / Cell), 0, W - 1); }; const int32 S = CellOf(A), E = CellOf(B);
	std::vector<int32> Marked; for (const FDisc& O : Others)
	{
		const double T = std::min(O.R + R, std::hypot(O.X - A.X, O.Y - A.Y) - 170); if (T < 60) continue;   // what stands close by may not be come any closer to
		for (int32 J = std::max(0, (int32)((O.Y - T + HalfY) / Cell)); J < std::min(H, (int32)((O.Y + T + HalfY) / Cell) + 1); J++) for (int32 K = std::max(0, (int32)((O.X - T + HalfX) / Cell)); K < std::min(W, (int32)((O.X + T + HalfX) / Cell) + 1); K++) if (std::hypot((K + .5) * Cell - HalfX - O.X, (J + .5) * Cell - HalfY - O.Y) < T && !Shut[J * W + K]) { Shut[J * W + K] = 1; Marked.push_back(J * W + K); }
	}
	Pass++; using FItem = std::pair<float, int32>; std::priority_queue<FItem, std::vector<FItem>, std::greater<FItem>> Open; const int32 Ex = E % W, Ey = E / W; auto Left = [&](int32 C) { const int32 Dx = std::abs(C % W - Ex), Dy = std::abs(C / W - Ey); return 1.4f * (std::max(Dx, Dy) + .414f * std::min(Dx, Dy)); };
	Cost[S] = 0; From[S] = -1; Seen[S] = Pass; Open.push({Left(S), S}); bool bFound = false; int32 Tries = 0;
	while (!Open.empty() && Tries++ < 4000000)
	{
		const FItem Top = Open.top(); const int32 C = Top.second; Open.pop(); if (C == E) { bFound = true; break; } if (Top.first > Cost[C] + Left(C) + .01f) continue;
		const int32 X = C % W, Y = C / W;
		for (int32 Dy = -1; Dy <= 1; Dy++) for (int32 Dx = -1; Dx <= 1; Dx++)
		{
			const int32 Nx = X + Dx, Ny = Y + Dy; if ((!Dx && !Dy) || Nx < 0 || Ny < 0 || Nx >= W || Ny >= H) continue; const int32 N = Ny * W + Nx; const float Free = Room[N];
			if (N != E && Shut[N]) continue; if (N != E && Free < R + 60 && !(std::abs(Nx - S % W) + std::abs(Ny - S / W) <= 4 && Free >= std::min(Room[C] - 20.0, R - 40.0) && Free > 60)) continue;
			const float Go = Cost[C] + (Dx && Dy ? 1.414f : 1.f) * (1 + (Free < R + 350 ? 1.2f : 0.f) + (Hedge[N] ? 14.f : 0.f)); if (Seen[N] == Pass && Go >= Cost[N]) continue; Seen[N] = Pass; Cost[N] = Go; From[N] = C; Open.push({Go + Left(N), N});
		}
	}
	if (bFound)
	{
		std::vector<FVector> Way; for (int32 C = E; C >= 0; C = From[C]) Way.push_back(FVector((C % W + .5) * Cell - HalfX, (C / W + .5) * Cell - HalfY, 0)); std::reverse(Way.begin(), Way.end()); Way.front() = FVector(A.X, A.Y, 0); Way.back() = FVector(B.X, B.Y, 0);
		size_t I = 0; while (I + 1 < Way.size()) { size_t J = std::min(Way.size() - 1, I + 60); while (J > I + 1 && !Line(Way[I], Way[J], R + 50)) J -= std::max<size_t>(1, (J - I) / 6); Out.push_back(Way[J]); I = J; }   // straight on wherever nothing is in the way
	}
	for (int32 C : Marked) Shut[C] = 0;
	return bFound;
}
FVector FFLLand::Free(const FVector& P, double R, const std::vector<FDisc>& Others) const
{
	for (int32 Level = R > 400 ? 2 : 1; Level > 0; Level--) for (int32 I = 0; I < 6000; I++)   // a vehicle is given a place with a wide way to it, if there is one near
	{
		const double A = I * 2.39996, D = 110 * std::sqrt((double)I); const FVector Q(P.X + std::cos(A) * D, P.Y + std::sin(A) * D, 0); if (std::abs(Q.X) > HalfX - 2000 || std::abs(Q.Y) > HalfY - 2000 || Joined[(int32)((Q.Y + HalfY) / Cell) * W + (int32)((Q.X + HalfX) / Cell)] < Level || !Clear(Q.X, Q.Y, R)) continue;
		bool bOk = true; for (const FDisc& O : Others) if (std::hypot(O.X - Q.X, O.Y - Q.Y) < O.R + R) { bOk = false; break; }
		if (bOk) return Q;
	}
	return P;
}
bool FFLLand::Sees(const FVector& Eye, const FVector& To) const
{
	const double L = FVector::Dist(Eye, To); const int32 N = std::min(400, (int32)(L / 150) + 2);
	for (int32 I = 0; I < N; I++)
	{
		const FVector P = Eye + (To - Eye) * ((double)I / N); if (P.Z < Ground(P.X, P.Y) + 15) return false;
		const int32 K = (int32)((P.X + HalfX) / Cell), J = (int32)((P.Y + HalfY) / Cell); if (P.X < -HalfX || P.Y < -HalfY || K >= W || J >= H || Room[J * W + K] > 250) continue;
		for (int32 B : Near[(J / 8) * (W / 8 + 1) + K / 8]) { const FBox& X = Boxes[B]; if (X.Crown > 0) { const double D = std::hypot(X.X - P.X, X.Y - P.Y); if (D < 90 || (P.Z > X.Foot + 330 && P.Z < X.Foot + X.Crown * 2 && D < X.Crown * .75)) return false; } else if (P.Z < X.Top && Gap(X, P.X, P.Y) < 40) return false; }
	}
	return true;
}
