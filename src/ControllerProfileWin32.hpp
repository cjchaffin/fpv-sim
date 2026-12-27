#pragma once

#include "ControllerProfileSnapshot.hpp"
#include <iterator>
#include <string_view>
#include <windows.h>

namespace kiln {

class ControllerProfileWin32 {
    std::wstring base;
    HANDLE folder = INVALID_HANDLE_VALUE;
    HANDLE handles[3]{INVALID_HANDLE_VALUE,INVALID_HANDLE_VALUE,INVALID_HANDLE_VALUE};
    std::size_t next = 0;

public:
    ControllerProfileWin32() = default;
    ControllerProfileWin32(const ControllerProfileWin32&) = delete;
    ControllerProfileWin32& operator=(const ControllerProfileWin32&) = delete;
    ~ControllerProfileWin32(){
        for(auto handle:handles)if(handle!=INVALID_HANDLE_VALUE)CloseHandle(handle);
        if(folder!=INVALID_HANDLE_VALUE)CloseHandle(folder);
    }

    bool open(const std::string& path){
        if(folder!=INVALID_HANDLE_VALUE)return false;
        int length=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,path.c_str(),-1,nullptr,0);
        if(length<4 || length>=32767)return false;
        base.resize(length);
        if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,path.c_str(),-1,base.data(),length))return false;
        base.pop_back();
        if(base[1]!=L':' || (base[2]!=L'\\' && base[2]!=L'/'))return false;
        folder=CreateFileW(base.c_str(),FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE,
            nullptr,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        BY_HANDLE_FILE_INFORMATION dir{};
        return folder!=INVALID_HANDLE_VALUE && GetFileInformationByHandle(folder,&dir) &&
            (dir.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY) &&
            !(dir.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT);
    }

    ProfileRead read(std::string_view name,std::vector<std::uint8_t>& bytes,std::size_t limit){
        if(next>=std::size(handles))return ProfileRead::error;
        auto file=base+L"\\"+std::wstring(name.begin(),name.end());
        auto handle=handles[next++]=CreateFileW(file.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,
            OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        if(handle==INVALID_HANDLE_VALUE){
            auto error=GetLastError();
            return error==ERROR_FILE_NOT_FOUND ? ProfileRead::missing : ProfileRead::error;
        }
        BY_HANDLE_FILE_INFORMATION info{};
        if(GetFileType(handle)!=FILE_TYPE_DISK || !GetFileInformationByHandle(handle,&info) ||
           (info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) ||
           info.nFileSizeHigh || !info.nFileSizeLow || info.nFileSizeLow>limit)return ProfileRead::error;
        bytes.resize(info.nFileSizeLow);
        DWORD got=0;
        if(!ReadFile(handle,bytes.data(),info.nFileSizeLow,&got,nullptr) || got!=bytes.size())
            return ProfileRead::error;
        return ProfileRead::complete;
    }
};

} // namespace kiln
