#pragma once

#include <string>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#endif

namespace kiln {

// One holder per actual Godot user directory on this Windows machine. Create
// before restoring the hangar and retain through final EEPROM/OSD shutdown.
// A nonempty return is a reason to stop startup, including a repeated claim.
class ProfileLock final {
#if defined(_WIN32)
    HANDLE directory_ = INVALID_HANDLE_VALUE;
    HANDLE marker_ = nullptr;

    static std::wstring location(const std::string& utf8) {
        if (utf8.empty() || utf8.size() > 4u * 32767u || utf8.find('\0') != std::string::npos)
            return {};
        const int bytes = static_cast<int>(utf8.size());
        const int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8.data(), bytes, nullptr, 0);
        if (n < 3 || n >= 32767) return {};
        std::wstring path(n, L'\0');
        if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8.data(), bytes, path.data(), n) != n)
            return {};
        for (auto& c : path) if (c == L'/') c = L'\\';
        const bool letter = (path[0] >= L'A' && path[0] <= L'Z') || (path[0] >= L'a' && path[0] <= L'z');
        const bool drive = letter && path[1] == L':' && path[2] == L'\\';
        const bool unc = path.rfind(L"\\\\", 0) == 0 && path[2] != L'.';
        if (!drive && !unc) return {};
        while (path.size() > 3 && path.back() == L'\\') path.pop_back();
        return path;
    }

    static HANDLE marker(const FILE_ID_INFO& id, DWORD& error) {
        // Stable across builds, case changes, folder aliases and logon sessions.
        // Never place a user's name or save path in the Windows object name.
        constexpr wchar_t prefix[] = L"Global\\KilnFPV.Hangar.";
        constexpr wchar_t hex[] = L"0123456789ABCDEF";
        wchar_t name[96]{};
        unsigned n = 0;
        for (const wchar_t c : prefix) if (c) name[n++] = c;
        for (int i = 60; i >= 0; i -= 4)
            name[n++] = hex[(id.VolumeSerialNumber >> i) & 15];
        for (const unsigned char c : id.FileId.Identifier) {
            name[n++] = hex[c >> 4];
            name[n++] = hex[c & 15];
        }
        // The handle's lifetime is the claim. Never wait on or recursively
        // acquire the mutex, even for a second core on the same thread.
        SetLastError(ERROR_SUCCESS);
        HANDLE value = CreateMutexW(nullptr, FALSE, name);
        error = GetLastError();
        return value;
    }
#endif

public:
    static constexpr const char* busy = "This hangar is already open. Close the other Kiln window and start again.";
    static constexpr const char* missing = "The Kiln save folder is missing. Check storage access and restart Kiln.";
    static constexpr const char* unavailable = "Kiln could not protect the save folder. Check folder access and restart Kiln.";

    ProfileLock() = default;
    ProfileLock(const ProfileLock&) = delete;
    ProfileLock& operator=(const ProfileLock&) = delete;
    ~ProfileLock() {
#if defined(_WIN32)
        if (marker_) CloseHandle(marker_);
        if (directory_ != INVALID_HANDLE_VALUE) CloseHandle(directory_);
#endif
    }

    std::string acquire(const std::string& directory) {
#if defined(_WIN32)
        if (marker_) return busy;
        const auto path = location(directory);
        if (path.empty()) return unavailable;
        // OPEN_EXISTING only. No sentinel file, no truncate and no fallback to
        // the current directory. A held folder may accept ordinary child writes.
        HANDLE root = CreateFileW(path.c_str(), FILE_READ_ATTRIBUTES,
            FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
        if (root == INVALID_HANDLE_VALUE) {
            const DWORD why = GetLastError();
            if (why == ERROR_FILE_NOT_FOUND || why == ERROR_PATH_NOT_FOUND || why == ERROR_DIRECTORY)
                return missing;
            return unavailable;
        }
        FILE_STANDARD_INFO attrs{};
        FILE_ID_INFO id{};
        if (!GetFileInformationByHandleEx(root, FileStandardInfo, &attrs, sizeof attrs) ||
            !attrs.Directory || attrs.DeletePending ||
            !GetFileInformationByHandleEx(root, FileIdInfo, &id, sizeof id)) {
            CloseHandle(root);
            return unavailable;
        }

        DWORD why = ERROR_SUCCESS;
        const HANDLE handle = marker(id, why);
        if (!handle || why == ERROR_ALREADY_EXISTS) {
            if (handle) CloseHandle(handle);
            CloseHandle(root);
            return handle ? busy : unavailable;
        }
        marker_ = handle;
        directory_ = root;
        return {};
#else
        (void)directory;
        return unavailable;
#endif
    }
};

} // namespace kiln
