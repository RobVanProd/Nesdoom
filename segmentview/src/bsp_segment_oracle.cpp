// Independent source physical segment/portal rendering experiment.
// Source BSP traversal orders actual source SEGS front-to-back. Project
// finite segment endpoints once into the camera, clip angular interval,
// process only touched screen columns. Original source line U/V and
// vertical portal clipping preserved. No per-view art/cache.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
#include <stdexcept>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <omp.h>
using namespace std;
struct Tex{int w,h;size_t off;};
struct Line{double ax,ay,bx,by,dx,dy,len;int flags,s1,s2;};
struct Side{int sx,sy,up,lo,mid,sec,noUp;};
struct Sector{int fl,ce,ft,ct,light,door,open,sky;};
struct Node{double x,y,dx,dy;int a,b;};
struct Seg{double ax,ay,bx,by;int line,side,other,off;};
struct Sub{int n,first;};
#pragma pack(push,1)
struct Task{int16_t x,y;uint8_t yaw,door;uint16_t app,cell;uint8_t phase,kind;};
struct Desc{uint16_t line,side,tex;int16_t ztop,eye;float u,v,depth;uint8_t part,lo,hi;};
struct Metrics{uint16_t start,candidates,front,screen,columns,accepted,portal,axis,diagonal,visited,firstSolid;};
#pragma pack(pop)
static_assert(sizeof(Task)==12&&sizeof(Desc)==25&&sizeof(Metrics)==22);
struct Event{double t,v;int n;};
double cross(double x,double y,double u,double v){return x*v-y*u;}
class FileMap{
public:int fd;size_t bytes;uint8_t*ptr;FileMap(string path,size_t n=0){fd=open(path.c_str(),n?O_RDWR|O_CREAT|O_TRUNC:O_RDONLY,0600);if(fd<0)throw runtime_error(path);if(n){if(ftruncate(fd,n))throw runtime_error("ftruncate");bytes=n;}else{struct stat st;fstat(fd,&st);bytes=st.st_size;}ptr=(uint8_t*)mmap(nullptr,bytes,n?PROT_READ|PROT_WRITE:PROT_READ,MAP_SHARED,fd,0);if(ptr==MAP_FAILED)throw runtime_error("mmap");}
~FileMap(){munmap(ptr,bytes);close(fd);}
};
int main(int argc,char**argv){
 if(argc<5){cerr<<"geometry tasks.bin mode output-prefix [PVS raw]"<<endl;return 1;}
 string p=argv[1],taskpath=argv[2],mode=argv[3],out=argv[4];bool pvs_build=mode=="pvs",center_order=mode=="center",axis_only=mode=="axis",coarse=mode=="coarse";
 ifstream f(p+"/source.txt");int nt,nl,ns,nsec,nn,nsub,nwall,sky;f>>nt>>nl>>ns>>nsec>>nn>>nsub>>nwall>>sky;
 vector<Tex>T(nt);for(auto&t:T)f>>t.w>>t.h>>t.off;
 vector<Line>L(nl);for(auto&t:L){f>>t.ax>>t.ay>>t.bx>>t.by>>t.flags>>t.s1>>t.s2;t.dx=t.bx-t.ax;t.dy=t.by-t.ay;t.len=hypot(t.dx,t.dy);}
 vector<Side>S(ns);for(auto&s:S)f>>s.sx>>s.sy>>s.up>>s.lo>>s.mid>>s.sec>>s.noUp;
 vector<Sector>Sec(nsec);for(auto&s:Sec)f>>s.fl>>s.ce>>s.ft>>s.ct>>s.light>>s.door>>s.open>>s.sky;
 vector<Node>N(nn);for(auto&s:N)f>>s.x>>s.y>>s.dx>>s.dy>>s.a>>s.b;
 vector<int>sub(nsub);for(auto&s:sub)f>>s;
 ifstream g(p+"/segments.txt");int nseg,nss;g>>nseg>>nss;vector<Seg>G(nseg);for(auto&s:G)g>>s.ax>>s.ay>>s.bx>>s.by>>s.line>>s.side>>s.other>>s.off;
 vector<Sub>B(nss);for(auto&s:B)g>>s.n>>s.first;
 auto sector=[&](double x,double y){int q=nn-1;while(!(q&32768)){auto&v=N[q];q=(x-v.x)*v.dy>(y-v.y)*v.dx?v.a:v.b;}return sub[q&32767];};
 FileMap A(taskpath);size_t count=A.bytes/sizeof(Task);auto*tasks=(Task*)A.ptr;
 vector<uint8_t>PVS(nsec*ns,0);
 if(pvs_build){
  // Compact sector/source-sidedef PVS from every source center/gate
  // geometric ray. Includes all traversed portals, not only opaque
  // or primary wall faces. No pixel colors or controller routes.
  int threads=omp_get_max_threads();vector<vector<uint8_t>>local(threads,vector<uint8_t>(nsec*ns,0));
  #pragma omp parallel
  {
   auto&pv=local[omp_get_thread_num()];vector<Event>ev;ev.reserve(128);
   #pragma omp for schedule(dynamic,128)
   for(size_t i=0;i<count;i++){
    auto q=tasks[i];double x=q.x,y=q.y;int start=sector(x,y),sec=start,eye=Sec[sec].fl+40;double a=-q.yaw*2*acos(-1.)/256,rx=cos(a)+sin(a)*(.5/192.),ry=sin(a)-cos(a)*(.5/192.);
    auto ch=[&](int s){auto&v=Sec[s];return v.door>=0&&(q.door&(1<<v.door))?v.open:v.ce;};
    ev.clear();for(int j=0;j<nl;j++){auto&l=L[j];double den=cross(rx,ry,l.dx,l.dy);if(abs(den)<1e-12)continue;double ax=l.ax-x,ay=l.ay-y,t=cross(ax,ay,l.dx,l.dy)/den,v=cross(ax,ay,rx,ry)/den;if(t>.001&&v>=0&&v<=1)ev.push_back({t,v,j});}
    sort(ev.begin(),ev.end(),[](auto&a,auto&b){if(a.t!=b.t)return a.t<b.t;if(a.v!=b.v)return a.v<b.v;return a.n<b.n;});int low=0,high=144;
    for(auto&e:ev){if(low>=high)break;auto&l=L[e.n];int sid,other;if(S[l.s1].sec==sec){sid=l.s1;other=l.s2;}else if(l.s2!=65535&&S[l.s2].sec==sec){sid=l.s2;other=l.s1;}else continue;
      pv[start*ns+sid]=1;
      double t=e.t;int fl=Sec[sec].fl,ce=ch(sec);int top=ceil(72-(ce-eye)*192./t-.5),bot=ceil(72-(fl-eye)*192./t-.5);low=max(low,min(high,top));high=max(low,min(high,bot));if(other==65535||(l.flags&1))break;
      int nxt=S[other].sec,nf=Sec[nxt].fl,nc=ch(nxt);if(nc<=nf)break;int nt=ceil(72-(nc-eye)*192./t-.5),nb=ceil(72-(nf-eye)*192./t-.5);low=max(low,min(high,nt));high=max(low,min(high,nb));sec=nxt;
    }
   }
  }
  for(auto&q:local)for(size_t i=0;i<PVS.size();i++)PVS[i]|=q[i];ofstream h(out,ios::binary);h.write((char*)PVS.data(),PVS.size());int n=0;for(auto q:PVS)n+=q!=0;cout<<"{\"pvs_source_rays\":"<<count<<",\"source_sector_sidedef_pairs\":"<<n<<",\"table_bytes\":"<<PVS.size()<<"}\n";return 0;
 }
 bool use_pvs=argc>=6;if(use_pvs){ifstream h(argv[5],ios::binary);h.read((char*)PVS.data(),PVS.size());if(!h)throw runtime_error("PVS read");}
 if(count%32)throw runtime_error("need full 32-column views");
 size_t views=count/32;FileMap O(out+".bin",count*18*sizeof(Desc)),M(out+"-metrics.bin",views*sizeof(Metrics));auto*dst=(Desc*)O.ptr;auto*met=(Metrics*)M.ptr;
 long long total=0;
 #pragma omp parallel reduction(+:total)
 {
  vector<int>order;order.reserve(nseg);vector<int>stack;stack.reserve(nn);
  #pragma omp for schedule(dynamic,16)
  for(size_t i=0;i<views;i++){
    Task q=tasks[i*32];double x=q.x,y=q.y,ox=x,oy=y;int start=sector(x,y);int eye=Sec[start].fl+40;double a=-q.yaw*2*acos(-1.)/256,fx=cos(a),fy=sin(a),sx=sin(a),sy=-cos(a);
    // Center-order control: same cell's BSP order, actual real p ray
    // and clipping. A geometric order index, not a sampled view.
    if(center_order||coarse){ox=floor((x+800)/32)*32-800+16;oy=-2016-floor((-2016-y)/32)*32-16;}
    auto ch=[&](int s){auto&v=Sec[s];return v.door>=0&&(q.door&(1<<v.door))?v.open:v.ce;};
    array<int,32>sec,low,high;array<double,32>rx,ry;Metrics m{};m.start=start;
    for(int c=0;c<32;c++){sec[c]=start;low[c]=0;high[c]=144;double t=(c*8+4.5-128)/192.;rx[c]=fx+sx*t;ry[c]=fy+sy*t;for(int r=0;r<18;r++)dst[(i*32+c)*18+r]={65535,65535,65535,0,(int16_t)eye,0,0,0,0,0,0};}
    order.clear();stack.clear();stack.push_back(nn-1);
    while(!stack.empty()){
      int k=stack.back();stack.pop_back();if(k&32768){auto&b=B[k&32767];for(int j=0;j<b.n;j++){int id=b.first+j;if(!use_pvs||PVS[start*ns+G[id].side])order.push_back(id);}continue;}
      auto&n=N[k];bool side=(ox-n.x)*n.dy>(oy-n.y)*n.dx;
      stack.push_back(side?n.b:n.a);stack.push_back(side?n.a:n.b);
    }
    m.candidates=order.size();
    for(auto id:order){
      auto&g=G[id];auto&l=L[g.line];bool axis=g.ax==g.bx||g.ay==g.by;if(axis_only&&!axis)continue;
      // Exact finite source SEG projection. A behind-camera endpoint
      // is clipped to positive near plane before angle → screen columns.
      double ax=g.ax-x,ay=g.ay-y,bx=g.bx-x,by=g.by-y;
      if(cross(ax,ay,bx,by)>1e-8)continue; // directed SEG front side (right of line)
      m.front++;
      double za=ax*fx+ay*fy,zb=bx*fx+by*fy,sa=ax*sx+ay*sy,sb=bx*sx+by*sy;
      if(za<=.001&&zb<=.001)continue;
      if(za<=.001){sa=sa+(sb-sa)*(.001-za)/(zb-za);za=.001;}
      if(zb<=.001){sb=sb+(sa-sb)*(.001-zb)/(za-zb);zb=.001;}
      double pa=128+192*sa/za,pb=128+192*sb/zb;
      int begin=max(0,(int)ceil((min(pa,pb)-4.5)/8.-1e-8)),end=min(31,(int)floor((max(pa,pb)-4.5)/8.+1e-8));
      if(begin>end)continue;m.screen++;m.columns+=end-begin+1;if(axis)m.axis++;else m.diagonal++;
      for(int c=begin;c<=end;c++){
        if(low[c]>=high[c]||sec[c]!=S[g.side].sec)continue;
        double den=cross(rx[c],ry[c],l.dx,l.dy);if(abs(den)<1e-12)continue;
        double t=cross(l.ax-x,l.ay-y,l.dx,l.dy)/den,v=cross(l.ax-x,l.ay-y,rx[c],ry[c])/den;if(t<=.001||v< -1e-7||v>1+1e-7)continue;
        if(l.s1!=g.side)v=1-v;
        // For approximate integer projection test, use native integer
        // camera-relative normal distance/depth and world U (no RGB).
        if(coarse){t=max(4.,round(t/4.)*4.);v=clamp(round(v*l.len/4.)*4./l.len,0.,1.);}
        m.accepted++;auto*s=dst+(i*32+c)*18;int own=sec[c],sid=g.side,other=g.other;
        auto drawWall=[&](int a,int b,int tx,int ztop,int part){
          auto&side=S[sid];double u=v*l.len+side.sx;for(int r=0;r<18;r++){int sy=r*8+4;if(sy>=max(0,a)&&sy<min(144,b)){double z=eye+(72-sy-.5)*t/192.;s[r]={(uint16_t)g.line,(uint16_t)sid,(uint16_t)tx,(int16_t)ztop,(int16_t)eye,(float)u,(float)(ztop-z+side.sy),(float)t,(uint8_t)part,(uint8_t)max(0,a),(uint8_t)min(144,b)};}}
        };
        int fl=Sec[own].fl,ce=ch(own);int top=ceil(72-(ce-eye)*192./t-.5),bot=ceil(72-(fl-eye)*192./t-.5);int lt=max(low[c],min(high[c],top)),hb=max(lt,min(high[c],bot));low[c]=lt;high[c]=hb;
        if(other==65535||(l.flags&1)){drawWall(low[c],high[c],S[sid].mid,ce,1);low[c]=high[c];m.firstSolid++;continue;}
        int nxt=S[other].sec,nf=Sec[nxt].fl,nc=ch(nxt);if(nc<=nf){drawWall(low[c],high[c],S[sid].noUp?S[sid].mid:S[sid].up,ce,4);low[c]=high[c];m.firstSolid++;continue;}
        int nt=ceil(72-(nc-eye)*192./t-.5),nb=ceil(72-(nf-eye)*192./t-.5);int l2=max(low[c],min(high[c],nt)),h2=max(l2,min(high[c],nb));drawWall(low[c],l2,S[sid].up,ce,2);drawWall(h2,high[c],S[sid].lo,nf,3);low[c]=l2;high[c]=h2;sec[c]=nxt;m.portal++;
      }
      bool done=true;for(int c=0;c<32;c++)if(low[c]<high[c]){done=false;break;}if(done)break;
    }
    for(int c=0;c<32;c++)if(low[c]>=high[c])m.visited++;
    met[i]=m;total+=m.accepted;
  }
 }
 cout<<"{\"source_segment_views\":"<<views<<",\"source_segment_columns\":"<<count<<",\"accepted_actual_wall_or_portal_hits\":"<<total<<",\"mode\":\""<<mode<<"\",\"PVS\":"<<(use_pvs?"true":"false")<<"}\n";
}
