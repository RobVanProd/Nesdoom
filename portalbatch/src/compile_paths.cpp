// V35 source topology and vertical visible-span programs. No RGB or art.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <vector>
#include <tuple>
#include <omp.h>
using namespace std;
struct Line{double ax,ay,bx,by,dx,dy;int flags,s1,s2;};
struct Side{int sx,sy,up,lo,mid,sec,noUp;};
struct Sector{int fl,ce,ft,ct,light,door,open,sky;};
struct Node{double x,y,dx,dy;int a,b;};
struct Hit{double dist;int line;};
struct Event{double dist;int sid,other,section,next;};
struct Desc{int id,part;};
struct Ray{array<uint16_t,18> rows{};array<uint16_t,16> path{};uint8_t n=0;};
// Row selector codes are geometric labels, never tile/pixel values:
// 1+sid*3 + {solid,upper,lower}, 0x8000 | sector*2 + {ceil,floor}
uint16_t wall(int sid,int part){return 1+sid*3+part;}
uint16_t plane(int s,int f){return 0x8000|s*2|f;}
double cross(double x,double y,double u,double v){return x*v-y*u;}
int main(int argc,char**argv){
 if(argc<4)return 2;int step=stoi(argv[2]);string dest=argv[3];ifstream f(string(argv[1])+"/source.txt");int nt,nl,ns,nsec,nn,nsub,nwall,sky;f>>nt>>nl>>ns>>nsec>>nn>>nsub>>nwall>>sky;
 for(int i=0;i<nt;i++){int a,b,c;f>>a>>b>>c;}
 vector<Line>L(nl);for(auto&t:L){f>>t.ax>>t.ay>>t.bx>>t.by>>t.flags>>t.s1>>t.s2;t.dx=t.bx-t.ax;t.dy=t.by-t.ay;}
 vector<Side>S(ns);for(auto&s:S)f>>s.sx>>s.sy>>s.up>>s.lo>>s.mid>>s.sec>>s.noUp;
 vector<Sector>Sec(nsec);for(auto&s:Sec)f>>s.fl>>s.ce>>s.ft>>s.ct>>s.light>>s.door>>s.open>>s.sky;
 vector<Node>N(nn);for(auto&s:N)f>>s.x>>s.y>>s.dx>>s.dy>>s.a>>s.b;
 vector<int>sub(nsub);for(auto&s:sub)f>>s;
 auto sector=[&](double x,double y){int q=nn-1;while(!(q&32768)){auto&v=N[q];q=(x-v.x)*v.dy>(y-v.y)*v.dx?v.a:v.b;}return sub[q&32767];};
 const int nx=192/step,ny=128/step;vector<array<int,3>>poses;for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){int x=1472+i*step+step/2,y=-2432-j*step-step/2;int s=sector(x,y);poses.push_back({x,y,s});}
 // 512 absolute half-heading rays; three explicit cos groups to test
 // source clip variation across view. Actual native U/depth separate.
 const int ncos=4;double cs[ncos]={1.,.975,.928,.863};vector<Ray>rays(size_t(nx)*ny*512*2*ncos);
 #pragma omp parallel
 {
 vector<Hit>hits;hits.reserve(nl);vector<Event>events;events.reserve(32);
 #pragma omp for schedule(dynamic,4)
 for(int pos=0;pos<(int)poses.size();pos++){
 auto [x,y,ss]=poses[pos];if(ss!=0&&ss!=3&&ss!=4)continue;
 for(int h=0;h<512;h++){
   double a=-h*2*acos(-1.)/512.,dx=cos(a),dy=sin(a);hits.clear();
   for(int j=0;j<nl;j++){auto&l=L[j];double d=cross(dx,dy,l.dx,l.dy);if(abs(d)<1e-11)continue;double ax=l.ax-x,ay=l.ay-y,t=cross(ax,ay,l.dx,l.dy)/d,v=cross(ax,ay,dx,dy)/d;if(t>.001&&v>=-1e-9&&v<=1.+1e-9)hits.push_back({t,j});}
   sort(hits.begin(),hits.end(),[](auto&a,auto&b){if(abs(a.dist-b.dist)>1e-9)return a.dist<b.dist;return a.line<b.line;});
   for(int door=0;door<2;door++){
    auto ce=[&](int s){auto&v=Sec[s];return v.door>=0&&((door>>v.door)&1)?v.open:v.ce;};
    int start=ss,eye=Sec[start].fl+40;events.clear();
    for(auto&h0:hits){auto&l=L[h0.line];int sid=-1,other=-1;if(S[l.s1].sec==start){sid=l.s1;other=l.s2;}else if(l.s2!=65535&&S[l.s2].sec==start){sid=l.s2;other=l.s1;}else continue;
      int next=other==65535||l.flags&1?-1:S[other].sec;int section=next<0?0:ce(next)<=Sec[next].fl?1:2;events.push_back({h0.dist,sid,other,section,next});if(section!=2)break;start=next;
    }
    for(int c=0;c<ncos;c++){
     Ray&r=rays[((pos*2+door)*512+h)*ncos+c];int lo=0,hi=18,sec=ss;auto height=[&](int z,double d){return clamp((int)ceil((72.-(z-eye)*192./d-.5-4.)/8.),0,18);};auto fill=[&](int a,int b,uint16_t q){for(int i=a;i<b;i++)r.rows[i]=q;};
     for(auto&e:events){if(lo>=hi)break;if(r.n<16)r.path[r.n++]=1+e.sid;double d=e.dist*cs[c];int a=clamp(height(ce(sec),d),lo,hi),b=clamp(height(Sec[sec].fl,d),a,hi);fill(lo,a,plane(sec,0));fill(b,hi,plane(sec,1));lo=a;hi=b;if(e.section!=2){fill(lo,hi,wall(e.sid,e.section==1?1:0));lo=hi;break;}int u=clamp(height(ce(e.next),d),lo,hi),v=clamp(height(Sec[e.next].fl,d),u,hi);fill(lo,u,wall(e.sid,1));fill(v,hi,wall(e.sid,2));lo=u;hi=v;sec=e.next;}
     if(lo<hi){int m=clamp(9,lo,hi);fill(lo,m,plane(sec,0));fill(m,hi,plane(sec,1));}
    }
   }
 }
 }
 }
 // Deduplicate strictly geometric vertical runs. IDs encode source
 // face/sector identity and row intervals, not color, stored views or
 // camera routes. Also factor ordered path names independent of row.
 map<vector<uint16_t>,uint16_t>paths,shapes;vector<uint16_t>pi(rays.size()),si(rays.size());map<int,long long>hist,phist,whist;set<uint16_t>faces;
 auto add=[](auto&m,auto&v){auto it=m.find(v);if(it!=m.end())return it->second;if(m.size()>=65534)throw runtime_error("too many geometry programs");uint16_t n=m.size();m.emplace(v,n);return n;};
 long long valid=0;for(size_t i=0;i<rays.size();i++){auto&r=rays[i];vector<uint16_t>p(r.path.begin(),r.path.begin()+r.n),s;int nr=0,nw=0;for(int j=0;j<18;j++)if(!j||r.rows[j]!=r.rows[j-1]){int k=j+1;while(k<18&&r.rows[k]==r.rows[j])k++;s.push_back(r.rows[j]);s.push_back(k);nr++;if(r.rows[j]&&r.rows[j]<0x8000){nw++;faces.insert(r.rows[j]);}}
 pi[i]=add(paths,p);si[i]=add(shapes,s);if(r.n){valid++;hist[nr]++;phist[r.n]++;whist[nw]++;}}
 auto dump=[&](auto&m,string fn){vector<vector<uint16_t>>v(m.size());for(auto&[k,i]:m)v[i]=k;ofstream o(dest+fn,ios::binary);uint32_t n=v.size();o.write((char*)&n,4);for(auto&q:v){uint16_t l=q.size();o.write((char*)&l,2);o.write((char*)q.data(),q.size()*2);}};
 dump(paths,"-paths.bin");dump(shapes,"-spans.bin");ofstream po(dest+"-path-index.bin",ios::binary);po.write((char*)pi.data(),pi.size()*2);ofstream so(dest+"-span-index.bin",ios::binary);so.write((char*)si.data(),si.size()*2);ofstream pp(dest+"-poses.txt");for(auto v:poses)pp<<v[0]<<" "<<v[1]<<" "<<v[2]<<"\n";
 auto hjson=[&](auto&m){cout<<"{";bool first=true;for(auto[k,v]:m){if(!first)cout<<",";first=false;cout<<"\""<<k<<"\":"<<v;}cout<<"}";};
 cout<<"{\"anchor_step\":"<<step<<",\"anchors\":"<<poses.size()<<",\"radial_rays\":"<<rays.size()/ncos<<",\"valid_cos_rays\":"<<valid<<",\"geometric_path_count\":"<<paths.size()<<",\"geometric_span_program_count\":"<<shapes.size()<<",\"source_visible_wall_faces\":"<<faces.size()<<",\"path_hist\":";hjson(phist);cout<<",\"span_hist\":";hjson(hist);cout<<",\"wall_run_hist\":";hjson(whist);cout<<"}\n";
}
