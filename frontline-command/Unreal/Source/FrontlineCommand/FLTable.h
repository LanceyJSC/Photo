#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FLReplay.h"
#include "Rules/FLRules.h"
#include "FLTable.generated.h"

class ACameraActor;
class AFLCard;
class AFLRig;
class AFLScene;
class AFLTheatre;
class FFLFilm;
struct FFLStage;
class AFLFx;
class UAudioComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class SFLHud;

enum class EFLScreen : uint8 { Menu, Mulligan, Play, Over, Watch };

/** Runs a match: input, the computer opponent, card layout, camera and fight scenes. The rules live in Rules/FLRules. */
/** A missile, shell or bomb kept ready to be shown again. */
USTRUCT()
struct FFLFlying
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<AFLRig> Rig;
	FString Model; bool bUsed = false;
};

UCLASS()
class AFLTable : public AActor
{
	GENERATED_BODY()
public:
	AFLTable();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// used by the on-screen controls
	void StartMatch();
	void ConfirmMulligan();
	void EndTurn();
	void ToMenu();
	void CycleQuality(); void Sharpness();
	void ToggleMusic() { bMusic = !bMusic; }
	void WatchBattle();                  // the battle that was just played, as a film
	void StopWatching();
	AFLTheatre* Battle() const { return Theatre; }
	bool CanEndTurn() const;
	EFLScreen Screen = EFLScreen::Menu;
	int32 Mine = 0, Theirs = 2, Quality = 1;
	bool bMusic = true;
	int32 FightStyle = 2;                // 2: a quick hit between the cards. 0 and 1 are the old cut-away scenes, now only for checking models with -FLShow
	float Bars = 0;                      // film bars at the top and bottom of a fight
	FL::FState Shown;                    // what is on the table right now; the real state may be a fight ahead
	FString Banner, Hint; float BannerTime = 0, HintTime = 0;

private:
	struct FStep { TFunction<bool(float T, float Dt)> Run; };
	friend struct FFLStage;
	void LoadGround();
	float GroundAt(double X, double Y) const;
	void HideCards(bool bHide);
	void Say(const FString& Text, float Time = 1.6f) { Banner = Text; BannerTime = Time; }
	void Tip(const FString& Text) { Hint = Text; HintTime = 2.6f; }
	void Play(const FString& Sound, float Volume = 1.f, float Pitch = 1.f);
	void Queue(TFunction<bool(float, float)> F) { Steps.Add(MakeShared<FStep>(FStep{MoveTemp(F)})); }
	void Do(const FL::FAction& A);
	void QueueEvents(const std::vector<FL::FEvent>& Ev, const FL::FState& After);
	struct FClash { int32 From = 0, To = 0, ToDamage = 0, FromDamage = 0, DefenceDamage = 0; bool bAirDefence = false, bStopped = false, bPins = false; };
	void QueueFight(const FClash& C, const FL::FState& Before, const FL::FState& After);
	void QueueScene(int32 Card, int32 Player, const std::vector<int32>& Cast, const std::vector<FL::FEvent>& Outcome, const FL::FState& Before, const FL::FState& After);
	void QueueFilm(const FString& Label, TFunction<TSharedPtr<FFLFilm>()> Start, TFunction<void()> Results);
	void Show(const FL::FEvent& E);      // damage, healing and bonuses appearing on a card
	void Sync(const FL::FState& S, bool bKeepDead);
	void Layout();
	void Glows();
	void Input(float Dt);
	void Release();
	void MoveCamera(float Dt);
	void Music();
	void Demo(float Dt); void DemoWatch(float Dt);
	void Film24(bool bOn);
	bool Record(const FL::FAction& A, std::vector<FL::FEvent>& Ev);   // makes a move and writes it down
	void Quick(int32 From, int32 To, int32 Card, TFunction<void()> Results, bool bAnswer);
	void ClearTable();
	void ShowArrow(const FVector* From, const FVector& To);
	FTransform HandSpot(double X, double Up, double Depth, double Scale, double Roll) const;
	FVector OnBoard(double Z = 16) const;
	FVector UnitPos(int32 Uid) const;
	AFLCard* UnitAt() const;
	bool Busy() const { return Steps.Num() > 0; }

	FL::FState Real;
	std::vector<FL::FAction> Options;    // everything the player may do now
	TArray<TSharedPtr<FStep>> Steps; float StepTime = 0;
	UPROPERTY() TMap<int32, TObjectPtr<AFLCard>> Units;
	UPROPERTY() TMap<int32, TObjectPtr<AFLCard>> Hand;
	UPROPERTY() TArray<TObjectPtr<AFLCard>> Backs;
	UPROPERTY() TObjectPtr<AFLCard> Preview;
	UPROPERTY() TObjectPtr<AFLCard> BigCard;
	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	UPROPERTY() TObjectPtr<AFLFx> Fx;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Dots;
	UPROPERTY() TArray<TObjectPtr<AFLRig>> Rigs;
	UPROPERTY() TArray<FFLFlying> Flying;
	UPROPERTY() TArray<TObjectPtr<UObject>> Kept;   // both sides' models, loaded one a frame while the hand is chosen so that no fight stutters
	TArray<FString> ToLoad;
	UPROPERTY() TObjectPtr<UAudioComponent> EngineLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> Score;
	FString ScoreName; float ScoreLevel = -1;
	UPROPERTY() TObjectPtr<AFLScene> Field;
	UPROPERTY() TObjectPtr<AFLTheatre> Theatre;
	std::vector<FFLMoment> Story;        // every move of this match as it was really played
	bool bFilming = false;
	TSharedPtr<FFLFilm> Film; TSharedPtr<FFLStage> Stage;
	TArray<int16> Heights; float GridX = 0, GridY = 0, GridStep = 0; int32 GridW = 0, GridH = 0;
	TSharedPtr<SFLHud> Hud;
	TSet<int32> Swap;                    // cards marked for replacement
	int32 HoverHand = 0, DragHand = 0, DragUnit = 0, Gap = -1, PreviewCard = -1; bool bWasDown = false, bGapFront = false;
	FL::FAction Pending; bool bPending = false;   // a unit has been placed and now needs a target for its effect
	FVector RayFrom = FVector::ZeroVector, RayDir = FVector::ForwardVector;
	FVector CamPos, CamLook, CamPosGoal, CamLookGoal; float CamSpeed = 4.f;
	float Think = 0, DemoTime = 0; float WatchTime = 0, WatchShot = 0; int32 WatchShots = 0, WatchPart = 0; bool bWatch = false, bHits = false; float HitsFor = 240; int32 HitSeen = 0, HitPart = 3; TArray<float> WatchFrames[3]; bool bDemo = false; int32 DemoShots = 0; TSet<FString> DemoModels; int32 DemoFights = 0, DemoShot = -1, DemoNext = 0; bool bShow = false, bNoShots = false; TMap<FString, TArray<float>> DemoFrames; FString DemoName;
};
