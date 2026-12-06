# The `.pix` format

One blob, everything the device needs: palette, frame count, timing, and RLE-compressed indexed frames. No external files, no ordering rules, no metadata that the device could disagree with.

Little-endian throughout. Magic `PIX1`.

## Header (13 bytes)

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 4 | magic | ASCII `PIX1` |
| 4 | 1 | version | `1` |
| 5 | 2 | width | pixels |
| 7 | 2 | height | pixels |
| 9 | 1 | frame_count | 1–255 |
| 10 | 2 | frame_delay_ms | default delay between frames |
| 12 | 1 | palette_count | 1–16 |

## Palette

`palette_count × 2` bytes, **RGB565 little-endian**:

```
r5 = (v >> 11) & 0x1F
g6 = (v >>  5) & 0x3F
b5 =  v        & 0x1F
```

16 colours because 4 bits is a pixel-art constraint, not a hardware one: it forces the art to have a palette instead of a gradient.

## Frame offset table

`frame_count × u32` little-endian, **absolute offsets** from the start of the blob, in frame order. This lets the decoder jump to any frame without walking the ones before it — needed for the button's "next frame" without decoding everything.

## Frame data

Each frame is `width × height` pixels as RLE runs:

```
(count: u8, index: u8) ...
```

- `count` 1–255, `index` < `palette_count`
- Runs are row-major and continuous; a run may cross a row boundary
- Run counts **must sum to exactly `width × height`** — anything else is a decode error (protection against a truncated transfer drawing half a face)

Worst case is 2 bytes per pixel (alternating indices): 120×120 → 28.8 KB/frame. Typical pixel art lands at 0.5–3 KB.

## Worked example

A 2×2 image, `[0,0,1,1]`, 2-colour palette (black, white), one frame:

```
50 49 58 31   "PIX1"
01            version
02 00         width  = 2
02 00         height = 2
01            frame_count
78 00         delay  = 120 ms
02            palette_count
00 00         black
FF FF         white
15 00 00 00   frame 0 at byte 21 (0x15)
02 00         run: 2 px of index 0
02 01         run: 2 px of index 1
```

25 bytes total. `tools/test_pixfmt.py::TestDocumentedExample` asserts these exact bytes, so this page cannot drift from the code.

## Reference implementations

- Python: [`tools/pixfmt.py`](../tools/pixfmt.py) — `encode()` / `decode()`
- C: [`firmware/pixfmt.h`](../firmware/pixfmt.h) — `pix_parse()` / `pix_decode_frame()`

Both are exercised against the same file by `tools/test_pixfmt.py` and `tools/host_test.c`. Change one, change all three (including this page).

## Compatibility rules

- Adding a field: bump `version`, append to the end of the header, keep old offsets valid.
- New compression: same header, new `version`, decoder refuses unknown versions rather than guessing.
- Never reuse `version 1` for a different layout — a stale file in flash must not render as noise.
