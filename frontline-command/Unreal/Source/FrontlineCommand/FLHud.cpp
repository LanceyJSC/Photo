#include "FLHud.h"
#include "FLTable.h"
#include "FLTheatre.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
const FLinearColor Ivory(.86f, .78f, .60f), Dull(.45f, .41f, .33f), Orange(.62f, .14f, .02f), Steel(.05f, .055f, .05f), Brass(.42f, .27f, .10f);
FSlateFontInfo Type(int32 Size, bool bHeavy = true) { return FSlateFontInfo(FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / TEXT("Fonts") / (bHeavy ? TEXT("SairaCondensed-ExtraBold.ttf") : TEXT("SairaCondensed-SemiBold.ttf"))), Size); }
const FSlateBrush* White() { return FCoreStyle::Get().GetBrush("WhiteBrush"); }
TSharedRef<STextBlock> Words(TAttribute<FText> Text, int32 Size, TAttribute<FSlateColor> Color = FSlateColor(Ivory), bool bHeavy = true, TAttribute<FLinearColor> Shadow = FLinearColor(0, 0, 0, .8f))
{
	return SNew(STextBlock).Text(Text).Font(Type(Size, bHeavy)).ColorAndOpacity(Color).ShadowOffset(FVector2D(2, 2)).ShadowColorAndOpacity(Shadow).Justification(ETextJustify::Center);
}
TSharedRef<SWidget> Button(TAttribute<FText> Text, int32 Size, TAttribute<FSlateColor> Fill, TFunction<void()> Click, TAttribute<bool> Enabled = true)
{
	return SNew(SBorder).BorderImage(White()).BorderBackgroundColor(FSlateColor(Brass)).Padding(3)
	[
		SNew(SButton).ButtonStyle(&FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder")).IsFocusable(false).IsEnabled(Enabled).ContentPadding(0)
		.OnClicked_Lambda([Click]() { Click(); return FReply::Handled(); })
		[ SNew(SBorder).BorderImage(White()).BorderBackgroundColor(Fill).Padding(FMargin(26, 9)).HAlign(HAlign_Center).VAlign(VAlign_Center)[ Words(Text, Size) ] ]
	];
}
}

TSharedRef<SWidget> SFLHud::Nations(bool bMine)
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox); const TWeakObjectPtr<AFLTable> T = Table;
	for (int32 I = 0; I < 4; I++)
		Row->AddSlot().AutoWidth().Padding(6)
		[ Button(FText::FromString(FString(UTF8_TO_TCHAR(FL::NationName((FL::ENation)I))).ToUpper()), 24, TAttribute<FSlateColor>::CreateLambda([T, I, bMine]() { return FSlateColor(T.IsValid() && (bMine ? T->Mine : T->Theirs) == I ? Orange : Steel); }), [T, I, bMine]() { if (T.IsValid()) (bMine ? T->Mine : T->Theirs) = I; }) ];
	return Row;
}

