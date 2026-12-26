// Standalone Win64 owner probes. Supply one NEW absolute scratch directory.
// Each terminal fault has its own process. No game, ports or hardware.
#include "../../src/ControllerModule.hpp"
#include <psapi.h>
#include <array>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <thread>
#include <type_traits>
#include <vector>
#pragma comment(lib, "psapi.lib")

namespace {
namespace fs = std::filesystem;
using Owner = kiln::ControllerModule;
static_assert(!std::is_copy_constructible_v<Owner> && !std::is_copy_assignable_v<Owner> &&
              !std::is_move_constructible_v<Owner> && !std::is_move_assignable_v<Owner>);

void require(bool good, const char* why) {
    if (!good) {
        std::fprintf(stderr,"CONTROLLER_MODULE FAIL %s\n",why);
        std::exit(1);
    }
}

fs::path executable() {
    std::wstring path(32768,L'\0');
    const DWORD n = GetModuleFileNameW(nullptr,path.data(),DWORD(path.size()));
    require(n && n<path.size(),"executable location");
    path.resize(n);
    return path;
}

bool resident() { return GetModuleHandleW(L"bf_flight.dll")!=nullptr; }

struct Memory { DWORD handles{}; size_t kib{}; };
Memory memory() {
    Memory m;
    PROCESS_MEMORY_COUNTERS_EX counters{};
    counters.cb = sizeof counters;
    require(GetProcessMemoryInfo(GetCurrentProcess(),reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&counters),
                                 sizeof counters)!=0,"private memory");
    require(GetProcessHandleCount(GetCurrentProcess(),&m.handles)!=0,"process handles");
    m.kib = counters.PrivateUsage/1024;
    return m;
}

auto fingerprint(const fs::path& folder) {
    std::map<fs::path,std::pair<fs::file_time_type,std::string>> result;
    for (const auto& file : fs::directory_iterator(folder)) {
        std::ifstream stream(file.path(),std::ios::binary);
        require(bool(stream),"profile read");
        result[file.path().filename()] = {file.last_write_time(),
            std::string(std::istreambuf_iterator<char>(stream),std::istreambuf_iterator<char>())};
    }
    return result;
}

void seed(Owner& bf,const std::string& path) {
    require(bf.acquire()==BF_OK && bf.ready() && bf.bf_abi()==BF_ABI,"initial load");
    require(bf.bf_version()[0] && bf.bf_open(":demo:",1)==BF_OK,"memory-only open");
    Owner other;
    require(other.acquire()==BF_BUSY && bf.acquire()==BF_BUSY,"duplicate core");
    std::thread worker([&] {
        Owner separate;
        require(separate.acquire()==BF_BUSY && !bf.ready() && bf.bf_abi()==0,"foreign thread");
        require(bf.release()==BF_BUSY && bf.acquire()==BF_BUSY && bf.bf_reset()==BF_BUSY,"thread guard");
        bf.bf_close();
    });
    worker.join();
    bf_settings settings{};
    require(bf.bf_get_settings(&settings)==BF_OK,"foreign close ignored");
    bf.bf_close();
    require(bf.ready() && resident() && bf.bf_reset()==BF_OFFLINE,"ordinary close retains module");
    require(bf.bf_open(path.c_str(),1)==BF_OK && bf.bf_port()==0 && bf.bf_configurator(0)==BF_OK,"private open");
    std::array<char,65537> report{};
    const char* script = "set roll_srate = 74";
    require(bf.bf_preview(script,report.data(),uint32_t(report.size()))==BF_OK,"preview");
    require(bf.bf_apply(script,report.data(),uint32_t(report.size()))==BF_OK,"apply synthetic tune");
    require(bf.bf_get_settings(&settings)==BF_OK && settings.srate[0]==74,"tune readback");
    require(bf.release()==BF_OK && !resident(),"seed release");
}

