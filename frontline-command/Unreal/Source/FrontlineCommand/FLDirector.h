#pragma once
#include "CoreMinimal.h"
#include "FLReplay.h"

/** Where the camera is and how it sees. Life size: 100 units are one metre. */
struct FFLLens { FVector Eye = FVector(0, 0, 5000), Look = FVector::ZeroVector; float Fov = 40, Roll = 0, Focus = 3000, Stop = 8; bool bCut = false; };
/** What the player is asking of the camera this frame. */
struct FFLHands { FVector Move = FVector::ZeroVector; double TurnX = 0, TurnY = 0, Wheel = 0, DragX = 0, DragY = 0; bool bFast = false; };

/** The three ways to watch a battle.
 *  Film: shots and cuts, planned from everything that is about to happen and placed afresh on every showing.
 *  Command: from above, like a strategy game. Free: go anywhere. */
class FFLDirector
{
public:
	enum class EShot : uint8 { Wide, Tank, TankFar, Men, MenBack, Chase, Wing, SkyUp, Hit, HitFar, Fall, Move, MoveLow, Rows };
	struct FShot { EShot Kind = EShot::Wide; float From = 0, To = 0, Key = -1; int32 Mover = -1, Man = -1, Group = -1, Strike = -1; FVector Mark = FVector::ZeroVector, Source = FVector::ZeroVector; float Size = 1, Rank = 0; bool bSlow = false, bMany = false; double Wide = 0; };
	struct FSkip { float From, To; };
	/** Plans the whole film. Played: the same battle, already played to its end unseen. */
	void Plan(const FFLReplay& Played, const FFLLand* InLand, int32 Seed);
	/** The film's camera for this moment. Dt: seconds as the viewer sees them. */
	void Film(const FFLReplay& Now, float Dt, FFLLens& Out);
	/** How fast time runs in the film just now: 1, or less for the biggest blasts. */
	float Pace(float Clock) const;
	/** Where the film goes on if nothing worth showing happens for a while; otherwise Clock. */
	float Next(float Clock) const { for (const FSkip& S : Skips) if (Clock >= S.From && Clock < S.To) return S.To; return Clock; }
	void Command(const FFLReplay& Now, const FFLHands& H, float Dt, FFLLens& Out);
	void Free(const FFLReplay& Now, const FFLHands& H, float Dt, FFLLens& Out);
	/** Takes over from where another view was looking. */
	void EnterCommand(const FFLLens& Was); void EnterFree(const FFLLens& Was); void EnterFilm() { Shot = -1; }
	/** The free camera stays with the vehicle or soldier nearest to the middle of the picture; again to let go. */
	void Follow(const FFLReplay& Now); bool Following() const { return Tail >= 0 || TailMan >= 0; }
	const FShot* Showing() const { return Shot >= 0 && Shot < (int32)Shots.size() ? &Shots[Shot] : nullptr; }
	bool Seen(const FFLReplay& Now, const FVector& Eye, const FVector& To, int32 NotMover) const;   // is anything, building, hill or vehicle, in the way?
	std::vector<FShot> Shots; std::vector<FSkip> Skips; float Length = 0;                            // Length: of the finished film, in seconds
private:
	struct FMark { FVector P = FVector::ZeroVector, D = FVector::ForwardVector, V = FVector::ZeroVector; double Tall = 200, Long = 400; bool bAir = false; };
	FMark Subject(const FFLReplay& Now, const FShot& S) const; void Set(const FFLReplay& Now, const FShot& S); double Rate(const FFLReplay& Now, const FShot& S, const FMark& M, const FVector& Eye) const; void Shake(const FFLReplay& Now, float Dt, FFLLens& Out, double Hand);
	const FFLLand* Land = nullptr; FRandomStream Rnd{1}; int32 Shot = -1, Side = 1, Last = -1; float Age = 0, Fov = 40, Jolt = 0, Time = 0; size_t Heard = 0; FVector Eye = FVector::ZeroVector, Look = FVector::ZeroVector, Off = FVector::ZeroVector, Drift = FVector::ZeroVector, LastEye = FVector::ZeroVector; FVector Held = FVector::ZeroVector; bool bRide = false, bFirst = true, bHeld = false;
	FVector Over = FVector::ZeroVector, OverV = FVector::ZeroVector; double High = 16000, HighTo = 16000, Turn = 0;                                                       // command view
	FVector FreeAt = FVector(0, 0, 5000), FreeV = FVector::ZeroVector; double Yaw = 0, Tilt = -20, Zoom = 60, ZoomTo = 60; int32 Tail = -1, TailMan = -1; FVector TailWas = FVector::ZeroVector;   // free view
};
