#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLFx.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

USTRUCT()
struct FFLPuff
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Comp;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector;
	FLinearColor Color = FLinearColor::White;
	float Age = 0, Life = 0, Size0 = 1, Size1 = 1, Spin = 0, Angle = 0, Gravity = 0, Drag = 0, FadeIn = .1f;
	bool bNumber = false; float Trail = 0, Run = 0;
};
USTRUCT()
struct FFLLamp
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	float Age = 0, Life = 0, Power = 0;
};

/** The simulated fire and smoke from Tools/make_pyro.py. Billow is one rolling puff, used for dust, trails and smoke columns. */
enum class EFLPyro : uint8 { Shell, Fireball, Burn, Jet, Muzzle, Billow, Count };
/** One picture-film of simulated fire or smoke. The sun lights it from its real direction. */
USTRUCT()
struct FFLPyro
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Comp;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	EFLPyro Kind = EFLPyro::Billow; FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector, Along = FVector::UpVector; FLinearColor Smoke = FLinearColor::Black;   // Smoke: how much light the smoke itself returns
	float Age = 0, Life = 0, Size0 = 1, Size1 = 1, Fire = 1, Fade = 1, Drag = 0, Gravity = 0, Roll = 0, Spin = 0, FadeIn = 0, Start = 0, End = 1; bool bFlip = false, bFlat = false;   // Start and End: which part of the film plays
};
/** Something on fire. It burns for as long as it keeps being asked for, then dies down. */
USTRUCT()
struct FFLFire
{
	GENERATED_BODY()
	UPROPERTY() FFLPyro Film;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	FVector Goal = FVector::ZeroVector, Vel = FVector::ZeroVector;   // of a flame on something fast
	float Asked = -99, Heat = 0, Next = 0; bool bJet = false, bKeep = false;
};

/** A clod of earth or lump of rubble thrown up by an explosion. */
USTRUCT()
struct FFLChunk
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Comp;
	FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector, Axis = FVector::UpVector;
	float Age = 0, Life = 0, Size = 1, Spin = 0, Floor = -1e9f, Trail = 0, Run = 0; bool bRest = false;
};

/** Smoke, fire, muzzle flashes, tracers, explosions and floating damage numbers. */
UCLASS()
class AFLFx : public AActor
{
	GENERATED_BODY()
public:
	AFLFx();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	void Muzzle(const FVector& Pos, const FVector& Dir, float Size);
	void Explosion(const FVector& Pos, float Size, float Drop = 0);   // Drop: how far below Pos the ground lies, if it is close
	void Tracer(const FVector& From, const FVector& To, float Time, float Size);
	void Trail(const FVector& Pos, float Size);
	void Dust(const FVector& Pos, const FVector& Vel, float Size);
	void Spark(const FVector& Pos, float Size);
	void Burn(const FVector& Pos, float Size);                        // flames and a column of black smoke; ask again to keep it burning
	void Jet(const FVector& Pos, const FVector& Dir, float Size);     // ammunition burning out of a hatch or turret ring; ask again to keep it going
	void Flame(const FVector& Pos, const FVector& Dir, float Size);   // a rocket motor, for one frame
	void Wreck(const FVector& Pos, float Size);                       // torn metal and burning fragments
	void Far(const FVector& Pos, float Size);                         // a shell landing in the distance
	void Number(const FVector& Pos, int32 Value, const FLinearColor& C);
	void SetSun(const FVector& Way, const FLinearColor& Direct, const FLinearColor& Sky);   // the light the smoke is seen by
	void Clear();                                                     // a new film starts: takes away what the last one left in the air
	float Shake = 0;   // the camera reads this
	float Big = 1;     // 1 on the card table, 4 on the life-size battlefield; set before play begins
	bool bField = false;   // the battlefield has its own fires
private:
	FFLPuff& Add(const TCHAR* Sprite, const FVector& Pos, const FVector& Vel, float Life, float S0, float S1, const FLinearColor& C);
	void Smother(const FVector& Pos, float Size, int32 Count, float Wide, float Late); void Ring(const FVector& Low, float Size, int32 Count, const FLinearColor& C);
	void Lamp(const FVector& Pos, float Power, float Life);
	FFLPyro& Pyro(EFLPyro Kind, const FVector& Pos, float Life, float S0, float S1, const FLinearColor& Smoke, float Fire = 0, bool bSmall = false);   // bSmall: a puff of a streamer, of which there are very many; they never take the place of an explosion
	void Ask(const FVector& Pos, const FVector& Dir, float Size, bool bJet);
	void Show(FFLPyro& P, float Film, float Fade, const FVector& Eye, const FVector& Up);
	void Load(FFLPyro& P, EFLPyro Kind);
	void Wisp(const FVector& Pos, const FVector& Vel, float Size, float& Run, float Dt);
	void Throw(TArray<FFLChunk>& From, int32& Turn, const FVector& Pos, float Size, int32 Count, float Lump);
	UPROPERTY() TArray<FFLPuff> Puffs;
	UPROPERTY() TArray<FFLPuff> Numbers;
	UPROPERTY() TArray<FFLPyro> Pyros;
	UPROPERTY() TArray<FFLFire> Fires;
	UPROPERTY() TArray<FFLChunk> Chunks;
	UPROPERTY() TArray<FFLChunk> Metal;
	UPROPERTY() TArray<FFLLamp> Lamps;
	int32 Next = 0, NextNumber = 0, NextLamp = 0, NextPyro = 0, NextSmall = 0, Large = 460, NextChunk = 0, NextMetal = 0; float Clock = 0; FVector SunWay = FVector(5, -7, -5.6); FLinearColor SunLight = FLinearColor(3.3f, 2.85f, 2.35f), SkyLight = FLinearColor(.55f, .62f, .72f); FRandomStream Rnd{7};
};
