#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLCard.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** How a card is shown. Units on the battlefield are photo plates; the hand and previews are full cards. */
enum class EFLLook : uint8 { Hand, Plate, HQ, Back };

/** One physical card. It glides towards Goal, so callers only say where it belongs. */
UCLASS()
class AFLCard : public AActor
{
	GENERATED_BODY()
public:
	AFLCard();
	virtual void Tick(float Dt) override;
	void Setup(EFLLook InLook, int32 InCard, const FString& Nation = FString());
	void SetNumbers(int32 Attack, int32 Defense, bool bHurt, bool bBuffed);
	void SetGlow(const FLinearColor& C);      // black = off
	void SetDim(float Brightness);
	void Kick(const FVector& Offset);         // knock the card; it springs back
	void Snap() { SetActorTransform(Goal); }
	/** Does this ray pass through the face of the card? */
	bool Hit(const FVector& From, const FVector& Dir, double& Dist) const;

	FTransform Goal;
	float Speed = 11.f;
	EFLLook Look = EFLLook::Hand;
	int32 Card = -1, Uid = 0, Attack = 0, Defense = 0;
	bool bDying = false;
private:
	UMaterialInstanceDynamic* Number(double X, double Y, double Z, double R, int32 N);
	FVector Size = FVector(150, 210, 0), Shake = FVector::ZeroVector;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Glow;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GlowMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Face;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AtkNum;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> DefNum;
};
