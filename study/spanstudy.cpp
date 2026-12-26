// Build angular candidate sets from exact phase-exhaustive ray coverage.
// Each face is a merged, source-derived fine-grid wall segment.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cmath>
#include <fstream>
#include <iostream>
#include <vector>
#include <map>
#include <set>
#include <unordered_map>
using namespace std;
struct Face{int dir,n,lo,hi,mat,sector;};
int main(int argc,char**argv){
 if(argc<4)return 1;ifstream f(argv[1],ios::binary);vector<uint8_t> g((istreambuf_iterator<char>(f)),{});int S=160,H=g.size()/S;
 ifstream ft(argv[2]);array<int,64>floorH{};for(auto &v:floorH)ft>>v;
 string p=argv[3];array<int,256>sl;for(int a=0;a<256;a++){double r=a*2*3.141592653589793/256;sl[a]=min(255,int(round(256*abs(sin(r))/(abs(sin(r))+abs(cos(r))))));}
 vector<Face>faces{{0,0,0,0,0,0}};array<vector<int>,4> fm;for(auto &v:fm)v.assign(g.size(),0);
 for(int dir=0;dir<4;dir++){
  bool yaxis=dir>=2;int sgn=(dir%2)?-1:1;
  int norm=yaxis?H:S,tan=yaxis?S:H;
  for(int n=1;n<norm-1;n++){
   int lastmat=-1,lastsect=-1,lastid=0;
   for(int t=0;t<tan;t++){
    int x=yaxis?t:n,y=yaxis?n:t,u=x-(!yaxis?sgn:0),v=y-(yaxis?sgn:0);
    int a=g[y*S+x],b=g[v*S+u];int mat=-1,sect=-1;
    if(a>=128&&a<192&&(b<128||b>=192)){mat=a&3;sect=b>=192?255:b;}
    if(mat!=lastmat||sect!=lastsect){
     lastmat=mat;lastsect=sect;lastid=0;
     if(mat>=0){lastid=faces.size();faces.push_back({dir,n,t,t+1,mat,sect});}
    }else if(lastid)faces[lastid].hi=t+1;
    if(lastid)fm[dir][y*S+x]=lastid;
   }
  }
 }
 // Reachable cells only; collision uses same one-way height limit.
 vector<int> reachable(g.size());vector<int> q{50*S+58};reachable[q[0]]=1;
 auto floor=[&](int v){return v<128?floorH[v]:v>=192?(v==192?17:14):999;};
 for(size_t i=0;i<q.size();i++){
  int b=q[i],y=b/S,x=b%S;
  for(int u:{-1,1,-S,S}){int j=b+u;if(j<0||j>=(int)g.size()||reachable[j]||(g[j]>=128&&g[j]<192))continue;
   if(floor(g[j])-floor(g[b])>3)continue;
   reachable[j]=1;q.push_back(j);
  }
 }
 // Include every open cell to avoid lookup miss on valid procedural movement.
 // RLE compression will determine whether storage permits all cells.
 map<vector<int>,int> ids;ids[{}]=0;vector<vector<int>> sets{{}};vector<uint8_t> atlas,idx;vector<int> pointers(g.size(),-1);
 long long all=0,fallback=0,single=0,runs=0,candidates=0,noFace=0;int maxSet=0,maxRuns=0;
 for(int y=1;y<H-1;y++)for(int x=1;x<S-1;x++){
  int z=g[y*S+x];if(z>=128&&z<192)continue;
  if(argc>4&&!reachable[y*S+x])continue;
  vector<pair<int,int>> rr;int prev=-1;
  pointers[y*S+x]=atlas.size();
  for(int group=0;group<64;group++){
   all++;
   set<int> fs;bool fb=z>=192;bool far=false;
   for(int a=group*4;a<group*4+4&&!fb;a++){
   int dx=(a<64||a>=192)?1:-1,dy=(a<128)?1:-1;
   if(!fb)for(int e0=0;e0<256&&!fb;e0++){
    int xx=x,yy=y,e=e0;bool hit=false;
    for(int k=1;k<=38;k++){
     int axis=e+sl[a]>=256;e=(e+sl[a])&255;
     if(axis)yy+=dy;else xx+=dx;
     if(xx<0||xx>=S||yy<0||yy>=H){fb=true;break;}
     int v=g[yy*S+xx];
     if(v>=192){fb=true;break;}
     if(v>=128){int dir=axis?(dy>0?2:3):(dx>0?0:1),id=fm[dir][yy*S+xx];if(!id)fb=true;else fs.insert(id);hit=true;break;}
     if(floorH[v]-floorH[z]>3){fb=true;break;}
    }
    if(!hit)far=true;
   }
   }
   int id=0;
   if(fb){fallback++;}
   else{
    vector<int> vs(fs.begin(),fs.end());if(far)vs.push_back(0);
    if(vs.empty())vs.push_back(0);
    single+=vs.size()==1;noFace+=vs.size()==1&&vs[0]==0;candidates+=vs.size();maxSet=max(maxSet,(int)vs.size());
    auto it=ids.find(vs);
    if(it==ids.end()){id=sets.size();ids[vs]=id;sets.push_back(vs);}else id=it->second;
   }
   if(id!=prev){rr.push_back({group,id});prev=id;}
  }
  maxRuns=max(maxRuns,(int)rr.size());runs+=rr.size();
  // Run table stores inclusive end angle followed by little-endian set id.
  for(size_t i=0;i<rr.size();i++){int e=i+1<rr.size()?rr[i+1].first-1:63;int id=rr[i].second;atlas.push_back(e);atlas.push_back(id&255);atlas.push_back(id>>8);}
 }
 cout<<"{\"directions\":"<<all<<",\"walkable_bfs\":"<<q.size()<<",\"faces\":"<<faces.size()<<",\"sets\":"<<sets.size()<<",\"runs\":"<<runs<<",\"bytes\":"<<atlas.size()<<",\"fallback_fraction\":"<<double(fallback)/all<<",\"singleton_fraction\":"<<double(single)/all<<",\"empty_fraction\":"<<double(noFace)/all<<",\"mean_candidates\":"<<double(candidates)/(all-fallback)<<",\"max_candidates\":"<<maxSet<<",\"max_runs_cell\":"<<maxRuns<<"}\n";
 // Unbanked records are split and indexed by the Python packer.
 ofstream af(p+"/span-rle.bin",ios::binary);af.write((char*)atlas.data(),atlas.size());
 ofstream pf(p+"/span-pointers.txt");for(int v:pointers)pf<<v<<"\n";
 ofstream ff(p+"/faces.txt");for(auto v:faces)ff<<v.dir<<" "<<v.n<<" "<<v.lo<<" "<<v.hi<<" "<<v.mat<<" "<<v.sector<<"\n";
 ofstream sf(p+"/sets.txt");for(auto &v:sets){for(int u:v)sf<<u<<" ";sf<<"\n";}
}
