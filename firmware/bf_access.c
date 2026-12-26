// Private register access built with the pinned Betaflight target's definitions.
// C++ and MSVC callers only see the plain C structs in bf_flight.h.
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "platform.h"
#include "common/filter.h"
#include "config/config.h"
#include "config/config_eeprom.h"
#include "drivers/osd.h"
#include "fc/controlrate_profile.h"
#include "fc/core.h"
#include "fc/rc.h"
#include "fc/rc_modes.h"
#include "fc/runtime_config.h"
#include "flight/failsafe.h"
#include "flight/pid.h"
#include "osd/osd.h"
#include "pg/vcd.h"
#include "sensors/battery.h"
#include "sensors/gyro.h"
#include "bf_flight.h"

#if !defined(SIMULATOR_BUILD) || !defined(SITL)
#error "The Kiln virtual controller requires a simulator target."
#endif

// A profile can assign an arbitrary role to any real RC channel. This
// virtual selector is separate from every channel and from the mode mask.
static int virtualLevelMode = -1;

void sim_select_level_mode(int mode)
{
    virtualLevelMode = mode;
}

bool sim_level_requested(boxId_e box)
{
    if (virtualLevelMode >= 0 && ARMING_FLAG(ARMED) && !failsafeIsActive()) {
        if (box == BOXANGLE) return virtualLevelMode == BF_MODE_ANGLE;
        if (box == BOXHORIZON) return virtualLevelMode == BF_MODE_HORIZON;
    }
    return IS_RC_MODE_ACTIVE(box);
}

void sim_read_rates(unsigned index, bf_settings *out)
{
    out->rates_type = -1;
    if (index >= CONTROL_RATE_PROFILE_COUNT) return;
    const controlRateConfig_t *rates = controlRateProfiles(index);
    out->rates_type = rates->rates_type;
    for (int n = 0; n != 3; ++n) {
        out->rc_rate[n] = rates->rcRates[n];
        out->srate[n] = rates->rates[n];
        out->expo[n] = rates->rcExpo[n];
        out->rate_limit[n] = rates->rate_limit[n];
    }
}

void sim_read_settings(bf_settings *out)
{
    out->pid_profile = getCurrentPidProfileIndex();
    out->rate_profile = getCurrentControlRateProfileIndex();
    sim_read_rates(out->rate_profile, out);
    for (int n = 0; n != 3; ++n) {
        out->p[n] = currentPidProfile->pid[n].P;
        out->i[n] = currentPidProfile->pid[n].I;
        out->d[n] = currentPidProfile->pid[n].D;
        out->f[n] = currentPidProfile->pid[n].F;
    }
    out->warning_cv = batteryConfig()->vbatwarningcellvoltage;
    out->critical_cv = batteryConfig()->vbatmincellvoltage;
    out->vbat_pos = osdElementConfig()->item_pos[OSD_MAIN_BATT_VOLTAGE];
    out->warnings_pos = osdElementConfig()->item_pos[OSD_WARNINGS];
    out->hd = vcdProfile()->video_system == VIDEO_SYSTEM_HD;
}

int sim_max_cell_voltage(void)
{
    return batteryConfig()->vbatmaxcellvoltage;
}

void sim_read_telemetry(bf_output *out)
{
    for (int n = 0; n != 3; ++n) {
        const float sign = n == 2 ? -1.0f : 1.0f;
        out->setpoint_dps[n] = sign * getSetpointRate(n);
        out->gyro_dps[n] = sign * gyro.gyroADCf[n];
    }
    out->battery_state = getVoltageState();
}

void sim_reset_throttle_filter(void)
{
    pt3Filter_t *filter = &getRcSmoothingData()->filterSetpoint[THROTTLE];
    pt3FilterInit(filter, filter->k);
}

void sim_reset_stick_filters(void)
{
    // Reset the running feedforward sums using the active rate profile.
    // initRcProcessing updates PT3 cutoffs but retains their sample history.
    initRcProcessing();
    rcSmoothingFilter_t *s = getRcSmoothingData();
    for (int axis = FD_ROLL; axis <= FD_YAW; ++axis) {
        pt3FilterInit(&s->filterSetpoint[axis], s->filterSetpoint[axis].k);
        pt3FilterInit(&s->filterFeedforward[axis], s->filterFeedforward[axis].k);
    }
}

void sim_disarm(void)
{
    if (ARMING_FLAG(ARMED)) disarm(DISARM_REASON_SWITCH);
    pidResetIterm();
    // An abrupt browser disconnect must not leave a phantom MSP interlock.
    unsetArmingDisabled(ARMING_DISABLED_MSP);
}

int sim_layout_size(void) { return sizeof(osdElementConfig()->item_pos); }
void sim_get_layout(void *out)
{
    memcpy(out, osdElementConfig()->item_pos, sizeof(osdElementConfig()->item_pos));
}
void sim_put_layout(const void *in)
{
    memcpy(osdElementConfigMutable()->item_pos, in, sizeof(osdElementConfig()->item_pos));
}

uint8_t *sim_eeprom(void) { return eepromData; }
int sim_eeprom_size(void) { return sizeof(eepromData); }
bool sim_eeprom_valid(void) { return isEEPROMVersionValid() && isEEPROMStructureValid(); }
