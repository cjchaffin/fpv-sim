#pragma once

#ifdef __cplusplus
extern "C" {
#endif

// Demo only. One simulation thread and one open/close per process.
// Metres, body-to-world quaternion (+Y up, -Z forward), m/s, pack volts.
// ready means eligible for a fresh rising arm request. armed is firmware-confirmed.
typedef struct {
    float x,y,z,qx,qy,qz,qw,speed,volts,throttle;
    int ticks,armed,ready,error;
} PilotState;

int pilot_open(void);
// Hold arm low with centred sticks and throttle <= .05 for 200 ms, then
// keep arm high to fly. Axes in [-1,1], throttle in [0,1]. A gap over
// 100 ms returns to the launch pad and clears the interlock.
PilotState pilot_frame(double seconds,float roll,float pitch,float yaw,float throttle,int arm);
void pilot_reset(void);
void pilot_close(void);

#ifdef __cplusplus
}
#endif
