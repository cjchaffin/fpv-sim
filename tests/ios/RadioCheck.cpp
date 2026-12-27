// Standalone input-test host. No firmware library or physical device API.
#include "RadioGate.hpp"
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
