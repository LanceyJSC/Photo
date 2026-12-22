#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "FLGameMode.generated.h"

/** Starts the game: spawns the battlefield, the effects and the card table into an empty map. */
UCLASS()
class AFLGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AFLGameMode();
	virtual void BeginPlay() override;
};
