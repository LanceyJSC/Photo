#include "FLGameMode.h"
#include "FLScene.h"
#include "FLTable.h"
#include "Engine/World.h"

AFLGameMode::AFLGameMode() { DefaultPawnClass = nullptr; }
void AFLGameMode::BeginPlay()
{
	Super::BeginPlay();
	GetWorld()->SpawnActor<AFLScene>();
	GetWorld()->SpawnActor<AFLTable>();
}
