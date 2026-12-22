#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLScene.generated.h"

/** The open battlefield: ground, trenches, ruins, woods, sky, light and fog. */
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class USkyLightComponent;
class UStaticMeshComponent;

UCLASS()
class AFLScene : public AActor
{
	GENERATED_BODY()
public:
	AFLScene();
	virtual void BeginPlay() override;
	void SetFightLight(bool bFight);
private:
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<USkyLightComponent> Fill;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Dome;
	void Scatter();
};
