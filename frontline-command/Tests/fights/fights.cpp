// Plays one fight or card scene and prints the camera, models and smoke at the times asked for. See run.sh.
// fights scene:<card> <who it affects, comma separated, * if destroyed, - for nobody> <player's side> <short> <seed> [seconds ...]
// <stopped>: 1 shot down by air defence, 2 hit by it but attacks, 3 only pins the defender
// fights <attacker card> <defender card or HQ_xx> <attacker on left> <stopped> <returns fire> <short> <attacker dies> <defender dies> <seed> [seconds ...]
#include "FLOrder.h"
#include "FLAssets.h"
#include "FLFx.h"
#include <cstdio>
UEngine*GEngine=nullptr;
#define SUN 8.2,-3.4,-4.4   // as AFLScene::SetFightLight
struct Grid{float x,y,st;int w,h;std::vector<short>v;float at(double X,double Y)const{double U=std::clamp((X-x)/st,0.,w-1.01),V=std::clamp((y-Y)/st,0.,h-1.01);int i=U,j=V;double a=U-i,b=V-j;auto H=[&](int c,int r){return v[r*w+c]*.1;};return(H(i,j)*(1-a)+H(i+1,j)*a)*(1-b)+(H(i,j+1)*(1-a)+H(i+1,j+1)*a)*b;}};
struct St:IFLStage{Grid g;AFLFx Fx;APlayerCameraManager Eye;std::string log;float now=0;void say(const char*n){char b[80];snprintf(b,80,"%.2f:%s ",now,n);log+=b;}
 // the game's own smoke and fire, with a camera that follows the film
 void open(){UGameplayStatics::Eye=&Eye;Eye.At=FVector(0,900,1000);Fx.BeginPlay();Fx.SetSun(FVector(SUN),FLinearColor(3.3f,2.85f,2.35f),FLinearColor(.55f,.62f,.72f));}void tick(float d,const FFLFilm&F){Eye.At=F.Cam;Eye.Way=(F.Look-F.Cam).Rotation();Fx.Tick(d);}
 float Ground(double X,double Y)const override{return g.at(X,Y);}void Sound(const FString&n,float,float)override{std::string s(n.s.begin(),n.s.end());say(s.c_str());}void Engine(const FString&n,float)override{std::string s(n.s.begin(),n.s.end());say(("engine["+s+"]").c_str());}
 void Muzzle(const FVector&p,const FVector&d,float s)override{Fx.Muzzle(p,d,s);}void Explosion(const FVector&p,float s)override{float H=p.Z-Ground(p.X,p.Y);Fx.Explosion(p,s,H<95?FMath::Max(H,0.f):0);}void Spark(const FVector&p,float s)override{Fx.Spark(p,s);}void Tracer(const FVector&a,const FVector&b,float t,float s)override{Fx.Tracer(a,b,t,s);}
 void Trail(const FVector&p,float s)override{Fx.Trail(p,s);}void Dust(const FVector&p,const FVector&v,float s)override{Fx.Dust(p,v,s);}void Burn(const FVector&p,float s)override{Fx.Burn(p,s);}void Jet(const FVector&p,const FVector&d,float s)override{Fx.Jet(p,d,s);}void Flame(const FVector&p,const FVector&d,float s)override{Fx.Flame(p,d,s);}
 void Wreck(const FVector&p,float s)override{Fx.Wreck(p,s);}void Far(const FVector&p,float s)override{Fx.Far(p,s);}void Results()override{say("RESULTS");}};
