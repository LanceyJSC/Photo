#pragma once
#include "CoreMinimal.h"
#include <vector>

/** The battlefield of a battle film: its shape, and everything on it that cannot be driven or walked through. Life size: 100 units are one metre.
 *  Written by Blender/theatre.py. Knows how to find a way round things and a clear place to stand. */
struct FFLThing { FString Mesh; TArray<FTransform> At; };
class FFLLand
{
public:
	static constexpr double M = 100;             // one metre
	static constexpr double River = 300;         // height of the water
	struct FDisc { double X, Y, R; };            // something standing about that has to be gone round
	bool Load(TArray<FFLThing>* Things = nullptr);
	double Ground(double X, double Y) const;
	FVector Spot(double X, double Y, double Up = 0) const { return FVector(X, Y, Ground(X, Y) + Up); }
	FVector Normal(double X, double Y, double Reach) const;
	/** Is there nothing fixed within R of here, and is it dry land? */
	bool Clear(double X, double Y, double R) const;
	/** How far the nearest fixed thing within R is (R if there is none); Push grows in the direction away from everything that close. */
	double Away(double X, double Y, double R, FVector& Push) const;
	/** A way from A to B for something R wide on either side. False if there is none. */
	bool Path(const FVector& A, const FVector& B, double R, const std::vector<FDisc>& Others, std::vector<FVector>& Out) const;
	/** Nothing in the way between A and B for something R wide on either side? */
	bool Straight(const FVector& A, const FVector& B, double R) const { return Line(A, B, R); }
	/** The nearest place to P with nothing within R. */
	FVector Free(const FVector& P, double R, const std::vector<FDisc>& Others) const;
	/** Can Eye see To, over the ground and between the buildings? */
	bool Sees(const FVector& Eye, const FVector& To) const;
	/** Among the branches of a tree, or in the woods beyond the field, where a camera would see nothing but leaves? */
	bool Leafy(const FVector& P) const;
	bool Flats(const FVector& P) const;
	/** How many ninths of a picture Angle degrees wide have a trunk, pole or wall standing close in front of the lens. */
	int32 Barred(const FVector& Eye, const FVector& Way, double Angle) const;   // close to the distant kind of tree, which is only a picture
private:
	struct FBox { float X, Y, C, S, Hx, Hy, Top, Crown = 0, Foot = 0; };   // Crown: how far a tree's branches reach, above Foot
	static constexpr double HalfX = 100000, HalfY = 64000, Cell = 200; static constexpr int32 W = 1000, H = 640;   // the part that is fought over
	float X0 = 0, Y0 = 0, Step = 0, Low = 0; int32 Gw = 0, Gh = 0; std::vector<uint16_t> High; std::vector<FBox> Boxes; std::vector<std::vector<int32>> Near; std::vector<float> Room; std::vector<uint8_t> Hedge, Joined;   // Joined: 1: a lorry can get there from the middle of the field, 2: with room to spare
	mutable std::vector<float> Cost; mutable std::vector<int32> From; mutable std::vector<uint32> Seen; mutable std::vector<uint8_t> Shut; mutable uint32 Pass = 0;
	static double Gap(const FBox& B, double X, double Y);   // how far a point is from a box, 0 inside
	bool Line(const FVector& A, const FVector& B, double R) const;
};
