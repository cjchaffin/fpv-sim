#include "ControllerProfile.hpp"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>

namespace fs = std::filesystem;

static void expect_locked(const fs::path& path,DWORD access){
    auto handle=CreateFileW(path.c_str(),access,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
        nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    assert(handle==INVALID_HANDLE_VALUE && GetLastError()==ERROR_SHARING_VIOLATION);
}

int main(){
    // Run in a fresh local scratch directory. Never reuse an existing fixture.
    auto dir=fs::current_path()/L"snapshot-\u96ea";
    if(!fs::create_directory(dir))return 1;
    auto eeprom=dir/"controller.eeprom";
    auto hd=dir/"hd.osd";
    auto analog=dir/"analog.osd";
    auto name=dir.u8string();
    kiln::ControllerProfile p;
    assert(!p.capture("relative",false) && !p.capture(name+"\xff",true));
    assert(!p.capture(name,false));
    std::ofstream(eeprom,std::ios::binary)<<"tune";
    assert(p.capture(name,true) && p.unchanged());
    std::ofstream(hd)<<"hd";
    std::ofstream(analog)<<"analog";
    assert(!p.unchanged() && !p.refresh_image());
    assert(p.capture(name,true));
    {
        kiln::ControllerProfile::ReadLock before,after;
        assert(before.matches(p) && after.matches(p));
        for(const auto& file:{eeprom,hd,analog}){
            expect_locked(file,GENERIC_WRITE);
            expect_locked(file,DELETE);
        }
    }
    std::ofstream(eeprom)<<"edit";
    assert(!p.unchanged() && p.refresh_image() && p.unchanged());
    {
        std::ofstream writer(analog,std::ios::app);
        assert(writer && !p.unchanged() && !p.refresh_image());
    }
    assert(p.unchanged());
    fs::resize_file(eeprom,1024*1024);
    assert(p.refresh_image());
    fs::resize_file(eeprom,1024*1024+1);
    assert(!p.refresh_image());
    fs::resize_file(eeprom,0);
    assert(!p.capture(name,true));
    for(const auto& file:{eeprom,hd,analog,dir})assert(fs::remove(file));
    std::cout<<"Windows profile read lock checks passed\n";
}
