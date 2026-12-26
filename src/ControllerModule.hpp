#pragma once

// Win64 only. Construct and use on the simulation thread. Call release()
// explicitly outside loader callbacks before destroying an acquired owner.
#if !defined(_WIN64) || !defined(KILN_BF_SHA256)
#error Define KILN_BF_SHA256 as 64 lowercase hex digits for the approved Win64 controller
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <bcrypt.h>
#include <cstdio>
#include <cstring>
#include <cwchar>
#include <string>
#include "bf_flight.h"
#pragma comment(lib, "bcrypt.lib")

#define KILN_BF_NAMES(X) \
    X(bf_abi) X(bf_apply) X(bf_arm_reason) X(bf_can_reload) X(bf_close) X(bf_configurator) \
    X(bf_get_settings) X(bf_last_error) X(bf_open) X(bf_osd) X(bf_port) X(bf_preview) \
    X(bf_render) X(bf_reset) X(bf_shutdown) X(bf_step) X(bf_step_mode) X(bf_version)
#define KILN_BF_STR_(x) #x
#define KILN_BF_STR(x) KILN_BF_STR_(x)

namespace kiln {
class ControllerModule final {
    // The static package audit reads this same, referenced symbol list.
    static constexpr size_t digestOffset = sizeof("KILN.BRIDGE.1\0bf_flight.dll");
#define KILN_BF_NAME(name) #name "\0"
    inline static constexpr char bridge[] = "KILN.BRIDGE.1\0bf_flight.dll\0"
        KILN_BF_STR(KILN_BF_SHA256) "\0" KILN_BF_NAMES(KILN_BF_NAME);
#undef KILN_BF_NAME
    static_assert([] {
        if constexpr (sizeof(KILN_BF_STR(KILN_BF_SHA256)) != 65) return false;
        for (size_t i=0; i<64; ++i) {
            const char c = bridge[digestOffset+i];
            if (!(c>='0' && c<='9') && !(c>='a' && c<='f')) return false;
        }
        return true;
    }(), "Expected lowercase SHA-256 hex without quotes");
    static_assert(BF_ABI==1 && sizeof(bf_input)==120 && sizeof(bf_output)==68 &&
                  sizeof(bf_settings)==132 && sizeof(bf_canvas)==1328, "Review controller ABI");

    struct Table {
#define KILN_BF_FIELD(name) decltype(&::name) name{};
        KILN_BF_NAMES(KILN_BF_FIELD)
#undef KILN_BF_FIELD
    } api_;
    const DWORD thread_ = GetCurrentThreadId();
    HMODULE image_{};
    HANDLE claim_{};
    int terminal_{};
    const char* message_ = "Virtual controller not loaded.";

    struct Handle {
        HANDLE h;
        explicit Handle(HANDLE value) : h(value) {}
        Handle(const Handle&) = delete;
        Handle& operator=(const Handle&) = delete;
        ~Handle() { if (h && h!=INVALID_HANDLE_VALUE) CloseHandle(h); }
    };

    static HMODULE containing(const void* address) noexcept {
        HMODULE module{};
        GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           reinterpret_cast<LPCWSTR>(address), &module);
        return module;
    }

    static std::wstring canonical(HANDLE file) {
        std::wstring path(32768, L'\0');
        const DWORD n = GetFinalPathNameByHandleW(file,path.data(),DWORD(path.size()),FILE_NAME_NORMALIZED);
        if (!n || n>=path.size()) return {};
        path.resize(n);
        return path;
    }

    static std::wstring location(HMODULE module) {
        if (!module) return {};
        std::wstring path(32768, L'\0');
        const DWORD n = GetModuleFileNameW(module,path.data(),DWORD(path.size()));
        if (!n || n>=path.size()) return {};
        Handle file(CreateFileW(path.c_str(),FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                                nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr));
        return file.h==INVALID_HANDLE_VALUE ? std::wstring{} : canonical(file.h);
    }

