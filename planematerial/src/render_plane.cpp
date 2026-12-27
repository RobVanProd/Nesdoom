// Offline source geometry/material projection, independent of the 6502
// runtime. All WAD texture bytes supplied privately by export_source.py.
// Each source task is one actual 8-pixel screen-space perspective tile column at world position,
// yaw and real door state. No prerecorded full screen image or music.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <fstream>
#include <iostream>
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
struct Desc{uint16_t tex,u,v,depth;uint8_t mask;};
#pragma pack(pop)
static_assert(sizeof(Task)==12 && sizeof(Desc)==9);
struct Event{double t,v;int n;};
constexpr int H=144,ROWS=18,W=8;
double cross(double x,double y,double u,double v){return x*v-y*u;}
int mod(int a,int n){int v=a%n;return v<0?v+n:v;}
class FileMap{
public:int fd;size_t bytes;uint8_t *ptr;
 FileMap(string path,size_t n=0){fd=open(path.c_str(),n?O_RDWR|O_CREAT|O_TRUNC:O_RDONLY,0600);if(fd<0)throw runtime_error(path);if(n){if(ftruncate(fd,n))throw runtime_error("ftruncate");bytes=n;}else{struct stat st;fstat(fd,&st);bytes=st.st_size;}ptr=(uint8_t*)mmap(nullptr,bytes,n?PROT_READ|PROT_WRITE:PROT_READ,MAP_SHARED,fd,0);if(ptr==MAP_FAILED)throw runtime_error("mmap");}
 ~FileMap(){munmap(ptr,bytes);close(fd);}
};
int main(int argc,char**argv){
 if(argc<2)return 1;string p=argv[1];ifstream f(p+"/source.txt");int nt,nl,ns,nsec,nn,nsub,nwall,sky;f>>nt>>nl>>ns>>nsec>>nn>>nsub>>nwall>>sky;
 vector<Tex>T(nt);for(auto &t:T)f>>t.w>>t.h>>t.off;
 vector<Line>L(nl);for(auto &t:L){f>>t.ax>>t.ay>>t.bx>>t.by>>t.flags>>t.s1>>t.s2;t.dx=t.bx-t.ax;t.dy=t.by-t.ay;t.len=hypot(t.dx,t.dy);}
 vector<Side>S(ns);for(auto &s:S)f>>s.sx>>s.sy>>s.up>>s.lo>>s.mid>>s.sec>>s.noUp;
 vector<Sector>Sec(nsec);for(auto &s:Sec)f>>s.fl>>s.ce>>s.ft>>s.ct>>s.light>>s.door>>s.open>>s.sky;
 vector<Node>N(nn);for(auto &s:N)f>>s.x>>s.y>>s.dx>>s.dy>>s.a>>s.b;
 vector<int>sub(nsub);for(auto&s:sub)f>>s;
 auto sector=[&](double x,double y){int q=nn-1;while(!(q&32768)){auto&v=N[q];q=(x-v.x)*v.dy>(y-v.y)*v.dx?v.a:v.b;}return sub[q&32767];};
 FileMap A(p+"/tasks.bin"),TX(p+"/textures.rgb");size_t count=A.bytes/sizeof(Task);auto *tasks=(Task*)A.ptr;
 FileMap O(p+"/source.rgb",count*H*W*3),M(p+"/source-mask.bin",count*ROWS*3),D(p+"/source-meta.bin",count*ROWS*sizeof(Desc));
 auto *descs=(Desc*)D.ptr;
 array<array<array<double,W>,32>,256> X,Y;for(int yaw=0;yaw<256;yaw++){double a=-yaw*2*acos(-1.)/256;for(int j=0;j<32;j++)for(int c=0;c<W;c++){double u=(j*8+c+.5-128.)/192.;X[yaw][j][c]=cos(a)+sin(a)*u;Y[yaw][j][c]=sin(a)-cos(a)*u;}}
 long long errors=0;
 #pragma omp parallel reduction(+:errors)
 {
 vector<Event> ev;ev.reserve(128);array<uint8_t,H*W>mask;
 #pragma omp for schedule(dynamic,128)
 for(size_t i=0;i<count;i++){
  Task q=tasks[i];double x=q.x,y=q.y;int start=sector(x,y);if(start<0||start>=nsec){errors++;continue;}int eye=Sec[start].fl+40;
  uint8_t*out=O.ptr+i*H*W*3;Desc*desc=descs+i*ROWS;memset(out,0,H*W*3);mask.fill(0);
  for(int r=0;r<ROWS;r++)desc[r]={65535,0,0,0,0};
  auto ceilH=[&](int s){auto&v=Sec[s];return v.door>=0&&(q.door&(1<<v.door))?v.open:v.ce;};
  auto light=[&](int s,double d){return clamp((.35+.65*Sec[s].light/255.)/(1+d/2200.),.22,1.);};
  auto put=[&](int r,int c,int tex,int u,int v,double fac,int kind,double depth){
   auto&t=T[tex];u=mod(u,t.w);v=mod(v,t.h);auto *p=TX.ptr+t.off+(v*t.w+u)*3;int at=(r*W+c)*3;for(int k=0;k<3;k++)out[at+k]=(uint8_t)(p[k]*fac);mask[r*W+c]=kind;
   if(c==4&&r%8==4){desc[r/8]={(uint16_t)tex,(uint16_t)u,(uint16_t)v,(uint16_t)min(65535.,max(0.,depth)),(uint8_t)kind};}
  };
  for(int c=0;c<W;c++){
   double rx=X[q.yaw][q.phase][c],ry=Y[q.yaw][q.phase][c];ev.clear();
   for(int j=0;j<nl;j++){auto&l=L[j];double den=cross(rx,ry,l.dx,l.dy);if(abs(den)<1e-12)continue;double ax=l.ax-x,ay=l.ay-y,t=cross(ax,ay,l.dx,l.dy)/den,v=cross(ax,ay,rx,ry)/den;if(t>.001&&v>=0&&v<=1)ev.push_back({t,v,j});}
   sort(ev.begin(),ev.end(),[](const Event&a,const Event&b){if(a.t!=b.t)return a.t<b.t;if(a.v!=b.v)return a.v<b.v;return a.n<b.n;});
   int sec=start,low=0,high=144;
   auto plane=[&](int a,int b,int s,int kind){auto &z=Sec[s];int h=kind==1?z.fl:ceilH(s);int tx=kind==1?z.ft:z.ct;
    for(int r=max(0,a);r<min(H,b);r++){double d=max(0.,(h-eye)*192./(72-r-.5));int xx=(int)floor(x+rx*d)&63,yy=(int)floor(y+ry*d)&63;if(kind==2&&z.sky){auto&t=T[sky];put(r,c,sky,(int)(q.yaw*t.w/256.)+q.phase*8+c,2*r,1.,kind,d);}else put(r,c,tx,xx,yy,light(s,d),kind,d);}
   };
   for(auto&e:ev){
    if(low>=high)break;auto&l=L[e.n];int sid,other;double v=e.v,t=e.t;
    if(S[l.s1].sec==sec){sid=l.s1;other=l.s2;}else if(l.s2!=65535&&S[l.s2].sec==sec){sid=l.s2;other=l.s1;v=1-v;}else continue;
    auto drawWall=[&](int a,int b,int tx,int ztop){auto&s=S[sid];int u=(int)(v*l.len+s.sx);double fac=light(sec,t);for(int r=max(0,a);r<min(H,b);r++){double z=eye+(72-r-.5)*t/192.;int vv=(int)(ztop-z+s.sy);put(r,c,tx,u,vv,fac,3,t);}};
    int fl=Sec[sec].fl,ce=ceilH(sec);int top=(int)ceil(72-(ce-eye)*192./t-.5),bot=(int)ceil(72-(fl-eye)*192./t-.5);
    int lt=max(low,min(high,top)),hb=max(lt,min(high,bot));plane(low,lt,sec,2);plane(hb,high,sec,1);low=lt;high=hb;
    if(other==65535||(l.flags&1)){drawWall(low,high,S[sid].mid,ce);low=high;break;}
    int nxt=S[other].sec,nf=Sec[nxt].fl,nc=ceilH(nxt);int nt=(int)ceil(72-(nc-eye)*192./t-.5),nb=(int)ceil(72-(nf-eye)*192./t-.5);int l2=max(low,min(high,nt)),h2=max(l2,min(high,nb));
    if(nc<=nf){drawWall(low,high,S[sid].noUp?S[sid].mid:S[sid].up,ce);low=high;break;}
    drawWall(low,l2,S[sid].up,ce);drawWall(h2,high,S[sid].lo,nf);low=l2;high=h2;sec=nxt;
   }
   int mid=max(low,min(high,72));plane(low,mid,sec,2);plane(mid,high,sec,1);
  }
  uint8_t* m=M.ptr+i*ROWS*3;for(int r=0;r<ROWS;r++){m[r*3]=m[r*3+1]=m[r*3+2]=0;for(int yy=r*8;yy<r*8+8;yy++)for(int c=0;c<W;c++){int k=mask[yy*W+c];if(k>=1&&k<=3)m[r*3+k-1]++;}}
 }
 }
 cout<<"{\"source_projection_tasks\":"<<count<<",\"source_bytes\":"<<O.bytes<<",\"mask_bytes\":"<<M.bytes<<",\"metadata_bytes\":"<<D.bytes<<",\"invalid_start_sectors\":"<<errors<<"}\n";return errors?2:0;
}