void SFLHud::Construct(const FArguments& Args)
{
	Table = Args._Table; const TWeakObjectPtr<AFLTable> T = Table; SetVisibility(EVisibility::SelfHitTestInvisible);
	auto On = [T](EFLScreen S) { return TAttribute<EVisibility>::CreateLambda([T, S]() { return T.IsValid() && T->Screen == S && T->Bars < .3f ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; }); };
	auto Text = [T](TFunction<FString(const AFLTable&)> F) { return TAttribute<FText>::CreateLambda([T, F]() { return T.IsValid() ? FText::FromString(F(*T)) : FText::GetEmpty(); }); };
	auto Watching = [T](bool bControls) { return TAttribute<EVisibility>::CreateLambda([T, bControls]() { return T.IsValid() && T->Screen == EFLScreen::Watch && T->Battle() && (!bControls || T->Battle()->Idle < 3.f || T->Battle()->bPaused) ? (bControls ? EVisibility::SelfHitTestInvisible : EVisibility::HitTestInvisible) : EVisibility::Collapsed; }); };
	auto View = [T](const TCHAR* Name, EFLView V) { return Button(FText::FromString(Name), 18, TAttribute<FSlateColor>::CreateLambda([T, V]() { return FSlateColor(T.IsValid() && T->Battle() && T->Battle()->View == V ? Orange : Steel); }), [T, V]() { if (T.IsValid() && T->Battle()) T->Battle()->SetView(V); }); };
	const TAttribute<FSlateColor> Black = FSlateColor(FLinearColor(0, 0, 0, .62f));
	ChildSlot
	[
		SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		// film bars during a fight
		+ SOverlay::Slot().VAlign(VAlign_Top)[ SNew(SBox).Visibility(EVisibility::HitTestInvisible).HeightOverride(TAttribute<FOptionalSize>::CreateLambda([T]() { return FOptionalSize(T.IsValid() ? 92 * T->Bars : 0.f); }))[ SNew(SImage).Image(White()).ColorAndOpacity(FLinearColor::Black) ] ]
		+ SOverlay::Slot().VAlign(VAlign_Bottom)[ SNew(SBox).Visibility(EVisibility::HitTestInvisible).HeightOverride(TAttribute<FOptionalSize>::CreateLambda([T]() { return FOptionalSize(T.IsValid() ? 92 * T->Bars : 0.f); }))[ SNew(SImage).Image(White()).ColorAndOpacity(FLinearColor::Black) ] ]
		// main menu
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBorder).Visibility(On(EFLScreen::Menu)).BorderImage(White()).BorderBackgroundColor(Black).Padding(FMargin(60, 36))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(FText::FromString(TEXT("FRONTLINE COMMAND")), 72) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 22, 0, 2)[ Words(FText::FromString(TEXT("YOUR FORCES")), 20, FSlateColor(Dull)) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Nations(true) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 14, 0, 2)[ Words(FText::FromString(TEXT("ENEMY FORCES")), 20, FSlateColor(Dull)) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Nations(false) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 30, 0, 0)[ Button(FText::FromString(TEXT("START BATTLE")), 36, FSlateColor(Orange), [T]() { if (T.IsValid()) T->StartMatch(); }) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 18, 0, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(6)[ Button(Text([](const AFLTable& A) { return FString::Printf(TEXT("GRAPHICS: %s"), A.Quality == 1 ? TEXT("LOW") : A.Quality == 2 ? TEXT("MEDIUM") : TEXT("HIGH")); }), 18, FSlateColor(Steel), [T]() { if (T.IsValid()) T->CycleQuality(); }) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(6)[ Button(Text([](const AFLTable& A) { return FString(A.bMusic ? TEXT("MUSIC: ON") : TEXT("MUSIC: OFF")); }), 18, FSlateColor(Steel), [T]() { if (T.IsValid()) T->ToggleMusic(); }) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(6)[ Button(FText::FromString(TEXT("QUIT")), 18, FSlateColor(Steel), []() { FPlatformMisc::RequestExit(false); }) ]
				]
			]
		]
		// opening hand
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 60)
		[
			SNew(SBorder).Visibility(On(EFLScreen::Mulligan)).BorderImage(White()).BorderBackgroundColor(Black).Padding(FMargin(34, 14))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(FText::FromString(TEXT("YOUR OPENING HAND")), 38) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(FText::FromString(TEXT("Click any cards you want to replace")), 20, FSlateColor(Ivory), false) ]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 46)
		[ SNew(SBox).Visibility(On(EFLScreen::Mulligan))[ Button(FText::FromString(TEXT("READY")), 32, FSlateColor(Orange), [T]() { if (T.IsValid()) T->ConfirmMulligan(); }) ] ]
		// Kredits
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(26)
		[
			SNew(SBorder).Visibility(On(EFLScreen::Play)).BorderImage(White()).BorderBackgroundColor(Black).Padding(FMargin(20, 6))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(Text([](const AFLTable& A) { return FString::Printf(TEXT("%d / %d"), A.Shown.Players[0].Kredits, A.Shown.Players[0].KreditSlots); }), 46, FSlateColor(FLinearColor(.95f, .55f, .08f))) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(FText::FromString(TEXT("KREDITS")), 16, FSlateColor(Dull)) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(Text([](const AFLTable& A) { return FString::Printf(TEXT("Deck %d   Counters %d"), (int32)A.Shown.Players[0].Deck.size(), (int32)A.Shown.Players[0].Counters.size()); }), 15, FSlateColor(Ivory), false) ]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(26)
		[
			SNew(SBorder).Visibility(On(EFLScreen::Play)).BorderImage(White()).BorderBackgroundColor(Black).Padding(FMargin(16, 6))
			[ Words(Text([](const AFLTable& A) { return FString::Printf(TEXT("ENEMY KREDITS %d / %d    DECK %d    COUNTERS %d"), A.Shown.Players[1].Kredits, A.Shown.Players[1].KreditSlots, (int32)A.Shown.Players[1].Deck.size(), (int32)A.Shown.Players[1].Counters.size()); }), 16, FSlateColor(Ivory), false) ]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(26)
		[ SNew(SBox).Visibility(On(EFLScreen::Play))[ Button(FText::FromString(TEXT("MENU")), 16, FSlateColor(Steel), [T]() { if (T.IsValid()) T->ToMenu(); }) ] ]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(26)
		[
			SNew(SBox).Visibility(On(EFLScreen::Play))
			[ Button(Text([](const AFLTable& A) { return FString(A.CanEndTurn() ? TEXT("END TURN") : A.Shown.Active == 1 ? TEXT("ENEMY TURN") : TEXT("...")); }), 30, TAttribute<FSlateColor>::CreateLambda([T]() { return FSlateColor(T.IsValid() && T->CanEndTurn() ? Orange : Steel); }), [T]() { if (T.IsValid()) T->EndTurn(); }) ]
		]
		// the battle film: what is going on, and the controls, which stay out of the way until the mouse moves
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 96)
		[ SNew(SBox).Visibility(Watching(false))[ Words(Text([](const AFLTable& A) { return A.Battle() ? A.Battle()->Caption().ToUpper() : FString(); }), 26, TAttribute<FSlateColor>::CreateLambda([T]() { return FSlateColor(T.IsValid() && T->Battle() && T->Battle()->CaptionOwner() == 1 ? FLinearColor(.95f, .42f, .22f) : Ivory); })) ] ]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 24)
		[
			SNew(SBorder).Visibility(Watching(true)).BorderImage(White()).BorderBackgroundColor(Black).Padding(FMargin(12, 6))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(4)[ View(TEXT("FILM  1"), EFLView::Film) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(4)[ View(TEXT("COMMAND  2"), EFLView::Command) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(4)[ View(TEXT("FREE  3"), EFLView::Free) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(FMargin(28, 4, 4, 4))[ Button(Text([](const AFLTable& A) { return FString(A.Battle() && A.Battle()->bPaused ? TEXT("PLAY") : TEXT("PAUSE")); }), 18, FSlateColor(Steel), [T]() { if (T.IsValid() && T->Battle()) T->Battle()->bPaused = !T->Battle()->bPaused; }) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(4)[ Button(Text([](const AFLTable& A) { return FString::Printf(TEXT("SPEED %dx"), A.Battle() ? A.Battle()->Speed : 1); }), 18, FSlateColor(Steel), [T]() { if (T.IsValid() && T->Battle()) { int32& S = T->Battle()->Speed; S = S >= 4 ? 1 : S * 2; } }) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(FMargin(28, 4, 4, 4))[ Button(FText::FromString(TEXT("LEAVE")), 18, FSlateColor(Steel), [T]() { if (T.IsValid()) T->StopWatching(); }) ]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 2)[ Words(Text([](const AFLTable& A)
				{
					const AFLTheatre* B = A.Battle(); if (!B) return FString();
					return FString(B->View == EFLView::Film ? TEXT("The film chooses its own shots and is different every time. Move with W A S D to take the camera yourself") : B->View == EFLView::Command ? TEXT("W A S D, the screen edges or dragging: move     Wheel: height     Q E or right button: turn") : TEXT("W A S D: fly     Q E: down, up     Drag: look round     Wheel: zoom     Shift: faster     F: follow what is in the middle"));
				}), 15, FSlateColor(Ivory), false) ]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).Visibility(TAttribute<EVisibility>::CreateLambda([T]() { return T.IsValid() && T->Screen == EFLScreen::Watch && T->Battle() && T->Battle()->bOver ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; }))
			[ Button(FText::FromString(TEXT("BACK TO THE RESULT")), 30, FSlateColor(Orange), [T]() { if (T.IsValid()) T->StopWatching(); }) ]
		]
		// big messages and small hints
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0, 0, 0, 160)
		[ SNew(SBox).Visibility(EVisibility::HitTestInvisible)[ Words(Text([](const AFLTable& A) { return A.Banner; }), 60, TAttribute<FSlateColor>::CreateLambda([T]() { return FSlateColor(Ivory.CopyWithNewOpacity(T.IsValid() ? FMath::Min(1.f, T->BannerTime * 2.5f) : 0)); }), true, TAttribute<FLinearColor>::CreateLambda([T]() { return FLinearColor(0, 0, 0, T.IsValid() ? FMath::Min(.8f, T->BannerTime * 2) : 0); })) ] ]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0, 150, 0, 0)
		[ SNew(SBox).Visibility(EVisibility::HitTestInvisible)[ Words(Text([](const AFLTable& A) { return A.Hint; }), 26, TAttribute<FSlateColor>::CreateLambda([T]() { return FSlateColor(FLinearColor(1.f, .62f, .25f, T.IsValid() ? FMath::Min(1.f, T->HintTime * 2) : 0)); }), false, TAttribute<FLinearColor>::CreateLambda([T]() { return FLinearColor(0, 0, 0, T.IsValid() ? FMath::Min(.8f, T->HintTime * 1.6f) : 0); })) ] ]
		// result
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBorder).Visibility(On(EFLScreen::Over)).BorderImage(White()).BorderBackgroundColor(Black).Padding(FMargin(70, 40))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Words(Text([](const AFLTable& A) { return FString(A.Shown.Winner == 0 ? TEXT("VICTORY") : TEXT("DEFEAT")); }), 90) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 20, 0, 0)
				[
					Button(Text([](const AFLTable& A) { const AFLTheatre* B = A.Battle(); return !B || B->Ready() ? FString(TEXT("WATCH THE BATTLE")) : FString::Printf(TEXT("SETTING UP THE BATTLE  %d%%"), FMath::RoundToInt(B->Loading() * 100)); }), 36, TAttribute<FSlateColor>::CreateLambda([T]() { return FSlateColor(T.IsValid() && T->Battle() && T->Battle()->Ready() ? Orange : Steel); }), [T]() { if (T.IsValid()) T->WatchBattle(); })
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)[ Words(FText::FromString(TEXT("Everything that happened in this match, as a film")), 18, FSlateColor(Dull), false) ]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 20, 0, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(8)[ Button(FText::FromString(TEXT("FIGHT AGAIN")), 28, FSlateColor(Steel), [T]() { if (T.IsValid()) T->StartMatch(); }) ]
					+ SHorizontalBox::Slot().AutoWidth().Padding(8)[ Button(FText::FromString(TEXT("MENU")), 28, FSlateColor(Steel), [T]() { if (T.IsValid()) T->ToMenu(); }) ]
				]
			]
		]
	];
}
