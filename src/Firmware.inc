// Methods of KilnCore. No background access to simulation or Godot objects.
// API is deliberately limited to isolated, virtual Betaflight instances.
#ifdef KILN_BF
void firmware_step(flight::Controls& rc){
    bf_input in{};
    const auto& s=craft.state;
    in.roll=float(rc.roll);in.pitch=float(rc.pitch);in.yaw=float(rc.yaw);in.throttle=float(rc.throttle);
    in.arm=rc.armed?1:0;
    const auto rates=craft.ratesDps();
    for(int i=0;i<3;i++){
        in.gyro_dps[i]=float(rates[i]);in.accel[i]=float(s.specificForce[i]);
        in.position[i]=float(s.position[i]);in.velocity[i]=float(s.velocity[i]);
    }
    auto q=view(s.attitude);
    for(int i=0;i<4;i++){in.rpm[i]=float(s.rpm[i]);in.attitude[i]=q[i];}
    in.volts=float(s.voltage);in.amps=float(s.current);in.mah=float(s.usedMah);
    in.open_volts=float(craft.openCircuit());in.cells=craft.config.cells;
    // The switch cannot request arming. Disabled aircraft and normal stock
    // demonstrations keep the original controller path.
    #ifdef BF_HAS_VIRTUAL_MODES
    const auto status=(rc.armed && selected_mode>=0)
        ? bf_step_mode(&in,&brain,selected_mode) : bf_step(&in,&brain);
    #else
    const auto status=bf_step(&in,&brain);
    #endif
    if(status!=BF_OK){
        rc.armed=false;drives.fill(0);gate.reset();fc_message=String::utf8(bf_last_error());return;
    }
    if(brain.failsafe){gate.reset();rc.armed=false;}
    if(rc.armed && !brain.armed)fc_message=String::utf8(bf_arm_reason());
    else fc_message=String();
    rc.armed=rc.armed && brain.armed;
    for(int j=0;j<4;j++)drives[j]=rc.armed?brain.motor[j]*motor_scale:0.;
    requested=Vector3(brain.setpoint_dps[0],brain.setpoint_dps[1],brain.setpoint_dps[2]);
    craft.config.propsOut=brain.props_out!=0;
}
#endif

Dictionary controller(String action,String data,int value){
    String report;
    bool ok=false;
    #ifdef KILN_BF
    have_osd=false;
    const std::string bytes=raw_text(data);
    if(action=="open" || action=="close" || action=="connect")selected_mode=-1;
    if(action=="close"){
        if(bf_active)bf_close();
        bf_active=false;brain={};ok=true;fc_message=String();
    }else if(action=="open"){
        ok=bf_abi()==BF_ABI && bf_open(bytes.c_str(),value!=0)==BF_OK;
        if(!ok && bf_active)bf_close();
        bf_active=ok;brain={};
    }else if(bf_active && action=="connect"){
        ok=bf_configurator(value?5761:0)==BF_OK;
    }else if(bf_active && (action=="apply" || action=="preview") && bytes.size()<=262144 && size_t(data.to_utf8_buffer().size())==bytes.size()){
        std::vector<char> lines(524288,0);
        ok=(action=="apply"?bf_apply:bf_preview)(bytes.c_str(),lines.data(),uint32_t(lines.size()))==BF_OK;
        report=String::utf8(lines.data());
    }
    fc_message=ok?String():String::utf8(bf_last_error());
    #else
    (void)data;(void)value;
    ok=action=="close";
    fc_message=String();
    #endif
    Dictionary d=firmware_state();
    d["ok"]=ok;d["report"]=report;d["status"]=fc_message;
    return d;
}

Dictionary firmware_state() const{
    Dictionary d;d["active"]=bf_active;d["available"]=false;
    d["port"]=0;d["clients"]=0;d["version"]="Acro";
    #ifdef KILN_BF
    d["available"]=bf_abi()==BF_ABI;
    d["version"]=String::utf8(bf_version());
    if(bf_active){
        d["port"]=bf_port();d["clients"]=brain.clients;
        d["reason"]=String::utf8(bf_arm_reason());
        d["inhibit"]=int64_t(brain.arming_disabled);d["battery"]=brain.battery_state;
        #ifdef BF_HAS_VIRTUAL_MODES
        d["modes_available"]=true;d["modes"]=int(brain.modes & 3);
        #endif
        bf_settings c{};
        if(bf_get_settings(&c)==BF_OK){
            auto trip=[](const int32_t* p){return Vector3i(p[0],p[1],p[2]);};
            d["type"]=c.rates_type;d["rc_rate"]=trip(c.rc_rate);d["srate"]=trip(c.srate);
            d["expo"]=trip(c.expo);d["limit"]=trip(c.rate_limit);
            d["p"]=trip(c.p);d["i"]=trip(c.i);d["d"]=trip(c.d);d["f"]=trip(c.f);
            d["warn"]=c.warning_cv;d["critical"]=c.critical_cv;
            d["vbat_pos"]=c.vbat_pos;d["warnings_pos"]=c.warnings_pos;d["hd"]=c.hd;
            d["rate_profile"]=c.rate_profile;d["pid_profile"]=c.pid_profile;
            d["props_out"]=c.props_out!=0;
        }
    }
    #endif
    return d;
}
PackedByteArray osd(int w,int h){
    PackedByteArray result;
    #ifdef KILN_BF
    if(bf_active && w>0 && w<=1920 && h>0 && h<=1080){
        result.resize(w*h*4);
        if(bf_render(result.ptrw(),w,h,w*4)!=BF_OK)result.clear();
    }
    #else
    (void)w;(void)h;
    #endif
    return result;
}

// A 53 x 20 character view is far cheaper to compare than transferring a
// 3.5 MiB texture when the firmware has not changed a single character.
PackedByteArray osd_delta(int w,int h,bool force){
    #ifdef KILN_BF
    bf_canvas next{};
    if(bf_active && bf_osd(&next)==BF_OK){
        if(have_osd && !force && next.cols==previous_osd.cols && next.rows==previous_osd.rows &&
           std::equal(std::begin(next.cells),std::end(next.cells),std::begin(previous_osd.cells)))
            return {};
        previous_osd=next;
        have_osd=true;
        return osd(w,h);
    }
    #endif
    return {};
}
PackedByteArray osd_cells(){
    PackedByteArray data;
    #ifdef KILN_BF
    bf_canvas c{};
    if(bf_active && bf_osd(&c)==BF_OK){
        data.resize(c.cols*c.rows);
        for(int y=0;y<c.rows;++y)
            std::copy_n(c.cells+y*BF_OSD_COLS,c.cols,data.ptrw()+y*c.cols);
    }
    #endif
    return data;
}
