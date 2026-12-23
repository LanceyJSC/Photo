#pragma once
#include "CoreMinimal.h"
#include "FLFight.h"

/** What a card does when it is not one unit fighting another. Each has its own short film. */
enum class EFLScene : uint8
{
	Convoy,      // supplies arrive by lorry
	AirDrop,     // supplies arrive by parachute
	Recon,       // a drone looks over the battlefield
	Fortify,     // earth barriers go up around the headquarters
	Muster,      // lorries bring up reserves, who take up positions
	Support,     // an armoured vehicle joins a friendly unit
	Cruise,      // a missile fired from the ground flies low to its target
	AirLaunch,   // the same, dropped by a jet
	Ballistic,   // a missile falls on its target from high above
	Barrage,     // rockets land along the whole front line
	Mine         // a unit drives over a mine
};

/** The scene for a card's effect. A new card gets a sensible one from what it does; name its art here if it needs another. */
inline EFLScene SceneFor(const FL::FCard& C)
{
	const FString Art = UTF8_TO_TCHAR(C.Art);
	switch (C.Effect)
	{
	case FL::EEffect::Draw: return C.IsUnit() ? EFLScene::Recon : Art == TEXT("us_rapid") ? EFLScene::AirDrop : EFLScene::Convoy;
	case FL::EEffect::HQ: return EFLScene::Fortify;
	case FL::EEffect::Summon: return EFLScene::Muster;
	case FL::EEffect::Buff: return EFLScene::Support;
	case FL::EEffect::AoeFront: return EFLScene::Barrage;
	case FL::EEffect::CmMine: return EFLScene::Mine;
	default: return Art == TEXT("us_tomahawk") ? EFLScene::Cruise : Art == TEXT("uk_storm") ? EFLScene::AirLaunch : EFLScene::Ballistic;
	}
}

/** Films one of the scenes above. Like FFLFight it only works out positions, cameras and timing. */
class FFLOrder : public FFLFilm
{
public:
	/** Nation played the card against Enemy. Cast: whoever is hit or helped; for Support the arriving vehicle comes first; for Fortify it is the headquarters. */
	void Begin(IFLStage* InStage, EFLScene InKind, const TArray<FFLFight::FSide>& Cast, const FString& Nation, const FString& Enemy, bool bLeft, bool bQuick, const FVector& CardAt, const FVector& Home, const FVector& HomeAt, float InHomeFov, int32 Seed);
	virtual bool Step(float Dt) override;
	virtual void Skip() override;
	virtual const FFLPose& PoseOf(int32 I) const override { return I < Poses.Num() ? Poses[I] : Field.PoseOf(I - Poses.Num()); }
private:
	struct FActor { FFLFighter K; FFLRigData Rig; FFLDoom Doom; bool bHQ = false, bDies = false, bDead = false; float DeadAge = 0, HitAge = 99; FVector At = FVector::ZeroVector, D = FVector::ForwardVector; };
	enum class EPart : uint8 { Dive, First, Second, Third, Home };
	struct FPart { EPart Kind; float Len; };
	int32 Add(const FString& Model, float Scale = .25f); int32 Add(const FFLFight::FSide& S);
	bool At(float When) const { return T >= When && T - Delta < When; }   // true for the one frame that passes When
	void Enter(); void Play();
	void PlayLorries(); void PlayAirDrop(); void PlayRecon(); void PlayFortify(); void PlaySupport(); void PlayMissile(); void PlayBarrage(); void PlayMine();
	void Drive(int32 I, const FVector& Mark, double Back, float Speed, float Rock = 0);    // a vehicle Back short of its mark
	void Die(int32 I);                                                  // one more moment of a vehicle being destroyed
	void Stand(int32 I); void Hurt(int32 I, float Size);
	void Fly(const FVector& Pos, const FVector& Dir, float Smoke, float Burn = 0);   // one frame of a missile; Burn: its motor is still alight
	void Tube(int32 I, int32 N, FVector& Mouth, FVector& Out) const;    // the mouth of a launch tube and the way it points
	float G(double X, double Y) const { return Stage->Ground(X, Y); }
	FVector P3(double Ahead, double Near, double Up) const { const FVector P = Middle() + D * Ahead + FVector(0, Near, 0); return P + FVector(0, 0, G(P.X, P.Y) + Up); }   // relative to the middle of the stage and the ground there
	static FVector Middle() { return FVector(0, 262, 0); }
	IFLStage* Stage = nullptr; EFLScene Kind = EFLScene::Convoy; TArray<FActor> Actors; TArray<FFLPose> Poses; TArray<FPart> Parts; TArray<FVector> Falls;
	FFLBattle Field; FString Weapon; float Run = 0;
	FVector D = FVector::ForwardVector, CardPos, HomePos, HomeLook; float HomeFov = 60, Delta = 0, Clock = 0, Puff = 0; bool bPuff = false, bResults = false; int32 First = 0; FRandomStream Rnd{1};
};
