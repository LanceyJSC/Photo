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
	bool bNumber = false, bBlast = false, bFlip = false, bKeep = false; float Wide = 1;
	FVector Along = FVector::UpVector;   // which way a filmed explosion bursts: up from the ground, or out of a gun
};
USTRUCT()
struct FFLLamp
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	float Age = 0, Life = 0, Power = 0;
};

/** A clod of earth or lump of rubble thrown up by an explosion. */
USTRUCT()
struct FFLChunk
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Comp;
	FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector, Axis = FVector::UpVector;
	float Age = 0, Life = 0, Size = 1, Spin = 0, Floor = -1e9f, Trail = 0; bool bRest = false;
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
	void Burn(const FVector& Pos, float Size);
	void Flame(const FVector& Pos, const FVector& Dir, float Size);   // a rocket motor, for one frame
	void Wreck(const FVector& Pos, float Size);                       // torn metal and burning fragments
	void Far(const FVector& Pos, float Size);                         // a shell landing in the distance
	void Number(const FVector& Pos, int32 Value, const FLinearColor& C);
	void Clear();                                                     // a new film starts: takes away what the last one left in the air
	float Shake = 0;   // the camera reads this
private:
	FFLPuff& Add(const TCHAR* Sprite, const FVector& Pos, const FVector& Vel, float Life, float S0, float S1, const FLinearColor& C);
	void Lamp(const FVector& Pos, float Power, float Life);
	void Blast(const FVector& Base, const FVector& Along, float Delay, float Life, float Size, float Wide = 1);   // plays the filmed explosion, bursting from Base
	void Throw(TArray<FFLChunk>& From, int32& Turn, const FVector& Pos, float Size, int32 Count, float Big);
	UPROPERTY() TArray<FFLPuff> Puffs;
	UPROPERTY() TArray<FFLPuff> Numbers;
	UPROPERTY() TArray<FFLPuff> Blasts;
	UPROPERTY() TArray<FFLChunk> Chunks;
	UPROPERTY() TArray<FFLChunk> Metal;
	UPROPERTY() TArray<FFLLamp> Lamps;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Fires;
	int32 Next = 0, NextNumber = 0, NextLamp = 0, NextBlast = 0, NextChunk = 0, NextMetal = 0; float Clock = 0, Emit = 0; FRandomStream Rnd{7};
};