    static bool approved(HANDLE file) noexcept {
        BY_HANDLE_FILE_INFORMATION info{};
        if (GetFileType(file)!=FILE_TYPE_DISK || !GetFileInformationByHandle(file,&info) ||
            info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT) ||
            info.nFileSizeHigh || !info.nFileSizeLow || info.nFileSizeLow>(256u<<20)) return false;
        BCRYPT_ALG_HANDLE algorithm{};
        BCRYPT_HASH_HANDLE hash{};
        if (BCryptOpenAlgorithmProvider(&algorithm,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0) return false;
        bool ok = BCryptCreateHash(algorithm,&hash,nullptr,0,nullptr,0,0)>=0;
        unsigned char block[32768], bytes[32];
        DWORD remaining = info.nFileSizeLow;
        while (ok && remaining) {
            DWORD got{};
            ok = ReadFile(file,block,sizeof block,&got,nullptr) && got && got<=remaining &&
                 BCryptHashData(hash,block,got,0)>=0;
            if (ok) remaining-=got;
        }
        ok = ok && BCryptFinishHash(hash,bytes,sizeof bytes,0)>=0;
        if (hash) BCryptDestroyHash(hash);
        BCryptCloseAlgorithmProvider(algorithm,0);
        constexpr char digits[] = "0123456789abcdef";
        for (size_t i=0; ok && i<sizeof bytes; ++i)
            ok = bridge[digestOffset+i*2]==digits[bytes[i]>>4] &&
                 bridge[digestOffset+i*2+1]==digits[bytes[i]&15];
        return ok;
    }

    template<class Fn> bool bind(Fn& target, const char*& name) const noexcept {
        const FARPROC proc = GetProcAddress(image_,name);
        if (!proc || containing(reinterpret_cast<const void*>(proc))!=image_) return false;
        static_assert(sizeof proc == sizeof target);
        std::memcpy(&target,&proc,sizeof proc);
        name += std::strlen(name)+1;
        return true;
    }

    bool resolve() noexcept {
        const char* name = bridge + digestOffset + 65;
#define KILN_BF_BIND(symbol) if (!bind(api_.symbol,name)) return false;
        KILN_BF_NAMES(KILN_BF_BIND)
#undef KILN_BF_BIND
        return *name=='\0' && api_.bf_abi()==BF_ABI && api_.bf_can_reload()==1;
    }

    bool owner() const noexcept { return thread_==GetCurrentThreadId(); }
    int unavailable() const noexcept { return owner()? BF_OFFLINE : BF_BUSY; }
    int fail(int code,const char* why) noexcept {
        message_ = why;
        return code;
    }
    int hold(int code,const char* why) noexcept {
        // Quarantine for process lifetime. Retain the claim even if a
        // different owner later releases the final outstanding reference.
        api_ = {};
        terminal_ = code;
        return fail(code,why);
    }

public:
    ControllerModule() = default;
    ControllerModule(const ControllerModule&) = delete;
    ControllerModule& operator=(const ControllerModule&) = delete;
    // Never run firmware or FreeLibrary from a destructor under loader lock.
    ~ControllerModule() = default;

    bool ready() const noexcept { return owner() && image_ && !terminal_; }
    const char* reason() const noexcept { return owner()? message_ : "Wrong virtual controller thread."; }

