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
        ? bf.bf_step_mode(&in,&brain,selected_mode) : bf.bf_step(&in,&brain);
    #else
    const auto status=bf.bf_step(&in,&brain);
    #endif
    if(status!=BF_OK){
        rc.armed=false;drives.fill(0);gate.reset();fc_message=String::utf8(bf.bf_last_error());return;
    }
    if(brain.failsafe){gate.reset();rc.armed=false;}
    if(rc.armed && !brain.armed)fc_message=String::utf8(bf.bf_arm_reason());
    else fc_message=String();
    rc.armed=rc.armed && brain.armed;
    for(int j=0;j<4;j++)drives[j]=rc.armed?brain.motor[j]*motor_scale:0.;
    requested=Vector3(brain.setpoint_dps[0],brain.setpoint_dps[1],brain.setpoint_dps[2]);
    craft.config.propsOut=brain.props_out!=0;
}
#endif

// A practice launch and a replay start with the same freshly opened
// controller. Ordinary pad resets, guide playback and the lab stay resident.
bool practice_failure(const String& message){
    practice_blocked=true;
    interrupt();
    rest.reset(false);
    powered=false;selected_mode=-1;requested=Vector3();drives.fill(0);
    craft.state.motor.fill(0);
    #ifdef KILN_BF
    brain={};have_osd=false;
    #endif
    fc_message=message;
    return false;
}

bool reset_practice(Vector3 p,double yaw){
    if(!p.is_finite() || !std::isfinite(yaw) || pending_site)
        return practice_failure("The launch point is unavailable.");
    #ifdef KILN_BF
    if(!bf_active && practice_blocked)
        return practice_failure("Reopen the aircraft before flying.");
    if(bf_active){
        bf_settings settings{};
        if(!bf.ready() || bf.bf_port()!=0 || brain.clients || bf.bf_get_settings(&settings)!=BF_OK ||
           settings.hd!=int(profile.hd))
            return practice_failure("Disconnect the App and reopen this aircraft.");
        kiln::ControllerProfile::ReadLock before,after;
        if(!before.matches(profile))
            return practice_failure("The saved tune has changed or is unavailable. Reopen this aircraft.");
        interrupt();
        brain={};have_osd=false;bf_active=false;
        if(bf.release()!=BF_OK || bf.acquire()!=BF_OK)
            return practice_failure(String::utf8(bf.reason()));
        if(bf.bf_open(profile.path.c_str(),int(profile.hd))!=BF_OK)
            return practice_failure(String::utf8(bf.bf_last_error()));
        bf_active=true;
        practice_blocked=false;
        reset_pad(p,yaw);
        if(!fc_message.is_empty() || bf.bf_port()!=0 || !after.matches(profile) ||
           bf.bf_get_settings(&settings)!=BF_OK || settings.hd!=int(profile.hd)){
            bf.bf_close();
            bf_active=false;
            return practice_failure("Could not reproduce the controller setup. Reopen this aircraft.");
        }
        return true;
    }
    #endif
    practice_blocked=false;
    fc_message=String();
    reset_pad(p,yaw);
    return true;
}

Dictionary controller(String action,String data,int value){
    String report;
    bool ok=false;
    #ifdef KILN_BF
    have_osd=false;
    const std::string bytes=raw_text(data);
    if(action=="open" || action=="close" || action=="connect")selected_mode=-1;
    bool remember=false;
    const bool editing=action=="apply" ||
        (action=="connect" && value && bf_active && !bf.bf_port());
    // Refuse changes made against a stale image. A failed retry must not
    // recreate a lost EEPROM or silently accept a different OSD bank.
    if(bf_active && editing && (practice_blocked || !profile.unchanged())){
        report="The saved tune changed or is unavailable. Reopen this aircraft.";
        practice_failure(report);
    }else if(action=="close"){
        // A refused first save can leave a pending write without an active
        // session. Only the original controller can retry that exact image.
        bf.bf_close();
        bf_active=false;brain={};ok=true;
        profile={};practice_blocked=false;
    }else if(action=="open"){
        ok=bf.ready() && bf.bf_abi()==BF_ABI &&
            bf.bf_open(bytes.c_str(),value!=0)==BF_OK;
        if(!ok && bf_active)bf.bf_close();
        bf_active=ok;brain={};practice_blocked=!ok;
        profile={};
        if(ok && !profile.capture(bytes,value!=0)){
            bf.bf_close();
            bf_active=false;
            ok=false;
            report="Could not verify this aircraft’s tune and layout files.";
            practice_failure(report);
        }
    }else if(bf_active && action=="connect"){
        const bool listening=bf.bf_port()!=0;
        ok=bf.bf_configurator(value?5761:0)==BF_OK;
        if(ok && !value){
            brain.clients=0;
            remember=listening;
        }
    }else if(bf_active && (action=="apply" || action=="preview") && bytes.size()<=262144 && size_t(data.to_utf8_buffer().size())==bytes.size()){
        std::vector<char> lines(524288,0);
        auto size=uint32_t(lines.size());
        ok=(action=="apply"?bf.bf_apply(bytes.c_str(),lines.data(),size):
                             bf.bf_preview(bytes.c_str(),lines.data(),size))==BF_OK;
        report=String::utf8(lines.data());
        remember=ok && action=="apply";
    }
    if(remember && !profile.refresh_image()){
        report="Could not verify the saved settings. Reopen this aircraft.";
        ok=false;
        practice_failure(report);
    }
    if(ok)fc_message=String();
    else if(!report.is_empty() && practice_blocked)fc_message=report;
    else{
        fc_message=String::utf8(bf.bf_last_error());
        if(fc_message.is_empty())fc_message="Controller operation unavailable.";
    }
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
    d["port"]=0;d["clients"]=0;d["version"]="Acro";d["supplied"]=false;
    #ifdef KILN_BF
    d["supplied"]=true;d["available"]=bf.ready() && bf.bf_abi()==BF_ABI;
    d["version"]=String::utf8(bf.bf_version());
    if(bf_active){
        d["port"]=bf.bf_port();d["clients"]=brain.clients;
        d["reason"]=String::utf8(bf.bf_arm_reason());
        d["inhibit"]=int64_t(brain.arming_disabled);d["battery"]=brain.battery_state;
        #ifdef BF_HAS_VIRTUAL_MODES
        d["modes_available"]=true;d["modes"]=int(brain.modes & 3);
        #endif
        bf_settings c{};
        if(bf.bf_get_settings(&c)==BF_OK){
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
        if(bf.bf_render(result.ptrw(),w,h,w*4)!=BF_OK)result.clear();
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
    if(bf_active && bf.bf_osd(&next)==BF_OK){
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
    if(bf_active && bf.bf_osd(&c)==BF_OK){
        data.resize(c.cols*c.rows);
        for(int y=0;y<c.rows;++y)
            std::copy_n(c.cells+y*BF_OSD_COLS,c.cols,data.ptrw()+y*c.cols);
    }
    #endif
    return data;
}
