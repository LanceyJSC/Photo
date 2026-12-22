#include "FLGameMode.h"
#include "FLScene.h"
#include "FLTable.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/World.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif

AFLGameMode::AFLGameMode() { DefaultPawnClass = nullptr; }
void AFLGameMode::BeginPlay()
{
	Super::BeginPlay();
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	Registry.ScanPathsSynchronous({TEXT("/Game/FL")}); TArray<FAssetData> Art; Registry.GetAssetsByPath(TEXT("/Game/FL"), Art, true);
	for (const FAssetData& A : Art) if (UObject* O = A.GetAsset()) Loaded.Add(O);
#if WITH_EDITOR
	FAssetCompilingManager::Get().FinishAllCompilation();   // the first run after an import still has textures to prepare
#endif
	GetWorld()->SpawnActor<AFLScene>();
	GetWorld()->SpawnActor<AFLTable>();
}
