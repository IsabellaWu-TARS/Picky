# Picky

**Design it. Code it. Print it. Carry it.**

Picky is a personalized digital keychain: a tiny pixel display inside a shell you designed yourself. Drop in a photo, prompt an AI for pixel art, hand-tune every pixel and animation frame in the browser, then print the frame it lives in.

Not another mass-produced photo keychain — a small platform for making one.

![Six frames of the demo heart animation](docs/images/demo-heart.png)

*`out` of the reference encoder: 32×32, 6 frames, 16 colours, 1281 bytes — 10% of raw.*

![status](https://img.shields.io/badge/status-hackathon%20build-orange)
![format](https://img.shields.io/badge/on--device%20format-.pix-blue)
![license](https://img.shields.io/badge/license-MIT-green)

---

## What actually exists right now

| Piece | State |
|---|---|
| `.pix` on-device container (16-color indexed, RLE, animation) | **working** — encoder + decoder + host-side C decoder, round-trip tested |
| Pixel drawing / AI pipeline (photos, prompts → pixel art) | not started |
| Web editor (canvas, palette, frame timeline) | not started |
| Firmware (ESP32 render loop, transfer over WebSerial) | decoder stub only |
| 3D-printable enclosure + lanyard loop | design spec only |

Honest status: the format is real and tested, everything else is specified in `docs/` and planned in `docs/ROADMAP.md`.

## The four pillars

- **Personal** — your photo, your drawing, your animation. Not a template.
- **AI-assisted** — a photo or a text prompt becomes 16-color pixel art you can then edit by hand.
- **Codeable** — pixels, palettes, frame timing and per-frame expressions are yours to script.
- **Printable** — the bezel, frame and lanyard loop are generated to fit your display and printed at home.

## Target hardware

| Part | Choice | Why |
|---|---|---|
| Display | 1.28" round IPS, GC9A01, 240×240 | reads as a jewel, not a screen; 120×120 logical grid = chunky pixels |
| MCU | ESP32-C6 (or ESP32-S3-Zero) | WiFi/BLE + native USB-C for cable transfer |
| Storage | 4 MB flash (on-module) | ~200 animated frames of 120×120 |
| Power | 200 mAh LiPo + TP4056 + load switch | days of idle looping |
| Shell | FDM PLA/PETG, snap-fit bezel | printable in ~40 min |

Full bill of materials, print settings and open questions: [`docs/HARDWARE.md`](docs/HARDWARE.md).

## Repo map

```
docs/       concept, architecture, hardware, .pix spec, roadmap
tools/      pixfmt.py (encoder/decoder), demo.py (generates demo art), tests
firmware/   pixfmt.h (C decoder) + host test
editor/     browser editor (stack TBD)
hardware/   enclosure sources, print settings, STLs
```

## Quickstart (no hardware needed)

```bash
python3 tools/test_pixfmt.py     # round-trip tests for the .pix format
python3 tools/demo.py            # writes out/demo.pix + out/demo.png
```

Build the C decoder against the demo file:

```bash
clang -O2 -std=c11 -o /tmp/pixcheck tools/host_test.c && /tmp/pixcheck out/demo.pix
```

## Why this, not a photo keychain

A photo keychain is finished when you pick the photo. Picky is finished when you have decided what the thing looks like, what it does when you press the button, and how it sits in your pocket. The editor is the product; the keychain is what you walk away with.

More in [`docs/CONCEPT.md`](docs/CONCEPT.md).

## Docs

- [`docs/CONCEPT.md`](docs/CONCEPT.md) — vision, users, differentiation, demo narrative
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — end-to-end system and data flow
- [`docs/HARDWARE.md`](docs/HARDWARE.md) — parts, power, print specs, assembly
- [`docs/PIXEL-FORMAT.md`](docs/PIXEL-FORMAT.md) — the `.pix` byte layout
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — December build plan and demo script

## Team

Isabella Wu · MIT License · 2026
