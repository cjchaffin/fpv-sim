// Standalone input-test host. No firmware library or physical device API.
#include "src/radio/Input.hpp"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/godot.hpp>
using namespace godot;
class KilnCore final : public RefCounted {
    GDCLASS(KilnCore, RefCounted)
    fpv::radio::Interlock gate;
protected:
    static void _bind_methods(){
        ClassDB::bind_method(D_METHOD("interrupt"),&KilnCore::interrupt);
        ClassDB::bind_method(D_METHOD("sample_udp","dt","axes","edge","bound","on","safe","ms"),
                             &KilnCore::sample_udp);
    }
public:
    void interrupt(){ gate.reset(); }
    Dictionary sample_udp(double dt,Vector4 v,bool edge,bool bound,bool on,bool safe,int64_t ms){
        fpv::radio::Sticks s{};
        s.roll=v.x; s.pitch=v.y; s.yaw=v.z; s.throttle=v.w;
        s.armBound=bound; s.armOn=bound && on; s.armSafe=!bound || safe;
        s.timestamp=1.+double(ms)*.001;
        bool ok=ms>=0 && !(bound && on && safe);
        if(!ok) gate.reset();
        Dictionary d;
        d["ok"]=ok;
        d["armed"]=ok && gate.update(s,dt,edge);
        d["ready"]=gate.ready();
        return d;
    }
};
static void init(ModuleInitializationLevel level){
    if(level==MODULE_INITIALIZATION_LEVEL_SCENE) GDREGISTER_CLASS(KilnCore);
}
static void done(ModuleInitializationLevel){}
extern "C" GDExtensionBool GDE_EXPORT radio_init(GDExtensionInterfaceGetProcAddress proc,
        GDExtensionClassLibraryPtr lib,GDExtensionInitialization *config){
    GDExtensionBinding::InitObject binding(proc,lib,config);
    binding.register_initializer(init);
    binding.register_terminator(done);
    binding.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
    return binding.init();
}
