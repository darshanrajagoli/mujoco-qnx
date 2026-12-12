/* Same inputs as ../strtod_roundtrip.c, but log every case so a third party can
 * judge it: original bits, the printed string, and the bits strtod/strtof returned.
 * Lines: D <orig_hex> <string> <parsed_hex>   and   F <orig_hex> <string> <parsed_hex> */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint64_t s = 0x9E3779B97F4A7C15ull;
static uint64_t next(void) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }
int main(int argc, char **argv)
{
    long n = argc > 1 ? atol(argv[1]) : 200000, done = 0;
    char buf[64];
    while (done < n) {
        uint64_t b = next(); double d; memcpy(&d, &b, sizeof d);
        uint32_t b32 = (uint32_t)next(); float f; memcpy(&f, &b32, sizeof f);
        if (d != d || d - d != 0 || f != f || f - f != 0) continue;
        snprintf(buf, sizeof buf, "%.17g", d);
        double pd = strtod(buf, NULL); uint64_t pb; memcpy(&pb, &pd, 8);
        printf("D %016llx %s %016llx\n", (unsigned long long)b, buf, (unsigned long long)pb);
        snprintf(buf, sizeof buf, "%.9g", (double)f);
        float pf = strtof(buf, NULL); uint32_t pfb; memcpy(&pfb, &pf, 4);
        printf("F %08x %s %08x\n", b32, buf, pfb);
        done++;
    }
    return 0;
}
