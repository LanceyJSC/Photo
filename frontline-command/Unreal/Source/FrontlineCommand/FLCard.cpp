#include "FLCard.h"
#include "FLAssets.h"
#include "Rules/FLRules.h"
#include "Components/TextRenderComponent.h"

using namespace FLAssets;

AFLCard::AFLCard() { PrimaryActorTick.bCanEverTick = true; USceneComponent* R = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); SetRootComponent(R); R->SetMobility(EComponentMobility::Movable); }

UMaterialInstanceDynamic* AFLCard::Number(double X, double Y, double Z, double R, int32 N)
{
	UStaticMeshComponent* C = Part(this, GetRootComponent(), Mesh(TEXT("Quad")), Mat(TEXT("M_Number")), false);
	C->SetRelativeLocation(At(X, Y, Z + .10)); C->SetRelativeScale3D(FVector(R * 1.54, R * 1.54, 1));
	UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(0); SetNumber(M, N); return M;
}

void AFLCard::Setup(EFLLook InLook, int32 InCard, const FString& Nation)
{
	Look = InLook; Card = InCard; USceneComponent* R = GetRootComponent();
	const FL::FCard* C = Card >= 0 ? &FL::Cards()[Card] : nullptr; const FString Id = C ? FString(UTF8_TO_TCHAR(C->Id)) : FString();
	auto AddFace = [&](const FString& Texture, double W, double H, double Z)
	{
		UStaticMeshComponent* F = Part(this, R, Mesh(TEXT("Quad")), Mat(TEXT("M_Face")), false); F->SetRelativeLocation(FVector(0, 0, Z)); F->SetRelativeScale3D(FVector(W, H, 1));
		Face = F->CreateDynamicMaterialInstance(0); if (UTexture2D* T = Tex(Texture)) Face->SetTextureParameterValue(TEXT("Face"), T);
	};
	if (Look == EFLLook::Hand || Look == EFLLook::Back)
	{
		const bool bUnit = C && C->IsUnit(); Size = FVector(CardW, CardH, 0);
		if (Look == EFLLook::Back) { Part(this, R, Mesh(TEXT("CardOrder"))); AddFace(TEXT("CardBack"), 1.5, 2.1, 8.8); }
		else
		{
			Part(this, R, Mesh(bUnit ? TEXT("CardUnit") : TEXT("CardOrder"))); AddFace(TEXT("Card_") + Id, 1.36, 1.96, 5.8); Number(-.60, .90, .08, .215, C->Cost);
			if (bUnit) { Number(-.62, .50, .08, .125, C->OpCost); AtkNum = Number(-.58, -.90, .08, .20, C->Attack); DefNum = Number(.58, -.90, .08, .20, C->Defense); Attack = C->Attack; Defense = C->Defense; }
		}
	}
	else if (Look == EFLLook::Plate)
	{
		Size = FVector(PlateW, PlateH, 0); constexpr double W = 2.02, H = 1.72; Part(this, R, Mesh(TEXT("Plate"))); AddFace(TEXT("Plate_") + Id, W - .15, H - .15, 7.6);
		Number(-W / 2 + .10, H / 2 - .10, .11, .115, C->OpCost); AtkNum = Number(-W / 2 + .12, -H / 2 + .14, .11, .20, C->Attack); DefNum = Number(W / 2 - .12, -H / 2 + .14, .11, .20, C->Defense); Attack = C->Attack; Defense = C->Defense;
	}
	else
	{
		// the bunker stands on the ground, with its plate tilted towards the player in front of it
		Size = FVector(PlateW, PlateH, 0); UStaticMeshComponent* B = Part(this, R, Mesh(TEXT("HQ_") + Nation)); B->SetRelativeLocation(FVector(0, -22, -14)); B->SetRelativeScale3D(FVector(.86));
		USceneComponent* P = NewObject<USceneComponent>(this); P->SetMobility(EComponentMobility::Movable); P->SetupAttachment(R); P->RegisterComponent(); P->SetRelativeLocation(FVector(0, 66, 10)); P->SetRelativeRotation(FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(-26.0)));
		Part(this, P, Mesh(TEXT("HQPlate"))); UStaticMeshComponent* Q = Part(this, P, Mesh(TEXT("Quad")), Mat(TEXT("M_Number")), false); Q->SetRelativeLocation(At(.36, 0, .20)); Q->SetRelativeScale3D(FVector(.27 * 1.5, .27 * 1.5, 1)); DefNum = Q->CreateDynamicMaterialInstance(0); SetNumber(DefNum, FL::HQDefense);
		const FLinearColor Field = Nation == TEXT("us") ? FLinearColor(.03f, .075f, .22f) : Nation == TEXT("uk") ? FLinearColor(.20f, .012f, .035f) : Nation == TEXT("ru") ? FLinearColor(.055f, .085f, .13f) : FLinearColor(.30f, .02f, .012f);
		UStaticMeshComponent* Panel = Part(this, P, Mesh(TEXT("Quad")), Mat(TEXT("M_Horizon")), false); Panel->SetRelativeLocation(At(0, 0, .09)); Panel->SetRelativeScale3D(FVector(1.18, .34, 1)); if (UMaterialInstanceDynamic* M = Panel->CreateDynamicMaterialInstance(0)) M->SetVectorParameterValue(TEXT("Color"), Field);
		UTextRenderComponent* L = NewObject<UTextRenderComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(P); L->RegisterComponent(); L->SetText(FText::FromString(TEXT("HQ"))); L->SetTextRenderColor(FColor(224, 208, 170));
		L->SetWorldSize(34); L->SetHorizontalAlignment(EHTA_Center); L->SetVerticalAlignment(EVRTA_TextCenter); L->SetCastShadow(false); L->SetRelativeLocation(At(-.26, 0, .13)); L->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector::UpVector, FVector(0, -1, 0)).ToQuat());
		Defense = FL::HQDefense;
	}
	Glow = Part(this, R, Mesh(TEXT("Quad")), Mat(TEXT("M_Flat")), false); Glow->SetRelativeLocation(FVector(0, 0, 1)); Glow->SetRelativeScale3D(FVector(Size.X / 100 + .09, Size.Y / 100 + .09, 1)); GlowMat = Glow->CreateDynamicMaterialInstance(0); Glow->SetVisibility(false);
}

