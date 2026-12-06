# Architecture

## Shape of the system

```
  photo / prompt / drawing
            │
            ▼
 ┌──────────────────────────────┐
 │  Editor (browser, local)     │   canvas · palette · frame timeline
 │  ├── AI step (image model)   │   photo or prompt  → 120×120 grid
 │  ├── pixel tools             │   brush, fill, dither, onion skin
 │  └── frame editor            │   N frames, per-frame delay
 └──────────────┬───────────────┘
                │  .pix blob (encode in the browser, or via tools/pixfmt.py)
                ▼
 ┌──────────────────────────────┐        ┌─────────────────────────┐
 │  Transfer                    │        │  Print pipeline          │
 │  WebSerial / USB-C, or BLE   │        │  parametric bezel        │
 └──────────────┬───────────────┘        │  → STL → slicer → PLA    │
                ▼                        └────────────┬────────────┘
 ┌──────────────────────────────┐                     │
 │  Firmware (ESP32-C6)         │                     ▼
 │  ├── pix_parse / pix_decode  │             physical keychain
 │  ├── framebuffer → GC9A01    │             (display + shell + loop)
 │  ├── animation timer         │
 │  └── button → next frame set │
 └──────────────────────────────┘
```

## Why the editor is a web app

- **No install for judges.** A URL is a better demo than an app store page.
- **WebSerial gives us flashing for free** — no driver, no desktop tool, one button.
- **Canvas is already a pixel grid.** The editor's internal model is the same indexed buffer the device uses, so the export step is an encoder, not a translator.

If WebSerial turns out to be flaky in Safari (it will), fallback is Chrome or a `curl`-able local upload endpoint on the device — the format does not change either way.

## The contract: one format, three decoders

Everything meets at `.pix` (spec in [`PIXEL-FORMAT.md`](PIXEL-FORMAT.md)):

| Implementation | Role |
|---|---|
| `tools/pixfmt.py` | editor export, tests, demo generation |
| `firmware/pixfmt.h` | on-device decode straight into a RGB565 framebuffer |
| browser encoder (planned) | keeps the round-trip server-free |

Constraint that keeps it simple: **16 colours, indexed, RLE, whole frames.** No alpha, no dithering in the format, no palette animation. If a feature cannot survive the round trip, it does not go in.

## Data flow, concretely

1. **Import.** Photo → downscale to 120×120 with a median-cut quantiser to 16 colours → grid of indices. The AI step only changes *how* the grid is produced, never the grid's shape.
2. **Edit.** Grid is `Uint8Array(w*h)`. Every tool mutates it. Undo is a bounded stack of snapshots (a 120×120 grid is 14 KB — 50 steps is fine in memory).
3. **Animate.** `frames: Uint8Array[]`, plus `delay_ms`. Preview loops in a canvas `setInterval`.
4. **Encode.** Runs of equal indices → `(count, index)` pairs.
5. **Transfer.** Device reads the blob, validates header, decodes one frame at a time into `uint16_t fb[14400]` (28.8 KB — fits comfortably in ESP32 SRAM).
6. **Render.** SPI at 40 MHz; push the framebuffer every `delay_ms`. Animation tick is a timer, not a render loop, so idle current stays low.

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
