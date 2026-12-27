/* Native host and Simulator CLI. No renderer, networking or device input. */
#include "bf_flight.h"
#include <math.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

_Static_assert(sizeof(bf_input) == 120 && sizeof(bf_output) == 68, "ABI 1 sizes");
_Static_assert(offsetof(bf_input, gyro_dps) == 20 && offsetof(bf_input, cells) == 116,
               "input offsets");
_Static_assert(offsetof(bf_output, armed) == 40 && offsetof(bf_output, modes) == 60,
               "output offsets");

#ifdef KILN_CORE
int replay(const char *, const char *);
#endif

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    if (!strcmp(argv[1], "core")) {
#ifdef KILN_CORE
        int rc = replay(argv[2], argv[3]);
        if (rc) fprintf(stderr, "replay error %d\n", rc);
        return rc;
#else
        return 3;
#endif
    }
    int inputs_only = !strcmp(argv[1], "inputs");
    if (!inputs_only && strcmp(argv[1], "fixture")) return 4;
    FILE *in = fopen(argv[2], "rb"), *ref = inputs_only ? NULL : fopen(argv[3], "rb");
    if (!in || (!inputs_only && !ref)) return 5;
    for (int t = 0; t < 2000; ++t) {
        bf_input i;
        bf_output o = {0};
        if (fread(&i, sizeof i, 1, in) != 1 || (!inputs_only && fread(&o, sizeof o, 1, ref) != 1))
            return 6;
        if (i.cells != 6 || i.arm != (t >= 300 && t < 1900) ||
            i.throttle != (t >= 450 && t < 1850 ? .32f : 0.f) ||
            (!inputs_only && o.armed != (t >= 305 && t <= 1916)) || o.clients || o.failsafe ||
            (o.modes & 3)) return 7;
        float sticks[] = {i.roll, i.pitch, i.yaw};
        for (int k = 0; k < 3; ++k) {
            int phase = t - 600 - k * 400;
            float stick = phase < 0 || phase >= 400 ? 0 : phase < 200 ? .25f : -.25f;
            double gyro = stick ? 30 * sin(phase * 3.141592653589793 / 200) : 0;
            if (sticks[k] != stick || !isfinite(i.gyro_dps[k]) ||
                fabs(i.gyro_dps[k] - gyro) > .00001 ||
                !isfinite(o.setpoint_dps[k]) || !isfinite(o.gyro_dps[k])) return 8;
        }
        for (int k = 0; k < 4; ++k)
            if (!(o.motor[k] >= 0 && o.motor[k] <= 1)) return 9;
    }
    if (fgetc(in) != EOF || ferror(in) || (ref && (fgetc(ref) != EOF || ferror(ref)))) return 10;
    fclose(in);
    if (ref) fclose(ref);
    if (inputs_only) puts("PASS ABI 1 layout and 2000 inputs");
    else puts("PASS fixture only: ABI 1, 2000 records, no firmware executed");
    return 0;
}
