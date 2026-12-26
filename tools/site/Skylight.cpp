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
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace sky {
// KL02 stores texture sizes. The map and shader supply the horizontal span.
// Double the grid width at each harbour expansion to retain 2 m sky texels.
constexpr int baseSide=512, levels=40, subdivisions=4, pad=64*subdivisions;
constexpr int defaultSpan=512, outerSpan=2048, longSpan=4096, rays=64;
int horizontalSpan(int argc,char** argv){
    if(argc==3)return defaultSpan;
    if(argc==4){
        const std::string span(argv[3]);
        if(span=="512")return defaultSpan;
        if(span=="1024")return 1024;
        if(span=="2048")return outerSpan;
        if(span=="4096")return longSpan;
    }
    throw std::runtime_error("Expected input.site output-light.site [512|1024|2048|4096]");
}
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
        // Reject malformed projections before converting pixel bounds to int.
        // Even the steepest ray scales a coordinate by < 4*(1+sqrt(127)).
        constexpr float limit=float(std::numeric_limits<int>::max())/64.f;
        for(const auto& v:p){
            if(!(std::abs(v.x)<limit&&std::abs(v.y)<limit&&std::abs(v.z)<limit))
                throw std::runtime_error("Geometry coordinate");
        }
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
template<int side> struct View {
    static constexpr int apron=side*subdivisions, stride=apron+2*pad;
    static constexpr int origin=(side-baseSide)*subdivisions/2;
    static constexpr size_t coarse=side*side*levels, total=coarse+2*apron*apron;
    // Limit wider grids to four workers. Each 4096 m worker uses
    // 361.25 MiB of raster and 288 MiB of counts.
    static constexpr int jobs=side==baseSide?8:4;
    static Bytes bake(const Scene& scene,int span);
    const float texelsPerMetre;
    const bool coverEdges;
    float dx=0,dz=0;
    int shiftX=0,shiftZ=0;
    std::vector<float> top;
    std::vector<uint8_t> near_floor;
    explicit View(int span):texelsPerMetre(float(apron)/span),coverEdges(span!=defaultSpan),
        top(stride*stride),near_floor(stride*stride){}
    // Shear in metres, then convert X and Z to fine texels. Elevations,
    // occlusion thresholds and the sample heights below stay in metres.
    V project(V p)const{
        // Anchor the arithmetic to the original 1024 m field. Extend the
        // integer window in both directions without rounding projected vertices.
        constexpr int baseStride=stride-2*origin;
        return {(p.x+dx*p.y)*texelsPerMetre+baseStride*.5f-.5f,p.y,
                (p.z+dz*p.y)*texelsPerMetre+baseStride*.5f-.5f};
    }
    void cast(const Triangle& f){
        V a=project(f.a),b=project(f.b),c=project(f.c);
        int x0=std::max(shiftX,int(std::ceil(std::min({a.x,b.x,c.x}))));
        int x1=std::min(shiftX+stride-1,int(std::floor(std::max({a.x,b.x,c.x}))));
        int z0=std::max(shiftZ,int(std::ceil(std::min({a.z,b.z,c.z}))));
        int z1=std::min(shiftZ+stride-1,int(std::floor(std::max({a.z,b.z,c.z}))));
        if(x1<x0||z1<z0)return;
        float ux=b.x-a.x,uz=b.z-a.z,vx=c.x-a.x,vz=c.z-a.z;
        float det=ux*vz-uz*vx;
        if(std::abs(det)<1.e-7f)return;
        float inv=1.f/det;
        for(int z=z0;z<=z1;++z){
            const int row=(z-shiftZ)*stride;
            for(int x=x0;x<=x1;++x){
                float u=((x-a.x)*vz-(z-a.z)*vx)*inv;
                float v=(ux*(z-a.z)-uz*(x-a.x))*inv;
                if(u>=-.00001f&&v>=-.00001f&&u+v<=1.00001f){
                    float y=a.y+u*(b.y-a.y)+v*(c.y-a.y);
                    const int index=row+(x-shiftX);
                    top[index]=std::max(top[index],y);
                    if(y>.203f&&y<1.45f)near_floor[index]=1;
                }
            }
        }
    }
    void expose(Bytes& counts,int beginLayer,int endLayer){
        // Even a narrow aperture should read as daylight. Accumulate a
        // cosine-weighted estimate with a small near-surface bias.
        // Layer -1 samples the two fine floor planes.
        for(int layer=beginLayer;layer<endLayer;++layer){
            const bool floor=layer<0;
            const float y=floor?.19f:layer+.5f;
            const float cut=y+(floor?.013f:.22f);
            const int size=floor?apron:side,step=floor?1:subdivisions;
            int x0=pad-origin+int(std::floor(dx*y*texelsPerMetre+step*.5f))-shiftX;
            int z0=pad-origin+int(std::floor(dz*y*texelsPerMetre+step*.5f))-shiftZ;
            if(coverEdges&&(std::min(x0,z0)<0||std::max(x0,z0)+(size-1)*step>=stride))
                throw std::runtime_error("Incomplete sky coverage");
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
    void band(const Scene& scene,Bytes& counts,int beginLayer,int endLayer,float centre){
        // Slide the buffer window by whole texels. Keep triangle arithmetic
        // in the original coordinates so overlap samples round identically.
        shiftX=int(std::round(dx*centre*texelsPerMetre))-origin;
        shiftZ=int(std::round(dz*centre*texelsPerMetre))-origin;
        std::fill(top.begin(),top.end(),0.f);
        std::fill(near_floor.begin(),near_floor.end(),uint8_t{0});
        for(const auto& f:scene)cast(f);
        expose(counts,beginLayer,endLayer);
    }
    Bytes trace(const Scene& scene,int slot){
        Bytes occluded(total);
        for(int i=slot;i<rays;i+=jobs){
            const double a=i*2.39996322972865332;
            const double slope=std::sqrt((i+.5)/(rays-i-.5));
            dx=float(std::cos(a)*slope);
            dz=float(std::sin(a)*slope);
            // At 2 texels/m a grazing ray can leave the padded image at high
            // elevations. Two centred passes cover those directions using
            // the same buffers. Even the steepest shift fits the 256 texel
            // margin (10 m * sqrt(127) * 2 texels/m < 226 texels).
            const float reach=std::max(std::abs(dx),std::abs(dz))*(levels-.5f)*texelsPerMetre;
            if(coverEdges&&reach>pad-1){
                band(scene,occluded,-1,levels/2,levels*.25f);
                band(scene,occluded,levels/2,levels,levels*.75f);
            }else{
                band(scene,occluded,-1,levels,0);
            }
        }
        return occluded;
    }
};
template<int side> Bytes View<side>::bake(const Scene& scene,int span){
    std::array<std::future<Bytes>,jobs> results;
    for(int slot=0;slot<jobs;++slot)
        results[slot]=std::async(std::launch::async,[&scene,slot,span](){return View(span).trace(scene,slot);});
    Bytes sum=results[0].get();
    for(int slot=1;slot<jobs;++slot){
        Bytes c=results[slot].get();
        for(size_t i=0;i<total;++i)sum[i]+=c[i];
    }
    for(auto& v:sum)v=uint8_t(255-(255*v+rays/2)/rays);
    // Filter the fine samples just enough to avoid stair steps on diagonals.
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
        const int span=horizontalSpan(argc,argv);
        std::ifstream f(argv[1],std::ios::binary);
        const auto scene=read(f);
        const uint32_t side=span==longSpan?4*baseSide:span==outerSpan?2*baseSide:baseSide;
        const uint32_t apron=side*subdivisions;
        auto sky=side==4*baseSide?View<4*baseSide>::bake(scene,span):
                 side==2*baseSide?View<2*baseSide>::bake(scene,span):View<baseSide>::bake(scene,span);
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
