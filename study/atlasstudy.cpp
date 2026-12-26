// Study spatial/angular compression and first-hit certainty. No prerecorded frames.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cmath>
#include <fstream>
#include <iostream>
#include <vector>
#include <unordered_map>
#include <set>
using namespace std;
struct Hit{int k=38,x=0,y=0,axis=0,wall=128,sector=-1,gate=-1,ledge=-1;};
int main(int argc,char**argv){
 if(argc<2)return 1;ifstream f(argv[1],ios::binary);vector<uint8_t> g((istreambuf_iterator<char>(f)),{});int S=160,H=g.size()/S;
 array<int,256>sl;for(int a=0;a<256;a++){double r=a*2*3.141592653589793/256;sl[a]=min(255,int(round(256*abs(sin(r))/(abs(sin(r))+abs(cos(r))))));}
 long long cells=0,certSum=0,cert4=0,cert8=0,certRuns=0,faceRuns=0,exactStep=0,samePlane=0,all=0,nearDoor=0,phaseBuckets=0,kindRuns=0,walk=0;
 auto cast=[&](int x,int y,int a,int e)->Hit{
  int dx=(a<64||a>=192)?1:-1,dy=(a<128)?1:-1;int start=g[y*S+x];Hit h;h.sector=start&63;
  for(int k=1;k<=38;k++){int axis=(e+sl[a]>=256);e=(e+sl[a])&255;int q=g[y*S+x];if(axis)y+=dy;else x+=dx;
   if(x<0||x>=S||y<0||y>=H)return h;int v=g[y*S+x];
   if(v>=192){if(h.gate<0)h.gate=v-192;continue;}
   if(v>=128){h.k=k;h.x=x;h.y=y;h.axis=axis;h.wall=v;h.sector=q<128?q:-1;return h;}
   if(v!=start&&h.ledge<0)h.ledge=v;
  }return h;
 };
 for(int y=1;y<H-1;y++)for(int x=1;x<S-1;x++){
  int z=g[y*S+x];if(z>=128&&z<192)continue;cells++;
  int lastcert=-1,lastKind=-1;array<int,6> lastface{-1,-1,-1,-1,-1,-1};
  for(int a=0;a<256;a++){
   all++;int dx=(a<64||a>=192)?1:-1,dy=(a<128)?1:-1;
   int s=sl[a],safe=0;
   if(z<128)for(int k=1;k<38;k++){int amin=k*s/256,amax=(k*s+255)/256;bool ok=true;
    for(int t=amin;t<=amax;t++){int xx=x+dx*(k-t),yy=y+dy*t;if(xx<0||xx>=S||yy<0||yy>=H||g[yy*S+xx]!=z){ok=false;break;}}
    if(!ok)break;safe=k;
   }
   certSum+=safe;cert4+=safe>=4;cert8+=safe>=8;if(safe!=lastcert){certRuns++;lastcert=safe;}
   Hit mid=cast(x,y,a,127);array<int,6>face{mid.axis,mid.axis?mid.y:mid.x,mid.wall,mid.sector,mid.gate,mid.ledge};
   if(face!=lastface){faceRuns++;lastface=face;}
   if(mid.gate>=0)nearDoor++;
   // An exact direct imposter for all incoming phases, not merely 4 sampled corners.
   bool same=true,step=true;int runs=0;array<int,6> prev{-1,-1,-1,-1,-1,-1};
   // Every possible 8-bit phase; actual authored phase is a subset.
   for(int e=0;e<256;e++){
    Hit h=cast(x,y,a,e);
    array<int,6>v{h.axis,h.axis?h.y:h.x,h.wall,h.sector,h.gate,h.ledge};
    if(v!=prev){runs++;prev=v;}
    if(v!=face)same=false;
    if(h.k!=mid.k||h.axis!=mid.axis||v!=face)step=false;
   }
   samePlane+=same;exactStep+=step;phaseBuckets+=runs;
   int kind=(same?1:0);if(lastKind!=kind){kindRuns++;lastKind=kind;}
  }
 }
 cout<<"{\"cells\":"<<cells<<",\"directions\":"<<all<<",\"mean_safe\":"<<double(certSum)/all<<",\"safe4_fraction\":"<<double(cert4)/all<<",\"safe8_fraction\":"<<double(cert8)/all<<",\"certificate_runs\":"<<certRuns<<",\"face_runs\":"<<faceRuns<<",\"face_rle_3byte_estimate\":"<<faceRuns*3<<",\"exact_plane_fraction_all_phases\":"<<double(samePlane)/all<<",\"exact_step_fraction_all_phases\":"<<double(exactStep)/all<<",\"phase_buckets\":"<<phaseBuckets<<",\"door_fraction\":"<<double(nearDoor)/all<<",\"certainty_runs\":"<<kindRuns<<"}\n";
}
