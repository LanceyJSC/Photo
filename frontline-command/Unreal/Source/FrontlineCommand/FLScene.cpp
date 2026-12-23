#include "FLScene.h"
#include "FLAssets.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace FLAssets;

AFLScene::AFLScene()
{
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(Root); Root->SetMobility(EComponentMobility::Movable);
	// low, warm, late-afternoon sun from behind the enemy's left
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun")); Sun->SetupAttachment(Root); Sun->SetMobility(EComponentMobility::Movable);
	SetFightLight(false); Sun->SetIntensity(8.f); Sun->SetLightColor(FLinearColor(1.f, .88f, .74f)); Sun->LightSourceAngle = .7f;
	Sun->DynamicShadowDistanceMovableLight = 6000.f; Sun->DynamicShadowCascades = 4; Sun->ContactShadowLength = .02f;
	Fill = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight")); Fill->SetupAttachment(Root); Fill->SetMobility(EComponentMobility::Movable); Fill->bRealTimeCapture = true; Fill->SetIntensity(1.6f); Fill->LowerHemisphereColor = FLinearColor(.34f, .28f, .19f);   // light off the ground, or aircraft are black from below
	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog")); Fog->SetupAttachment(Root);
	// the haze has the colour of the lowest part of the photographed sky (Blender/sky.py) and stops short of the dome, so the plain fades into it
	Fog->SetFogHeightFalloff(.02f); Fog->SetFogMaxOpacity(1.f); Fog->SetFogInscatteringColor(FLinearColor(.335f, .345f, .350f)); Fog->SetDirectionalInscatteringColor(FLinearColor::Black); Fog->SetFogCutoffDistance(70000.f); SetFightLight(false);
	Post = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Post")); Post->SetupAttachment(Root); Post->bUnbound = true;
	FPostProcessSettings& S = Post->Settings;
	S.bOverride_AutoExposureMethod = true; S.AutoExposureMethod = AEM_Manual; S.bOverride_AutoExposureApplyPhysicalCameraExposure = true; S.AutoExposureApplyPhysicalCameraExposure = false; S.bOverride_AutoExposureBias = true; S.AutoExposureBias = .6f;
	S.bOverride_BloomIntensity = true; S.BloomIntensity = .55f; S.bOverride_VignetteIntensity = true; S.VignetteIntensity = .45f; S.bOverride_FilmGrainIntensity = true; S.FilmGrainIntensity = .12f;
	S.bOverride_ColorContrast = true; S.ColorContrast = FVector4(1.06, 1.06, 1.06, 1.0); S.bOverride_ColorSaturation = true; S.ColorSaturation = FVector4(.94, .94, .94, 1.0);
	S.bOverride_AmbientOcclusionIntensity = true; S.AmbientOcclusionIntensity = .7f; S.bOverride_AmbientOcclusionRadius = true; S.AmbientOcclusionRadius = 40.f;
}

void AFLScene::SetFightLight(bool bFight)
{
	// In fights the sun stands low to one side, as a film crew would wait for: it draws out every plate and bolt, throws long shadows and lights the edges of smoke and dust
	SunWay = bFight ? FVector(8.2, -3.4, -4.4) : FVector(9, 6.5, -5.2); const FRotator Way = SunWay.Rotation(); const float Power = bFight ? 9.f : 8.f, Above = bFight ? 1.25f : 1.6f;
	if (Sun) { Sun->SetRelativeRotation(Way); Sun->SetIntensity(Power); Sun->SetDynamicShadowDistanceMovableLight(bFight ? 3600.f : 6000.f); Sun->SetCascadeDistributionExponent(bFight ? 3.2f : 3.f); }   // all the shadow detail goes where the camera is
	if (Fill) Fill->SetIntensity(Above);
	SunSeen = FLinearColor(1.f, .88f, .74f) * (Power * .42f); SkySeen = FLinearColor(.36f, .40f, .47f) * Above;
	if (Fog) { Fog->SetFogDensity(bFight ? .036f : .028f); Fog->SetStartDistance(bFight ? 500.f : 1300.f); }   // hills two kilometres off are pale but clear, as on a real afternoon
	if (Dome) Dome->SetRelativeRotation(FRotator(0, Way.Yaw + 27.7, 0));   // the photographed sun stays where the light comes from
	if (!Post) return;
	// graded like film: cool shadows, warm light, colours held back, bright edges that glow a little, and grain
	FPostProcessSettings& S = Post->Settings; S.AutoExposureBias = bFight ? .25f : .6f;
	S.ColorContrast = bFight ? FVector4(1.10, 1.10, 1.10, 1.0) : FVector4(1.06, 1.06, 1.06, 1.0); S.ColorSaturation = bFight ? FVector4(.86, .86, .86, 1.0) : FVector4(.94, .94, .94, 1.0);
	S.bOverride_ColorGainShadows = S.bOverride_ColorGainHighlights = bFight; S.ColorGainShadows = FVector4(.94, .99, 1.07, 1.0); S.ColorGainHighlights = FVector4(1.04, 1.0, .94, 1.0);
	S.BloomIntensity = bFight ? .75f : .55f; S.VignetteIntensity = bFight ? .55f : .45f; S.FilmGrainIntensity = bFight ? .22f : .12f; S.bOverride_SceneFringeIntensity = bFight; S.SceneFringeIntensity = .22f;
	S.bOverride_LocalExposureHighlightContrastScale = S.bOverride_LocalExposureShadowContrastScale = bFight; S.LocalExposureHighlightContrastScale = .75f; S.LocalExposureShadowContrastScale = .80f;   // holds detail in fire and in deep shade at once, as a good film camera does
	S.bOverride_MotionBlurAmount = S.bOverride_MotionBlurMax = S.bOverride_MotionBlurTargetFPS = true; S.MotionBlurAmount = bFight ? .22f : 0.f; S.MotionBlurMax = 2.f; S.MotionBlurTargetFPS = 24;   // the half-open shutter of a film camera
}

