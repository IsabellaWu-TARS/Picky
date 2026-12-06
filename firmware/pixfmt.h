#ifndef PIXFMT_H
#define PIXFMT_H

/*
 * Picky .pix decoder — spec: docs/PIXEL-FORMAT.md
 *
 * Decode straight into a RGB565 framebuffer sized width*height. No malloc,
 * no floating point, no libc beyond memcmp. Frames are decoded one at a time
 * so a 12-frame animation never needs more than one framebuffer of RAM.
 */

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define PIX_HEADER_SIZE 13
#define PIX_MAX_PALETTE 16
#define PIX_MAX_FRAMES 255

enum {
    PIX_OK = 0,
    PIX_ERR_MAGIC = -1,
    PIX_ERR_VERSION = -2,
    PIX_ERR_TRUNCATED = -3,
    PIX_ERR_FRAME = -4,
    PIX_ERR_RANGE = -5,
};

typedef struct {
    uint16_t width;
    uint16_t height;
    uint16_t frame_delay_ms;
    uint8_t frame_count;
    uint8_t palette_count;
    uint16_t palette[PIX_MAX_PALETTE];
    const uint8_t *blob;
    size_t len;
    size_t table_off;
} pix_t;

static inline uint16_t pix__u16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static inline uint32_t pix__u32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

/* Parse and validate the header. Returns PIX_OK or a negative error. */
static inline int pix_parse(pix_t *out, const uint8_t *blob, size_t len)
{
    if (out == NULL || blob == NULL)
        return PIX_ERR_RANGE;
    memset(out, 0, sizeof(*out));
    if (len < PIX_HEADER_SIZE)
        return PIX_ERR_TRUNCATED;
    if (memcmp(blob, "PIX1", 4) != 0)
        return PIX_ERR_MAGIC;
    if (blob[4] != 1)
        return PIX_ERR_VERSION;

    out->width = pix__u16(blob + 5);
    out->height = pix__u16(blob + 7);
    out->frame_count = blob[9];
    out->frame_delay_ms = pix__u16(blob + 10);
    out->palette_count = blob[12];

    if (out->width == 0 || out->height == 0)
        return PIX_ERR_RANGE;
    if (out->frame_count == 0)
        return PIX_ERR_RANGE;
    if (out->palette_count == 0 || out->palette_count > PIX_MAX_PALETTE)
        return PIX_ERR_RANGE;

    out->table_off = PIX_HEADER_SIZE + (size_t)2 * out->palette_count;
    if (out->table_off + (size_t)4 * out->frame_count > len)
        return PIX_ERR_TRUNCATED;

    for (uint8_t i = 0; i < out->palette_count; i++)
        out->palette[i] = pix__u16(blob + PIX_HEADER_SIZE + 2 * (size_t)i);

    out->blob = blob;
    out->len = len;
    return PIX_OK;
}

/* Byte offset of frame `index`, or 0 if it does not point inside the blob. */
static inline size_t pix_frame_offset(const pix_t *p, uint8_t index)
{
    if (index >= p->frame_count)
        return 0;
    size_t data_start = p->table_off + (size_t)4 * p->frame_count;
    size_t at = pix__u32(p->blob + p->table_off + (size_t)4 * index);
    if (at < data_start || at >= p->len)
        return 0;
    return at;
}

/*
 * Decode one frame into `fb`, which must hold width*height uint16_t values.
 * On error `fb` contents are unspecified — keep the previous frame.
 */
static inline int pix_decode_frame(const pix_t *p, uint8_t index, uint16_t *fb)
{
    if (p == NULL || fb == NULL || index >= p->frame_count)
        return PIX_ERR_RANGE;

    size_t at = pix_frame_offset(p, index);
    if (at == 0)
        return PIX_ERR_FRAME;

    size_t total = (size_t)p->width * p->height;
    size_t written = 0;
    size_t pos = at;

    while (written < total) {
        if (pos + 2 > p->len)
            return PIX_ERR_TRUNCATED;
        uint8_t count = p->blob[pos];
        uint8_t idx = p->blob[pos + 1];
        if (count == 0)
            return PIX_ERR_FRAME;
        if (idx >= p->palette_count)
            return PIX_ERR_FRAME;
        if (written + count > total)
            return PIX_ERR_FRAME;

        uint16_t colour = p->palette[idx];
        for (uint8_t i = 0; i < count; i++)
            fb[written + i] = colour;
        written += count;
        pos += 2;
    }
    return PIX_OK;
}

#endif /* PIXFMT_H */