    [[nodiscard]] int acquire() noexcept try {
        if (!owner()) return BF_BUSY;
        if (terminal_) return terminal_;
        if (image_) return BF_BUSY;
        wchar_t label[64]{};
        std::swprintf(label,64,L"Local\\KilnFPV.VirtualController.%08lX",GetCurrentProcessId());
        SetLastError(ERROR_SUCCESS);
        Handle guard(CreateMutexW(nullptr,FALSE,label));
        const DWORD result = GetLastError();
        if (!guard.h) return fail(BF_IO,"Could not claim the virtual controller.");
        // Basename queries only veto residency. Never borrow or load by name.
        if (result==ERROR_ALREADY_EXISTS || GetModuleHandleW(L"bf_flight.dll"))
            return fail(BF_BUSY,"The virtual controller is already in use.");
        auto path = location(containing(bridge));
        if (path.size()<8 || path.compare(0,4,L"\\\\?\\") || path[5]!=L':' || path[6]!=L'\\')
            return fail(BF_IO,"Missing local host path.");
        path.resize(path.rfind(L'\\')+1);
        path += L"bf_flight.dll";
        // Deny write and delete sharing through validation and binding.
        Handle file(CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                                FILE_FLAG_OPEN_REPARSE_POINT|FILE_FLAG_SEQUENTIAL_SCAN,nullptr));
        if (file.h==INVALID_HANDLE_VALUE) return fail(BF_IO,"Virtual controller unavailable.");
        if (!approved(file.h) || canonical(file.h)!=path)
            return fail(BF_REJECTED,"Virtual controller file mismatch.");
        image_ = LoadLibraryExW(path.c_str(),nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!image_) return fail(BF_IO,"Could not load the virtual controller.");
        terminal_ = BF_BUSY; // Never expose a partially bound table.
        claim_ = guard.h;
        guard.h = nullptr;
        if (location(image_)!=path || !resolve())
            return hold(BF_REJECTED,"Unsupported virtual controller. Restart required.");
        message_ = "";
        terminal_ = BF_OK;
        return BF_OK;
    } catch (...) {
        if (image_) return hold(BF_IO,"Controller validation failed. Restart required.");
        return fail(BF_IO,"Controller path unavailable.");
    }

    [[nodiscard]] int release() noexcept {
        if (!owner()) return BF_BUSY;
        if (terminal_) return terminal_;
        if (!image_) return BF_OK;
        terminal_ = BF_BUSY; // Also block re-entry while the loader releases this image.
        api_.bf_close();
        const int result = api_.bf_shutdown();
        api_ = {};
        if (result!=BF_OK) return hold(result,"Controller shutdown failed. Restart required.");
        if (!FreeLibrary(image_)) return hold(BF_IO,"Controller unload failed. Restart required.");
        image_ = nullptr;
        if (GetModuleHandleW(L"bf_flight.dll"))
            return hold(BF_BUSY,"Controller still referenced. Restart required.");
        if (!CloseHandle(claim_)) return hold(BF_IO,"Controller claim failed to close. Restart required.");
        claim_ = nullptr;
        message_ = "Virtual controller not loaded.";
        terminal_ = BF_OK;
        return BF_OK;
    }

    uint32_t bf_abi() const { return ready()? api_.bf_abi() : 0; }
    const char* bf_version() const { return ready()? api_.bf_version() : "Unavailable"; }
    const char* bf_last_error() const { return ready()? api_.bf_last_error() : reason(); }
    const char* bf_arm_reason() const { return ready()? api_.bf_arm_reason() : reason(); }
    void bf_close() const { if (ready()) api_.bf_close(); }
    int bf_open(const char* path,int hd) const { return ready()? api_.bf_open(path,hd) : unavailable(); }
    int bf_reset() const { return ready()? api_.bf_reset() : unavailable(); }
    int bf_step(const bf_input* in,bf_output* out) const {
        return ready()? api_.bf_step(in,out) : unavailable();
    }
    int bf_step_mode(const bf_input* in,bf_output* out,int mode) const {
        return ready()? api_.bf_step_mode(in,out,mode) : unavailable();
    }
    int bf_osd(bf_canvas* out) const { return ready()? api_.bf_osd(out) : unavailable(); }
    int bf_render(uint8_t* data,int w,int h,int stride) const {
        return ready()? api_.bf_render(data,w,h,stride) : unavailable();
    }
    int bf_get_settings(bf_settings* out) const { return ready()? api_.bf_get_settings(out) : unavailable(); }
    int bf_preview(const char* text,char* report,uint32_t n) const {
        return ready()? api_.bf_preview(text,report,n) : unavailable();
    }
    int bf_apply(const char* text,char* report,uint32_t n) const {
        return ready()? api_.bf_apply(text,report,n) : unavailable();
    }
    int bf_configurator(int port) const { return ready()? api_.bf_configurator(port) : unavailable(); }
    int bf_port() const { return ready()? api_.bf_port() : 0; }
};
} // namespace kiln

#undef KILN_BF_STR
#undef KILN_BF_STR_
#undef KILN_BF_NAMES

