/* Print random doubles/floats with enough digits to be exact, parse them back,
 * count how many come back different. A correctly rounded strtod gives 0.
 *   cc -O2 -o rt strtod_roundtrip.c && ./rt            (libc strtod)
 * Link against libmujoco on QNX to test the port's replacement.          */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint64_t s = 0x9E3779B97F4A7C15ull;
static uint64_t next(void) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }

int main(int argc, char **argv)
{
    long n = argc > 1 ? atol(argv[1]) : 200000, bad_d = 0, bad_f = 0, done = 0;
    char buf[64];
    while (done < n) {
        uint64_t b = next(); double d; memcpy(&d, &b, sizeof d);
        uint32_t b32 = (uint32_t)next(); float f; memcpy(&f, &b32, sizeof f);
        if (d != d || d - d != 0 || f != f || f - f != 0) continue;   /* skip NaN/inf */
        snprintf(buf, sizeof buf, "%.17g", d);
        if (strtod(buf, NULL) != d) bad_d++;
        snprintf(buf, sizeof buf, "%.9g", (double)f);
        if (strtof(buf, NULL) != f) bad_f++;
        done++;
    }
    printf("{\"n\":%ld,\"double_wrong\":%ld,\"float_wrong\":%ld,\"strtof_2_1\":\"%.9g\"}\n",
           n, bad_d, bad_f, strtof("2.1", NULL));
    return 0;
}
