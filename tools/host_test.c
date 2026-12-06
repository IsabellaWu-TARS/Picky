/* Host-side check for firmware/pixfmt.h — no board required.
 *
 *   python3 tools/demo.py
 *   clang -O2 -std=c11 -o /tmp/pixcheck tools/host_test.c
 *   /tmp/pixcheck out/demo.pix
 *
 * Prints the header and a FNV-1a checksum per decoded frame. tools/test_pixfmt.py
 * prints the same checksums; if they match, editor and firmware agree.
 */

#include <stdio.h>
#include <stdlib.h>

#include "../firmware/pixfmt.h"

static uint32_t fnv1a32(const uint8_t *data, size_t len)
{
    uint32_t h = 0x811C9DC5u;
    for (size_t i = 0; i < len; i++) {
        h ^= data[i];
        h *= 0x01000193u;
    }
    return h;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: %s FILE.pix\n", argv[0]);
        return 2;
    }

    FILE *f = fopen(argv[1], "rb");
    if (!f) {
        perror("open");
        return 2;
    }
    if (fseek(f, 0, SEEK_END) != 0) {
        perror("seek");
        fclose(f);
        return 2;
    }
    long size = ftell(f);
    if (size <= 0) {
        fprintf(stderr, "empty file\n");
        fclose(f);
        return 2;
    }
    rewind(f);

    uint8_t *blob = malloc((size_t)size);
    if (!blob) {
        fprintf(stderr, "out of memory\n");
        fclose(f);
        return 2;
    }
    if (fread(blob, 1, (size_t)size, f) != (size_t)size) {
        fprintf(stderr, "short read\n");
        free(blob);
        fclose(f);
        return 2;
    }
    fclose(f);

    pix_t pix;
    int rc = pix_parse(&pix, blob, (size_t)size);
    if (rc != PIX_OK) {
        fprintf(stderr, "pix_parse failed: %d\n", rc);
        free(blob);
        return 1;
    }

    printf("file      %s (%ld bytes)\n", argv[1], size);
    printf("size      %ux%u\n", pix.width, pix.height);
    printf("frames    %u @ %u ms\n", pix.frame_count, pix.frame_delay_ms);
    printf("palette   %u\n", pix.palette_count);

    uint16_t *fb = malloc((size_t)pix.width * pix.height * sizeof(uint16_t));
    if (!fb) {
        fprintf(stderr, "out of memory\n");
        free(blob);
        return 2;
    }

    int failures = 0;
    for (uint8_t i = 0; i < pix.frame_count; i++) {
        rc = pix_decode_frame(&pix, i, fb);
        if (rc != PIX_OK) {
            printf("frame %3u  ERROR %d\n", i, rc);
            failures++;
            continue;
        }
        printf("frame %3u  checksum %08x\n", i,
               fnv1a32((const uint8_t *)fb, (size_t)pix.width * pix.height * sizeof(uint16_t)));
    }

    free(fb);
    free(blob);
    return failures ? 1 : 0;
}
