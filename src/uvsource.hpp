#pragma once
#include <vector>
#include <array>
#include <fstream>
#include <string>
#include <cmath>
#include <cstdint>
struct SourceUV {
 struct Line {double ax,ay,bx,by,off;};
 std::vector<Line> lines;
 std::vector<uint16_t> cells;
 std::array<double,256> sn{},cs{};
 double x0=0,y0=0;
 explicit SourceUV(const std::string &p){
  std::ifstream o(p+"/texture-origin.txt");o>>x0>>y0;
  std::ifstream f(p+"/walls-uv.txt");Line l;while(f>>l.ax>>l.ay>>l.bx>>l.by>>l.off)lines.push_back(l);
  std::ifstream c(p+"/walluv.bin",std::ios::binary);uint16_t j;while(c.read((char*)&j,2))cells.push_back(j);
  for(int a=0;a<256;a++){double t=a*2*3.141592653589793/256;sn[a]=sin(t);cs[a]=cos(t);}
 }
 int phase4(int x,int y,int xx,int yy,int axis,int a,int mat,int S) const {
  double normal=(axis?std::abs(yy-y):std::abs(xx-x))-.5;
  double t=normal/std::max(.0001,std::abs(axis?sn[a]:cs[a]));
  double wx=x0+32*(x+.5+t*cs[a]),wy=y0-32*(y+.5+t*sn[a]);
  double u=axis?wx:wy;
  size_t i=yy*S+xx;
  if(i<cells.size()&&cells[i]<lines.size()){
   Line l=lines[cells[i]];double vx=l.bx-l.ax,vy=l.by-l.ay,len=std::hypot(vx,vy);
   if(len>0)u=((wx-l.ax)*vx+(wy-l.ay)*vy)/len+l.off;
  }
  // Width of each representative supplied source texture.
  static constexpr int widths[]{128,64,256,64};
  int q=(int)std::floor(4*u/widths[mat]);return (q%4+4)%4;
 }
};
