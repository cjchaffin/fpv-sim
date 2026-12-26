#include "ProfileLock.hpp"
#include <filesystem>
#include <iostream>
#include <string>
#include <type_traits>

namespace {
using Lock = kiln::ProfileLock;

static_assert(!std::is_copy_constructible_v<Lock>);
static_assert(!std::is_copy_assignable_v<Lock>);
static_assert(!std::is_move_constructible_v<Lock>);
static_assert(!std::is_move_assignable_v<Lock>);

std::string utf8(const wchar_t* arg) {
    return std::filesystem::path(arg).u8string();
}

int report(const std::string& result) {
    if (result.empty()) {
        std::cout << "ACQUIRED" << std::endl;
        return 0;
    }
    const int code = result == Lock::busy ? 10 : result == Lock::missing ? 11 : 12;
    std::cout << (code == 10 ? "BUSY " : code == 11 ? "MISSING " : "UNAVAILABLE ") << result << std::endl;
    return code;
}

int sameProcess(const std::string& folder, const std::string& other) {
    Lock contender;
    {
        Lock first, second;
        if (!first.acquire(folder).empty()) return 20;
        if (first.acquire(folder) != Lock::busy || first.acquire(other) != Lock::busy) return 21;
        if (contender.acquire(folder) != Lock::busy || second.acquire(folder) != Lock::busy) return 22;
        if (!second.acquire(other).empty()) return 23;
        if (contender.acquire(other) != Lock::busy || contender.acquire(folder) != Lock::busy) return 24;
    }
    // A rejected instance can acquire after the owner leaves, without
    // inheriting an old handle or pinning a busy object.
    if (!contender.acquire(folder).empty()) return 25;
    Lock invalid;
    if (invalid.acquire("") != Lock::unavailable || invalid.acquire(".") != Lock::unavailable ||
        invalid.acquire("C:relative") != Lock::unavailable ||
        invalid.acquire(other + '\0' + "tail") != Lock::unavailable ||
        invalid.acquire(other + "\xFF") != Lock::unavailable) return 26;
    if (!invalid.acquire(other).empty()) return 27;
    DWORD before{}, after{};
    if (!GetProcessHandleCount(GetCurrentProcess(), &before)) return 28;
    for (int i = 0; i < 512; ++i) {
        Lock busy;
        if (busy.acquire(folder) != Lock::busy || busy.acquire(other) != Lock::busy) return 29;
    }
    if (!GetProcessHandleCount(GetCurrentProcess(), &after) || after != before) return 30;
    std::cout << "SAME_PROCESS_OK" << std::endl;
    return 0;
}
} // namespace

int wmain(int argc, wchar_t** argv) {
    if (argc < 3 || argc > 4) return 2;
    const std::wstring mode(argv[1]);
    const auto folder = utf8(argv[2]);
    if (mode == L"local" && argc == 4) return sameProcess(folder, utf8(argv[3]));
    if (mode != L"probe" && mode != L"hold" && mode != L"race") return 2;
    std::string command;
    if (mode == L"race") {
        std::cout << "READY" << std::endl;
        if (!std::getline(std::cin, command) || command != "claim") return 3;
    }
    Lock guard;
    const int code = report(guard.acquire(folder));
    if (code || mode == L"probe") return code;
    // Closing the parent's pipe is also a clean shutdown.
    if (std::getline(std::cin, command) && command != "release") return 4;
    return 0;
}
