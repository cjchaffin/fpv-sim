#include "Sound.hpp"
#include <cstdio>
int main(){
    flight::Model m;m.reset({0,50,0});
    kiln::Rotors s;
    double sum=0,peak=0,quiet=0,hit=0;
    for(int i=0;i<144000;i++){
        if(i%48==0) m.step({.23,0,0,.43,true});
        if(i==72000) s.strike(15.);
        auto sample=s.next(m,48000,i<96000);
        for(double v:sample) {
            if(!std::isfinite(v))return 1;
            if(i<48000){sum+=v*v;peak=std::max(peak,std::abs(v));}
            if(i>=72000&&i<73500)hit=std::max(hit,std::abs(v));
            if(i>122000)quiet=std::max(quiet,std::abs(v));
        }
    }
    const double rms=std::sqrt(sum/96000.);
    std::printf("rms %.6f peak %.3f impact %.3f muted %.3g\n",rms,peak,hit,quiet);
    return rms<.012 || peak>.94 || quiet>1e-6 || hit<.3;
}
