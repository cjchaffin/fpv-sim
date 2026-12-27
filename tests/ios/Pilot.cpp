// One virtual K5, one fixed-step owner. No dynamic controller, CLI, sockets or file EEPROM.
#include "tests/flight/K5.hpp"
#include "src/world/Collision.hpp"
#include "src/flight/PadRest.hpp"
#include "bf_flight.h"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/godot.hpp>
#include <cmath>
#include "RadioGate.hpp"

using namespace godot;
class KilnPilot final : public RefCounted {
    GDCLASS(KilnPilot, RefCounted)
    flight::Model model{flight::k5()};
    kiln::World site;
    kiln::PadRest rest;
    flight::Vec3 launch{};
    double heading=0;
    bool loaded=false, selected=false;
    bool active=false, armed=false, requested=false;
    unsigned idle=0;
    unsigned bumps=0, cooldown=0;
    static flight::Vec3 metres(Vector3 a) { return {a.x,a.y,a.z}; }
    static Vector3 view(flight::Vec3 a) { return Vector3(real_t(a.x),real_t(a.y),real_t(a.z)); }
protected:
    static void _bind_methods() {
        ClassDB::bind_method(D_METHOD("install_site","triangles"), &KilnPilot::install_site);
        ClassDB::bind_method(D_METHOD("sweep","start","end","radius"), &KilnPilot::sweep);
        ClassDB::bind_method(D_METHOD("select_pad","origin","yaw"), &KilnPilot::select_pad);
        ClassDB::bind_method(D_METHOD("launch_pose"), &KilnPilot::launch_pose);
        ClassDB::bind_method(D_METHOD("restart"), &KilnPilot::restart);
        ClassDB::bind_method(D_METHOD("advance","ticks","sticks","arm"), &KilnPilot::advance);
    }
public:
    ~KilnPilot() { if(active) bf_close(); }
    // Unindexed float32 XYZ in the original KFP3 solid-prefix order. Rendering
    // batches and distance culling never participate in the collision tree.
    int install_site(const PackedVector3Array &triangles) {
        constexpr int count=425480;
        if(active || loaded || triangles.size()!=3*count) return 0;
        const Vector3 *p=triangles.ptr();
        kiln::World pending;
        pending.reserve(count);
        for(int i=0;i<3*count;i+=3){
            for(int j=0;j<3;j++){
                const Vector3 &q=p[i+j];
                if(!q.is_finite() || q.length_squared()>10000.*10000.) return 0;
            }
            pending.add(metres(p[i]),metres(p[i+1]),metres(p[i+2]));
        }
        int n=pending.bake();
        if(n!=count) return 0;
        site=std::move(pending);
        loaded=true;
        return n;
    }
    double sweep(Vector3 p,Vector3 q,double r) const {
        if(!loaded || !p.is_finite() || !q.is_finite() || !std::isfinite(r) || r<0) return -2;
        auto hit=site.cast(metres(p),metres(q),r);
        return hit.valid()?hit.t:-1.;
    }
    bool select_pad(Vector3 origin,double yaw) {
        if(!loaded || armed || requested || !origin.is_finite() || !std::isfinite(yaw)
           || std::abs(origin.x)>255 || std::abs(origin.z)>255 || origin.y<0 || origin.y>183) return false;
        const auto p=metres(origin);
        const flight::Vec3 lift{0,1.45,0};
        const auto body=p+flight::Vec3{0,.008,0};
        if(!site.cast(p,p-flight::Vec3{0,.12,0},0).valid() ||
           site.cast(body,body+lift,.073).valid()) return false;
        const auto rotation=flight::Quat::yaw(yaw);
        for(int i=0;i<4;++i){
            const auto hub=p+rotation.rotate(model.motorLocation(i));
            if(site.cast(hub,hub+lift,model.config.propInches*.0127).valid()) return false;
        }
        // Main.gd adds the CG offset as a Vector3 before crossing the ABI.
        origin.y+=real_t(std::max(0.,model.config.cg.y));
        launch=metres(origin);
        heading=yaw;
        selected=true;
        return true;
    }
    Transform3D launch_pose() const {
        return Transform3D(Basis(Vector3(0,1,0),real_t(-heading)),view(launch));
    }
    bool restart() {
        if(!selected) return false;
        if(!active) active=bf_abi()==1 && bf_open(":demo:",0)==BF_OK;
        idle=bumps=cooldown=0;
        armed=requested=false;
        model.reset(launch,heading);
        rest.reset(true);
        return active && bf_port()==0 && bf_reset()==BF_OK;
    }
    Array advance(int ticks, Vector4 v, bool arm) {
        if(!active || ticks<1 || ticks>100 || !v.is_finite() ||
           v.w<0 || v.w>1 || fabs(v.x)>1 || fabs(v.y)>1 || fabs(v.z)>1) return {};
        if(arm && !requested && (idle<300 || v.w>.03)) return {};
        requested=arm;
        auto &s=model.state;
        double peak=0;
        for(int t=0;t<ticks;++t){
            auto rates=model.ratesDps();
            bf_input in{};
            bf_output out{};
            in.roll=v.x; in.pitch=v.y; in.yaw=v.z; in.throttle=v.w; in.arm=arm;
            for(int i=0;i<3;i++){
                in.gyro_dps[i]=float(rates[i]); in.accel[i]=float(s.specificForce[i]);
                in.position[i]=float(s.position[i]); in.velocity[i]=float(s.velocity[i]);
            }
            in.attitude[0]=float(s.attitude.x); in.attitude[1]=float(s.attitude.y);
            in.attitude[2]=float(s.attitude.z); in.attitude[3]=float(s.attitude.w);
            for(int i=0;i<4;i++) in.rpm[i]=float(s.rpm[i]);
            in.volts=float(s.voltage); in.open_volts=float(model.openCircuit());
            in.amps=float(s.current); in.mah=float(s.usedMah); in.cells=model.config.cells;
            if(bf_step(&in,&out)!=BF_OK || out.clients || out.failsafe ||
               (out.modes&3) || bf_port()) return {};
            idle=arm ? 0 : idle+1;
            armed=arm && out.armed;
            flight::Controls drive{};
            drive.armed=armed;
            drive.throttle=v.w; drive.roll=v.x; drive.pitch=v.y; drive.yaw=v.z;
            model.config.propsOut=out.props_out!=0;
            flight::Motors motors{};
            for(int i=0;i<4;i++){
                if(!(out.motor[i]>=0 && out.motor[i]<=1)) return {};
                motors[i]=armed ? out.motor[i] : 0.;
            }
            const auto start=s.position;
            const auto before=s.attitude;
            flight::Environment env{};
            env.heightAboveSurface=site.height(start,.65);
            rest.beforeStep(model,env,arm || drive.armed);
            model.step(drive,env,&motors);
            const double hit=site.resolve(model,start,before);
            rest.afterStep(model,site,hit);
            peak=std::max(peak,hit);
            if(cooldown) --cooldown;
            if(hit>1 && !cooldown){
                ++bumps;
                cooldown=220;
            }
            if(!std::isfinite(s.position.length()) || !(s.voltage>0) || !(s.soc>0)) return {};
        }
        return Array::make(view(s.position),
            Quaternion(real_t(s.attitude.x),real_t(s.attitude.y),real_t(s.attitude.z),real_t(s.attitude.w)),
            armed,s.voltage,(int64_t)s.tick,idle>=300,view(s.velocity),peak,(int64_t)bumps);
    }
};
static void initialize(ModuleInitializationLevel level){
    if(level==MODULE_INITIALIZATION_LEVEL_SCENE){
        GDREGISTER_CLASS(KilnPilot);
        GDREGISTER_CLASS(KilnCore);
    }
}
static void terminate(ModuleInitializationLevel){}
extern "C" GDExtensionBool GDE_EXPORT kiln_init(GDExtensionInterfaceGetProcAddress proc,
        GDExtensionClassLibraryPtr lib,GDExtensionInitialization *init){
    GDExtensionBinding::InitObject binding(proc,lib,init);
    binding.register_initializer(initialize);
    binding.register_terminator(terminate);
    binding.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
    return binding.init();
}