void AFLCard::SetNumbers(int32 A, int32 D, bool bHurt, bool bBuffed)
{
	const FLinearColor Plain(.88f, .80f, .62f), Red(1.f, .16f, .06f), Green(.25f, .95f, .30f); Attack = A; Defense = D;
	SetNumber(AtkNum, A); SetNumber(DefNum, D);
	if (AtkNum) AtkNum->SetVectorParameterValue(TEXT("Color"), bBuffed ? Green : Plain);
	if (DefNum) DefNum->SetVectorParameterValue(TEXT("Color"), bHurt ? Red : bBuffed ? Green : Plain);
}
void AFLCard::SetGlow(const FLinearColor& C) { const bool bOn = !C.IsAlmostBlack(); if (!Glow) return; Glow->SetVisibility(bOn); if (bOn) GlowMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(C.R, C.G, C.B, .9f)); }
void AFLCard::SetDim(float B) { if (Face) Face->SetVectorParameterValue(TEXT("Tint"), FLinearColor(B, B, B)); }
void AFLCard::Kick(const FVector& O) { Shake += O; }

void AFLCard::Tick(float Dt)
{
	Super::Tick(Dt);
	const float K = 1.f - FMath::Exp(-Speed * Dt); FTransform T = GetActorTransform();
	T.SetLocation(FMath::Lerp(T.GetLocation() , Goal.GetLocation() + Shake, K)); T.SetRotation(FQuat::Slerp(T.GetRotation(), Goal.GetRotation(), K).GetNormalized()); T.SetScale3D(FMath::Lerp(T.GetScale3D(), Goal.GetScale3D(), K));
	Shake *= FMath::Exp(-7.f * Dt); SetActorTransform(T);
}

bool AFLCard::Hit(const FVector& From, const FVector& Dir, double& Dist) const
{
	const FTransform T = GetActorTransform(); const FVector O = T.InverseTransformPosition(From), D = T.InverseTransformVector(Dir);
	if (FMath::Abs(D.Z) < 1e-6) return false;
	const double S = (8.0 - O.Z) / D.Z; if (S <= 0) return false;
	const FVector P = O + D * S; Dist = S; return FMath::Abs(P.X) < Size.X / 2 && FMath::Abs(P.Y) < Size.Y / 2;
}
