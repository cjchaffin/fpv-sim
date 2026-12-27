#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace kiln {

// A reader pins the directory and each opened file until destruction. Only
// an absent file can return missing. Refuse oversized files before allocating.
enum class ProfileRead { complete, missing, error };

// Retain just the controller bytes from the last successful open or edit.
// A practice reset must never create a new EEPROM or switch an OSD bank.
template<class Reader>
struct ControllerProfileSnapshot {
    std::string path;
    bool hd = false;
    using Bytes = std::vector<std::uint8_t>;
    std::array<Bytes,3> files;

    // The caller still owns the process-wide hangar lock. Use a separate
    // reader for each snapshot so both can stay pinned across a reset.
    class ReadLock {
        Reader reader;
        static constexpr const char* names[] = {"controller.eeprom","hd.osd","analog.osd"};
    public:
        ReadLock() = default;
        ReadLock(const ReadLock&) = delete;
        ReadLock& operator=(const ReadLock&) = delete;

        bool read(ControllerProfileSnapshot& p){
            decltype(p.files) snapshot;
            if(p.path!=":demo:"){
                if(p.path.empty() || p.path.find('\0')!=std::string::npos || !reader.open(p.path))
                    return false;
                for(std::size_t i=0;i<snapshot.size();++i){
                    constexpr std::size_t limit=1024*1024;
                    auto& bytes=snapshot[i];
                    const auto status=reader.read(names[i],bytes,limit);
                    if(i>0 && status==ProfileRead::missing){
                        bytes.clear();
                        continue;
                    }
                    if(status!=ProfileRead::complete || bytes.empty() || bytes.size()>limit)return false;
                }
            }
            p.files=std::move(snapshot);
            return true;
        }
        bool matches(const ControllerProfileSnapshot& p){
            ControllerProfileSnapshot current;
            current.path=p.path;
            return read(current) && current.files==p.files;
        }
    };

    bool unchanged() const {
        // Release all read handles before the owner commits its atomic rename.
        ReadLock lock;
        return lock.matches(*this);
    }

    bool refresh_image(){
        // An in-place tune edit may update the EEPROM. Switching the two OSD
        // banks is reserved for an explicit open in the other sensor format.
        ControllerProfileSnapshot snapshot;
        snapshot.path=path;
        snapshot.hd=hd;
        ReadLock lock;
        if(!lock.read(snapshot) || snapshot.files[1]!=files[1] || snapshot.files[2]!=files[2])
            return false;
        files[0]=std::move(snapshot.files[0]);
        return true;
    }

    bool capture(const std::string& name,bool layout){
        ControllerProfileSnapshot snapshot;
        snapshot.path=name;
        snapshot.hd=layout;
        ReadLock lock;
        bool ok=lock.read(snapshot);
        *this=ok?std::move(snapshot):ControllerProfileSnapshot{};
        return ok;
    }
};

} // namespace kiln
