// Source-linedef ray portals. All computation is an offline asset converter;
// native NES still resolves compact geometric strip IDs from live controller state.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <numeric>
#include <tuple>
#include <vector>
#include <string>
using namespace std;
constexpr int S=160,R=18,HOR=9;
struct Sec{int floor,ceil,openCeil,surf,door,light;};
struct Side{int sec,xoff,yoff,mid,upper,lower,midTex,upTex,loTex;};
struct Line{double ax,ay,bx,by,dx,dy,len;int flags;Side side[2];};
struct Event{double t,u;int lid;};
struct Art{int tex=-1,u=0,v=0,d=0,slope=0,sign=0,light=0;};
struct P{int key,mat,depth,t,b,door,ut,ub,pair,mask,cp,rt,rb,legacy;Art art;};
struct Ray{
 int low=0,high=R,stepTop=R,stepBot=R,upperTop=R,upperBot=R,lowerMask=0,upperMask=0;
 array<int,R> floorCat;
 Ray(){floorCat.fill(-1);}
};
int main(int argc,char**argv){
 if(argc<2)return 1;string p=argv[1];ifstream f(p+"/physics.bin",ios::binary);vector<uint8_t>g((istreambuf_iterator<char>(f)),{});int H=g.size()/S;
 ifstream fc(p+"/floorH.txt");array<int,64> floorH{};for(auto&v:floorH)fc>>v;
 ifstream fs(p+"/source-sectors.txt");vector<Sec> secs;Sec sc;while(fs>>sc.floor>>sc.ceil>>sc.openCeil>>sc.surf>>sc.door>>sc.light)secs.push_back(sc);
 ifstream fl(p+"/source-lines.txt");vector<Line> lines;Line l;while(fl>>l.ax>>l.ay>>l.bx>>l.by>>l.flags){for(int i=0;i<2;i++){auto&q=l.side[i];fl>>q.sec>>q.xoff>>q.yoff>>q.mid>>q.upper>>q.lower>>q.midTex>>q.upTex>>q.loTex;}l.dx=l.bx-l.ax;l.dy=l.by-l.ay;l.len=hypot(l.dx,l.dy);lines.push_back(l);}
 ifstream td(p+"/source-texture-dims.txt");vector<pair<int,int>>texDims;int tw,th;while(td>>tw>>th)texDims.push_back({tw,th});
 ifstream fg(p+"/source-grid-sector.bin",ios::binary);vector<uint16_t>gridSec;uint16_t n;while(fg.read((char*)&n,2))gridSec.push_back(n);
 double ox,oy;ifstream fo(p+"/texture-origin.txt");fo>>ox>>oy;
 auto floor=[&](int v){return v<128?floorH[v]:v>=192?(v==192?17:14):999;};auto walk=[](int v){return v<128||v>=192;};
 vector<int>reach(g.size());vector<int>q{50*S+58};reach[q[0]]=1;
 for(size_t i=0;i<q.size();i++)for(int u:{-1,1,-S,S}){int j=q[i]+u;if(j<0||j>=(int)g.size()||reach[j]||!walk(g[j]))continue;if(floor(g[j])-floor(g[q[i]])>3)continue;reach[j]=1;q.push_back(j);}
 map<vector<int>,int> profids,stateids;vector<vector<int>>profs,states;vector<int>ptr(g.size(),-1);vector<uint8_t>rle;
 auto getId=[&](P a){vector<int>k{a.key,a.mat,a.depth,a.t,a.b,a.door,a.ut,a.ub,a.pair,a.mask,a.cp,a.rt,a.rb,a.legacy,a.art.tex,a.art.u,a.art.v,a.art.d,a.art.slope,a.art.sign,a.art.light};auto it=profids.find(k);if(it!=profids.end())return it->second;int i=profs.size();profids[k]=i;profs.push_back(k);return i;};
 struct Dir{double x,y;};array<Dir,256>dir;for(int a=0;a<256;a++){double t=-a*2*acos(-1.0)/256;dir[a]={cos(t),sin(t)};}
 auto clamp=[](int n){return min(R,max(0,n));};
 auto srow=[&](int z,int eye,double t){return (int)ceil((72.0-(z-eye)*192.0/t-.5-4)/8);};
 auto span=[&](int a,int b){return b<=a?0:(1<<b)-(1<<a);};
 auto pair=[&](const Ray& r,int bottom,int mask){int far=-1,near=-1;for(int k=max(HOR,bottom);k<14;k++)if(!(mask&(1<<k))&&r.floorCat[k]>=0){far=r.floorCat[k];break;}array<int,4>count{};for(int k=max(14,bottom);k<R;k++)if(!(mask&(1<<k))&&r.floorCat[k]>=0)count[r.floorCat[k]]++;if(count[0]+count[1]+count[2]+count[3])near=max_element(count.begin(),count.end())-count.begin();if(far<0)far=near<0?0:near;if(near<0)near=far;return far*4+near;};
 auto terminal=[&](const Ray&r,int low,int high,int mat,int phase,double t,int rt,int rb,int door,Art art){int top=min(R-1,low),bot=max(1,high);if(top>=bot)top=bot=HOR;int rawT=rt,rawB=rb;if(rawB-rawT<18||t>256)rawT=rawB=0;int oldmask=span(r.stepTop,r.stepBot),combined=r.lowerMask|r.upperMask;int pc=pair(r,bot,oldmask),cp=pair(r,bot,combined);return getId({(top<<5)|(bot-1),mat*4+phase,min(96,max(1,(int)nearbyint(t/16))),r.stepTop,r.stepBot,door,r.upperTop,r.upperBot,pc,combined,cp,rawT,rawB,mat*2+(phase>>1),art});};
 struct Node{double x,y,dx,dy;unsigned a,b;};vector<Node>nodes;Node nn;ifstream fn(p+"/source-nodes.txt");while(fn>>nn.x>>nn.y>>nn.dx>>nn.dy>>nn.a>>nn.b)nodes.push_back(nn);vector<int>subs;int sn;ifstream fsub(p+"/source-subs.txt");while(fsub>>sn)subs.push_back(sn);
 auto sector=[&](double x,double y){unsigned n=nodes.size()-1;while(!(n&32768)){auto &q=nodes[n];n=(x-q.x)*q.dy>(y-q.y)*q.dx?q.a:q.b;}return subs[n&32767];};
 vector<Event> events;events.reserve(lines.size());
 auto cast=[&](double wx,double wy,int start,int a,double&nearDist){
  int eye=secs[start].floor+40;
   events.clear();auto dv=dir[a];for(int i=0;i<(int)lines.size();i++){auto &L=lines[i];double den=dv.x*L.dy-dv.y*L.dx;if(abs(den)<1e-10)continue;double ax=L.ax-wx,ay=L.ay-wy,t=(ax*L.dy-ay*L.dx)/den,u=(ax*dv.y-ay*dv.x)/den;if(t>.001&&u>=-1e-9&&u<=1.000000001)events.push_back({t,u,i});}
   sort(events.begin(),events.end(),[](const Event&a,const Event&b){return a.t==b.t?a.lid<b.lid:a.t<b.t;});
   Ray r;vector<int>state;int sec=start,gateMask=0;bool done=false;int baseId=-1;
   auto currentCeil=[&](int s){return secs[s].door>=0?secs[s].openCeil:secs[s].ceil;};
   for(auto&e:events){
    if(r.low>=r.high)break;
    auto&L=lines[e.lid];int side=L.side[0].sec==sec?0:L.side[1].sec==sec?1:-1;if(side<0)continue;auto sd=L.side[side];int other=L.side[1-side].sec;if(other==sec&&!(L.flags&1))continue;
    int f0=secs[sec].floor,c0=currentCeil(sec);int rt=srow(c0,eye,e.t),rb=srow(f0,eye,e.t),top=clamp(rt),bot=clamp(rb);int lo=max(r.low,min(r.high,top)),hi=max(lo,min(r.high,bot));
    for(int k=hi;k<r.high;k++)r.floorCat[k]=secs[sec].surf;
    r.low=lo;r.high=hi;
    auto phase=[&](int mat){static int width[]={128,64,128,64};double u=(side?1-e.u:e.u)*L.len+sd.xoff;int ph=(int)std::floor(4*u/width[mat]);return (ph%4+4)%4;};
    auto uvArt=[&](int tid,int ztop){
     Art out; if(tid<0||tid>=(int)texDims.size()||e.t>256||rb-rt<8||L.len<.001)return out;
     auto [ww,hh]=texDims[tid];if(ww<=0||hh<=0)return out;
     double uu=(side?1-e.u:e.u)*L.len+sd.xoff;uu=fmod(uu,ww);if(uu<0)uu+=ww;
     double ratio=(dv.y*L.dy+dv.x*L.dx)/(dv.x*L.dy-dv.y*L.dx);
     // q=(dy,-dx), cross(q,L)/cross(d,L). Actual source orientation
     // sets signed horizontal texture derivative; depth varies with x.
     int sign=((side?1:-1)*(dv.x*L.dy-dv.y*L.dx)>=0)?1:-1;
     int v0=(ztop-eye+sd.yoff)%hh;if(v0<0)v0+=hh;
     out.tex=tid;out.u=(int(std::floor(uu/4))*4+2)%ww;out.v=v0;
     out.d=max(1,min(64,(int)nearbyint(e.t/4)));
     out.slope=max(-12,min(12,(int)nearbyint(ratio*2)));out.sign=sign;
     out.light=max(0,min(8,(secs[sec].light+16)/32));return out;
    };
    if(other<0||(L.flags&1)){
     nearDist=min(nearDist,e.t);
     int m=sd.mid;baseId=terminal(r,r.low,r.high,m,phase(m),e.t,rt,rb,255,uvArt(sd.midTex,c0));done=true;break;
    }
    int f1=secs[other].floor,c1=currentCeil(other),door=secs[other].door;
    if(door>=0&&!(gateMask&(1<<door))){
     gateMask|=1<<door;int m=3;state.push_back(door);state.push_back(terminal(r,r.low,r.high,m,phase(m),e.t,rt,rb,door,uvArt(sd.upTex>=0?sd.upTex:sd.midTex,c0)));
    }
    int nt=clamp(srow(c1,eye,e.t)),nb=clamp(srow(f1,eye,e.t));int l2=max(r.low,min(r.high,nt)),h2=max(l2,min(r.high,nb));
    if(l2>r.low){nearDist=min(nearDist,e.t);r.upperMask|=span(r.low,l2);if(r.upperTop==R){r.upperTop=r.low;r.upperBot=l2;}}
    if(r.high>h2){nearDist=min(nearDist,e.t);r.lowerMask|=span(h2,r.high);if(r.stepTop==R){r.stepTop=h2;r.stepBot=r.high;}}
    r.low=l2;r.high=h2;sec=other;
   }
   if(!done){
    for(int k=max(HOR,r.low);k<r.high;k++)r.floorCat[k]=secs[sec].surf;
    baseId=terminal(r,HOR,HOR,0,0,10000,HOR,HOR,255,Art{});
   }
   state.insert(state.begin(),baseId);return state;
 };
 auto geometry=[&](int id){auto&p=profs[id];int top=p[0]>>5,bot=(p[0]&31)+1,mask=p[9];uint64_t b=0;for(int r=0;r<R;r++){int v=(mask&(1<<r))||(p[6]<=r&&r<p[7])?3:(r<top?2:r>=bot?1:3);b|=uint64_t(v)<<(2*r);}return b;};
 auto mismatch=[&](uint64_t a,uint64_t b){uint64_t x=a^b;return __builtin_popcountll((x|(x>>1))&0x555555555ULL);};
 vector<array<int,5>>patches;map<array<int,5>,int>patchIds;vector<uint32_t>phaseMap;vector<int>patchFreq,patchBenefit;
 struct Hold{uint32_t center,patch,phase;uint64_t truth;};vector<Hold>hold;
 long long rays=0,gates=0,empty=0,phaseEligible=0,phaseCandidates=0,holdBase=0,holdPhase=0,holdTotal=0;
 for(int pos=0;pos<(int)g.size();pos++){
  if(!reach[pos])continue;int x=pos%S,y=pos/S,start=gridSec[pos];if(start<0||start>=(int)secs.size())return 4;double wx=ox+32*(x+.5),wy=oy-32*(y+.5);
  ptr[pos]=rle.size();vector<std::pair<int,int>>rr;int prev=-1;
  for(int a=0;a<256;a++){
   rays++;double nearDist=1e9;auto state=cast(wx,wy,start,a,nearDist);
   if(state.size()>1)gates++;
   int patch=0;
   if(state.size()==1&&nearDist<320){
    phaseEligible++;array<int,5> variant{};variant[0]=state[0];bool ok=true;int benefit=0;
    for(int i=0;i<4;i++){
     double xx=wx+(i&1?8:-8),yy=wy-(i&2?8:-8);int sec=sector(xx,yy);double nt=1e9;auto st=cast(xx,yy,sec,a,nt);
     if(st.size()!=1){ok=false;break;}variant[i+1]=st[0];benefit+=mismatch(geometry(st[0]),geometry(state[0]));
    }
    if(ok&&benefit>0){
     auto it=patchIds.find(variant);
     if(it==patchIds.end()){patch=patches.size()+1;patchIds[variant]=patch;patches.push_back(variant);patchFreq.push_back(0);patchBenefit.push_back(0);}else patch=it->second;
     patchFreq[patch-1]++;phaseCandidates++;
     // Test independent offsets distinct from both the +/-8 anchors and
     // held-out +/-4, +/-12 positions. Rotate the offsets per angular ray
     // so records need positive benefit over the interior rather than
     // large changes at a possibly unstable doorway.
     int gain=0;
     for(int i=0;i<4;i++){
      int dx=(((pos*13+a*7+i*3)&2)?11:6)*(i&1?1:-1),dy=(((pos*11+a*17+i*5)&2)?6:11)*(i&2?1:-1);
      double xx=wx+dx,yy=wy-dy,nt=1e9;auto st=cast(xx,yy,sector(xx,yy),a,nt);
      if(st.size()!=1){gain-=R;continue;}
      auto truth=geometry(st[0]);gain+=mismatch(geometry(state[0]),truth)-mismatch(geometry(variant[i+1]),truth);
     }
     patchBenefit[patch-1]+=gain;
    }
    // A disjoint deterministic subcell grid at +/-12 and +/-4 source
    // units (not the fitted quarter-cell origins). Sample only static rays.
    if(ok&&((uint64_t(pos)*2654435761u+uint64_t(a)*2246822519u)&127)==0){
     for(int iy=0;iy<4;iy++)for(int ix=0;ix<4;ix++){
      double xx=wx+(ix*8-12),yy=wy-(iy*8-12);double nt=1e9;auto actual=cast(xx,yy,sector(xx,yy),a,nt);if(actual.size()!=1)continue;
      int phase=(ix==1&&iy==1)?0:(ix>=2?1:0)+(iy>=2?2:0)+1;uint64_t truth=geometry(actual[0]);hold.push_back({(uint32_t)state[0],(uint32_t)patch,(uint32_t)phase,truth});
      holdBase+=mismatch(geometry(state[0]),truth);holdPhase+=mismatch(geometry(patch?variant[phase]:state[0]),truth);holdTotal+=R;
     }
    }
   }
   phaseMap.push_back(patch);
   int id;auto it=stateids.find(state);if(it!=stateids.end())id=it->second;else{id=states.size();stateids[state]=id;states.push_back(state);}if(id!=prev){rr.push_back({a,id});prev=id;}
  }
  for(size_t j=0;j<rr.size();j++){int id=rr[j].second,end=j+1<rr.size()?rr[j+1].first-1:255;rle.push_back(end);rle.push_back(id&255);rle.push_back((id>>8)&255);rle.push_back((id>>16)&255);}
 }
 // Prune to a broad globally weighted raw shortlist; final compressed
 // phase record selection is a later packing decision.
 vector<int> order(patches.size());iota(order.begin(),order.end(),0);sort(order.begin(),order.end(),[&](int a,int b){long long aa=patchBenefit[a],bb=patchBenefit[b];return aa==bb?a<b:aa>bb;});if(order.size()>8192)order.resize(8192);
 vector<int> patchRemap(patches.size()+1);vector<array<int,5>>chosen;vector<int>chosenFreq;
 vector<int> chosenGain;for(int i:order){if(patchBenefit[i]<=0)continue;chosenGain.push_back(patchBenefit[i]);patchRemap[i+1]=chosen.size()+1;chosen.push_back(patches[i]);chosenFreq.push_back(patchFreq[i]);}
 for(auto&m:phaseMap)m=patchRemap[m];
 vector<int> used(profs.size());for(auto&s:states){used[s[0]]=1;for(size_t j=2;j<s.size();j+=2)used[s[j]]=1;}
 for(auto&z:chosen)for(int id:z)used[id]=1;
 vector<int> remap(profs.size(),-1);vector<vector<int>>np;for(size_t i=0;i<profs.size();i++)if(used[i]){remap[i]=np.size();np.push_back(profs[i]);}
 for(auto&s:states){s[0]=remap[s[0]];for(size_t j=2;j<s.size();j+=2)s[j]=remap[s[j]];}
 for(auto&z:chosen)for(int&id:z)id=remap[id];
 for(auto&h:hold){h.center=remap[h.center];h.patch=patchRemap[h.patch];}
 profs.swap(np);
 cout<<"{\"cells\":"<<q.size()<<",\"directions\":"<<rays<<",\"profiles\":"<<profs.size()<<",\"states\":"<<states.size()<<",\"rle_bytes\":"<<rle.size()<<",\"gate_directions\":"<<gates<<",\"phase_eligible\":"<<phaseEligible<<",\"raw_phase_candidate_directions\":"<<phaseCandidates<<",\"raw_patch_records\":"<<patches.size()<<",\"shortlisted\":"<<chosen.size()<<",\"raw_holdout_category_errors_center\":"<<holdBase<<",\"raw_holdout_category_errors_all_candidates\":"<<holdPhase<<",\"raw_holdout_sample_rows\":"<<holdTotal<<"}\n";
 ofstream af(p+"/profile-rle.bin",ios::binary);af.write((char*)rle.data(),rle.size());ofstream pf(p+"/profile-ptr.txt");for(int v:ptr)pf<<v<<"\n";ofstream ff(p+"/profiles.txt");for(auto&v:profs){for(int k:v)ff<<k<<" ";ff<<"\n";}ofstream sf(p+"/states.txt");for(auto&v:states){for(int k:v)sf<<k<<" ";sf<<"\n";}
 ofstream pa(p+"/patchmap32.bin",ios::binary);pa.write((char*)phaseMap.data(),phaseMap.size()*4);ofstream ps(p+"/phase-patterns.txt");for(auto&v:chosen){for(int id:v)ps<<id<<" ";ps<<"\n";}
 ofstream gain(p+"/phase-gain.txt");for(int x:chosenGain)gain<<x<<"\n";
 ofstream ho(p+"/phase-holdout.txt");for(auto&h:hold)ho<<h.center<<" "<<h.patch<<" "<<h.phase<<" "<<h.truth<<"\n";
}
