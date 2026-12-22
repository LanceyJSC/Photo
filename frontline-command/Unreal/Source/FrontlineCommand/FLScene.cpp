#include "FLScene.h"
#include "FLAssets.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace FLAssets;

AFLScene::AFLScene()
{
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(Root); Root->SetMobility(EComponentMobility::Movable);
	// low, warm, late-afternoon sun from behind the enemy's left
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun")); Sun->SetupAttachment(Root); Sun->SetMobility(EComponentMobility::Movable);
	SetFightLight(false); Sun->SetIntensity(9.f); Sun->SetLightColor(FLinearColor(1.f, .80f, .58f)); Sun->SetAtmosphereSunLight(true); Sun->LightSourceAngle = 1.2f;
	Sun->DynamicShadowDistanceMovableLight = 6000.f; Sun->DynamicShadowCascades = 4; Sun->ContactShadowLength = .02f;
	USkyAtmosphereComponent* Sky = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Sky")); Sky->SetupAttachment(Root);
	USkyLightComponent* Fill = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight")); Fill->SetupAttachment(Root); Fill->SetMobility(EComponentMobility::Movable); Fill->bRealTimeCapture = true; Fill->SetIntensity(1.6f); Fill->LowerHemisphereColor = FLinearColor(.34f, .28f, .19f);   // light off the ground, or aircraft are black from below
	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog")); Fog->SetupAttachment(Root);
	Fog->SetFogDensity(.16f); Fog->SetFogHeightFalloff(.12f); Fog->SetStartDistance(1500.f); Fog->SetFogMaxOpacity(.86f); Fog->SetFogInscatteringColor(FLinearColor(.40f, .31f, .24f));
	UPostProcessComponent* Post = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Post")); Post->SetupAttachment(Root); Post->bUnbound = true;
	FPostProcessSettings& S = Post->Settings;
	S.bOverride_AutoExposureMethod = true; S.AutoExposureMethod = AEM_Manual; S.bOverride_AutoExposureApplyPhysicalCameraExposure = true; S.AutoExposureApplyPhysicalCameraExposure = false; S.bOverride_AutoExposureBias = true; S.AutoExposureBias = .6f;
	S.bOverride_BloomIntensity = true; S.BloomIntensity = .55f; S.bOverride_VignetteIntensity = true; S.VignetteIntensity = .45f; S.bOverride_FilmGrainIntensity = true; S.FilmGrainIntensity = .12f;
	S.bOverride_ColorContrast = true; S.ColorContrast = FVector4(1.06, 1.06, 1.06, 1.0); S.bOverride_ColorSaturation = true; S.ColorSaturation = FVector4(.94, .94, .94, 1.0);
	S.bOverride_AmbientOcclusionIntensity = true; S.AmbientOcclusionIntensity = .7f; S.bOverride_AmbientOcclusionRadius = true; S.AmbientOcclusionRadius = 40.f;
}

void AFLScene::SetFightLight(bool bFight)
{
	if (Sun) Sun->SetRelativeRotation((bFight ? FVector(8, -4.2, -5.6) : FVector(9, 6.5, -5.2)).Rotation());
	if (Fog) { Fog->SetFogDensity(bFight ? .30f : .16f); Fog->SetStartDistance(bFight ? 350.f : 1500.f); }   // haze in fights, so distance can be seen
}   // fights are filmed with the sun over the camera's shoulder

void AFLScene::BeginPlay()
{
	Super::BeginPlay();
	for (const TCHAR* N : {TEXT("GroundNear"), TEXT("GroundFar"), TEXT("GroundEdge"), TEXT("RuinBrick"), TEXT("RuinPlaster"), TEXT("RuinTimber"), TEXT("Wire")}) Part(this, GetRootComponent(), Mesh(N));
	// plain ground out to the horizon, hidden by the fog
	UStaticMeshComponent* Far = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Horizon")), false); Far->SetRelativeLocation(FVector(0, -2000, -45)); Far->SetRelativeScale3D(FVector(1200, 1200, 1));
	Scatter();
}

void AFLScene::Scatter()
{
	// Written by Blender/export.py: group count, then per group a 16 character name, a count, and position, rotation, scale for each copy
	TArray<uint8> Raw; if (!FFileHelper::LoadFileToArray(Raw, *(FPaths::ProjectContentDir() / TEXT("Data/scatter.bin")))) { UE_LOG(LogTemp, Error, TEXT("Frontline Command: scatter.bin is missing")); return; }
	int32 At = 0; bool bOk = true;
	auto Read = [&](void* To, int32 Size) { if (At + Size > Raw.Num()) { bOk = false; return; } FMemory::Memcpy(To, Raw.GetData() + At, Size); At += Size; };
	int32 Groups = 0; Read(&Groups, 4);
	for (int32 G = 0; G < Groups && bOk; G++)
	{
		ANSICHAR Name[17] = {}; int32 Count = 0; Read(Name, 16); Read(&Count, 4);
		const FString N(ANSI_TO_TCHAR(Name)); const bool bBlade = N.StartsWith(TEXT("Grass")), bGrass = bBlade || N.StartsWith(TEXT("Tuft")), bPebble = N == TEXT("Stone_7") || N == TEXT("Stone_8") || N == TEXT("Stone_9");
		TArray<FTransform> Places; Places.Reserve(Count);
		for (int32 I = 0; I < Count && bOk; I++)
		{
			float F[8] = {}; Read(F, sizeof(F)); if (!bOk) break;
			// the strip where fights are filmed: short trampled grass, nothing to drive into
			const bool bLane = FMath::Abs(F[0]) < 1250 && FMath::Abs(F[1] - 262) < (bGrass ? 170 : 85); if (bLane && !bGrass && !bPebble) continue;
			Places.Add(FTransform(FQuat(F[3], F[4], F[5], F[6]).GetNormalized(), FVector(F[0], F[1], F[2]), FVector(F[7], F[7], F[7] * (bLane && bBlade ? .32 : 1.0))));
		}
		UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Mesh(N)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(!bGrass && !bPebble); if (bGrass) C->SetCullDistances(2400, 3200); C->SetupAttachment(GetRootComponent()); C->RegisterComponent();
		C->AddInstances(Places, false, false);
	}
	if (!bOk) UE_LOG(LogTemp, Error, TEXT("Frontline Command: scatter.bin is damaged"));
}
