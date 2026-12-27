// Simulator-only, single owner. No dynamic controller, CLI, sockets or file EEPROM.
#include "tests/flight/K5.hpp"
#include "bf_flight.h"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/godot.hpp>
#include <cmath>
#include "RadioGate.hpp"

using namespace godot;
class KilnPilot final : public RefCounted {
    GDCLASS(KilnPilot, RefCounted)
    flight::Model model{flight::k5()};
    bool active=false, armed=false, requested=false;
    unsigned idle=0;
    static constexpr double pad=.065;
protected:
    static void _bind_methods() {
        ClassDB::bind_method(D_METHOD("restart"), &KilnPilot::restart);
        ClassDB::bind_method(D_METHOD("advance","ticks","sticks","arm"), &KilnPilot::advance);
    }
public:
    ~KilnPilot() { if(active) bf_close(); }
    bool restart() {
        if(!active) active=bf_abi()==1 && bf_open(":demo:",0)==BF_OK;
        idle=0;
        armed=requested=false;
        model.reset({0,pad,0});
        return active && bf_port()==0 && bf_reset()==BF_OK;
    }
    Array advance(int ticks, Vector4 v, bool arm) {
        if(!active || ticks<1 || ticks>100 || !v.is_finite() ||
           v.w<0 || v.w>1 || fabs(v.x)>1 || fabs(v.y)>1 || fabs(v.z)>1) return {};
        if(arm && !requested && (idle<300 || v.w>.03)) return {};
        requested=arm;
        auto &s=model.state;
        for(int t=0;t<ticks;++t){
            auto rates=model.ratesDps();
            bf_input in{};
            bf_output out{};
            in.roll=v.x; in.pitch=v.y; in.yaw=v.z; in.throttle=v.w; in.arm=arm;
            for(int i=0;i<3;i++){
                in.gyro_dps[i]=rates[i]; in.accel[i]=s.specificForce[i];
                in.position[i]=s.position[i]; in.velocity[i]=s.velocity[i];
            }
            in.attitude[0]=s.attitude.x; in.attitude[1]=s.attitude.y;
            in.attitude[2]=s.attitude.z; in.attitude[3]=s.attitude.w;
            for(int i=0;i<4;i++) in.rpm[i]=s.rpm[i];
            in.volts=s.voltage; in.open_volts=model.openCircuit();
            in.amps=s.current; in.mah=s.usedMah; in.cells=model.config.cells;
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
            flight::Environment env{};
            env.heightAboveSurface=s.position.y;
            model.step(drive,env,&motors);
            if(s.position.y<pad){
                s.position.y=pad;
                model.contact({0,-s.velocity.y,0});
                s.velocity.y=0;
            }
            if(!std::isfinite(s.position.length()) || !(s.voltage>0)) return {};
        }
        return Array::make(Vector3(s.position.x,s.position.y,s.position.z),
            Quaternion(s.attitude.x,s.attitude.y,s.attitude.z,s.attitude.w),
            armed,s.voltage,(int64_t)s.tick,idle>=300);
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
