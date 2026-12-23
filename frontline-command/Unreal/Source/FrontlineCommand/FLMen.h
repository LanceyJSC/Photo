#pragma once
#include "CoreMinimal.h"
#include "FLReplay.h"
#include <vector>

/** The parts of a soldier's body, in the order the skeleton and the recorded movement use. The weapon is the last. */
enum class EFLPart : uint8 { Pelvis, Belly, Chest, Head, UArmL, FArmL, HandL, FingL, UArmR, FArmR, HandR, FingR, ThighL, ShinL, FootL, ThighR, ShinR, FootR, Weapon };
/** One moment of one body: how far each part has turned from its place at rest, and where its joint is. Centimetres, Unreal axes, x the way the man faces, the ground at z 0 under him. */
struct FFLBody { static constexpr int32 Num = 19; FQuat Turn[Num]; FVector At[Num]; };

/** Moves soldiers. Legs, hips and back come from recordings of real people; both hands are kept on the weapon, which points where the man is aiming. */
class FFLMoves
{
public:
	bool Load();
	void Pose(const FFLSoldier& S, double Clock, FFLBody& Out) const;
	static const TCHAR* Bone(int32 Part);
	FVector RestAt(int32 Part) const { return FVector(Rest[Part].X, -Rest[Part].Y, Rest[Part].Z) * 100; }   // where a joint is when the man stands at rest, in centimetres and Unreal's axes like FFLBody
private:
	struct FClip { int32 Frames = 0; float Rate = 30, Length = 0; std::vector<FQuat> Q; std::vector<FVector> H; };
	struct FHold { FVector At; FQuat Turn; float Arms = 1; };     // the weapon, and how firmly the arms follow it rather than the recording
	struct FBare { FQuat Q[18]; FVector H; FHold Gun; float Risers = 0; };
	FVector Rest[18], TipL, TipR, ToeL, ToeR, Gun0; std::vector<FClip> Clips; int32 Run0 = 0, Run1 = 0, Stand = 0, Ready = 0, Kneel = 0, Tripod = 0, Prone = 0, Crouch = 0, Hang = 0, Fall[4] = {0, 0, 0, 0};
	void Sample(const FClip& C, double Frame, bool bLoop, FBare& Out) const;
	void Layer(const FFLSoldier& S, EFLDo Do, float Since, double Clock, FBare& Out) const;
	void Joints(const FQuat* Q, const FVector& H, FVector* P) const;
};
