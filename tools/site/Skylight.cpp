// Offline sky visibility for the static architecture. Rasterise from 64
// directions on the upper hemisphere into sheared XZ planes. A single pass
// answers all the sample heights, without a dependency on a particular GPU.
// Outside the baked region the shader fades to open air.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <future>
#include <stdexcept>
#include <string>
#include <vector>

namespace sky {
constexpr int side=512, levels=40, density=4, apron=side*density;
constexpr int pad=64*density, stride=apron+2*pad;
constexpr int rays=64, jobs=8;
constexpr size_t coarse=side*side*levels, total=coarse+2*apron*apron;
using Bytes=std::vector<uint8_t>;
struct V {float x,y,z;};
struct Triangle {V a,b,c;};
using Scene=std::vector<Triangle>;
uint32_t number(std::ifstream& f){
    uint32_t v;
    f.read(reinterpret_cast<char*>(&v),4);
    return v;
}
Scene read(std::ifstream& f){
    f.exceptions(std::ios::badbit|std::ios::failbit);
    if(number(f)!=0x3350464b)throw std::runtime_error("Expected KFP3");
    f.seekg(number(f),std::ios::cur);
    Scene scene;
    scene.reserve(440000);
    auto groups=number(f);
    if(groups>5000)throw std::runtime_error("Group count");
    for(uint32_t i=0;i<groups;++i){
        auto len=number(f);
        if(!len||len>96)throw std::runtime_error("Material name");
        std::string material(len,' ');
        f.read(material.data(),len);
        auto n=number(f),count=number(f),solid=number(f);
        if(n>10000000||solid>count||count>30000000||solid%3)throw std::runtime_error("Geometry size");
        if(!solid||material=="yard"||material=="wild"||material=="bark"){
            f.seekg(n*48ull+4ull*count,std::ios::cur);
            continue;
        }
        std::vector<V> p(n);
        static_assert(sizeof(V)==12);
        f.read(reinterpret_cast<char*>(p.data()),n*12ull);
        f.seekg(n*36ull,std::ios::cur);
        std::vector<uint32_t> idx(solid);
        f.read(reinterpret_cast<char*>(idx.data()),solid*4ull);
        f.seekg((count-solid)*4ull,std::ios::cur);
        for(uint32_t j=0;j<solid;j+=3){
            Triangle t{p.at(idx[j]),p.at(idx[j+1]),p.at(idx[j+2])};
            if(std::max({t.a.y,t.b.y,t.c.y})>.203f)scene.push_back(t);
        }
    }
    return scene;
}
struct View {
    float dx,dz;
    std::vector<float> top;
    std::vector<uint8_t> near_floor;
    View():dx(0),dz(0),top(stride*stride),near_floor(stride*stride){}
    V project(V p)const{
        return {(p.x+dx*p.y)*density+stride*.5f-.5f,p.y,
                (p.z+dz*p.y)*density+stride*.5f-.5f};
    }
    void cast(const Triangle& f){
        V a=project(f.a),b=project(f.b),c=project(f.c);
        int x0=std::max(0,int(std::ceil(std::min({a.x,b.x,c.x}))));
        int x1=std::min(stride-1,int(std::floor(std::max({a.x,b.x,c.x}))));
        int z0=std::max(0,int(std::ceil(std::min({a.z,b.z,c.z}))));
        int z1=std::min(stride-1,int(std::floor(std::max({a.z,b.z,c.z}))));
        if(x1<x0||z1<z0)return;
        float ux=b.x-a.x,uz=b.z-a.z,vx=c.x-a.x,vz=c.z-a.z;
        float det=ux*vz-uz*vx;
        if(std::abs(det)<1.e-7f)return;
        float inv=1.f/det;
        for(int z=z0;z<=z1;++z){
            float* row=top.data()+z*stride;
            for(int x=x0;x<=x1;++x){
                float u=((x-a.x)*vz-(z-a.z)*vx)*inv;
                float v=(ux*(z-a.z)-uz*(x-a.x))*inv;
                if(u>=-.00001f&&v>=-.00001f&&u+v<=1.00001f){
                    float y=a.y+u*(b.y-a.y)+v*(c.y-a.y);
                    row[x]=std::max(row[x],y);
                    if(y>.203f&&y<1.45f)near_floor[z*stride+x]=1;
                }
            }
        }
    }
    void expose(Bytes& counts){
        // Even a narrow aperture should read as daylight. Accumulate a
        // cosine-weighted estimate with a small near-surface bias.
        for(int layer=0;layer<=levels;++layer){
            const bool floor=layer==levels;
            const float y=floor?.19f:layer+.5f;
            const float cut=y+(floor?.013f:.22f);
            const int size=floor?apron:side,step=floor?1:density;
            int x0=pad+int(std::floor(dx*y*density+step*.5f));
            int z0=pad+int(std::floor(dz*y*density+step*.5f));
            int first=std::max(0,(-x0+step-1)/step),end=std::min(size,(stride-x0+step-1)/step);
            auto* dest=counts.data()+(floor?coarse:layer*side*side);
            for(int k=0;k<size;++k){
                const int z=z0+k*step;
                if(z<0||z>=stride)continue;
                const auto* src=top.data()+z*stride;
                for(int j=first;j<end;++j){
                    dest[k*size+j]+=uint8_t(src[x0+j*step]>cut);
                    if(floor)dest[apron*apron+k*size+j]+=near_floor[z*stride+x0+j*step];
                }
            }
        }
    }
    Bytes trace(const Scene& scene,int slot){
        Bytes occluded(total);
        for(int i=slot;i<rays;i+=jobs){
            const double a=i*2.39996322972865332;
            const double slope=std::sqrt((i+.5)/(rays-i-.5));
            dx=float(std::cos(a)*slope);
            dz=float(std::sin(a)*slope);
            std::fill(top.begin(),top.end(),0.f);
            std::fill(near_floor.begin(),near_floor.end(),uint8_t{0});
            for(const auto& f:scene)cast(f);
            expose(occluded);
        }
        return occluded;
    }
};
Bytes bake(const Scene& scene){
    std::array<std::future<Bytes>,jobs> results;
    for(int slot=0;slot<jobs;++slot)
        results[slot]=std::async(std::launch::async,[&scene,slot](){return View().trace(scene,slot);});
    Bytes sum(total);
    for(auto& r:results){
        Bytes c=r.get();
        for(size_t i=0;i<total;++i)sum[i]+=c[i];
    }
    for(auto& v:sum)v=uint8_t(255-(255*v+rays/2)/rays);
    // Filter the 25 cm samples just enough to avoid stair steps on diagonals.
    for(int plane=0;plane<2;++plane){
        auto floor=sum.begin()+coarse+plane*apron*apron;
        Bytes fine(floor,floor+apron*apron);
        for(int k=1;k<apron-1;++k)for(int j=1;j<apron-1;++j){
            const int q=k*apron+j;
            floor[q]=uint8_t((fine[q]*4+fine[q-1]+fine[q+1]+fine[q-apron]+fine[q+apron]+4)/8);
        }
    }
    return sum;
}
}
int main(int argc,char** argv){
    using namespace sky;
    try{
        if(argc!=3)throw std::runtime_error("Pass Northbank.site and Northbank-light.site");
        std::ifstream f(argv[1],std::ios::binary);
        const auto scene=read(f);
        auto sky=bake(scene);
        std::ofstream out(argv[2],std::ios::binary);
        out.exceptions(std::ios::failbit|std::ios::badbit);
        const uint32_t header[]={0x32304c4b,side,levels,apron};
        out.write(reinterpret_cast<const char*>(header),sizeof header);
        out.write(reinterpret_cast<const char*>(sky.data()),sky.size());
        out.close();
        std::printf("Sky %dx%dx%d, apron %dx%d, %d rays through %zu faces\n",
            side,side,levels,apron,apron,rays,scene.size());
        return 0;
    }catch(const std::exception& e){
        std::fprintf(stderr,"Bake failed: %s\n",e.what());
        return 1;
    }
}
