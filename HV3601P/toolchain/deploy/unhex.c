/* unhex - decode an ASCII-hex file into raw bytes and print a FNV-1a hash.
 *
 * usage: unhex <hexfile> <outfile>
 *
 * Prints to stderr: "unhex: <bytes> bytes fnv=<8 hex digits>"
 * The hash lets the uploader verify the round trip without needing
 * md5sum/sha256sum on the device (BusyBox 1.17.2 has neither).
 *
 * Build (see ../build.ps1):
 *   zig cc -target arm-linux-musleabi -mcpu=cortex_a9 -mfloat-abi=soft -Os -s -o unhex unhex.c
 */
#include <stdio.h>
#include <stdlib.h>

static int hexval(int c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <hexfile> <outfile>\n", argv[0]);
        return 2;
    }

    FILE *in = fopen(argv[1], "rb");
    if (!in) { perror("unhex: open in"); return 1; }
    FILE *out = fopen(argv[2], "wb");
    if (!out) { perror("unhex: open out"); fclose(in); return 1; }

    static char buf[65536];
    static unsigned char obuf[32768];
    unsigned long total = 0;
    unsigned int fnv = 2166136261u;
    size_t n;
    int hi = -1;

    while ((n = fread(buf, 1, sizeof buf, in)) > 0) {
        size_t i, o = 0;
        for (i = 0; i < n; i++) {
            int v = hexval((unsigned char)buf[i]);
            if (v < 0) continue;          /* skip whitespace / newlines */
            if (hi < 0) { hi = v; continue; }
            obuf[o++] = (unsigned char)((hi << 4) | v);
            hi = -1;
        }
        for (i = 0; i < o; i++) {
            fnv ^= obuf[i];
            fnv *= 16777619u;
        }
        if (o && fwrite(obuf, 1, o, out) != o) {
            perror("unhex: write"); return 1;
        }
        total += o;
    }

    fclose(in);
    if (fclose(out) != 0) { perror("unhex: close"); return 1; }

    fprintf(stderr, "unhex: %lu bytes fnv=%08x\n", total, fnv);
    return 0;
}
