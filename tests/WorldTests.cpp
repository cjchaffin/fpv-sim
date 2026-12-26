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
}
