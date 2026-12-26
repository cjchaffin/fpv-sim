#include "world/Collision.hpp"
#include <cstdio>
#include <cstdlib>
using namespace kiln;
void check(bool ok,const char* name){ if(!ok){std::fprintf(stderr,"FAIL %s\n",name);std::exit(1);}}
int main() {
    World w;
    auto wall=[&](double left,double right) {
        w.add({left,-2,0},{right,2,0},{left,2,0});w.add({left,-2,0},{right,-2,0},{right,2,0});
    };
    wall(-2,-.25);wall(.25,2);
    w.add({-30,-2,-30},{-30,-2,30},{30,-2,30});
    w.add({-30,-2,-30},{30,-2,-30},{30,-2,30});
    w.bake();
    check(!w.cast({0,0,4},{0,0,-4},.2).valid(),"open gap");
    for(double sign:{-1.,1.}){
        auto h=w.cast({1,0,5*sign},{1,0,-5*sign},.08);
        check(h.valid() && std::abs(h.t-.492)<1e-8 && h.normal.z*sign>.9999,"fast two sided");
        h=w.cast({.19,0,2*sign},{.19,0,-2*sign},.1);
        check(h.valid() && std::abs(h.t-.48)<1e-7 && h.normal.x<-.5,"grazing edge");
        check(w.cast({.23,2.02,2*sign},{.23,2.02,-2*sign},.05).valid(),"vertex");
    }
    check(!w.cast({.18,0,2},{.18,0,-2},.065).valid(),"beyond graze");
    check(std::abs(w.height({0,3,0},10)-5)<1e-7,"height");
    flight::Model m;
    m.reset({0,2,3});
    double peak=0;
    for(int i=0;i<1800;i++){
        auto p=m.state.position;auto q=m.state.attitude;
        m.step({},{}); peak=std::max(peak,w.resolve(m,p,q));
        check(m.state.position.y>-1.936,"blocked floor");
    }
    check(peak>6 && std::abs(m.state.position.y+1.935)<.0001,"impact then settle");
    std::printf("CONTACT PASS floor=%.6f impact=%.2f m/s\n",m.state.position.y,peak);
    m.reset({0,-1.934,3});
    const auto prev=m.state.attitude;
    m.state.omega={0,0,-24};
    m.state.attitude=Quat::axisAngle({0,0,-1},.024);
    const double strike=w.resolve(m,m.state.position,prev);
    check(strike>1.85 && m.state.velocity.y>.15 && m.state.omega.z>-23,"pure rotation tip strike");
    std::printf("ROTATION PASS tip=%.3f omega=%.3f\n",strike,m.state.omega.z);
    World rim;
    rim.add({0,.96,-.12},{0,1.04,-.04},{0,1.04,-.12});
    rim.add({0,.96,-.12},{0,.96,-.04},{0,1.04,-.04});
    rim.bake();
    double drift[2]{};
    for(int direction=0;direction<2;++direction){
        m.config.propsOut=direction!=0;
        m.reset({-.14632,1,0});m.primeHover();
        m.state.velocity={4,0,0};
        const auto origin=m.state.position;
        const auto attitude=m.state.attitude;
        const flight::Controls hold{0,0,0,m.hoverThrottle(),true};
        m.step(hold);
        const auto speeds=m.state.rpm;
        const auto impact=rim.resolve(m,origin,attitude);
        drift[direction]=m.state.velocity.z;
        const double post=m.state.rpm[1];
        std::printf("RIM strike=%.2f m/s FR=%.0f to %.0f rpm drift=%.4f m/s\n",
            impact,speeds[1],post,drift[direction]);
        check(impact>3.9&&post<speeds[1]*.25&&post>=0,"right-front rim slows");
        for(int j:{0,2,3})check(speeds[j]==m.state.rpm[j],"other rotors isolated");
        const flight::Motors duty{.43,.43,.43,.43};
        for(int j=0;j<90;++j)m.step(hold,{},&duty);
        check(m.state.rpm[1]>post+1000,"struck rotor spins back up");
        m.reset({-.14632,1,0});
        for(auto value:m.state.rpm)check(value==0.,"reset clears rim response");
    }
    // The off-centre wall impulse itself produces yaw and sliding friction.
    // Compare to a stationary blade, not a zero-deflection reference.
    m.reset({-.14632,1,0});
    m.state.velocity={4,0,0};
    const auto controlStart=m.state.position;
    m.state.position.x+=4*flight::dt;
    rim.resolve(m,controlStart,m.state.attitude);
    const double control=m.state.velocity.z;
    std::printf("RIM zero-rpm drift=%.4f m/s\n",control);
    check(std::abs(drift[0]-drift[1])>.15,"prop rotation changes strike deflection");
    check((drift[0]-control)*(drift[1]-control)<=0,"blade contribution reverses");
    m.reset({0,-1.93,4});m.primeHover();
    m.state.velocity={0,-7,0};
    const auto floorStart=m.state.position;
    const auto flat=m.state.attitude;
    m.step({0,0,0,m.hoverThrottle(),true});
    const auto airborne=m.state.rpm;
    check(w.resolve(m,floorStart,flat)>6.9,"level landing");
    check(airborne==m.state.rpm,"floor does not grab rotors");
}
