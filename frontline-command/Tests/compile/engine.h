#pragma once
// Declarations of the parts of Unreal that only the table and the battle film use. Nothing here works: it is only for catching mistakes without the engine.
#include "unreal_standin.h"
#include <atomic>
#define HALF_PI2 1.5707963f
using EVisibilityBlend=int;
template<class T>struct TUniquePtr:std::unique_ptr<T>{TUniquePtr(){}void Reset(T*p=nullptr){this->reset(p);}};
struct FRunnable{virtual~FRunnable(){}virtual uint32 Run()=0;};enum EThreadPriority{TPri_BelowNormal};struct FRunnableThread{static FRunnableThread*Create(FRunnable*,const TCHAR*,uint32,EThreadPriority);void WaitForCompletion();};
struct FIntPoint{int X,Y;};struct FPlatformTime{static double Seconds();};struct FApp{static double GetDeltaTime();};
template<int N>struct TInlineAllocator{};template<class A=void>struct TBitArray{std::vector<char>v;TBitArray(bool,int n):v(n){}char&operator[](int i){return v[i];}void Add(bool b){v.push_back(b);}};
struct USkinnedAsset:UObject{};struct FMeshBoneInfo{};struct FReferenceSkeleton{int32 GetNum()const;int32 GetParentIndex(int32)const;const TArray<FTransform>&GetRefBonePose()const;FName GetBoneName(int32)const;};struct USkeletalMesh:USkinnedAsset{const FReferenceSkeleton&GetRefSkeleton()const;};
inline bool operator==(const FName&,const FName&){return true;}
namespace EBoneSpaces{enum Type{WorldSpace,ComponentSpace};}
struct UPoseableMeshComponent:USceneComponent{TArray<FTransform>BoneSpaceTransforms;float BoundsScale;void SetSkinnedAssetAndUpdate(USkinnedAsset*,bool=true);USkinnedAsset*GetSkinnedAsset()const;void SetBoneTransformByName(FName,const FTransform&,EBoneSpaces::Type);void RefreshBoneTransforms();void SetCollisionEnabled(ECollisionEnabled::Type);};
template<class T,class U>T*Cast(U*u){return static_cast<T*>(u);}
enum class EAttenuationDistanceModel{NaturalSound};namespace EAttenuationShape{enum Type{Sphere};}
struct FSoundAttenuationSettings{bool bAttenuate,bSpatialize,bAttenuateWithLPF;EAttenuationDistanceModel DistanceAlgorithm;float dBAttenuationAtMax,FalloffDistance,LPFRadiusMin,LPFRadiusMax,LPFFrequencyAtMin,LPFFrequencyAtMax;EAttenuationShape::Type AttenuationShape;FVector AttenuationShapeExtents;};struct USoundAttenuation:UObject{FSoundAttenuationSettings Attenuation;};
enum{INDEX_NONE=-1};enum EAM2{AEM_X};namespace TextGlobal{}
#undef ParseIntoArray
struct FScreenshotRequest2{};
