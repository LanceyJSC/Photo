#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLScene.generated.h"

/** The open battlefield: ground, trenches, ruins, woods, sky, light and fog. */
UCLASS()
class AFLScene : public AActor
{
	GENERATED_BODY()
public:
	AFLScene();
	virtual void BeginPlay() override;
private:
	void Scatter();
};