std::vector<bf_output> fly(const Owner& bf,int mode) {
    bf_settings settings{};
    require(bf.bf_get_settings(&settings)==BF_OK && settings.srate[0]==74,"preserved tune");
    require(bf.bf_port()==0 && bf.bf_reset()==BF_OK,"cold reset");
    require(bf.bf_arm_reason()!=nullptr && bf.bf_last_error()!=nullptr,"string bridge");
    bf_input in{};
    in.attitude[3]=1;
    in.accel[1]=9.80665f;
    in.cells=6;
    in.volts=in.open_volts=25.2f;
    std::vector<bf_output> trace(520);
    for (size_t i=0;i<trace.size();++i) {
        in.arm=i>180;
        in.throttle=i>310?.35f:0.f;
        in.roll=i>370?.08f:0.f;
        const int status = mode<0 ? bf.bf_step(&in,&trace[i]) : bf.bf_step_mode(&in,&trace[i],mode);
        require(status==BF_OK && trace[i].clients==0,"virtual tick");
    }
    require(trace.back().armed && !trace.back().failsafe,"simulated arming");
    if (mode>=0) require((trace.back().modes & 3u)==unsigned(mode),"virtual mode");
    bf_canvas canvas{};
    std::array<uint8_t,64*48*4> pixels{};
    require(bf.bf_osd(&canvas)==BF_OK && canvas.cols>0 && canvas.rows>0,"glyphs");
    require(bf.bf_render(pixels.data(),64,48,64*4)==BF_OK,"CPU raster");
    return trace;
}

void repeat(const fs::path& folder) {
    const auto path=folder.u8string();
    Owner bf;
    seed(bf,path);
    const auto original=fingerprint(folder);
    require(original.count("controller.eeprom")==1,"fresh synthetic profile");
    std::array<std::vector<bf_output>,4> expected;
    Memory before;
    DWORD peak{};
    for (int cycle=0;cycle<64;++cycle) {
        require(bf.acquire()==BF_OK && bf.bf_open(path.c_str(),1)==BF_OK,"cold reopen");
        const int index=cycle%4;
        const auto trace=fly(bf,index-1);
        auto& reference=expected[index];
        if (reference.empty()) reference=trace;
        require(std::memcmp(trace.data(),reference.data(),sizeof(bf_output)*trace.size())==0,"changed output bytes");
        require(bf.release()==BF_OK && !bf.ready() && !resident(),"terminal unload");
        require(bf.release()==BF_OK && bf.bf_reset()==BF_OFFLINE && !bf.bf_abi(),"no stale call");
        require(original==fingerprint(folder),"source profile changed");
        if (cycle>=7) {
            const auto sample=memory();
            if (cycle==7) before=sample;
            if (sample.handles>peak) peak=sample.handles;
        }
    }
    const auto after=memory();
    std::printf("64 cold cycles, 33280 ticks, handles %lu -> %lu (peak %lu), private KiB %zu -> %zu\n",
                before.handles,after.handles,peak,before.kib,after.kib);
    require(after.handles<=before.handles && after.kib<=before.kib+2048,"resource growth");
    Owner next;
    require(next.acquire()==BF_OK && next.release()==BF_OK,"new owner after clean release");
}

