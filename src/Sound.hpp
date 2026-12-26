#pragma once
#include "flight/Flight.hpp"
#include <array>
#include <cstdint>
#include <cmath>

namespace kiln {
// Engine-independent, deterministic four-voice rotor and contact synthesizer.
// Frequencies track mechanical RPM, rather than pilot throttle or camera velocity.
class Rotors {
    std::array<double,4> phase{},speed{};
    double wash{},bump{},tone{},air{},volume{},noiseLow{};
    std::uint32_t rng{0x80952ee1u};
    double noise(){
        rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
        return (double(rng)/2147483648.)-1.;
    }
public:
    void reset(){*this=Rotors{};}
    void strike(double amount){bump=std::max(bump,std::min(1.,amount/9.));}
    std::array<float,2> next(const flight::Model& model,double hz,bool audible) {
        const auto& s=model.state;
        const double dt=1./hz;
        volume+=(double(audible)-volume)*(125.*dt);
        double left=0,right=0;
        for(int j=0;j<4;j++){
            speed[j]+=(s.rpm[j]-speed[j])*(225.*dt);
            const double rpm=std::max(0.,speed[j]);
            const double power=std::min(rpm/31000.,1.);
            const double amp=std::sqrt(power)*(.46+.54*power);
            phase[j]+=rpm*(dt/60.);
            phase[j]-=std::floor(phase[j]);
            const double p=phase[j]*(2*flight::pi);
            const double blade=p*model.config.blades;
            const double v=amp*(.20*std::sin(p)+.51*std::sin(blade)
                +.19*std::sin(blade*2+.8)+.08*std::sin(blade*3-.45)+.055*std::sin(p*7));
            left+=v*(j<2?.12:.18);right+=v*(j<2?.18:.12);
        }
        const double hiss=noise();
        wash+=(hiss-wash)*std::min(1.,dt*7000.);
        noiseLow+=(hiss-noiseLow)*dt*550.;
        air+=(std::min(1.,s.velocity.length()/41.)-air)*dt*33.;
        tone+=dt*(52.+64.*bump);
        tone-=std::floor(tone);
        const double contact=bump*(.39*std::sin(tone*2*flight::pi)+.2*wash+.26*hiss*bump);
        bump*=1.-dt*19.;
        const double mix=air*(.15*wash+.84*noiseLow)+contact
            +.12*wash*(speed[0]+speed[1]+speed[2]+speed[3])/110000.;
        auto clip=[&](double x){return float(std::clamp((x+mix)*volume,-.95,.95));};
        return {clip(left),clip(right)};
    }
};
} // namespace kiln
