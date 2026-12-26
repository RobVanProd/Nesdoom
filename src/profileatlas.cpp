// Precompute geometry-conditioned angular column profiles at cell-centered
// render origins. These are individual wall/ledge/depth impostors, NOT frames.
// Dynamic gates choose the first closed door override live.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
#include <set>
#include "uvsource.hpp"
using namespace std;
struct P {int key,mat,depth,stepTop,stepBot,door,upperTop,upperBot,floorPair,riserMask,correctedPair,rawTop,rawBot,legacyMat;};
int main(int argc,char**argv){
 if(argc<5)return 1;ifstream f(argv[1],ios::binary);vector<uint8_t> g((istreambuf_iterator<char>(f)),{});int S=160,H=g.size()/S;ifstream ft(argv[2]),ct(argv[3]);array<int,64>floorH{},ceilH{};for(auto &v:floorH)ft>>v;for(auto &v:ceilH)ct>>v;
 string p=argv[4];SourceUV uv(p);ifstream surfFile(p+"/surface.bin",ios::binary);vector<uint8_t> surface((istreambuf_iterator<char>(surfFile)),{});if(surface.size()!=g.size())return 2;
 array<int,256>sl,err,ax,ay;
 for(int a=0;a<256;a++){double r=a*2*3.141592653589793/256,ss=abs(sin(r))/(abs(cos(r))+abs(sin(r))),v=4.5/8;sl[a]=min(255,int(round(256*ss)));err[a]=(int(255*ss*((cos(r)>=0)?1-v:v))+int(255*(1-ss)*((sin(r)>=0)?v:1-v)))&255;ax[a]=round(16*abs(cos(r)));ay[a]=round(16*abs(sin(r)));}
 vector<int> reach(g.size());vector<int> q{50*S+58};reach[q[0]]=1;
 auto floor=[&](int v){return v<128?floorH[v]:v>=192?(v==192?17:14):999;};
 auto walk=[&](int v){return v<128||v>=192;};
 for(size_t i=0;i<q.size();i++)for(int u:{-1,1,-S,S}){int j=q[i]+u;if(j<0||j>=(int)g.size()||reach[j]||!walk(g[j]))continue;if(floor(g[j])-floor(g[q[i]])>3)continue;reach[j]=1;q.push_back(j);}
 map<vector<int>,int> profids;vector<vector<int>> profs;
 map<vector<int>,int> stateids;vector<vector<int>> states;
 vector<uint8_t> rle;vector<int> ptr(g.size(),-1);
 long long dirs=0,runs=0,withdoors=0,withledge=0,distinctWall=0;int maxRuns=0;
 auto clampRow=[](int v){return min(18,max(0,v));};
 auto roundEven=[](double v){return (int)nearbyint(v);};
 auto project=[&](int delta,int scale){return clampRow(1+roundEven(8.0+delta*scale/4.0));};
 auto scale=[&](int d,int axis,int a){
  // normalDist is in eighths of a fine grid cell. Clamp, don't wrap far distances.
  int w=min(255,max(1,d*8-4));
  return min(31,max(0,roundEven(12.0*(axis?ay[a]:ax[a])/w)));
 };
 auto getId=[&](P v){
  vector<int> k{v.key,v.mat,v.depth,v.stepTop,v.stepBot,v.door,v.upperTop,v.upperBot,v.floorPair,v.riserMask,v.correctedPair,v.rawTop,v.rawBot,v.legacyMat};
  auto it=profids.find(k);if(it!=profids.end())return it->second;
  int id=profs.size();profids[k]=id;profs.push_back(k);return id;
 };
 for(size_t pos=0;pos<g.size();pos++){
  if(!reach[pos])continue;int x=pos%S,y=pos/S,z=g[pos],base=floor(z),eye=base+5;
  int cameraCeil=z<128?ceilH[z]:26;
  ptr[pos]=rle.size();vector<pair<int,int>> rr;int prevState=-1;
  for(int a=0;a<256;a++){
   dirs++;int xx=x,yy=y,e=err[a],dx=(a<64||a>=192)?1:-1,dy=a<128?1:-1;
   array<int,18> planeCat;planeCat.fill(-1);
   int stepTop=18,stepBot=18, upperTop=18,upperBot=18;int riserMask=0;int clipTop=0,clipBot=18;int doormask=0;vector<int> state;bool found=false;
   auto pair=[&](int bot,int lowerMask){
     // Only rows still available to visible floor can vote; don't
     // substitute the camera's gray floor for hidden/unassigned samples.
     int far=-1,near=-1;
     for(int r=max(9,bot);r<14;r++)if(!(lowerMask&(1<<r))&&!(upperTop<=r&&r<upperBot)&&planeCat[r]>=0){far=planeCat[r];break;}
     array<int,3> count{};
     for(int r=max(14,bot);r<17;r++)if(!(lowerMask&(1<<r))&&planeCat[r]>=0)count[planeCat[r]]++;
     if(count[0]+count[1]+count[2])near=int(max_element(count.begin(),count.end())-count.begin());
     if(far<0)far=near<0?surface[pos]:near;
     if(near<0)near=far;
     return far*3+near;
   };
   auto makeProfile=[&](int axis,int mat,int before,int door){
    int d=axis?abs(yy-y):abs(xx-x),sc=scale(d,axis,a);
    int fl=before<128?floorH[before]:base,ce=before<128?ceilH[before]:cameraCeil;
    int top=min(17,project(eye-ce,sc)),bot=max(1,project(eye-fl,sc));
    int rawTop=1+roundEven(8.0+(eye-ce)*sc/4.0),rawBot=1+roundEven(8.0+(eye-fl)*sc/4.0);
    if(rawBot-rawTop<18||d>8){rawTop=rawBot=0;}
    if(argc>5&&atoi(argv[5])!=0){
     top=max(top,clipTop);bot=min(bot,clipBot);
     if(top>=bot){top=9;bot=9;}
    }
    int key=sc==0?((9<<5)|8):((top<<5)|(bot-1));
    int lt=stepTop,lb=stepBot,mask=0;
    if(argc>5&&atoi(argv[5])==4&&riserMask){lt=__builtin_ctz((unsigned)riserMask);lb=32-__builtin_clz((unsigned)riserMask);}
    if(argc>5&&atoi(argv[5])>=5)mask=riserMask;
    int cover=(1<<lb)-(1<<lt);
    return getId({key,mat*4+uv.phase4(x,y,xx,yy,axis,a,mat,S),min(96,2*max(abs(xx-x),abs(yy-y))),lt,lb,door,upperTop,upperBot,pair(bot,cover),mask,pair(bot,mask?mask:cover),rawTop,rawBot,mat*2+((xx^yy)&1)});
   };
   for(int k=1;k<=38;k++){
    int axis=e+sl[a]>=256;e=(e+sl[a])&255;int bp=yy*S+xx,before=g[bp];
    if(axis)yy+=dy;else xx+=dx;
    if(xx<0||xx>=S||yy<0||yy>=H)break;int v=g[yy*S+xx];
    int ds=scale(axis?abs(yy-y):abs(xx-x),axis,a);
    int beforeFloor=before<128?floorH[before]:floor(before);
    int floorRow=project(eye-beforeFloor,ds);
    for(int r=floorRow;r<18;r++)if(planeCat[r]<0)planeCat[r]=surface[bp];
    if(v>=192){int d=v-192;if(!(doormask&(1<<d))){doormask|=1<<d;state.push_back(d);state.push_back(makeProfile(axis,3,before,d));}continue;}
    if(v>=128){state.insert(state.begin(),makeProfile(axis,v&3,before,255));found=true;break;}
    // Clip distant surfaces through the actual open height of each
    // traversed portal, including ceilings. Do not clip across an
    // unchanged sector height. Quantize overlays only if requested.
    if(before<128&&v<128&&v!=before){
     int sc=scale(axis?abs(yy-y):abs(xx-x),axis,a);
     int ot=project(eye-ceilH[before],sc), ob=project(eye-floorH[before],sc);
     int nt=project(eye-ceilH[v],sc), nb=project(eye-floorH[v],sc);
     if(floorH[v]>floorH[before]){
       int l=max(clipTop,nb),h=min(clipBot,ob);
       if(h>l)riserMask|=(1<<h)-(1<<l);
     }
     if(ceilH[v]<ceilH[before]&&upperTop==18&&nt>ot&&argc>5&&atoi(argv[5])>=2){
       upperTop=max(clipTop,ot);upperBot=min(clipBot,nt);
       if(atoi(argv[5])>=3){upperTop=max(0,1+((max(1,upperTop)-1)/2)*2);upperBot=min(18,1+((max(1,upperBot)-1+1)/2)*2);}
       if(upperTop>=upperBot)upperTop=upperBot=18;
     }
     clipTop=max(clipTop,max(ot,nt));clipBot=min(clipBot,min(ob,nb));
    }
    if(stepTop==18&&floorH[v]-base>3){
      int sc=scale(axis?abs(yy-y):abs(xx-x),axis,a);stepTop=project(eye-floorH[v],sc);stepBot=project(eye-base,sc);
      if(stepTop>=stepBot)stepTop=stepBot=18;
    }
   }
   if(!found){
    int l=stepTop,b=stepBot,m=0;
    if(argc>5&&atoi(argv[5])==4&&riserMask){l=__builtin_ctz((unsigned)riserMask);b=32-__builtin_clz((unsigned)riserMask);}
    if(argc>5&&atoi(argv[5])>=5)m=riserMask;
    state.insert(state.begin(),getId({(9<<5)|8,0,96,l,b,255,upperTop,upperBot,pair(9,(1<<b)-(1<<l)),m,pair(9,m?m:((1<<b)-(1<<l))),0,0,0}));
   }
   if(state.size()>1)withdoors++;
   if(stepTop<stepBot)withledge++;
   int id;
   auto it=stateids.find(state);if(it==stateids.end()){id=states.size();states.push_back(state);stateids[state]=id;}else id=it->second;
   if(id!=prevState){rr.push_back({a,id});prevState=id;}
  }
  runs+=rr.size();maxRuns=max(maxRuns,(int)rr.size());
  for(size_t j=0;j<rr.size();j++){int id=rr[j].second,end=j+1<rr.size()?rr[j+1].first-1:255;rle.push_back(end);rle.push_back(id&255);rle.push_back((id>>8)&255);rle.push_back((id>>16)&255);}
 }
 cout<<"{\"cells\":"<<q.size()<<",\"directions\":"<<dirs<<",\"profiles\":"<<profs.size()<<",\"states\":"<<states.size()<<",\"runs\":"<<runs<<",\"rle_bytes\":"<<rle.size()<<",\"door_fraction\":"<<double(withdoors)/dirs<<",\"ledge_fraction\":"<<double(withledge)/dirs<<",\"max_runs_per_cell\":"<<maxRuns<<"}\n";
 ofstream af(p+"/profile-rle.bin",ios::binary);af.write((char*)rle.data(),rle.size());
 ofstream pf(p+"/profile-ptr.txt");for(int v:ptr)pf<<v<<"\n";
 ofstream ff(p+"/profiles.txt");for(auto&v:profs){for(int k:v)ff<<k<<" ";ff<<"\n";}
 ofstream sf(p+"/states.txt");for(auto&v:states){for(int k:v)sf<<k<<" ";sf<<"\n";}
}
