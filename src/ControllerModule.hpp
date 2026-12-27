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
#include "ControllerSession.hpp"
#pragma comment(lib, "bcrypt.lib")

#define KILN_BF_STR_(x) #x
#define KILN_BF_STR(x) KILN_BF_STR_(x)

namespace kiln {
class Win64ControllerLoader final {
    friend class ControllerSession<Win64ControllerLoader>;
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
    HMODULE image_{};
    HANDLE claim_{};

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

    bool resolve(ControllerApi& api) noexcept {
        const char* name = bridge + digestOffset + 65;
#define KILN_BF_BIND(symbol) if (!bind(api.symbol,name)) return false;
        KILN_BF_NAMES(KILN_BF_BIND)
#undef KILN_BF_BIND
        return *name=='\0';
    }

    bool resident() const noexcept { return image_!=nullptr; }
    bool accepts(const ControllerApi& api) const noexcept { return api.bf_can_reload()==1; }

    int load(ControllerApi& api,const char*& why) noexcept try {
        wchar_t label[64]{};
        std::swprintf(label,64,L"Local\\KilnFPV.VirtualController.%08lX",GetCurrentProcessId());
        SetLastError(ERROR_SUCCESS);
        Handle guard(CreateMutexW(nullptr,FALSE,label));
        const DWORD result = GetLastError();
        if (!guard.h) { why = "Could not claim the virtual controller."; return BF_IO; }
        // Basename queries only veto residency. Never borrow or load by name.
        if (result==ERROR_ALREADY_EXISTS || GetModuleHandleW(L"bf_flight.dll"))
            { why = "The virtual controller is already in use."; return BF_BUSY; }
        auto path = location(containing(bridge));
        if (path.size()<8 || path.compare(0,4,L"\\\\?\\") || path[5]!=L':' || path[6]!=L'\\')
            { why = "Missing local host path."; return BF_IO; }
        path.resize(path.rfind(L'\\')+1);
        path += L"bf_flight.dll";
        // Deny write and delete sharing through validation and binding.
        Handle file(CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                                FILE_FLAG_OPEN_REPARSE_POINT|FILE_FLAG_SEQUENTIAL_SCAN,nullptr));
        if (file.h==INVALID_HANDLE_VALUE) { why = "Virtual controller unavailable."; return BF_IO; }
        if (!approved(file.h) || canonical(file.h)!=path)
            { why = "Virtual controller file mismatch."; return BF_REJECTED; }
        image_ = LoadLibraryExW(path.c_str(),nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!image_) { why = "Could not load the virtual controller."; return BF_IO; }
        claim_ = guard.h;
        guard.h = nullptr;
        if (location(image_)!=path || !resolve(api))
            { why = "Unsupported virtual controller. Restart required."; return BF_REJECTED; }
        return BF_OK;
    } catch (...) {
        why = resident()? "Controller validation failed. Restart required." : "Controller path unavailable.";
        return BF_IO;
    }

    int unload(const char*& why) noexcept {
        if (!FreeLibrary(image_)) { why = "Controller unload failed. Restart required."; return BF_IO; }
        image_ = nullptr;
        if (GetModuleHandleW(L"bf_flight.dll"))
            { why = "Controller still referenced. Restart required."; return BF_BUSY; }
        if (!CloseHandle(claim_)) { why = "Controller claim failed to close. Restart required."; return BF_IO; }
        claim_ = nullptr;
        return BF_OK;
    }
};

using ControllerModule = ControllerSession<Win64ControllerLoader>;
} // namespace kiln

#undef KILN_BF_STR
#undef KILN_BF_STR_
