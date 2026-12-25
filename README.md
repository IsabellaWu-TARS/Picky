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
| Java desktop photo uploader | photo → 48×64 pixel preview → raw RGB565 over USB serial |
| TPM408-2.8 firmware | validates, saves, restores, and displays uploaded images on the 240×320 ILI9341 |
| AI prompts, hand-drawing editor, multi-image animation | not implemented |
| 3D-printable enclosure + lanyard loop | design spec only |

The Java app and firmware implement the wired single-image demo path. They have host-side build/protocol checks; displaying on the physical board still requires flashing and testing on the TPM408-2.8.

## The four pillars

- **Personal** — your photo, your drawing, your animation. Not a template.
- **AI-assisted** — a photo or a text prompt becomes 16-color pixel art you can then edit by hand.
- **Codeable** — pixels, palettes, frame timing and per-frame expressions are yours to script.
- **Printable** — the bezel, frame and lanyard loop are generated to fit your display and printed at home.

## Target hardware

| Part | Choice | Why |
|---|---|---|
| Display | Yellow TPM408-2.8, ILI9341, 240×320 | supplied demo board; 48×64 grid scales 5× |
| MCU | Classic ESP32-WROOM | select ESP32 Dev Module; USB serial for demo transfer |
| Storage | ESP32 Preferences (NVS) | two image slots preserve the last valid upload |
| Power | 200 mAh LiPo + TP4056 + load switch | days of idle looping |
| Shell | FDM PLA/PETG, snap-fit bezel | printable in ~40 min |

Full bill of materials, print settings and open questions: [`docs/HARDWARE.md`](docs/HARDWARE.md).

## Repo map

```
docs/       concept, architecture, hardware, .pix spec, roadmap
tools/      pixfmt.py (encoder/decoder), demo.py (generates demo art), tests
firmware/   ESP32 USB receiver + .pix C decoder + host test
editor/     Java Swing photo uploader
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

## Build and run the USB serial photo demo

With a JDK (11+), Arduino CLI, curl, and Bash installed, prepare the dependencies:

```bash
bash setup.sh
```

`setup.sh` only installs dependencies: it downloads the pinned Java serial library, installs ESP32 support and the display library if needed, and creates a Python `.venv` and installs requirements only when a Python requirements file exists. The current Python tools use only the standard library, so no venv is needed. Run tests separately with `python -m unittest discover -s tools -p 'test_*.py'`.

Run the Java app (the launcher compiles it when started):
```bash
bash editor/run.sh
```

Open a photo, select the board's serial port, and click **Send to board**. To flash over serial:
```bash
arduino-cli upload -p COM5 --fqbn esp32:esp32:esp32 firmware/picky_serial
```

The board resets when the app opens its serial port; wait for upload completion before disconnecting.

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