void put(bool&g,const char*start,const FTransform&T){printf("%s%s,%f,%f,%f",g?"":",",start,T.T.X,T.T.Y,T.T.Z);g=false;for(FVector e:{FVector(1,0,0),FVector(0,1,0),FVector(0,0,1)}){FVector v=T.TransformPosition(e)-T.T;printf(",%f,%f,%f",v.X,v.Y,v.Z);}}
std::string leaf(const std::wstring&w){std::string n(w.begin(),w.end());return n.substr(n.rfind('.')+1);}
FFLFighter K(std::string n){FL::FCard c{};for(auto&x:FL::Cards())if(n==x.Id)return FighterFor(x);fprintf(stderr,"no card %s\n",n.c_str());exit(1);}
int main(int c,char**a){ // name attacker|fighter defender left stopped ret quick aDies dDies seed  t0 t1 step
 St st;std::ifstream f(CONTENT_A "/Data/heights.bin",std::ios::binary);f.read((char*)&st.g,20);st.g.v.resize(st.g.w*st.g.h);f.read((char*)st.g.v.data(),st.g.v.size()*2);
 auto side=[&](std::string n,bool d){FFLFight::FSide s;if(n.rfind("HQ_",0)==0){s.bHQ=true;s.K={TEXT(""),TEXT("mg_50cal"),TEXT(""),EFLMove::Foot,1,0.f,.3f};s.Nation=FString(std::wstring(n.begin()+3,n.end()));}else{s.K=K(n);for(auto&x:FL::Cards())if(n==x.Id)s.Nation=NationCode(x.Nation);}s.bDies=d;s.Damage=3;return s;};
 std::string A=a[1],B=a[2];FVector H(0,920,1040),L(0,45,0);std::unique_ptr<FFLFilm>Film;int from;auto name=[](FString&m,const std::string&n){if(n.rfind("HQ_",0)==0)m=FString(std::wstring(n.begin(),n.end()));};
 if(A.rfind("scene:",0)==0){int card=-1,i=0;for(auto&x:FL::Cards()){if(A.substr(6)==x.Id)card=i;i++;}if(card<0){fprintf(stderr,"no card %s\n",a[1]);return 1;}TArray<FFLFight::FSide>C;std::stringstream q(B);std::string n;while(std::getline(q,n,','))if(n!="-"){bool d=n.back()=='*';if(d)n.pop_back();auto x=side(n,d);x.Model=x.K.Model;name(x.Model,n);C.Add(x);}
  auto*F=new FFLOrder;F->Begin(&st,SceneFor(FL::Cards()[card]),C,NationCode(FL::Cards()[card].Nation),FL::Cards()[card].Nation==FL::ENation::RU?TEXT("us"):TEXT("ru"),atoi(a[3]),atoi(a[4]),FVector(-121,0,18),H,L,61.9f,atoi(a[5]));Film.reset(F);from=6;}
 else{int o[7];for(int i=0;i<7;i++)o[i]=atoi(a[3+i]);auto sa=side(A,o[4]),sb=side(B,o[5]);sa.Model=sa.K.Model;sb.Model=sb.K.Model;name(sb.Model,B);auto*F=new FFLFight;F->Begin(&st,sa,sb,o[0],o[1]==1||o[1]==2,o[1]==1,o[2],o[1]==3,o[3],FVector(-121,0,18),FVector(0,-245,18),H,L,61.9f,o[6]);Film.reset(F);from=10;}
 FFLFilm&F=*Film;int n=F.Models.Num();std::vector<AFLRig>R(n);for(int i=0;i<n;i++)R[i].Setup(F.Models[i]);
 std::vector<float>W;for(int i=from;i<c;i++)W.push_back(atof(a[i]));size_t w=0;bool w0=0,table=1;int last=-1;printf("[");bool first=true;float t=0;
 while(t<30){float d=1/60.f*F.Slow;st.now=t;if(!w0){w0=1;st.open();}bool done=F.Step(d);if(F.bTable!=table){table=F.bTable;if(!table)st.Fx.Clear();}st.tick(d,F);t+=d;int id=F.Shot;if(id!=last){last=id;char b[60];snprintf(b,60,"\n%.2f SHOT %d: ",t,F.Shot);st.log+=b;}
  if(!std::isfinite(F.Cam.X+F.Look.Z)||![&]{for(int i=0;i<n;i++){auto&p=F.PoseOf(i);if(!std::isfinite(p.Pos.X+p.Pos.Y+p.Pos.Z+p.Rot.X+p.Rot.W+p.Char))return false;}return true;}()){fprintf(stderr,"NOT FINITE at %f\n",t);return 1;}
  if(!done&&!F.bTable){double g=st.Ground(F.Cam.X,F.Cam.Y);if(F.Cam.Z<g+8)fprintf(stderr,"camera low %f\n",t);}
  if(w<W.size()&&t>=W[w]){w++;printf("%s{\"t\":%.2f,\"shot\":\"%d\",\"cam\":[%f,%f,%f],\"look\":[%f,%f,%f],\"fov\":%f,\"fade\":%f,\"parts\":[",first?"":",",t,F.Shot,F.Cam.X,F.Cam.Y,F.Cam.Z,F.Look.X,F.Look.Y,F.Look.Z,F.Fov,F.Fade);first=false;bool g=true;
   for(int i=0;i<n;i++){R[i].Pose(F.PoseOf(i));if(R[i].Hidden)continue;for(auto*p:R[i].Parts){if(!p->Vis)continue;auto*m=dynamic_cast<UInstancedStaticMeshComponent*>(p);std::vector<FTransform>I;if(m)I=m->I.v;else I.push_back(FTransform());std::string n(p->M->Name.begin(),p->M->Name.end());n=n.substr(n.rfind('.')+1);
     for(auto&x:I){printf("%s[\"%s\",%f",g?"":",",n.c_str(),F.PoseOf(i).Char);g=false;FVector Z=p->World(x.TransformPosition({}));printf(",%f,%f,%f",Z.X,Z.Y,Z.Z);for(FVector e:{FVector(1,0,0),FVector(0,1,0),FVector(0,0,1)}){FVector q=p->World(x.TransformPosition(e))-Z;printf(",%f,%f,%f",q.X,q.Y,q.Z);}printf("]");}}}
   for(auto&r:F.Rounds){FQuat q=r.bTurn?r.Turn:FRotationMatrix::MakeFromXZ(r.Dir,FVector(0,.1,1)).ToQuat();printf("%s[\"SM_%s\",%f,%f,%f,%f",g?"":",",std::string(r.Model.s.begin(),r.Model.s.end()).c_str(),r.Char,r.Pos.X,r.Pos.Y,r.Pos.Z);g=false;for(FVector e:{FVector(1,0,0),FVector(0,1,0),FVector(0,0,1)}){FVector v=q*e*r.Scale;printf(",%f,%f,%f",v.X,v.Y,v.Z);}printf("]");}
   std::vector<UStaticMeshComponent*>Q;for(auto*p:st.Fx.Parts){if(!p->Vis)continue;if(p->Mid){Q.push_back(p);continue;}put(g,("[\""+leaf(p->M->Name)+"\",0").c_str(),p->Rel);printf("]");}
   printf("],\"films\":[");g=true;auto four=[](const FLinearColor*c){printf(",%f,%f,%f,%f",c->R,c->G,c->B,c->A);};
   for(auto*p:Q)if(auto*x=p->Mid->T.Get(L"SideA")){put(g,("[\""+leaf((*x)->Name)+"\"").c_str(),p->Rel);for(auto*k:{L"Cells",L"SunFrom",L"SkyFrom",L"Smoke"})four(p->Mid->V.Get(k));for(auto*k:{L"Mix",L"Fire",L"Fade"})printf(",%f",*p->Mid->F.Get(k));printf("]");}
   printf("],\"sprites\":[");g=true;for(auto*p:Q)if(auto*x=p->Mid->T.Get(L"Sprite")){put(g,("[\""+leaf((*x)->Name)+"\"").c_str(),p->Rel);auto*c=p->Mid->V.Get(L"Color");if(c)four(c);else printf(",0,0,0,0");printf("]");}printf("]}");}
  if(done)break;}
 printf("]\n");fprintf(stderr,"%s vs %s: %.2f s%s\n",A.c_str(),B.c_str(),t,st.log.c_str());}