void probe(const fs::path& root) {
    const auto test=root.filename();
    const auto dll=root/"bf_flight.dll";
    const auto profile=root/L"Å-飛-🛸";
    require(executable().filename()=="probe.exe" && root.parent_path().filename()==L"Unicode β-飛-🛸" &&
            !fs::exists(profile) && !fs::exists(root/"result.txt") && !fs::exists(root/"errors.txt"),
            "probe requires a fresh case");
    FILE* log{};
    require(_wfreopen_s(&log,(root/"result.txt").c_str(),L"wt",stdout)==0,"result file");
    require(_wfreopen_s(&log,(root/"errors.txt").c_str(),L"wt",stderr)==0,"error file");
    require(!resident(),"static controller import");
    Owner bf;
    if (test=="missing") {
        require(bf.acquire()==BF_IO && !resident(),"missing sibling, valid CWD decoy");
    } else if (test=="corrupt" || test=="wrong") {
        require(bf.acquire()==BF_REJECTED && !resident(),"mismatch must fail before loading");
    } else if (test=="locked") {
        HANDLE held=CreateFileW(dll.c_str(),GENERIC_READ,0,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        require(held!=INVALID_HANDLE_VALUE,"obstruct candidate");
        require(bf.acquire()==BF_IO && !resident(),"reject inaccessible file");
        CloseHandle(held);
        require(bf.acquire()==BF_OK && bf.release()==BF_OK,"retry after file unlock");
    } else if (test=="retained") {
        require(bf.acquire()==BF_OK,"load before extra reference");
        HMODULE extra{};
        require(GetModuleHandleExW(0,L"bf_flight.dll",&extra)!=0,"extra loader reference");
        require(bf.release()==BF_BUSY && !bf.ready() && resident(),"detect outstanding reference");
        require(bf.bf_reset()==BF_OFFLINE && bf.acquire()==BF_BUSY,"terminal quarantine");
        require(FreeLibrary(extra) && !resident(),"release test reference");
        Owner other;
        require(other.acquire()==BF_BUSY && !resident(),"no retry after ownership breach");
    } else if (test=="unsaved") {
        require(fs::create_directories(profile/"controller.eeprom.new"),"fresh write obstacle");
        require(bf.acquire()==BF_OK && bf.bf_open(profile.u8string().c_str(),1)==BF_IO,"refused EEPROM");
        require(bf.release()==BF_IO && !bf.ready() && resident(),"retain failed shutdown image");
        Owner other;
        require(bf.acquire()==BF_IO && bf.bf_reset()==BF_OFFLINE && other.acquire()==BF_BUSY,"failed shutdown guard");
        require(!fs::exists(profile/"controller.eeprom"),"no fabricated EEPROM");
    } else if (test=="abandoned") {
        // A missed explicit release must not invoke controller teardown
        // from an unknown destruction context or admit a second owner.
        {
            Owner forgotten;
            require(forgotten.acquire()==BF_OK && forgotten.bf_open(":demo:",1)==BF_OK,"abandon fixture");
        }
        require(resident() && bf.acquire()==BF_BUSY,"destructor must not unload");
    } else if (test=="repeat") {
        repeat(profile);
    } else require(false,"unknown test");
    std::printf("PASS %s\n",test.string().c_str());
}

void run(const fs::path& base) {
    const auto exe=executable();
    const auto dll=exe.parent_path()/"bf_flight.dll";
    require(base.is_absolute() && fs::create_directory(base),"use a new absolute scratch directory");
    const auto root=base/L"Unicode β-飛-🛸";
    require(fs::create_directory(root),"new Unicode path");
    for (const char* name : {"missing","corrupt","wrong","locked","retained","unsaved","abandoned","repeat"}) {
        const auto folder=root/name;
        require(fs::create_directory(folder),"fresh case");
        const auto child=folder/"probe.exe";
        const auto target=folder/"bf_flight.dll";
        fs::copy_file(exe,child);
        if (folder.filename()!="missing") fs::copy_file(folder.filename()=="wrong"?exe:dll,target);
        if (folder.filename()=="corrupt") std::ofstream(target,std::ios::binary|std::ios::app).put('!');
        // A valid DLL in the CWD must never substitute for a rejected sibling.
        std::wstring command=L"\""+child.wstring()+L"\" --probe";
        STARTUPINFOW startup{};
        startup.cb=sizeof startup;
        PROCESS_INFORMATION process{};
        require(CreateProcessW(child.c_str(),command.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,
                               exe.parent_path().c_str(),&startup,&process)!=0,"start private process");
        CloseHandle(process.hThread);
        DWORD code{};
        const bool ok=WaitForSingleObject(process.hProcess,INFINITE)==WAIT_OBJECT_0 &&
                      GetExitCodeProcess(process.hProcess,&code) && code==0;
        CloseHandle(process.hProcess);
        for (const auto file : {"result.txt","errors.txt"}) {
            std::ifstream stream(folder/file);
            std::string line;
            while (std::getline(stream,line)) std::puts(line.c_str());
        }
        require(ok,name);
    }
    std::puts("CONTROLLER_MODULE PASS 8 isolated processes");
}
} // namespace

int wmain(int argc,wchar_t** argv) try {
    require(argc==2,"pass a new absolute scratch directory");
    if (std::wstring(argv[1])==L"--probe") probe(executable().parent_path());
    else run(argv[1]);
    return 0;
} catch (const std::exception& e) {
    std::fprintf(stderr,"CONTROLLER_MODULE FAIL %s\n",e.what());
    return 1;
}
