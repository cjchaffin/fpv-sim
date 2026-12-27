// Static late-sun visibility for Northbank. Build on the asset host only.
// Rasterize in the same orthographic basis as daylight.gdshaderinc. A
// companded R8 height keeps the contact shadow sharp at ground level.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>

namespace {
constexpr int width=4096, height=2048;
struct Point { float x,y,z; };
static_assert(sizeof(Point)==12);
struct Pixel { double u,v,y; };
Pixel project(Point p){
    double x=.743144825*p.x+.669130606*p.z;
    double z=-.669130606*p.x+.743144825*p.z;
    double y=.927183855*p.y-.374606593*z;
    return {(x+384.)*(width/768.)-.5,(y+160.)*(height/384.)-.5,p.y};
}
std::vector<uint8_t> map(width*height);
void draw(Pixel a,Pixel b,Pixel c){
    int x0=std::max(0,int(std::ceil(std::min({a.u,b.u,c.u}))));
    int y0=std::max(0,int(std::ceil(std::min({a.v,b.v,c.v}))));
    int x1=std::min(width-1,int(std::floor(std::max({a.u,b.u,c.u}))));
    int y1=std::min(height-1,int(std::floor(std::max({a.v,b.v,c.v}))));
    double du=b.u-a.u,dv=b.v-a.v,eu=c.u-a.u,ev=c.v-a.v;
    double area=du*ev-dv*eu;
    if(std::abs(area)<1.e-10) return;
    for(int y=y0;y<=y1;++y) for(int x=x0;x<=x1;++x){
        double l=((x-a.u)*ev-(y-a.v)*eu)/area;
        double m=((y-a.v)*du-(x-a.u)*dv)/area;
        if(l<0 || m<0 || l+m>1.) continue;
        double h=a.y+(b.y-a.y)*l+(c.y-a.y)*m;
        if(h<=.025) continue;
        auto &dest=map[y*width+x];
        dest=std::max(dest,static_cast<uint8_t>(std::min(255.,.5+255.*std::sqrt(h/96.))));
    }
}
}
int main(int argc,char **argv){
    if(argc!=3) return 2;
    std::ifstream stream(argv[1],std::ios::binary);
    Point p[3];
    int count=0;
    while(stream.read(reinterpret_cast<char*>(p),sizeof p)){
        for(const auto &q:p)
            if(!(std::abs(q.x)<6000 && std::abs(q.y)<6000 && std::abs(q.z)<6000))return 3;
        draw(project(p[0]),project(p[1]),project(p[2]));
        ++count;
    }
    if(!count || !stream.eof() || stream.gcount())return 4;
    std::ofstream out(argv[2],std::ios::binary);
    out.write(reinterpret_cast<const char*>(map.data()),map.size());
    std::cout<<count<<" sun casters\n";
    return out.good()?0:5;
}
