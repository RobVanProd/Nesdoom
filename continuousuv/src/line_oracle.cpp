// Source-only geometric oracle: continuous physical wall hits at the actual
// screen-column midpoint. Retains original linedef, sidedef, UV, and portal
// interval. Offline verification/export only; no native game uses this code.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <string>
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
#pragma pack(push,1)
struct Task{int16_t x,y;uint8_t yaw,door;uint16_t app,cell;uint8_t phase,kind;};
struct Desc{uint16_t line,side,tex;int16_t ztop,eye;float u,v,depth;uint8_t part,lo,hi;};
#pragma pack(pop)
static_assert(sizeof(Task)==12 && sizeof(Desc)==25);
struct Event{double t,v;int n;};
double cross(double x,double y,double u,double v){return x*v-y*u;}
class FileMap{
 public:int fd;size_t bytes;uint8_t *ptr;
 FileMap(string path,size_t n=0){fd=open(path.c_str(),n?O_RDWR|O_CREAT|O_TRUNC:O_RDONLY,0600);if(fd<0)throw runtime_error(path);if(n){if(ftruncate(fd,n))throw runtime_error("ftruncate");bytes=n;}else{struct stat st;fstat(fd,&st);bytes=st.st_size;}ptr=(uint8_t*)mmap(nullptr,bytes,n?PROT_READ|PROT_WRITE:PROT_READ,MAP_SHARED,fd,0);if(ptr==MAP_FAILED)throw runtime_error("mmap");}
 ~FileMap(){munmap(ptr,bytes);close(fd);}
};
int main(int argc,char**argv){
 if(argc<4)return 1;string p=argv[1],mode=argv[2],out=argv[3];bool radial=mode=="radial";int H=radial?120:144,ROWS=H/8;
 if(!radial&&mode!="view")return 1;
 ifstream f(p+"/source.txt");int nt,nl,ns,nsec,nn,nsub,nwall,sky;f>>nt>>nl>>ns>>nsec>>nn>>nsub>>nwall>>sky;
 vector<Tex>T(nt);for(auto &t:T)f>>t.w>>t.h>>t.off;
 vector<Line>L(nl);for(auto &t:L){f>>t.ax>>t.ay>>t.bx>>t.by>>t.flags>>t.s1>>t.s2;t.dx=t.bx-t.ax;t.dy=t.by-t.ay;t.len=hypot(t.dx,t.dy);}
 vector<Side>S(ns);for(auto &s:S)f>>s.sx>>s.sy>>s.up>>s.lo>>s.mid>>s.sec>>s.noUp;
 vector<Sector>Sec(nsec);for(auto &s:Sec)f>>s.fl>>s.ce>>s.ft>>s.ct>>s.light>>s.door>>s.open>>s.sky;
 vector<Node>N(nn);for(auto &s:N)f>>s.x>>s.y>>s.dx>>s.dy>>s.a>>s.b;
 vector<int>sub(nsub);for(auto&s:sub)f>>s;
 auto sector=[&](double x,double y){int q=nn-1;while(!(q&32768)){auto&v=N[q];q=(x-v.x)*v.dy>(y-v.y)*v.dx?v.a:v.b;}return sub[q&32767];};
 FileMap A(p+"/tasks.bin");size_t count=A.bytes/sizeof(Task);auto *tasks=(Task*)A.ptr;
 FileMap O(out,count*ROWS*sizeof(Desc));auto* descs=(Desc*)O.ptr;
 long long errors=0, walls=0;
 #pragma omp parallel reduction(+:errors,walls)
 {
  vector<Event> ev;ev.reserve(128);
  #pragma omp for schedule(dynamic,128)
  for(size_t i=0;i<count;i++){
   Task q=tasks[i];double x=q.x,y=q.y;int start=sector(x,y);if(start<0||start>=nsec){errors++;continue;}int eye=Sec[start].fl+40;
   Desc*desc=descs+i*ROWS;for(int r=0;r<ROWS;r++)desc[r]={65535,65535,65535,0,(int16_t)eye,0,0,0,0,0,0};
   auto ceilH=[&](int s){auto&v=Sec[s];return v.door>=0&&(q.door&(1<<v.door))?v.open:v.ce;};
   double a=-q.yaw*2*acos(-1.)/256, u=radial?.5/192.:(q.phase*8+4.5-128.)/192.;
   double rx=cos(a)+sin(a)*u,ry=sin(a)-cos(a)*u;
   ev.clear();
   for(int j=0;j<nl;j++){auto&l=L[j];double den=cross(rx,ry,l.dx,l.dy);if(abs(den)<1e-12)continue;double ax=l.ax-x,ay=l.ay-y,t=cross(ax,ay,l.dx,l.dy)/den,v=cross(ax,ay,rx,ry)/den;if(t>.001&&v>=0&&v<=1)ev.push_back({t,v,j});}
   sort(ev.begin(),ev.end(),[](const Event&a,const Event&b){if(a.t!=b.t)return a.t<b.t;if(a.v!=b.v)return a.v<b.v;return a.n<b.n;});
   int sec=start,low=0,high=H;
   for(auto&e:ev){
    if(low>=high)break;auto&l=L[e.n];int sid,other;double v=e.v,t=e.t;
    if(S[l.s1].sec==sec){sid=l.s1;other=l.s2;}else if(l.s2!=65535&&S[l.s2].sec==sec){sid=l.s2;other=l.s1;v=1-v;}else continue;
    auto drawWall=[&](int a,int b,int tx,int ztop,int part){
      auto&s=S[sid];double u=v*l.len+s.sx;
      for(int r=0;r<ROWS;r++){int sy=r*8+4;if(sy>=max(0,a)&&sy<min(H,b)){
        double z=eye+(72-sy-.5)*t/192.;
        desc[r]={(uint16_t)e.n,(uint16_t)sid,(uint16_t)tx,(int16_t)ztop,(int16_t)eye,(float)u,(float)(ztop-z+s.sy),(float)t,(uint8_t)part,(uint8_t)max(0,a),(uint8_t)min(H,b)};
        walls++;
      }}
    };
    int fl=Sec[sec].fl,ce=ceilH(sec);int top=(int)ceil(72-(ce-eye)*192./t-.5),bot=(int)ceil(72-(fl-eye)*192./t-.5);
    int lt=max(low,min(high,top)),hb=max(lt,min(high,bot));low=lt;high=hb;
    if(other==65535||(l.flags&1)){drawWall(low,high,S[sid].mid,ce,1);low=high;break;}
    int nxt=S[other].sec,nf=Sec[nxt].fl,nc=ceilH(nxt);int nt=(int)ceil(72-(nc-eye)*192./t-.5),nb=(int)ceil(72-(nf-eye)*192./t-.5);int l2=max(low,min(high,nt)),h2=max(l2,min(high,nb));
    if(nc<=nf){drawWall(low,high,S[sid].noUp?S[sid].mid:S[sid].up,ce,4);low=high;break;}
    drawWall(low,l2,S[sid].up,ce,2);drawWall(h2,high,S[sid].lo,nf,3);low=l2;high=h2;sec=nxt;
   }
  }
 }
 cout<<"{\"tasks\":"<<count<<",\"rows\":"<<ROWS<<",\"source_wall_rows\":"<<walls<<",\"errors\":"<<errors<<",\"descriptor_bytes\":"<<O.bytes<<"}\n";return errors?2:0;
}
