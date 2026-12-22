#pragma once
// Small working stand-ins for the parts of Unreal the fights use, so they can be tested without the engine.
#include <cmath>
#include <algorithm>
#include <fstream>
#include <sstream>
#include <type_traits>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <functional>
#include <initializer_list>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>
using int32=int;using uint8=unsigned char;using uint32=unsigned;using TCHAR=wchar_t;using ANSICHAR=char;
#define TEXT(x) L##x
#define UCLASS(...)
#define USTRUCT(...)
#define UPROPERTY(...)
#define GENERATED_BODY()
#define UE_LOG(...)
#define UE_ARRAY_COUNT(a) (int)(sizeof(a)/sizeof(a[0]))
#define PI 3.1415926535f
using int16=short;
#define SAssignNew(v,T) v=MakeShared<T>(), *v
template<class T>T&&MoveTemp(T&t){return (T&&)t;}
struct FString{std::wstring s;FString(){}FString(const TCHAR*c):s(c?c:L""){}FString(std::wstring w):s(w){}const TCHAR*operator*()const{return s.c_str();}bool IsEmpty()const{return s.empty();}FString ToUpper()const{return*this;}void Split(std::vector<FString>&o)const{std::wistringstream i(s);std::wstring w;while(i>>w)o.push_back(w);}bool StartsWith(const TCHAR*)const{return 0;}template<class...A>static FString Printf(const TCHAR*f,A...a){std::wstring g(f);for(size_t i;(i=g.find(L"%s"))!=std::wstring::npos;)g.replace(i,2,L"%ls");wchar_t b[512];swprintf(b,512,g.c_str(),a...);return b;}bool operator<(const FString&o)const{return s<o.s;}FString operator/(const TCHAR*c)const{return s+L"/"+c;}FString operator/(const FString&c)const{return s+L"/"+c.s;}};
inline bool operator==(const FString&a,const TCHAR*b){return a.s==b;}inline bool operator==(const FString&a,const FString&b){return a.s==b.s;}inline FString operator+(const FString&a,const FString&b){return a.s+b.s;}inline FString operator+(const TCHAR*a,const FString&b){return a+b.s;}inline bool operator==(const TCHAR*a,const FString&b){return a==b.s;}
inline const TCHAR*UTF8_TO_TCHAR(const char*c){static std::map<std::string,std::wstring>m;std::string s(c);return m.emplace(s,std::wstring(s.begin(),s.end())).first->second.c_str();}inline const TCHAR*ANSI_TO_TCHAR(const char*){return L"";}
struct FRotator{double P=0,Y=0,R=0;FRotator(){}FRotator(double p,double y,double r):P(p),Y(y),R(r){}static const FRotator ZeroRotator;};
struct FVector{double X=0,Y=0,Z=0;FVector(){}explicit FVector(double a):X(a),Y(a),Z(a){}FVector(double a,double b,double c):X(a),Y(b),Z(c){}FVector operator+(const FVector&o)const{return{X+o.X,Y+o.Y,Z+o.Z};}FVector operator-(const FVector&o)const{return{X-o.X,Y-o.Y,Z-o.Z};}FVector operator-()const{return{-X,-Y,-Z};}FVector operator*(double s)const{return{X*s,Y*s,Z*s};}FVector operator/(double s)const{return*this*(1/s);}FVector&operator+=(const FVector&o){return*this=*this+o;}FVector&operator-=(const FVector&o){return*this=*this-o;}FVector&operator*=(double s){return*this=*this*s;}double Size()const{return std::sqrt(X*X+Y*Y+Z*Z);}double Size2D()const{return std::hypot(X,Y);}FVector GetSafeNormal()const{double n=Size();return n>1e-8?*this*(1/n):FVector();}FVector GetSafeNormal2D()const{return FVector(X,Y,0).GetSafeNormal();}bool IsNearlyZero()const{return Size()<1e-4;}FRotator Rotation()const{return{std::atan2(Z,Size2D()),std::atan2(Y,X),0};}static FVector CrossProduct(FVector a,FVector b){return{a.Y*b.Z-a.Z*b.Y,a.Z*b.X-a.X*b.Z,a.X*b.Y-a.Y*b.X};}static double Dist(FVector a,FVector b){return(a-b).Size();}static const FVector ZeroVector,OneVector,UpVector,RightVector,ForwardVector;};
struct FVector4{FVector4(double,double,double,double){}};struct FVector2D{FVector2D(double,double){}};
struct FQuat{double X=0,Y=0,Z=0,W=1;FQuat(){}FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}FQuat(FVector a,double t){double s=std::sin(t/2);X=a.X*s;Y=a.Y*s;Z=a.Z*s;W=std::cos(t/2);}explicit FQuat(const struct FMatrix&m);FQuat operator*(const FQuat&b)const{return{W*b.X+X*b.W+Y*b.Z-Z*b.Y,W*b.Y-X*b.Z+Y*b.W+Z*b.X,W*b.Z+X*b.Y-Y*b.X+Z*b.W,W*b.W-X*b.X-Y*b.Y-Z*b.Z};}FVector operator*(const FVector&v)const{FVector q(X,Y,Z),t=FVector::CrossProduct(q,v)*2;return v+t*W+FVector::CrossProduct(q,t);}FQuat GetNormalized()const{return*this;}static FQuat Slerp(FQuat a,FQuat,double){return a;}static const FQuat Identity;};
namespace EAxis{enum Type{X,Y,Z};}
struct FMatrix{FVector A,B,C;FMatrix(){}FMatrix(FVector a,FVector b,FVector c,FVector):A(a),B(b),C(c){}FVector GetUnitAxis(EAxis::Type t)const{return t==EAxis::X?A:t==EAxis::Y?B:C;}FQuat ToQuat()const{double m[3][3]={{A.X,B.X,C.X},{A.Y,B.Y,C.Y},{A.Z,B.Z,C.Z}},t=m[0][0]+m[1][1]+m[2][2];FQuat q;if(t>0){double s=std::sqrt(t+1)*2;q={(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s,s/4};}else{int i=0;if(m[1][1]>m[0][0])i=1;if(m[2][2]>m[i][i])i=2;int j=(i+1)%3,k=(i+2)%3;double s=std::sqrt(1+m[i][i]-m[j][j]-m[k][k])*2,v[3];v[i]=s/4;v[j]=(m[j][i]+m[i][j])/s;v[k]=(m[k][i]+m[i][k])/s;q={v[0],v[1],v[2],(m[k][j]-m[j][k])/s};}return q;}};
inline FQuat::FQuat(const FMatrix&m){*this=m.ToQuat();}
struct FRotationMatrix:FMatrix{explicit FRotationMatrix(FRotator r){double cp=std::cos(r.P),sp=std::sin(r.P),cy=std::cos(r.Y),sy=std::sin(r.Y);A={cp*cy,cp*sy,sp};B={-sy,cy,0};C=FVector::CrossProduct(A,B);}static FMatrix MakeFromXZ(FVector x,FVector z){x=x.GetSafeNormal();FVector y=FVector::CrossProduct(z.GetSafeNormal(),x).GetSafeNormal();return{x,y,FVector::CrossProduct(x,y),{}};}static FMatrix MakeFromZY(FVector z,FVector y){z=z.GetSafeNormal();FVector x=FVector::CrossProduct(y.GetSafeNormal(),z).GetSafeNormal();return{x,FVector::CrossProduct(z,x),z,{}};}};
struct FTransform{FVector T,S{1,1,1};FQuat Q;FTransform(){}FTransform(FVector t):T(t){}explicit FTransform(FQuat q):Q(q){}FTransform(FQuat q,FVector t,FVector s=FVector(1.0)):T(t),S(s),Q(q){}FVector GetLocation()const{return T;}FVector GetScale3D()const{return S;}FQuat GetRotation()const{return Q;}void SetLocation(FVector v){T=v;}void SetRotation(FQuat q){Q=q;}void SetScale3D(FVector v){S=v;}FVector TransformPosition(FVector v)const{return Q*FVector(v.X*S.X,v.Y*S.Y,v.Z*S.Z)+T;}FVector InverseTransformPosition(FVector)const{return{};}FVector InverseTransformVector(FVector)const{return{};}};
struct FLinearColor{float R=0,G=0,B=0,A=1;FLinearColor(){}FLinearColor(float r,float g,float b,float a=1):R(r),G(g),B(b),A(a){}bool IsAlmostBlack()const{return R+G+B<.01;}static const FLinearColor White,Black;FLinearColor CopyWithNewOpacity(float)const{return*this;}};
struct FMath{
#define F1(n,f) static float n(float x){return f(x);}static double n(double x){return f(x);}
F1(Exp,std::exp)F1(Sin,std::sin)F1(Cos,std::cos)F1(Sqrt,std::sqrt)F1(Abs,std::abs)
template<class T>static T Square(T a){return a*a;}static float Pow(float a,float b){return std::pow(a,b);}static float Atan2(float a,float b){return std::atan2(a,b);}static double Atan2(double a,double b){return std::atan2(a,b);}static float Fmod(float a,float b){return std::fmod(a,b);}static double Fmod(double a,double b){return std::fmod(a,b);}
template<class T>static T Clamp(T a,T l,T h){return a<l?l:a>h?h:a;}template<class T>static T Max(T a,T b){return a>b?a:b;}template<class T>static T Min(T a,T b){return a<b?a:b;}template<class T,class U>static T Lerp(const T&a,const T&b,const U&t){return a+(b-a)*t;}static float PerlinNoise1D(float x){return std::sin(x*2.1f)*.5f;}static double DegreesToRadians(double x){return x*PI/180;}static float DegreesToRadians(float x){return x*PI/180;}static double RadiansToDegrees(double x){return x*180/PI;}static float RadiansToDegrees(float x){return x*180/PI;}static int Rand(){return rand();}static int RandRange(int a,int b){return a+rand()%(b-a+1);}static float FRandRange(float a,float b){return a+(b-a)*(rand()/(float)RAND_MAX);}static double FRandRange(double a,double b){return a+(b-a)*(rand()/(double)RAND_MAX);}};
struct FRandomStream{unsigned s;FRandomStream(int a):s(a*7919u+13){}float n(){s=s*1664525u+1013904223u;return(s>>8)/16777216.f;}float FRandRange(float a,float b){return a+(b-a)*n();}int RandRange(int a,int b){return a+(int)(n()*(b-a+1));}FVector VRand(){return FVector(n()-.5,n()-.5,n()-.5).GetSafeNormal();}};
struct FMemory{static void Memcpy(void*a,const void*b,size_t n){memcpy(a,b,n);}};
template<class T>struct TArray{std::vector<T>v;void Add(const T&t){v.push_back(t);}int Num()const{return(int)v.size();}T&operator[](int i){return v[i];}const T&operator[](int i)const{return v[i];}void SetNum(int n){v.resize(n);}void Reserve(int){}void Empty(){v.clear();}void RemoveAt(int){}T&Last(){return v.back();}const T&Last()const{return v.back();}bool IsValidIndex(int i)const{return i>=0&&i<Num();}void Pop(){}T*GetData(){return v.data();}auto begin(){return v.begin();}auto end(){return v.end();}auto begin()const{return v.begin();}auto end()const{return v.end();}};
template<class K,class V>struct TPair{K Key;V Value;};
template<class K,class V>struct TMap{std::vector<TPair<K,V>>v;TMap(){}TMap(std::initializer_list<TPair<K,V>>l):v(l){}V*Find(const K&k){for(auto&p:v)if(p.Key==k)return&p.Value;return nullptr;}const V*Find(const K&k)const{for(auto&p:v)if(p.Key==k)return&p.Value;return nullptr;}V&Add(const K&k,const V&x){v.push_back({k,x});return v.back().Value;}V&FindOrAdd(const K&){return v[0].Value;}void Empty(){}auto begin(){return v.begin();}auto end(){return v.end();}auto begin()const{return v.begin();}auto end()const{return v.end();}struct It{TPair<K,V>*p;explicit operator bool()const{return p;}void operator++(){}const K&Key(){return p->Key;}V&Value(){return p->Value;}void RemoveCurrent(){}};It CreateIterator(){return{nullptr};}};
template<class T>struct TSet{std::set<T>v;bool Contains(const T&t)const{return v.count(t);}void Add(const T&t){v.insert(t);}void Remove(const T&t){v.erase(t);}void Empty(){v.clear();}auto begin()const{return v.begin();}auto end()const{return v.end();}};
template<class T>using TFunction=std::function<T>;
template<class T>using TSharedPtr0=std::shared_ptr<T>;
template<class T>struct TSharedRef:std::shared_ptr<T>{TSharedRef(std::shared_ptr<T>p):std::shared_ptr<T>(p){}};
template<class T>struct TSharedPtr:std::shared_ptr<T>{TSharedPtr(){}TSharedPtr(std::shared_ptr<T>p):std::shared_ptr<T>(p){}bool IsValid()const{return!!this->get();}T*Get()const{return this->get();}void Reset(){std::shared_ptr<T>::reset();}TSharedRef<T>ToSharedRef()const{return TSharedRef<T>(*this);}};
template<class T,class...A>TSharedRef<T>MakeShared(A&&...a){return TSharedRef<T>(std::make_shared<T>(std::forward<A>(a)...));}
template<class T>struct TObjectPtr{T*p=nullptr;TObjectPtr(){}TObjectPtr(T*q):p(q){}T*operator->()const{return p;}operator T*()const{return p;}};
template<class T>struct TWeakObjectPtr{T*p=nullptr;TWeakObjectPtr(){}TWeakObjectPtr(T*q):p(q){}T*operator->()const{return p;}T*Get()const{return p;}bool IsValid()const{return p;}};struct TArrayS:TArray<FString>{};
#define ParseIntoArray(W,D) Split(W.v)

struct FName{FName(const TCHAR*){}};
struct UWorld;struct UObject{UWorld*GetWorld()const{return nullptr;}};
struct UTexture2D:UObject{};struct UMaterialInterface:UObject{};struct USoundBase:UObject{};struct UStaticMesh:UObject{std::wstring Name;};
struct UMaterialInstanceDynamic:UMaterialInterface{void SetVectorParameterValue(FName,FLinearColor){}void SetScalarParameterValue(FName,float){}void SetTextureParameterValue(FName,UTexture2D*){}};
namespace EComponentMobility{enum Type{Movable};}namespace ECollisionEnabled{enum Type{NoCollision};}enum class ELightUnits{Candelas};enum EAEM{AEM_Manual};
struct USceneComponent:UObject{USceneComponent*Parent=nullptr;FTransform Rel;bool Vis=true;void SetMobility(EComponentMobility::Type){}void SetupAttachment(USceneComponent*p){Parent=p;}void RegisterComponent(){}void SetRelativeLocation(FVector v){Rel.T=v;}void SetWorldLocation(FVector){}void SetRelativeRotation(FQuat q){Rel.Q=q;}void SetRelativeRotation(FRotator){}void SetRelativeScale3D(FVector v){Rel.S=v;}void SetWorldTransform(FTransform t){Rel=t;}void SetVisibility(bool b){Vis=b;}FVector World(FVector v)const{v=Rel.TransformPosition(v);return Parent?Parent->World(v):v;}};
struct UStaticMeshComponent:USceneComponent{virtual~UStaticMeshComponent(){}UStaticMesh*M=nullptr;void SetStaticMesh(UStaticMesh*m){M=m;}void SetCollisionEnabled(ECollisionEnabled::Type){}void SetCastShadow(bool){}void SetMaterial(int,UMaterialInterface*){}UMaterialInstanceDynamic*CreateDynamicMaterialInstance(int){return new UMaterialInstanceDynamic;}};
struct UInstancedStaticMeshComponent:UStaticMeshComponent{TArray<FTransform>I;void AddInstances(const TArray<FTransform>&a,bool,bool){I=a;}bool BatchUpdateInstancesTransforms(int,const TArray<FTransform>&a,bool,bool,bool){I=a;return 1;}};using UHierarchicalInstancedStaticMeshComponent=UInstancedStaticMeshComponent;
struct ULightComponent:USceneComponent{void SetIntensity(float){}void SetLightColor(FLinearColor){}void SetCastShadows(bool){}float ContactShadowLength;};
struct UPointLightComponent:ULightComponent{void SetIntensityUnits(ELightUnits){}void SetAttenuationRadius(float){}};
struct UDirectionalLightComponent:ULightComponent{void SetAtmosphereSunLight(bool){}float LightSourceAngle,DynamicShadowDistanceMovableLight;int DynamicShadowCascades;};
struct USkyLightComponent:ULightComponent{bool bRealTimeCapture;};struct USkyAtmosphereComponent:USceneComponent{};
struct UExponentialHeightFogComponent:USceneComponent{void SetFogDensity(float){}void SetFogHeightFalloff(float){}void SetStartDistance(float){}void SetFogMaxOpacity(float){}void SetFogInscatteringColor(FLinearColor){}};
struct FPostProcessSettings{bool bOverride_AutoExposureMethod,bOverride_AutoExposureApplyPhysicalCameraExposure,AutoExposureApplyPhysicalCameraExposure,bOverride_AutoExposureBias,bOverride_BloomIntensity,bOverride_VignetteIntensity,bOverride_FilmGrainIntensity,bOverride_ColorContrast,bOverride_ColorSaturation,bOverride_AmbientOcclusionIntensity,bOverride_AmbientOcclusionRadius,bOverride_DepthOfFieldFocalDistance,bOverride_DepthOfFieldFstop;float DepthOfFieldFocalDistance,DepthOfFieldFstop;EAEM AutoExposureMethod;float AutoExposureBias,BloomIntensity,VignetteIntensity,FilmGrainIntensity,AmbientOcclusionIntensity,AmbientOcclusionRadius;FVector4 ColorContrast{1,1,1,1},ColorSaturation{1,1,1,1};};
struct FPP2{};struct UPostProcessComponent:USceneComponent{bool bUnbound;FPostProcessSettings Settings;};
struct UAudioComponent:USceneComponent{void FadeOut(float,float){}};
namespace EEndPlayReason{enum Type{Quit};}
struct AActor:UObject{struct{bool bCanEverTick;}PrimaryActorTick;USceneComponent*RootC=nullptr;bool Hidden=false;std::vector<UStaticMeshComponent*>Parts;virtual void BeginPlay(){}virtual void Tick(float){}virtual void EndPlay(const EEndPlayReason::Type){}template<class T>T*CreateDefaultSubobject(FName){return new T;}void SetRootComponent(USceneComponent*c){RootC=c;}USceneComponent*GetRootComponent()const{return RootC;}void SetActorTransform(FTransform t){RootC->Rel=t;}FTransform GetActorTransform()const{return RootC->Rel;}FVector GetActorLocation()const{return RootC->Rel.T;}void SetActorLocationAndRotation(FVector,FRotator){}void SetActorHiddenInGame(bool h){Hidden=h;}void Destroy(){}};
struct AGameModeBase:AActor{void*DefaultPawnClass;};
struct UWorld{template<class T>T*SpawnActor(){return new T;}float GetTimeSeconds(){return 0;}};
struct UCameraComponent{FPostProcessSettings PostProcessSettings;void SetConstraintAspectRatio(bool){}void SetFieldOfView(float){}};struct ACameraActor:AActor{UCameraComponent*GetCameraComponent(){return nullptr;}};
struct APlayerCameraManager:AActor{FVector GetCameraLocation()const{return{};}FRotator GetCameraRotation()const{return{};}void SetManualCameraFade(float,FLinearColor,bool){}void StopCameraFade(){}};
struct FKey{};namespace EKeys{extern FKey LeftMouseButton,RightMouseButton,Escape,SpaceBar;}enum class EMouseLockMode{DoNotLock};
struct FInputModeGameAndUI{void SetHideCursorDuringCapture(bool){}void SetLockMouseToViewportBehavior(EMouseLockMode){}};
struct APlayerController:AActor{bool bShowMouseCursor;AActor*GetViewTarget(){return nullptr;}void SetViewTarget(AActor*){}void SetInputMode(FInputModeGameAndUI){}bool DeprojectMousePositionToWorld(FVector&,FVector&){return 0;}bool IsInputKeyDown(FKey){return 0;}bool WasInputKeyJustReleased(FKey)const{return 0;}bool WasInputKeyJustPressed(FKey)const{return 0;}};
struct UGameplayStatics{static APlayerController*GetPlayerController(const UObject*,int){return nullptr;}static APlayerCameraManager*GetPlayerCameraManager(const UObject*,int){return nullptr;}static void SetGlobalTimeDilation(const UObject*,float){}static void PlaySound2D(const UObject*,USoundBase*,float,float){}static UAudioComponent*SpawnSound2D(const UObject*,USoundBase*,float){return nullptr;}};
struct SWidget{};struct SCompoundWidget:SWidget{};
struct UGameViewportClient{void AddViewportWidgetContent(TSharedRef<struct SFLHud>,int){}void RemoveViewportWidgetContent(TSharedRef<struct SFLHud>){}};struct UEngine{UGameViewportClient*GameViewport;};extern UEngine*GEngine;
enum EF{ECVF_SetByGameSetting};struct IConsoleVariable{void Set(float,EF){}};struct IConsoleManager{static IConsoleManager&Get();IConsoleVariable*FindConsoleVariable(const TCHAR*){return nullptr;}};
struct FPlatformMisc{static void RequestExit(bool){}};struct FCommandLine{static const TCHAR*Get(){return L"";}};struct FParse{static bool Value(const TCHAR*,const TCHAR*,int&){return 0;}static bool Param(const TCHAR*,const TCHAR*){return 0;}};struct FPaths{static FString ProjectSavedDir(){return{};}static FString ProjectContentDir(){return CONTENT;}};struct FScreenshotRequest{static void RequestScreenshot(FString,bool,bool){}};struct FFileHelper{static bool LoadFileToArray(TArray<uint8>&a,const TCHAR*p){std::wstring w(p);std::ifstream f(std::string(w.begin(),w.end()),std::ios::binary);a.v.assign(std::istreambuf_iterator<char>(f),{});return a.Num()>0;}static bool LoadFileToStringArray(TArray<FString>&a,const TCHAR*p){std::wstring w(p);std::ifstream f(std::string(w.begin(),w.end()));std::string l;while(std::getline(f,l))a.Add(std::wstring(l.begin(),l.end()));return a.Num()>0;}};
template<class T>T*NewObject(AActor*a){T*t=new T;if constexpr(std::is_base_of_v<UStaticMeshComponent,T>)a->Parts.push_back(t);return t;}struct FCString{static float Atof(const TCHAR*c){return wcstod(c,nullptr);}static int Strcmp(const TCHAR*a,const TCHAR*b){return wcscmp(a,b);}};struct FModuleManager{template<class T>static T&LoadModuleChecked(const TCHAR*){static T t;return t;}};struct FAssetData{UObject*GetAsset()const{return nullptr;}};struct IAssetRegistry{void ScanPathsSynchronous(std::initializer_list<FString>){}void GetAssetsByPath(const TCHAR*,TArray<FAssetData>&,bool){}};struct FAssetRegistryModule{IAssetRegistry r;IAssetRegistry&Get(){return r;}};
#define WITH_EDITOR 0
template<class T>T*LoadObject(void*,const TCHAR*p){T*t=new T;if constexpr(std::is_same_v<T,UStaticMesh>){t->Name=p;}return t;}enum{EHTA_Center,EVRTA_TextCenter};struct FColor{FColor(int,int,int){}};struct FText{static FText FromString(FString){return{};}};struct UTextRenderComponent:USceneComponent{void SetText(FText){}void SetTextRenderColor(FColor){}void SetWorldSize(float){}void SetHorizontalAlignment(int){}void SetVerticalAlignment(int){}void SetCastShadow(bool){}};

inline const FVector FVector::ZeroVector(0,0,0),FVector::OneVector(1,1,1),FVector::UpVector(0,0,1),FVector::RightVector(0,1,0),FVector::ForwardVector(1,0,0);inline const FQuat FQuat::Identity;inline const FRotator FRotator::ZeroRotator;inline const FLinearColor FLinearColor::White(1,1,1),FLinearColor::Black(0,0,0);

template<class T>struct TActorIterator{TActorIterator(UWorld*){}explicit operator bool()const{return 0;}void operator++(){}T*operator*()const{return nullptr;}};
