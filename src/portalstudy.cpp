// Portal-clipped tile columns (study): all blocking height transitions
// composited front-to-back. Uses the existing collision grid and exact
// source-derived heights; no frame cache, no gameplay input stream.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
using namespace std;
struct Col { array<uint8_t,16> tile; uint8_t mat; };
int main(int argc,char**argv){
 if(argc<5)return 1;ifstream f(argv[1],ios::binary);vector<uint8_t> g((istreambuf_iterator<char>(f)),{});int S=160,H=g.size()/S;array<int,64> fh{},ch{};ifstream ff(argv[2]),cf(argv[3]);for(auto&a:fh)ff>>a;for(auto&a:ch)cf>>a;
 string p=argv[4];ifstream pf(p+"/profile-ptr.txt");vector<int>ptr;int w;while(pf>>w)ptr.push_back(w);
 array<int,256>sl,err,ax,ay; array<double,256>sn,cs;
 for(int a=0;a<256;a++){double r=a*2*3.141592653589793/256,ss=abs(sin(r))/(abs(cos(r))+abs(sin(r))),v=4.5/8;sl[a]=min(255,int(round(256*ss)));err[a]=(int(255*ss*((cos(r)>=0)?1-v:v))+int(255*(1-ss)*((sin(r)>=0)?v:1-v)))&255;ax[a]=round(16*abs(cos(r)));ay[a]=round(16*abs(sin(r)));sn[a]=sin(r);cs[a]=cos(r);}
 array<int,4> df{17,14,14,14},dc{63,63,63,63};
 // Neighbouring actual sector clearance determines approximate open-door height.
 for(size_t i=0;i<g.size();i++)if(g[i]>=192){int k=g[i]-192;
  for(int d:{-1,1,-S,S})if((int)i+d>=0&&(int)i+d<(int)g.size()&&g[i+d]<128)dc[k]=min(dc[k],ch[g[i+d]]);}
 auto fl=[&](int v){return v<128?fh[v]:df[v-192];};
 auto ce=[&](int v){return v<128?ch[v]:max(df[v-192]+5,dc[v-192]);};
 auto project=[](int delta,int scale){return max(0,min(16,(int)nearbyint(8.0+delta*scale/4.0)));};
 auto scale=[&](int d,int axis,int a){return min(31,max(0,(int)nearbyint(12.0*(axis?ay[a]:ax[a])/max(1,d*8-4))));};
 map<vector<int>,int> dict,sdict; vector<vector<int>> cols,states;vector<uint16_t> rows;long long portalCount=0,dirs=0,doors=0,overdraw=0;
 auto ident=[&](Col c){vector<int> k;for(int r:c.tile)k.push_back(r);k.push_back(c.mat); auto p=dict.find(k);if(p!=dict.end())return p->second;int id=cols.size();dict[k]=id;cols.push_back(k);return id;};
 for(size_t i=0;i<ptr.size();i++)if(ptr[i]>=0){
  int x=i%S,y=i/S,base=fl(g[i]),eye=base+5;
  for(int a=0;a<256;a++){dirs++;int xx=x,yy=y,e=err[a],dx=(a<64||a>=192)?1:-1,dy=a<128?1:-1;int low=0,high=16,doorMask=0,portals=0;Col c;c.tile.fill(255);c.mat=0;vector<int> state;int final=-1;
   auto planes=[&](int cur,int sc){int top=project(eye-ce(cur),sc),bot=project(eye-fl(cur),sc);
    int l=clamp(top,low,high),h=clamp(bot,l,high);
    for(int r=low;r<l;r++)c.tile[r]=128+min(7,max(0,7-r));
    for(int r=h;r<high;r++)c.tile[r]=136+min(7,max(0,r-8));
    low=l;high=h;
   };
   auto wall=[&](Col &dst,int l,int h,int top,int bot,int mat,int phase){if(h<=l)return;
    for(int r=l;r<h;r++)dst.tile[r]=64+mat*16+phase*8+2+clamp((6*(2*(r-top)+1))/(2*max(1,bot-top)),0,5);dst.mat=mat*2+phase;};
   auto phase=[&](int axis,int d){double tang=axis?(x+.5+(d-.5)*cs[a]/max(.0001,abs(sn[a]))):(y+.5+(d-.5)*sn[a]/max(.0001,abs(cs[a])));return int(floor(tang*2))&1;};
   for(int k=1;k<=38&&low<high;k++){int cur=g[yy*S+xx];int axis=e+sl[a]>=256;e=(e+sl[a])&255;if(axis)yy+=dy;else xx+=dx;
    if(xx<0||xx>=S||yy<0||yy>=H)break;int next=g[yy*S+xx],d=axis?abs(yy-y):abs(xx-x),sc=scale(d,axis,a),ph=phase(axis,d);
    if(next>=128&&next<192){planes(cur,sc);wall(c,low,high,project(eye-ce(cur),sc),project(eye-fl(cur),sc),next&3,ph);final=ident(c);break;}
    if(next>=192&&!(doorMask&(1<<(next-192)))){doorMask|=1<<(next-192);planes(cur,sc);Col closed=c;wall(closed,low,high,project(eye-ce(cur),sc),project(eye-fl(cur),sc),3,ph);state.push_back(next-192);state.push_back(ident(closed));}
    if(fl(next)==fl(cur)&&ce(next)==ce(cur))continue;
    int oldlow=low,oldhigh=high;planes(cur,sc);
    int nt=project(eye-ce(next),sc),nb=project(eye-fl(next),sc);
    // Near portal lintels and risers block later profiles. Use a
    // conservative shared brown transition material until exact sidedef
    // UV binning is added; nearest actual wall determines main palette.
    int l=clamp(nt,low,high),h=clamp(nb,l,high);
    wall(c,low,l,project(eye-ce(cur),sc),nt,1,ph);
    wall(c,h,high,nb,project(eye-fl(cur),sc),1,ph);
    if(l!=low||h!=high)portals++;
    low=l;high=h;
   }
   if(final<0){for(int r=low;r<high;r++)if(c.tile[r]==255)c.tile[r]=r<8?128+min(7,7-r):136+min(7,r-8);for(int r=0;r<16;r++)if(c.tile[r]==255)c.tile[r]=r<8?128:136;final=ident(c);}
   if(portals)portalCount++;if(doorMask)doors++;
   state.insert(state.begin(),final);auto it=sdict.find(state);int id;if(it==sdict.end()){id=states.size();sdict[state]=id;states.push_back(state);}else id=it->second;rows.push_back(id);
  }
 }
 cout<<"{\"directions\":"<<dirs<<",\"portal_occluding_directions\":"<<portalCount<<",\"door_directions\":"<<doors<<",\"unique_columns\":"<<cols.size()<<",\"unique_states\":"<<states.size()<<",\"column_bytes\":"<<cols.size()*16<<"}\n";
 ofstream a(p+"/portal-columns.txt");for(auto &c:cols){for(int x:c)a<<x<<" ";a<<"\n";}
 ofstream b(p+"/portal-states.txt");for(auto &v:states){for(int x:v)b<<x<<" ";b<<"\n";}
 if(states.size()>65535)return 2;ofstream r(p+"/portal-rows.bin",ios::binary);r.write((char*)rows.data(),rows.size()*2);
}
