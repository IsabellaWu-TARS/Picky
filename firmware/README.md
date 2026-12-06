# firmware/

ESP32-C6 / ESP32-S3 firmware. Not started — `pixfmt.h` (decoder) exists and is host-tested.

## Responsibilities

- Parse `.pix` blobs from flash, validate before use
- Decode one frame at a time into a RGB565 framebuffer (`uint16_t fb[width*height]`)
- Drive a GC9A01 panel over SPI at 40 MHz with 2× nearest-neighbour upscale
- Animation timer honouring `frame_delay_ms`
- Button: press → next frame set; long press → next stored animation
- USB-C / WebSerial receive path for new designs

## Current files

| File | State |
|---|---|
| `pixfmt.h` | works — `pix_parse`, `pix_decode_frame`, host-tested against `tools/demo.py` output |
| driver, main, storage | not written |

## Host test

The decoder is plain C so it can be tested on the laptop without a board:

```bash
python3 tools/demo.py
clang -O2 -std=c11 -o /tmp/pixcheck tools/host_test.c && /tmp/pixcheck out/demo.pix
```

Expect: header echo plus a per-frame checksum. If those checksums match the ones `tools/test_pixfmt.py` prints, the device and the editor agree.

## Notes

- Decode into a static framebuffer, never malloc per frame.
- Keep the last-good animation in a separate flash sector so a failed transfer does not brick the display.
- Full refresh of a 120×120 area at 10 fps is ~2.8 MB/s of SPI traffic — comfortably inside 40 MHz SPI.
