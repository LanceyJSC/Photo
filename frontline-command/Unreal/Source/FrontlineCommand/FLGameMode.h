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
private:
	UPROPERTY() TArray<TObjectPtr<UObject>> Loaded;   // keeps the art in memory, so cards and models never appear blank or late
};
