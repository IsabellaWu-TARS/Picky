# Picky

![Picky — customized keychain](assets/picky_logo.png)

**Design it. Code it. Print it. Carry it.**

Picky is a personalized digital keychain: a tiny pixel display inside a shell you designed yourself. Drop in a photo, turn it into 16-colour pixel art, send it to the board, then print the Macaron case it lives in.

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
| One-click Python pixel-art pipeline | photo → `tools/photo2pix.py` → `.pix` → `firmware/cyd_hello/` on the CYD |
| macOS launcher (`Picky Picture.command`) | double-click, pick a photo, flash the keychain in about a minute |
| Java desktop photo uploader | photo → 48×64 pixel preview → raw RGB565 over USB serial |
| TPM408-2.8 firmware (`firmware/picky_serial/`) | validates, saves, restores, and displays uploaded images on the 240×320 ILI9341 |
| Pocket e-reader (`firmware/picky_reader/`) | markdown → page-perfect `book_text.h` → tap-to-turn pages on the CYD |
| v2 battery-ready Macaron case | printable STL + STEP for body and lid, with a 603450 LiPo bay |
| AI prompts, hand-drawing editor, multi-image animation | not implemented |

Two wired demo paths are in the repo. The Python pipeline targets the ESP32-2432S028R “Cheap Yellow Display” and embeds a `.pix` blob at compile time. The Java app and `firmware/picky_serial/` implement the TPM408-2.8 USB serial photo path from PR #1. Both have host-side checks; displaying on a physical board still requires flashing and testing.

## The four pillars

- **Personal** — your photo, your drawing, your animation. Not a template.
- **AI-assisted** — a photo or a text prompt becomes 16-color pixel art you can then edit by hand.
- **Codeable** — pixels, palettes, frame timing and per-frame expressions are yours to script.
- **Printable** — the bezel, frame and lanyard loop are generated to fit your display and printed at home.

## Target hardware

| Part | Choice | Why |
|---|---|---|
| Display (Python pipeline) | ESP32-2432S028R CYD, ST7789, 320×240 | `cyd_hello`, colortest, and the e-reader |
| Display (Java serial demo) | Yellow TPM408-2.8, ILI9341, 240×320 | supplied demo board; 48×64 grid scales 5× |
| MCU | Classic ESP32-WROOM | select ESP32 Dev Module; USB serial for demo transfer |
| Storage | compiled-in `.pix` blob, or ESP32 Preferences (NVS) | CYD firmware embeds the picture; serial firmware keeps two image slots |
| Power | 603450 LiPo + USB-C charger/boost in the v2 case | battery-ready Macaron shell |
| Shell | FDM PLA/PETG, two-piece snap case | printable body + lid in `case/v2/` |

Full bill of materials, print settings and open questions: [`docs/HARDWARE.md`](docs/HARDWARE.md).

## Repo map

```
Picky Picture.command   one-click macOS launcher for the Python pixel-art pipeline
assets/                 Picky logo and Macaron case concept art
case/v2/                battery-ready Macaron case: STL, STEP, preview renders
docs/                   concept, architecture, hardware, .pix spec, roadmap, picture guide
tools/                  pixfmt.py, photo2pix.py, md2book.py, demo.py, tests
firmware/               CYD sketches, TPM408 serial receiver, .pix C decoder
editor/                 Java Swing photo uploader
hardware/               enclosure notes and print settings
```

## One-click Python pixel-art pipeline

On a Mac with Arduino IDE 2 and Pillow installed, plug the CYD in and double-click **`Picky Picture.command`**. The launcher asks for a photo and a background (flat pink, flat dark, or keep the photo), converts it with `tools/photo2pix.py`, packs the `.pix` blob into `firmware/cyd_hello/demo_pix.h`, then compiles and uploads `firmware/cyd_hello/`.

The same steps from a terminal:

```bash
python3 -m pip install pillow
python3 tools/photo2pix.py photo.jpg --orient auto --bg "#eaa08f" --out out/keychain
```

`photo2pix.py` crops to a 160×120 (or 120×160 portrait) grid, removes a smooth backdrop, quantises to 16 colours, and writes a `.pix` plus a 4× PNG preview. `cyd_hello` decodes that blob with `firmware/pixfmt.h` and scales it to fill the panel.

Step-by-step cards and troubleshooting: [`docs/guide/`](docs/guide/).

Flash the CYD picture firmware directly with:

```bash
arduino-cli compile -b esp32:esp32:esp32 firmware/cyd_hello
arduino-cli upload  -p /dev/cu.usbserial-1110 \
    -b esp32:esp32:esp32:UploadSpeed=115200 firmware/cyd_hello
```

`firmware/cyd_colortest/` fills the panel with eight RGB565 bars so you can check colour order and inversion before sending a picture.

## Bonus: pocket e-reader

`firmware/picky_reader/` turns the same CYD into a tap-to-turn e-book. `tools/md2book.py` wraps a markdown article to the FreeSans 12pt pixel width and writes `firmware/picky_reader/book_text.h`. Tap the right side of the screen (or press BOOT) for the next page; tap the left side for the previous page.

```bash
python3 tools/md2book.py ARTICLE.md --title "My Book" --out firmware/picky_reader
arduino-cli compile -b esp32:esp32:esp32 firmware/picky_reader
```

## Java serial uploader (PR #1)

Matt’s Java Swing app opens a photo, center-crops it to 48×64, shows a nearest-neighbour 240×320 preview, and sends little-endian RGB565 over USB serial to `firmware/picky_serial/` on the TPM408-2.8.

With a JDK (11+), Arduino CLI, curl, and Bash installed, prepare the dependencies:

```bash
bash setup.sh
```

`setup.sh` only installs dependencies: it downloads the pinned Java serial library, installs ESP32 support and the display library if needed, and creates a Python `.venv` and installs requirements only when a Python requirements file exists. The current Python tools use only the standard library, except `photo2pix.py`, which needs Pillow. Run tests separately with `python -m unittest discover -s tools -p 'test_*.py'`.

Run the Java app (the launcher compiles it when started):

```bash
bash editor/run.sh
```

Open a photo, select the board's serial port, and click **Send to board**. To flash over serial:

```bash
arduino-cli upload -p COM5 --fqbn esp32:esp32:esp32 firmware/picky_serial
```

The board resets when the app opens its serial port; wait for upload completion before disconnecting. Protocol details: [`editor/README.md`](editor/README.md).

## v2 battery-ready Macaron case

`case/v2/` is a two-piece FDM shell for the ESP32 2.8" yellow board. The front has a macaron bezel, chamfered screen window, and a top-left keyring. The back lid carries a debossed Picky star and wordmark. Inside: the board on top, a 1.2 mm divider, a 603450 LiPo bay, and a USB-C charge port with a slide switch.

Print these:

- [`case/v2/picky_v2_body_print.stl`](case/v2/picky_v2_body_print.stl)
- [`case/v2/picky_v2_lid_print.stl`](case/v2/picky_v2_lid_print.stl)

CAD sources: [`case/v2/picky_v2_body.step`](case/v2/picky_v2_body.step), [`case/v2/picky_v2_lid.step`](case/v2/picky_v2_lid.step).

![Picky v2 Macaron case preview](case/v2/picky_v2_preview.png)

![Picky v2 internals](case/v2/picky_v2_internals.png)

Colour and form explorations for the same 2.8" keychain:

![ESP32 2.8 inch compact keychain case concepts](assets/picky_case_concepts.png)

## Quickstart (no hardware needed)

```bash
python3 tools/test_pixfmt.py     # round-trip tests for the .pix format
python3 tools/demo.py            # writes out/demo.pix + out/demo.png
python3 tools/demo.py --art smiley
```

Build the C decoder against the demo file:

```bash
clang -O2 -std=c11 -o /tmp/pixcheck tools/host_test.c && /tmp/pixcheck out/demo.pix
```

## Why this, not a photo keychain

A photo keychain is finished when you pick the photo. Picky is finished when you have decided what the thing looks like, what it does when you press the button, and how it sits in your pocket. The editor is the product; the keychain is what you walk away with.

More in [`docs/CONCEPT.md`](docs/CONCEPT.md).

## Docs

- [`docs/guide/`](docs/guide/) — no-code picture guide for `Picky Picture.command`
- [`docs/CONCEPT.md`](docs/CONCEPT.md) — vision, users, differentiation, demo narrative
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — end-to-end system and data flow
- [`docs/HARDWARE.md`](docs/HARDWARE.md) — parts, power, print specs, assembly
- [`docs/PIXEL-FORMAT.md`](docs/PIXEL-FORMAT.md) — the `.pix` byte layout
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — December build plan and demo script

## Team

Isabella Wu · MIT License · 2026
