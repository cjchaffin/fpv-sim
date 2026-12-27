#pragma once
// Only structured, bounded simulator settings. No text input or hardware bridge.
#include "bf_flight.h"
#include <array>
#include <string>

namespace northbank {
using Tune = std::array<int,23>;
inline Tune values(const bf_settings &s) {
    Tune a{};
    for(int i=0;i<3;++i) {
        a[i]=s.rc_rate[i]; a[3+i]=s.srate[i]; a[6+i]=s.expo[i];
        a[9+i]=s.p[i]; a[12+i]=s.i[i]; a[15+i]=s.d[i]; a[18+i]=s.f[i];
    }
    a[21]=s.warning_cv; a[22]=s.critical_cv;
    return a;
}
inline bool valid(const Tune &a) {
    for (int i=0;i<21;++i) {
        constexpr int hi[]={180,180,100,200,200,200,250};
        if(a[i]<(i<6?1:0) || a[i]>hi[i/3]) return false;
        if(i<3 && a[i]>a[i+3]) return false;
    }
    return a[22]>=280 && a[21]>a[22] && a[21]<=390;
}
inline std::string commands(const Tune &a) {
    if(!valid(a))return {};
    std::string r="set rates_type = ACTUAL\n";
    auto put=[&](std::string key,int value){
        r+="set "+key+" = "+std::to_string(value)+"\n";
    };
    for(int i=0;i<3;++i){
        const std::string axis=i==0?"roll":i==1?"pitch":"yaw";
        put(axis+"_rc_rate",a[i]); put(axis+"_srate",a[i+3]); put(axis+"_expo",a[i+6]);
        put("p_"+axis,a[i+9]); put("i_"+axis,a[i+12]);
        put("d_"+axis,a[i+15]); put("f_"+axis,a[i+18]);
    }
    put("vbat_warning_cell_voltage",a[21]);
    put("vbat_min_cell_voltage",a[22]);
    return r;
}
#ifdef BF_STATIC
int apply_memory(const Tune &t);
#endif
}
