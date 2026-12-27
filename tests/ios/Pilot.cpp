// One virtual quad, one fixed-step owner. Apple uses memory-only firmware settings.
#include "tests/flight/K5.hpp"
#include "src/world/Collision.hpp"
#include "src/flight/PadRest.hpp"
#include "bf_flight.h"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/godot.hpp>
#include "src/Sound.hpp"
#include "src/flight/Turtle.hpp"
#include "VirtualTune.hpp"
#if defined(_WIN32) && !defined(BF_STATIC)
#include <godot_cpp/classes/os.hpp>
#endif
#include <cmath>
#include "RadioGate.hpp"

using namespace godot;
class KilnPilot final : public RefCounted {
    GDCLASS(KilnPilot, RefCounted)
    flight::Model model{flight::k5()};
    kiln::World site;
    kiln::PadRest rest;
    kiln::Rotors rotors;
    kiln::Turtle turtle;
    flight::Environment air{};
    PackedVector3Array original;
    northbank::Tune defaults{};
    double last_contact=0;
    int mode=0,actual_mode=0;
    bool racing=false,flip=false,cut=false;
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
        ClassDB::bind_method(D_METHOD("tune","factory"), &KilnPilot::tune);
        ClassDB::bind_method(D_METHOD("configure","aircraft","tune","wind","gust","hold"), &KilnPilot::configure);
        ClassDB::bind_method(D_METHOD("level","mode"), &KilnPilot::level);
        ClassDB::bind_method(D_METHOD("audio","frames","hz","enabled"), &KilnPilot::audio);
        ClassDB::bind_method(D_METHOD("turtle_ready"), &KilnPilot::turtle_ready);
        ClassDB::bind_method(D_METHOD("recovery","on"), &KilnPilot::recovery);
        ClassDB::bind_method(D_METHOD("cut_recovery"), &KilnPilot::cut_recovery);
        ClassDB::bind_method(D_METHOD("instruments"), &KilnPilot::instruments);
        ClassDB::bind_method(D_METHOD("course","triangles"), &KilnPilot::course);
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
        original=triangles;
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
        // Use the same settled-envelope probe as Windows World.gd. Seven-inch
        // prop spheres would otherwise start inside the 72 mm pad surface.
        const auto floor=site.cast(p,p-flight::Vec3{0,.12,0},0);
        if(!floor.valid())return false;
        const double extra=std::max(0.,model.config.propInches-5.1)*.0127;
        const flight::Vec3 rise{0,std::max(0.,.065+extra-.12*floor.t),0};
        if(site.cast(body+rise-flight::Vec3{0,extra,0},body+rise+lift,.073).valid())return false;
        const auto rotation=flight::Quat::yaw(yaw);
        for(int i=0;i<4;++i){
            const auto hub=p+rotation.rotate(model.motorLocation(i))+rise;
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
    // Windows tests use a fresh disposable host profile. On iPhone firmware
    // settings live only in this process and are repopulated by the saved preset.
    PackedInt32Array tune(bool factory) const {
        bf_settings cfg{};
        if(!active || (!factory && bf_get_settings(&cfg)!=BF_OK)) return {};
        auto vals=factory?defaults:northbank::values(cfg);
        PackedInt32Array result;
        for(int v:vals)result.push_back(v);
        return result;
    }
    bool configure(const Dictionary &d,const PackedInt32Array &v,Vector3 wind,double gust,bool hold) {
        if(!active || armed || requested || v.size()!=23 || !wind.is_finite() ||
           wind.length()>18.01 || !std::isfinite(gust) || gust<0 || gust>4) return false;
        northbank::Tune a{};
        for(int i=0;i<23;++i)a[i]=v[i];
        if(!northbank::valid(a)) return false;
        auto c=flight::k5();
        if(!d.is_empty()){
            auto num=[&](const char* key,double base,double lo,double hi) {
                double value=double(d.get(key,base));
                return std::isfinite(value)?std::clamp(value,lo,hi):base;
            };
            auto vec=[&](const char* key,flight::Vec3 base,double lo,double hi){
                auto value=metres(Vector3(d.get(key,view(base))));
                for(int i=0;i<3;++i)value[i]=std::isfinite(value[i])?std::clamp(value[i],lo,hi):base[i];
                return value;
            };
            c.massKg=num("mass_kg",c.massKg,.1,2.5);
            c.cg=vec("cg",{},-.08,.08); c.inertia=vec("inertia",c.inertia,.00005,.05);
            c.dragArea=vec("drag_area",c.dragArea,.001,.2);
            c.wheelbaseM=num("wheelbase_m",c.wheelbaseM,.1,.4);
            c.kv=num("kv",c.kv,800,5500);
            c.propInches=num("prop_inches",c.propInches,2.5,8);
            c.pitchInches=num("pitch_inches",c.pitchInches,1.5,6);
            c.blades=int(num("blades",c.blades,2,5)); c.cells=int(num("cells",c.cells,4,6));
            c.capacityMah=num("capacity_mah",c.capacityMah,300,6000);
            c.resistanceOhm=num("resistance_ohm",c.resistanceOhm,.003,.25);
            c.escAmps=num("esc_amps",c.escAmps,15,100);
            c.windingOhm=num("winding_ohm",c.windingOhm,.04,.6);
            c.rotorInertia=num("rotor_inertia",c.rotorInertia,1e-7,6e-5);
            c.avionicsWatts=num("avionics_watts",c.avionicsWatts,0,40);
            c.xing5140Fit=bool(d.get("xing_5140_fit",false));
        }
        bf_settings prior{};
        if(bf_get_settings(&prior)!=BF_OK) return false;
        if(northbank::values(prior)!=a) {
#ifdef BF_STATIC
            if(northbank::apply_memory(a)!=BF_OK) return false;
#else
            if(bf_apply(northbank::commands(a).c_str(),nullptr,0)!=BF_OK) return false;
#endif
            bf_settings read{};
            if(bf_get_settings(&read)!=BF_OK || northbank::values(read)!=a) return false;
        }
        c.infiniteBattery=hold;
        model.config=c;
        air.wind=metres(wind); air.turbulence=gust;
        return true;
    }
    bool level(int value){
        if(value<0 || value>2)return false;
        mode=value;
        return true;
    }
    PackedVector2Array audio(int n,int hz,bool on){
        PackedVector2Array buf;
        if(n<1 || n>16384 || hz<16000 || hz>192000)return buf;
        buf.resize(n);
        auto *p=buf.ptrw();
        for(int i=0;i<n;++i){
            auto frame=rotors.next(model,hz,on);
            p[i]=Vector2(frame[0],frame[1]);
        }
        return buf;
    }
    bool turtle_ready() const {
        return !armed && !requested && kiln::Turtle::eligible(model,air,last_contact);
    }
    bool recovery(bool on) {
        if(on==flip) return true;
        if(requested || armed || (on && !turtle_ready()))return false;
        flip=on; cut=false; turtle.reset(); idle=0;
        return true;
    }
    bool cut_recovery() {
        if(flip)cut=true;
        return cut;
    }
    Dictionary instruments() const {
        Dictionary d;
        auto &s=model.state;
        d["mah"]=s.usedMah; d["amps"]=s.current; d["soc"]=s.soc; d["volts"]=s.voltage;
        d["rpm"]=Vector4(real_t(s.rpm[0]),real_t(s.rpm[1]),real_t(s.rpm[2]),real_t(s.rpm[3]));
        d["mode"]=actual_mode; d["ready"]=turtle_ready();
        d["turtle"]=flip; d["cut"]=cut; d["cells"]=model.config.cells;
        d["mass"]=model.config.massKg; d["hold"]=model.config.infiniteBattery;
        d["wind"]=view(air.wind); d["gust"]=air.turbulence;
        d["tick"]=int64_t(s.tick); d["armed"]=armed;
        return d;
    }
    // Re-bake only when switching between the course and free flight.
    // The original collision tree remains untouched in free flight.
    bool course(const PackedVector3Array &gates) {
        if(armed || requested || !loaded || gates.size()%3 || gates.size()>18000)return false;
        if(gates.is_empty() && !racing)return true;
        kiln::World next;
        next.reserve(original.size()/3+gates.size()/3);
        auto add=[&](const PackedVector3Array &tri){
            const Vector3 *v=tri.ptr();
            for(int i=0;i<tri.size();i+=3){
                if(!v[i].is_finite()||!v[i+1].is_finite()||!v[i+2].is_finite())return false;
                next.add(metres(v[i]),metres(v[i+1]),metres(v[i+2]));
            }
            return true;
        };
        if(!add(original) || !add(gates) || next.bake()!=(original.size()+gates.size())/3)return false;
        site=std::move(next);
        racing=!gates.is_empty();
        return true;
    }
    bool restart() {
        if(!selected) return false;
        if(!active) {
            const char *profile=":demo:";
#if defined(_WIN32) && !defined(BF_STATIC)
            // Windows-only verification harness. Never open a desktop pilot folder.
            const auto temp=OS::get_singleton()->get_environment("KILN_NB4_PROFILE").utf8();
            if(temp.length()>0)profile=temp.get_data();
#endif
            active=bf_abi()==1 && bf_open(profile,0)==BF_OK;
            bf_settings current{};
            if(!active || bf_get_settings(&current)!=BF_OK)return false;
            defaults=northbank::values(current);
        }
        flip=cut=false; last_contact=0; actual_mode=0;
        rotors.reset(); turtle.reset();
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
        if(!arm && requested) {idle=0; turtle.reset(); cut=false;}
        requested=arm;
        if(flip && v.w>.05)cut=true;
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
            if(flip || s.reversing || s.soc<=0) {
                in.arm=0; in.roll=in.pitch=in.yaw=in.throttle=0;
            }
            int rc=mode ? bf_step_mode(&in,&out,mode) : bf_step(&in,&out);
            if(rc!=BF_OK || out.clients || out.failsafe || bf_port())return {};
            actual_mode=out.modes&3;
            if(flip && (out.armed || out.failsafe))cut=true;
            idle=arm ? 0 : idle+1;
            armed=in.arm && out.armed;
            flight::Controls drive{};
            drive.armed=armed;
            drive.throttle=in.throttle; drive.roll=in.roll; drive.pitch=in.pitch; drive.yaw=in.yaw;
            model.config.propsOut=out.props_out!=0;
            flight::Motors motors{};
            for(int i=0;i<4;i++){
                if(!(out.motor[i]>=0 && out.motor[i]<=1)) return {};
                motors[i]=armed ? out.motor[i] : 0.;
            }
            const auto start=s.position;
            const auto before=s.attitude;
            auto &env=air;
            env.heightAboveSurface=site.height(start,.65);
            rest.beforeStep(model,env,arm || drive.armed);
            if(flip && arm && !cut) {
                turtle.step(model,env,v.x,v.y,last_contact);
                cut=turtle.stopped();
            } else model.step(drive,env,&motors);
            const double hit=site.resolve(model,start,before);
            last_contact=hit;
            rest.afterStep(model,site,hit);
            peak=std::max(peak,hit);
            if(cooldown) --cooldown;
            if(hit>1 && !cooldown){
                ++bumps;rotors.strike(hit);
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
