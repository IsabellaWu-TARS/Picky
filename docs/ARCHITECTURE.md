# Architecture

## Shape of the system

```
  photo
            │
            ▼
 ┌──────────────────────────────┐
 │  Java desktop uploader       │   photo · pixel preview
 │  └── photo conversion        │   center crop → 48×64 RGB565
 └──────────────┬───────────────┘
                │  PCK1 frame · RGB565
                ▼
 ┌──────────────────────────────┐        ┌─────────────────────────┐
 │  Transfer                    │        │  Print pipeline          │
 │  USB serial                  │        │  parametric bezel        │
 └──────────────┬───────────────┘        │  → STL → slicer → PLA    │
                ▼                        └────────────┬────────────┘
 ┌──────────────────────────────┐                     │
 │  Firmware (classic ESP32)    │                     ▼
 │  ├── validate RGB565 + CRC   │             physical keychain
 │  ├── save to Preferences     │             (display + shell + loop)
 │  └── draw → ILI9341          │
 └──────────────────────────────┘
```

## Current demo app

- The Java Swing app runs locally and sends a photo over USB serial.
- Its 48×64 nearest-neighbour preview matches the frame drawn by firmware.
- The browser editor, indexed `.pix` export, and animation workflow remain future work.
- The demo transfers raw RGB565 in a small `PCK1` packet; `.pix` remains a separate animation format.

## The contract: one format, three decoders

Everything meets at `.pix` (spec in [`PIXEL-FORMAT.md`](PIXEL-FORMAT.md)):

| Implementation | Role |
|---|---|
| `tools/pixfmt.py` | editor export, tests, demo generation |
| `firmware/pixfmt.h` | on-device decode straight into a RGB565 framebuffer |
| browser encoder (planned) | keeps the round-trip server-free |

Constraint that keeps it simple: **16 colours, indexed, RLE, whole frames.** No alpha, no dithering in the format, no palette animation. If a feature cannot survive the round trip, it does not go in.

## Data flow, concretely

1. **Import.** The Java app center-crops a photo to the board's 3:4 aspect ratio and downsamples it to 48×64.
2. **Preview.** Nearest-neighbour scaling previews the exact 240×320 output.
3. **Transfer.** Java sends a `PCK1` header, CRC32, and raw RGB565 pixels over USB serial.
4. **Validate and save.** ESP32 checks dimensions and CRC, writes the inactive Preferences slot, then marks it active.
5. **Render.** Firmware scales each pixel 5× to fill the ILI9341 panel and restores the last complete image at boot.

## Budgets

| Thing | Budget | Note |
|---|---|---|
| Flash per frame (typical pixel art) | 0.5–3 KB | worst case 28.8 KB on noise |
| Whole demo animation (6 frames) | < 20 KB | see `tools/demo.py` |
| RAM | 30 KB framebuffer + blob | decode frame-by-frame, never whole animation |
| Frame rate | 8–12 fps | keychain, not a game console |

## Failure modes worth designing for

- **Blob larger than flash.** Check the size before writing; refuse with a readable error rather than a half-flashed device.
- **Truncated transfer.** Header carries a frame count; a frame whose runs do not sum to `w*h` is a decode error, not a partial draw. Keep the old animation on screen.
- **Wrong palette.** Device validates `palette_count ≤ 16` and `width,height` against its own panel limits before accepting.
- **Dead battery mid-write.** Animation lives in a separate sector; the bootloader can recover an empty slot and show a "connect me" frame instead of a brick.
