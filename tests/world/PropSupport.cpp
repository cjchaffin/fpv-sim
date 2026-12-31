// Finite landing patches, tilted contacts and individual rotor strikes.
// This test exercises the shared solver with synthetic geometry only.
#include "../../src/world/Collision.hpp"
#include <cstdio>
#include <cstdlib>

namespace {
using namespace flight;
using kiln::World;
int checks{};
void require(bool ok,const char* reason) {
    if (!ok) {
        std::fprintf(stderr,"PROP_SUPPORT FAIL %s\n",reason);
        std::exit(1);
    }
    ++checks;
}

World horizontal(double y) {
    World result;
    result.add({-1,y,-1},{1,y,-1},{1,y,1});
    result.add({1,y,1},{-1,y,1},{-1,y,-1});
    result.bake();
    return result;
}

World panel(double z) {
    World result;
    result.add({0,-.035,z-.004},{0,.035,z-.004},{0,.035,z+.004});
    result.add({0,.035,z+.004},{0,-.035,z+.004},{0,-.035,z-.004});
    result.bake();
    return result;
}

// End the first sweep 0.1 mm clear, then move 0.1 mm into the
// intended surface. Gravity and drive are deliberately held out of this
// one-contact probe. Preserve the incoming velocity for the impulse test.
double sweep(const World& world,Model& m,Vec3 contact,Vec3 direction) {
    auto& s=m.state;
    const Vec3 start=contact-direction*.00030;
    s.velocity=direction*.2;
    s.position=start+s.velocity*dt;
    require(world.resolve(m,start,s.attitude)==0,"premature contact");
    const Vec3 next=s.position;
    s.position+=s.velocity*dt;
    return world.resolve(m,next,s.attitude);
}

void level(const Config& c,double depth) {
    const auto floor=horizontal(0);
    Model m(c);
    m.primeHover();
    const Motors rpm=m.state.rpm;
    const double impact=sweep(floor,m,{0,depth+c.cg.y,0},{0,-1,0});
    require(std::abs(impact-.2)<1e-10,"first support must be the hull");
    require(m.state.omega.length()<1e-10 && m.state.velocity.length()<1e-10,"centered landing torque");
    require(m.state.rpm==rpm,"level landing cost rotor speed");
    require(std::abs(m.state.position.y-depth-c.cg.y-.000001)<1e-10,"support height");
    require(std::abs(m.state.specificForce.y-gravity-.2/dt)<1e-8,"landing IMU impulse");
    if (c.propInches>=5.1)
        require(std::abs(depth-c.propInches*.0127-.00023)<1e-10,"230 micron hull margin");
}

void hull_edges(const Config& c,double depth) {
    // Only the body can reach this slim wall midway between the hubs.
    for (double side:{-1.,1.}) {
        Model m(c);
        require(std::abs(sweep(panel(0),m,{-side*.073,0,0},{side,0,0})-.2)<1e-10,"side reach changed");
    }
    Model roof(c);
    require(std::abs(sweep(horizontal(0),roof,{0,c.cg.y-.081,0},{0,1,0})-.2)<1e-10,"roof reach changed");
    // Approach the origin, the nearest vertex of a small triangular shelf.
    // Neither the infinite plane nor the rotors should trigger the collision.
    World corner;
    corner.add({0,0,0},{.012,0,0},{0,0,.012});
    corner.bake();
    Model m(c);
    Vec3 normal=Vec3{-.17,1,-.17}.normalized();
    const Vec3 p=normal*.073-Vec3{0,.073-depth,0}+c.cg;
    require(std::abs(sweep(corner,m,p,-normal)-.2)<1e-9,"corner support missed");
    // Some incident momentum becomes rotation about the offset contact.
    require((m.state.velocity+normal*.2).dot(normal)>.19 && m.state.velocity.length()<.02,
            "corner impulse direction");
}

void tilted(const Config& c,int index) {
    const auto floor=horizontal(0);
    Model m(c);
    m.primeHover();
    auto& s=m.state;
    const Motors rpm=s.rpm;
    const Vec3 hub=m.motorLocation(index);
    s.attitude=Quat::axisAngle({1,0,0},std::copysign(.12,hub.z))*
               Quat::axisAngle({0,0,1},std::copysign(.08,-hub.x));
    const Vec3 offset=s.attitude.rotate(hub-c.cg);
    const double y=c.propInches*.0127-offset.y;
    for (int j=0;j<4;++j) if (j!=index)
        require(s.attitude.rotate(m.motorLocation(j)-c.cg).y>offset.y+.005,"wrong low corner");
    require(std::abs(sweep(floor,m,{0,y,0},{0,-1,0})-.2)<1e-9,"tilted rotor support");
    const Vec3 moment=s.attitude.inverseRotate(offset.cross({0,1,0}));
    require(s.omega.dot(moment)>0,"tilted normal impulse must turn the frame");
    require(s.rpm==rpm,"off-equator support slowed blade");
}

void duct(double span,double reference) {
    const double scale=kiln::sceneScale(span,span/reference);
    require(scale==span/reference,"catalog scale");
    Config c;
    c.wheelbaseM=reference;
    c.propInches=3.;
    Model m(c);
    m.primeHover();
    auto& s=m.state;
    const auto rpm=s.rpm;
    const double hub=span/std::sqrt(8.);
    const double width=hub+.0428*scale;
    const World wall=panel(hub);
    // Pass with 0.1 mm clearance, then cross the outside of the ring.
    s.velocity={.2,0,0};
    Vec3 from={-width-.0003,0,0};
    s.position=from+s.velocity*dt;
    require(wall.resolve(m,from,s.attitude,scale)==0,"duct clearance");
    from=s.position;
    s.position+=s.velocity*dt;
    require(wall.resolve(m,from,s.attitude,scale)>0,"duct hit");
    require(s.rpm==rpm,"stationary guard hit spinning blade");
    const World floor=horizontal(0.);
    s.velocity={0,-.2,0};
    from={0,.065*scale+.0003,0};
    s.position=from+s.velocity*dt;
    require(floor.resolve(m,from,s.attitude,scale)==0,"scaled body clearance");
    from=s.position;
    s.position+=s.velocity*dt;
    require(floor.resolve(m,from,s.attitude,scale)>0,"scaled body hit");
}

void rotor(Config c,int index,bool out) {
    c.propsOut=out;
    Model m(c);
    m.primeHover();
    auto& s=m.state;
    const Motors rpm=s.rpm;
    const Vec3 hub=m.motorLocation(index)-c.cg;
    const double side=std::copysign(1.,hub.x);
    const Vec3 p={-hub.x-side*c.propInches*.0127,-hub.y,0};
    const World wall=panel(hub.z);
    // The edge crosses the wall halfway through one 1 ms step.
    const Vec3 from=p-Vec3{side*.002,0,0};
    s.velocity={side*4,0,0};
    s.position=from+s.velocity*dt;
    const double impact=wall.resolve(m,from,s.attitude);
    require(std::abs(impact-4.)<1e-9,"side strike speed");
    for (int j=0;j<4;++j)
        require(j==index ? s.rpm[j]>=0 && s.rpm[j]<rpm[j] : s.rpm[j]==rpm[j],"rotor isolation");
}
}

int main() {
    duct(.065,.140);
    duct(.075,.150);
    require(kiln::sceneScale(.225,.5)==1. && kiln::sceneScale(.065,1.)==1., "ignore invalid pairs");
    for (double span:{.235,.242}) for (double prop:{5.,5.1,5.2}) {
        Config c;
        c.wheelbaseM=span;
        c.propInches=prop;
        c.cg={0,.005,0};
        const double depth=prop==5.2?.06627:.065;
        level(c,depth);
        hull_edges(c,depth);
        for (int i=0;i<4;++i) {
            tilted(c,i);
            rotor(c,i,false);
            rotor(c,i,true);
        }
    }
    std::printf("PROP_SUPPORT PASS %d checks\n",checks);
}
