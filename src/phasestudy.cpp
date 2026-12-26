// Certify safe near-wall corrections for arbitrary quantized 8-bit DDA phase.
// Only direct static wall hits with same plane, material and previous sector,
// and no gate/ledge, for EVERY possible phase. Actual camera normal fraction
// then selects one exact projected tile span; ambiguous angles stay snapped.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
#include "uvsource.hpp"
using namespace std;
struct Hit{int valid=0,dir=0,d=0,mat=0,sector=0,hx=0,hy=0;};
int main(int argc,char**argv){
 if(argc<5)return 1;ifstream f(argv[1],ios::binary);vector<uint8_t> g((istreambuf_iterator<char>(f)),{});int S=160,H=g.size()/S;array<int,64> floorH{},ceilH{};ifstream ff(argv[2]),cc(argv[3]);for(auto &a:floorH)ff>>a;for(auto &a:ceilH)cc>>a;
 string p=argv[4];SourceUV uv(p);ifstream pf(p+"/profile-ptr.txt");vector<int>ptr;int off;while(pf>>off)ptr.push_back(off);
 array<int,256>sl,err,ax,ay;
 for(int a=0;a<256;a++){double r=a*2*3.141592653589793/256,ss=abs(sin(r))/(abs(cos(r))+abs(sin(r))),v=4.5/8;sl[a]=min(255,int(round(256*ss)));err[a]=(int(255*ss*((cos(r)>=0)?1-v:v))+int(255*(1-ss)*((sin(r)>=0)?v:1-v)))&255;ax[a]=round(16*abs(cos(r)));ay[a]=round(16*abs(sin(r)));}
 auto cast=[&](int x,int y,int a,int e,int base)->Hit{
  int ox=x,oy=y,dx=(a<64||a>=192)?1:-1,dy=a<128?1:-1;
  for(int k=1;k<=38;k++){int axis=e+sl[a]>=256;e=(e+sl[a])&255;int before=g[y*S+x];if(axis)y+=dy;else x+=dx;if(x<0||x>=S||y<0||y>=H)return {};
   int v=g[y*S+x];if(v>=192)return {};
   if(v>=128){if(before>=128)return {};return {1,axis?(dy>0?2:3):(dx>0?0:1),axis?abs(y-oy):abs(x-ox),v&3,before,x,y};}
   if(floorH[v]-base>3)return {};
  }return {};
 };
 auto proj=[](int delta,int sc){return max(0,min(18,1+(int)nearbyint(8+delta*sc/4.0)));};
 map<vector<int>,int> patchids;vector<vector<int>> patches;vector<uint16_t> data;int maxD=argc>5?atoi(argv[5]):8;
 long long all=0,good=0,nontrivial=0,dirs=0;
 for(size_t i=0;i<ptr.size();i++){
  if(ptr[i]<0)continue;int x=i%S,y=i/S,z=g[i];if(z>=128){for(int a=0;a<256;a++)data.push_back(0);all+=256;continue;}
  int base=floorH[z],eye=base+5;
  for(int a=0;a<256;a++){
   all++;Hit h=cast(x,y,a,err[a],base);if(!h.valid||h.d>maxD){data.push_back(0);continue;}
   bool ok=true;
   // Strong all-phase certificate. Geometry/view-direction ambiguity stays uncorrected.
   for(int e=0;e<256;e++){Hit q=cast(x,y,a,e,base);if(!q.valid||q.dir!=h.dir||q.d!=h.d||q.mat!=h.mat||q.sector!=h.sector){ok=false;break;}}
   if(!ok){data.push_back(0);continue;}good++;
   vector<int> zt;zt.push_back(h.dir>=2?1:0);int mat=h.mat*4+(uv.phase4(x,y,h.hx,h.hy,h.dir>=2,a,h.mat,S)&2);
   int eyeFloor=eye-floorH[h.sector],eyeCeil=eye-ceilH[h.sector];
   int key0=-1;bool changed=false;
   for(int frac=0;frac<8;frac++){
    int w=(h.dir&1)?((h.d-1)*8+frac):(h.d*8-frac);int sc=min(31,max(0,(int)nearbyint(12.0*(h.dir>=2?ay[a]:ax[a])/max(1,w))));
    int top=min(17,proj(eyeCeil,sc)),bot=max(1,proj(eyeFloor,sc));int key=sc==0?((9<<5)|8):((top<<5)|(bot-1));zt.push_back(key);zt.push_back(mat);
    if(key0<0)key0=key;else if(key!=key0)changed=true;
   }
   if(!changed){data.push_back(0);continue;}nontrivial++;
   auto it=patchids.find(zt);int id;if(it==patchids.end()){id=patches.size()+1;patchids[zt]=id;patches.push_back(zt);}else id=it->second;
   data.push_back(id);
  }
 }
 cout<<"{\"directions\":"<<all<<",\"safe_near\":"<<good<<",\"nontrivial\":"<<nontrivial<<",\"nontrivial_fraction\":"<<double(nontrivial)/all<<",\"unique_patches\":"<<patches.size()<<",\"max_cell_distance\":"<<maxD<<"}\n";
 ofstream od(p+"/patchmap.bin",ios::binary);od.write((char*)data.data(),data.size()*2);
 ofstream of(p+"/patches.txt");for(auto &v:patches){for(int q:v)of<<q<<" ";of<<"\n";}
}
