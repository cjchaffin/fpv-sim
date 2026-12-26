#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>
#include <utility>
#include <windows.h>

namespace kiln {

// Retain just the controller bytes from the last successful open or edit.
// A practice reset must never create a new EEPROM or switch an OSD bank.
struct ControllerProfile {
    std::string path;
    bool hd = false;
    using Bytes = std::vector<std::uint8_t>;
    std::array<Bytes,3> files;

    // While replacing the controller, refuse changes to any existing files.
    // On return the caller still owns the process-wide hangar lock.
    class ReadLock {
        HANDLE folder = INVALID_HANDLE_VALUE;
        HANDLE handles[3]{INVALID_HANDLE_VALUE,INVALID_HANDLE_VALUE,INVALID_HANDLE_VALUE};
        static constexpr const wchar_t* names[] = {L"controller.eeprom",L"hd.osd",L"analog.osd"};
    public:
        ReadLock() = default;
        ReadLock(const ReadLock&) = delete;
        ReadLock& operator=(const ReadLock&) = delete;
        ~ReadLock(){
            for(auto handle:handles)if(handle!=INVALID_HANDLE_VALUE)CloseHandle(handle);
            if(folder!=INVALID_HANDLE_VALUE)CloseHandle(folder);
        }
        bool read(ControllerProfile& p){
            if(p.path==":demo:")return true;
            if(p.path.empty() || p.path.find('\0')!=std::string::npos)return false;
            int length=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,p.path.c_str(),-1,nullptr,0);
            if(length<4 || length>=32767)return false;
            std::wstring base(length,L'\0');
            if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,p.path.c_str(),-1,base.data(),length))return false;
            base.pop_back();
            if(base[1]!=L':' || (base[2]!=L'\\' && base[2]!=L'/'))return false;
            folder=CreateFileW(base.c_str(),FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE,
                nullptr,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
            BY_HANDLE_FILE_INFORMATION dir{};
            if(folder==INVALID_HANDLE_VALUE || !GetFileInformationByHandle(folder,&dir) ||
               !(dir.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY) ||
               (dir.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT))return false;
            for(size_t i=0;i<p.files.size();++i){
                auto f=base+L"\\"+names[i];
                auto handle=handles[i]=CreateFileW(f.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,
                    OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
                if(handle==INVALID_HANDLE_VALUE){
                    if(i>0 && GetLastError()==ERROR_FILE_NOT_FOUND)continue;
                    return false;
                }
                BY_HANDLE_FILE_INFORMATION info{};
                if(GetFileType(handle)!=FILE_TYPE_DISK || !GetFileInformationByHandle(handle,&info) ||
                   (info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) ||
                   info.nFileSizeHigh || !info.nFileSizeLow || info.nFileSizeLow>1024*1024)return false;
                auto& bytes=p.files[i];
                bytes.resize(info.nFileSizeLow);
                DWORD got=0;
                if(!ReadFile(handle,bytes.data(),info.nFileSizeLow,&got,nullptr) || got!=bytes.size())return false;
            }
            return true;
        }
        bool matches(const ControllerProfile& p){
            ControllerProfile current;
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
        ControllerProfile snapshot;
        snapshot.path=path;
        snapshot.hd=hd;
        ReadLock lock;
        if(!lock.read(snapshot) || snapshot.files[1]!=files[1] || snapshot.files[2]!=files[2])
            return false;
        files[0]=std::move(snapshot.files[0]);
        return true;
    }

    bool capture(const std::string& name,bool layout){
        ControllerProfile snapshot;
        snapshot.path=name;
        snapshot.hd=layout;
        ReadLock lock;
        bool ok=lock.read(snapshot);
        *this=ok?std::move(snapshot):ControllerProfile{};
        return ok;
    }
};

} // namespace kiln
