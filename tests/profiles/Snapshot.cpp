#include "ControllerProfileSnapshot.hpp"
#include <cassert>
#include <iostream>
#include <map>

using Bytes = std::vector<std::uint8_t>;
using kiln::ProfileRead;

struct MemoryReader {
    inline static std::map<std::string,Bytes> disk;
    inline static std::string failed;
    inline static int locks = 0;
    bool held = false;

    bool open(const std::string& path){
        assert(path=="test");
        ++locks;
        held=true;
        return true;
    }
    ~MemoryReader(){if(held)--locks;}
    ProfileRead read(const std::string& name,Bytes& bytes,std::size_t limit){
        assert(held && limit==1024*1024);
        if(name==failed)return ProfileRead::error;
        auto file=disk.find(name);
        if(file==disk.end())return ProfileRead::missing;
        bytes=file->second;
        return ProfileRead::complete;
    }
};

int main(){
    using Profile = kiln::ControllerProfileSnapshot<MemoryReader>;
    auto& disk=MemoryReader::disk;
    Profile p;
    assert(p.capture(":demo:",false) && p.unchanged() && p.refresh_image());
    assert(!p.capture(std::string("test\0suffix",11),true));
    assert(!p.capture("test",true));
    disk["controller.eeprom"]={1,0,2};
    assert(p.capture("test",true) && p.hd && p.unchanged());
    assert(p.files[0]==disk.at("controller.eeprom") && p.files[1].empty() && p.files[2].empty());
    {
        Profile::ReadLock before,after;
        assert(before.matches(p) && after.matches(p) && MemoryReader::locks==2);
    }
    assert(MemoryReader::locks==0);
    disk["controller.eeprom"]={2,0,1};
    assert(!p.unchanged() && p.refresh_image() && p.unchanged());
    const auto saved=p.files;
    disk["controller.eeprom"]={42};
    MemoryReader::failed="analog.osd";
    assert(!p.refresh_image() && p.files==saved && MemoryReader::locks==0);
    MemoryReader::failed.clear();
    disk["hd.osd"]={3};
    assert(!p.refresh_image() && p.files==saved);
    disk["analog.osd"]={4};
    assert(p.capture("test",false) && !p.hd && p.unchanged());
    disk.erase("analog.osd");
    assert(!p.unchanged() && !p.refresh_image());
    assert(p.capture("test",true) && p.files[2].empty());
    disk["hd.osd"].clear();
    assert(!p.capture("test",false) && p.path.empty() && !p.hd && p.files==Profile{}.files);
    disk["hd.osd"].resize(1024*1024);
    assert(p.capture("test",false));
    disk["hd.osd"].push_back(1);
    assert(!p.unchanged() && !p.refresh_image());
    disk.erase("controller.eeprom");
    assert(!p.capture("test",false) && MemoryReader::locks==0);
    std::cout<<"Controller snapshot checks passed\n";
}
