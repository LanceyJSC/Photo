#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLScene.generated.h"

/** The open battlefield: ground, trenches, ruins, woods, sky, light and fog. */
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UPostProcessComponent;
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
	FVector SunWay = FVector(9, 6.5, -5.2); FLinearColor SunSeen, SkySeen;   // the light as smoke should be lit by it
private:
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<USkyLightComponent> Fill;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Post;
	void Scatter(const TCHAR* File, bool bFar);
};
