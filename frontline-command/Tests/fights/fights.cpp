// Plays one fight or card scene and prints the camera, models and smoke at the times asked for. See run.sh.
// fights scene:<card> <who it affects, comma separated, * if destroyed, - for nobody> <player's side> <short> <seed> [seconds ...]
// <stopped>: 1 shot down by air defence, 2 hit by it but attacks, 3 only pins the defender
// fights <attacker card> <defender card or HQ_xx> <attacker on left> <stopped> <returns fire> <short> <attacker dies> <defender dies> <seed> [seconds ...]
#include "FLOrder.h"
#include "FLAssets.h"
#include <cstdio>
UEngine*GEngine=nullptr;
struct Grid{float x,y,st;int w,h;std::vector<short>v;float at(double X,double Y)const{double U=std::clamp((X-x)/st,0.,w-1.01),V=std::clamp((y-Y)/st,0.,h-1.01);int i=U,j=V;double a=U-i,b=V-j;auto H=[&](int c,int r){return v[r*w+c]*.1;};return(H(i,j)*(1-a)+H(i+1,j)*a)*(1-b)+(H(i,j+1)*(1-a)+H(i+1,j+1)*a)*b;}};
struct Puffy{FVector p,v;float age,life,s0,s1;int kind;FVector up=FVector(0,0,1);};
struct St:IFLStage{Grid g;std::vector<Puffy>P;std::string log;float now=0;int shot=0;void say(const char*n){char b[80];snprintf(b,80,"%.2f:%s ",now,n);log+=b;}
 float Ground(double X,double Y)const override{return g.at(X,Y);}void Sound(const FString&n,float,float)override{std::string s(n.s.begin(),n.s.end());say(s.c_str());}void Engine(const FString&n,float)override{std::string s(n.s.begin(),n.s.end());say(("engine["+s+"]").c_str());}
 void Muzzle(const FVector&p,const FVector&d,float s)override{if(s>=.6f)P.push_back({p-d*(3*s),{},0,.95f,112*s,112*s,5,d});else P.push_back({p+d*(12*s),d*190*s,0,.08f,26*s,40*s,0});for(int i=0;i<6;i++)P.push_back({p+d*(i*9)*s,d*(40+30*i)*s,0,1.4f,18*s,74*s,1});}
 void Explosion(const FVector&p,float s)override{float H=p.Z-Ground(p.X,p.Y),low=H<95&&H>0?H+3:12*s;P.push_back({p-FVector(0,0,low),{},0,2.9f,225*s,225*s,5});P.push_back({p+FVector(34*s,-6*s,-low),{},-.09f,2.5f,150*s,150*s,5,FVector(.37,-.05,.93)});for(int i=0;i<5;i++){FVector v(std::cos(i*2.4),std::sin(i*2.4),.3+.1*i);P.push_back({p+v*12*s,v*70*s,0,2.2f,36*s,150*s,2});}}
 void Spark(const FVector&p,float s)override{P.push_back({p,{},0,.1f,22*s,40*s,0});P.push_back({p,FVector(0,0,40),0,.7f,10*s,44*s,1});}
 void Tracer(const FVector&a,const FVector&b,float t,float s)override{P.push_back({a,(b-a)*(1/t),0,t,9*s,9*s,3});}
 void Trail(const FVector&p,float s)override{P.push_back({p,{},0,1.1f,9*s,40*s,4});}void Dust(const FVector&p,const FVector&v,float s)override{P.push_back({p,v,0,1.3f,16*s,78*s,1});}
 void Burn(const FVector&p,float s)override{P.push_back({p,FVector(6,2,70)*s,0,.55f,40*s,18*s,0});P.push_back({p+FVector(0,0,22*s),FVector(20,5,82)*s,0,2.4f,34*s,150*s,2});}void Flame(const FVector&p,const FVector&d,float s)override{P.push_back({p,{},0,.045f,40*s,34*s,3});P.push_back({p-d*(8*s),{},0,.055f,19*s,9*s,0});}
 void Wreck(const FVector&p,float s)override{for(int i=0;i<5;i++)P.push_back({p+FVector(i*9-18,8-i*4,20+i*16)*s,FVector(14,4,58+i*16)*s,0,4.5f+i*.5f,60*s,230*s,2});for(int i=0;i<9;i++){FVector v(std::cos(i*2.4),std::sin(i*2.4),1.2);P.push_back({p,v*(170+18*i)*s,0,1.4f,15*s,5*s,0});}}
 void Far(const FVector&p,float s)override{P.push_back({p-FVector(0,0,4*s),{},0,2.6f,150*s,150*s,5});for(int i=0;i<5;i++){FVector v(std::cos(i*2.4),std::sin(i*2.4),1.4);P.push_back({p,v*46*s,0,3.4f,34*s,150*s,i%2?2:1});}}void Results()override{say("RESULTS");}
 void tick(float d){for(auto&q:P){q.age+=d;q.p+=q.v*d;}std::erase_if(P,[](auto&q){return q.age>=q.life;});}};