void AFLScene::SetShadowReach(float Reach) { if (Sun) Sun->SetDynamicShadowDistanceMovableLight(Reach); }
void AFLScene::SetField(bool bField)
{
	for (UStaticMeshComponent* C : Table) if (C) C->SetVisibility(!bField);
	SetFightLight(bField); if (Dome) Dome->SetRelativeScale3D(FVector(bField ? 22.0 : 1.5)); if (!Sun || !Fog || !Fill || !Post) return;
	Sun->FarShadowCascadeCount = bField ? 1 : 0; Sun->FarShadowDistance = bField ? 160000.f : 0.f; Sun->ContactShadowLength = .02f; Sun->SetLightColor(bField ? FLinearColor(1.f, .89f, .76f) : FLinearColor(1.f, .88f, .74f)); Fog->SetFogCutoffDistance(bField ? 1250000.f : 70000.f); Fog->SetFogHeightFalloff(bField ? .001f : .02f);
	if (!bField) { Fog->SetFogInscatteringColor(FLinearColor(.335f, .345f, .350f)); Post->Settings.AmbientOcclusionRadius = 40.f; Sun->MarkRenderStateDirty(); return; }
	// the same afternoon as Blender/film_battle.py: the sun's way there is (.62, .56, -.40) with y to the north, and the haze hides two thirds of what lies five kilometres off
	SunWay = FVector(.62, -.56, -.40); const FRotator Way = SunWay.Rotation(); Sun->SetRelativeRotation(Way); Sun->SetIntensity(9.5f); Sun->SetCascadeDistributionExponent(3.4f); Sun->MarkRenderStateDirty(); if (Dome) Dome->SetRelativeRotation(FRotator(0, Way.Yaw + 27.7, 0));
	Fog->SetFogDensity(.00192f); Fog->SetStartDistance(6000.f); Fog->SetFogInscatteringColor(FLinearColor(.37f, .405f, .45f)); Fill->SetIntensity(1.25f); SunSeen = FLinearColor(1.f, .88f, .74f) * 3.7f; SkySeen = FLinearColor(.36f, .40f, .47f) * 1.3f;
	FPostProcessSettings& S = Post->Settings; S.MotionBlurAmount = .5f; S.MotionBlurMax = 3.f; S.AmbientOcclusionRadius = 120.f; S.VignetteIntensity = .40f; S.FilmGrainIntensity = .16f; S.SceneFringeIntensity = .12f; S.ColorSaturation = FVector4(.92, .92, .92, 1.0);   // half of each picture's time with the shutter open, as in every film
}

void AFLScene::BeginPlay()
{
	Super::BeginPlay();
	for (const TCHAR* N : {TEXT("GroundNear"), TEXT("GroundFar"), TEXT("Country"), TEXT("RuinBrick"), TEXT("RuinPlaster"), TEXT("RuinTimber"), TEXT("Wire")}) Table.Add(Part(this, GetRootComponent(), Mesh(N)));
	// plain ground out to the horizon, hidden by the fog
	UStaticMeshComponent* Far = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Horizon")), false); Far->SetRelativeLocation(FVector(0, -2000, -45)); Far->SetRelativeScale3D(FVector(1300, 1300, 1)); Table.Add(Far);
	Dome = Part(this, GetRootComponent(), Mesh(TEXT("Sky")), Mat(TEXT("M_Sky")), false); Dome->SetRelativeLocation(FVector(0, 0, -10)); Dome->SetRelativeScale3D(FVector(1.5)); SetFightLight(false);   // its lowest ring lies just under the plain
	Scatter(TEXT("scatter"), false); Scatter(TEXT("country"), true);
}

void AFLScene::Scatter(const TCHAR* File, bool bFar)
{
	// Written by Blender/nature.py (the battlefield) and Blender/country.py (woods, villages and pylons out to the horizon): group count, then per group a 16 character name, a count, and position, rotation, scale for each copy
	TArray<uint8> Raw; if (!FFileHelper::LoadFileToArray(Raw, *(FPaths::ProjectContentDir() / FString::Printf(TEXT("Data/%s.bin"), File)))) { UE_LOG(LogTemp, Error, TEXT("Frontline Command: %s.bin is missing"), File); return; }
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
			const bool bLane = !bFar && FMath::Abs(F[0]) < 1250 && FMath::Abs(F[1] - 262) < (bGrass ? 170 : 85); if (bLane && !bGrass && !bPebble) continue;
			Places.Add(FTransform(FQuat(F[3], F[4], F[5], F[6]).GetNormalized(), FVector(F[0], F[1], F[2]), FVector(F[7], F[7], F[7] * (bLane && bBlade ? .32 : 1.0))));
		}
		UHierarchicalInstancedStaticMeshComponent* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Mesh(N)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(!bGrass && !bPebble); if (bGrass) C->SetCullDistances(2400, 3200);
		if (N.StartsWith(TEXT("Wood")) || N == TEXT("Pylon")) { C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; }   // far-off trees are two crossed pictures
		 C->SetupAttachment(GetRootComponent()); C->RegisterComponent();
		C->AddInstances(Places, false, false); Table.Add(C);
	}
	if (!bOk) UE_LOG(LogTemp, Error, TEXT("Frontline Command: %s.bin is damaged"), File);
}
