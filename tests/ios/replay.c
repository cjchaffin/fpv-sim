/* Compile as C11 with the ported ABI header. Run on one simulation thread. */
#include "../../firmware/bf_flight.h"
#include <stdio.h>
#include "network.h"
_Static_assert(sizeof(bf_input) == 120 && sizeof(bf_output) == 68, "ABI layout");

int replay(const char *bundle_input, const char *sandbox_output) {
    FILE *in = fopen(bundle_input, "rb");
    if (!in) return 1;
    FILE *out = fopen(sandbox_output, "wb");
    int result = 2;
    if (out && bf_abi() == 1 && !bf_open(":demo:", 0)) {
        result = 3;
        if (!bf_reset() && !bf_port()) {
            for (int t = 0; t < 2000; ++t) {
                bf_input i;
                bf_output o = {0};
                if (fread(&i, sizeof i, 1, in) != 1) { result = 5; goto finish; }
                if (bf_step(&i, &o)) { result = 6; goto finish; }
                if (o.clients || o.failsafe) { result = 7; goto finish; }
                if (!check_transport(t)) { result = 8; goto finish; }
                if (fwrite(&o, sizeof o, 1, out) != 1) { result = 9; goto finish; }
            }
            if (fgetc(in) == EOF && !ferror(in) && !bf_port()) result = 0;
        }
finish:
        bf_close();
    }
    fclose(in);
    if (out && fclose(out)) return 4;
    return result;
}
