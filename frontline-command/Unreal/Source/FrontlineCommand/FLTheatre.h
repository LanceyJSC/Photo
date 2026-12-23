#pragma once
#include "CoreMinimal.h"
#include "FLDirector.h"
#include "FLMen.h"
#include "FLReplay.h"
#include "GameFramework/Actor.h"
#include "HAL/Runnable.h"
#include <atomic>
#include <vector>
#include "FLTheatre.generated.h"

class ACameraActor;
class AFLFx;
class AFLRig;
class AFLScene;
class FRunnableThread;
class UAudioComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UInstancedStaticMeshComponent;
class UPoseableMeshComponent;
class USoundAttenuation;

enum class EFLView : uint8 { Film, Command, Free };

/** Plays the whole battle once, unseen and on its own thread, so that the director knows every shot and hit in advance and no way has to be searched for while the film runs. */
class FFLScout : public FRunnable
{
public:
	FFLLand Land; TArray<FFLThing> Things; FFLReplay Played; FFLDirector Director; std::vector<FFLMoment> Story; int32 Seed = 1, Showing = 1;
	std::atomic<bool> bDone{false}, bStop{false}; std::atomic<float> Share{0.f}; bool bOk = false, bPlayed = false;
	~FFLScout();
	void Go();                          // plays and plans; once played, only plans the next showing
	virtual uint32 Run() override;
private:
	TUniquePtr<FRunnableThread> Thread;
};

/** One soldier as he is shown. */
USTRUCT()
struct FFLTrooper
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Weapon;
	FString Code; int32 Detail = -1; bool bNew = true; FFLBody Was, Is; FVector WasAt = FVector::ZeroVector, At = FVector::ZeroVector; float WasYaw = 0, Yaw = 0, Lean = 0; bool bShow = false;   // Lean: how far he lies along the slope, 0 for standing upright
};
/** How the bones of a soldier's model belong to the parts that are moved. */
struct FFLSkeleton { TArray<int32> Part; TArray<int32> Parent; TArray<FQuat> Turn; TArray<FVector> Size; TArray<FTransform> Local; FQuat Face = FQuat::Identity; };

/** The battlefield of a battle film, life size, with the battle that was played going on in it. */
UCLASS()
class AFLTheatre : public AActor
{
	GENERATED_BODY()
public:
	AFLTheatre();
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	/** Gets a battle ready in the background. */
	void Prepare(const std::vector<FFLMoment>& Story, int32 Seed);
	void Forget();                                               // a new match starts
	bool Ready() const { return bReady && Scout.IsValid() && Scout->bDone; }
	bool Wanted() const { return Scout.IsValid(); }
	float Loading() const;                                       // 0 to 1
	/** Loads a little more; the table calls this every frame. */
	void Load();
	void Open(AFLScene* InScene, ACameraActor* InCamera);        // the battle from the start, with a new film
	void Close();
	bool IsOpen() const { return bOpen; }
	/** How many vehicles and aircraft have been lost so far, and how long ago the last was, in seconds of the battle. For the demo's pictures. */
	int32 Losses(float& Since) const;
	void Step(float Dt);                                         // one picture

	void SetView(EFLView V);
	EFLView View = EFLView::Film;
	bool bPaused = false; int32 Speed = 1;                       // 1, 2 or 4 times
	bool bOver = false;                                          // the battle has been shown to its end
	float Idle = 0;                                              // how long since the mouse moved
	float Progress() const { return Live.IsValid() ? Live->Progress() : 0; }
	FString Caption() const; int32 CaptionOwner() const; bool Following() const { return Director.Following(); }
	FFLLens Lens;
private:
	friend struct FFLFieldStage;
	void Input(float Dt, FFLHands& H);
	void Tick24(bool bLive);
	void Show(float Part);                                       // Part: how far between the last two moments
	void ShowMen(float Part); void ShowSounds(float Dt); void Grow(bool bAll); void Hide(bool bHide);
	void Light();
	const FFLSkeleton& Bones(const FString& Code, class USkeletalMesh* Mesh);
	UHierarchicalInstancedStaticMeshComponent* Many(const FString& Name, const TArray<FTransform>& At, float Near, float Far, bool bShadow, bool bFarShadow);
	void Sound(const FVector& At, const FString& Name, float Volume, float Pitch);

	TSharedPtr<FFLScout> Scout; TSharedPtr<FFLReplay> Live; TSharedPtr<IFLStage> Stage; FFLDirector Director; FFLMoves Moves; bool bMoves = false;
	UPROPERTY() TArray<TObjectPtr<AFLRig>> Rigs;                 // one for each of the replay's vehicles
	UPROPERTY() TArray<TObjectPtr<AFLRig>> Flying;               // missiles, shells, bombs and pieces of wreck
	UPROPERTY() TArray<FFLTrooper> Men;
	UPROPERTY() TObjectPtr<AFLFx> Fx;
	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	UPROPERTY() TObjectPtr<AFLScene> Scene;
	UPROPERTY() TObjectPtr<USoundAttenuation> Reach;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Engines;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Grass;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Chutes;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Crates;
	TArray<FString> FlyingModel; TArray<int32> EngineOf; TArray<FIntPoint> GrassAt; TArray<uint8> Green; TMap<FString, FFLSkeleton> Skeletons;
	TArray<FFLPose> Was; std::vector<FFLFilm::FRound> WasRounds; TArray<FTransform> WasChutes; TArray<float> Rolled;
	struct FLate { float When; FVector At; FString Name; float Volume, Pitch; }; TArray<FLate> Late; TMap<int32, float> Passed;
	int32 Showing = 0, Loaded = 0, Seed = 1, LoadThing = 0; bool bReady = false, bOpen = false, bMute = false, bCut = false; float Rest = 0, SkipTo = -1, Dark = 0, Clock = 0, SoundNext = 0; FVector GrassEye = FVector(1e9), MeadowEye = FVector(1e9); FVector2D Mouse = FVector2D(-1, -1), DragFrom = FVector2D(-1, -1); double High = 0;
};