FFLFighter K(std::string n){FL::FCard c{};for(auto&x:FL::Cards())if(n==x.Id)return FighterFor(x);fprintf(stderr,"no card %s\n",n.c_str());exit(1);}
int main(int c,char**a){ // name attacker|fighter defender left stopped ret quick aDies dDies seed  t0 t1 step
 St st;std::ifstream f(CONTENT_A "/Data/heights.bin",std::ios::binary);f.read((char*)&st.g,20);st.g.v.resize(st.g.w*st.g.h);f.read((char*)st.g.v.data(),st.g.v.size()*2);
 auto side=[&](std::string n,bool d){FFLFight::FSide s;if(n.rfind("HQ_",0)==0){s.bHQ=true;s.K={TEXT(""),TEXT("mg_50cal"),TEXT(""),EFLMove::Foot,1,0.f,.3f};s.Nation=FString(std::wstring(n.begin()+3,n.end()));}else{s.K=K(n);for(auto&x:FL::Cards())if(n==x.Id)s.Nation=NationCode(x.Nation);}s.bDies=d;s.Damage=3;return s;};
 std::string A=a[1],B=a[2];FVector H(0,920,1040),L(0,45,0);std::unique_ptr<FFLFilm>Film;int from;auto name=[](FString&m,const std::string&n){if(n.rfind("HQ_",0)==0)m=FString(std::wstring(n.begin(),n.end()));};
 if(A.rfind("scene:",0)==0){int card=-1,i=0;for(auto&x:FL::Cards()){if(A.substr(6)==x.Id)card=i;i++;}if(card<0){fprintf(stderr,"no card %s\n",a[1]);return 1;}TArray<FFLFight::FSide>C;std::stringstream q(B);std::string n;while(std::getline(q,n,','))if(n!="-"){bool d=n.back()=='*';if(d)n.pop_back();auto x=side(n,d);x.Model=x.K.Model;name(x.Model,n);C.Add(x);}
  auto*F=new FFLOrder;F->Begin(&st,SceneFor(FL::Cards()[card]),C,NationCode(FL::Cards()[card].Nation),FL::Cards()[card].Nation==FL::ENation::RU?TEXT("us"):TEXT("ru"),atoi(a[3]),atoi(a[4]),FVector(-121,0,18),H,L,61.9f,atoi(a[5]));Film.reset(F);from=6;}
 else{int o[7];for(int i=0;i<7;i++)o[i]=atoi(a[3+i]);auto sa=side(A,o[4]),sb=side(B,o[5]);sa.Model=sa.K.Model;sb.Model=sb.K.Model;name(sb.Model,B);auto*F=new FFLFight;F->Begin(&st,sa,sb,o[0],o[1]==1||o[1]==2,o[1]==1,o[2],o[1]==3,o[3],FVector(-121,0,18),FVector(0,-245,18),H,L,61.9f,o[6]);Film.reset(F);from=10;}
 FFLFilm&F=*Film;int n=F.Models.Num();std::vector<AFLRig>R(n);for(int i=0;i<n;i++)R[i].Setup(F.Models[i]);
 std::vector<float>W;for(int i=from;i<c;i++)W.push_back(atof(a[i]));size_t w=0;int last=-1;printf("[");bool first=true;float t=0;
 while(t<30){float d=1/60.f*F.Slow;st.now=t;bool done=F.Step(d);st.tick(d);t+=d;int id=F.Shot;if(id!=last){last=id;char b[60];snprintf(b,60,"\n%.2f SHOT %d: ",t,F.Shot);st.log+=b;}
  if(!std::isfinite(F.Cam.X+F.Look.Z)||![&]{for(int i=0;i<n;i++){auto&p=F.PoseOf(i);if(!std::isfinite(p.Pos.X+p.Pos.Y+p.Pos.Z+p.Rot.X+p.Rot.W+p.Char))return false;}return true;}()){fprintf(stderr,"NOT FINITE at %f\n",t);return 1;}
  if(!done&&!F.bTable){double g=st.Ground(F.Cam.X,F.Cam.Y);if(F.Cam.Z<g+8)fprintf(stderr,"camera low %f\n",t);}
  if(w<W.size()&&t>=W[w]){w++;printf("%s{\"t\":%.2f,\"shot\":\"%d\",\"cam\":[%f,%f,%f],\"look\":[%f,%f,%f],\"fov\":%f,\"fade\":%f,\"parts\":[",first?"":",",t,F.Shot,F.Cam.X,F.Cam.Y,F.Cam.Z,F.Look.X,F.Look.Y,F.Look.Z,F.Fov,F.Fade);first=false;bool g=true;
   for(int i=0;i<n;i++){R[i].Pose(F.PoseOf(i));if(R[i].Hidden)continue;for(auto*p:R[i].Parts){if(!p->Vis)continue;auto*m=dynamic_cast<UInstancedStaticMeshComponent*>(p);std::vector<FTransform>I;if(m)I=m->I.v;else I.push_back(FTransform());std::string n(p->M->Name.begin(),p->M->Name.end());n=n.substr(n.rfind('.')+1);
     for(auto&x:I){printf("%s[\"%s\",%f",g?"":",",n.c_str(),F.PoseOf(i).Char);g=false;FVector Z=p->World(x.TransformPosition({}));printf(",%f,%f,%f",Z.X,Z.Y,Z.Z);for(FVector e:{FVector(1,0,0),FVector(0,1,0),FVector(0,0,1)}){FVector q=p->World(x.TransformPosition(e))-Z;printf(",%f,%f,%f",q.X,q.Y,q.Z);}printf("]");}}}
   for(auto&r:F.Rounds){FQuat q=FRotationMatrix::MakeFromXZ(r.Dir,FVector(0,.1,1)).ToQuat();printf("%s[\"SM_%s\",0,%f,%f,%f",g?"":",",std::string(r.Model.s.begin(),r.Model.s.end()).c_str(),r.Pos.X,r.Pos.Y,r.Pos.Z);g=false;for(FVector e:{FVector(1,0,0),FVector(0,1,0),FVector(0,0,1)}){FVector v=q*e*r.Scale;printf(",%f,%f,%f",v.X,v.Y,v.Z);}printf("]");}
   printf("],\"puffs\":[");g=true;for(auto&q:st.P){float k=q.age/q.life;if(k<0)continue;printf("%s[%d,%f,%f,%f,%f,%f,%f,%f,%f]",g?"":",",q.kind,q.p.X,q.p.Y,q.p.Z,q.s0+(q.s1-q.s0)*std::sqrt(k),k,q.up.X,q.up.Y,q.up.Z);g=false;}printf("]}");}
  if(done)break;}
 printf("]\n");fprintf(stderr,"%s vs %s: %.2f s%s\n",A.c_str(),B.c_str(),t,st.log.c_str());}
