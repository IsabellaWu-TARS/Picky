# Hardware

Prices are rough USD estimates for planning only — **verify at order time**, they move.

## Current demo board

The USB photo demo targets the yellow **TPM408-2.8** board with a classic ESP32-WROOM and 240×320 ILI9341 display. Select **ESP32 Dev Module** in Arduino IDE. Its TFT SPI wiring is MOSI 13, MISO 12, SCLK 14, CS 15, DC 2, and backlight 21. The sketch uses a 48×64 image grid and scales each pixel 5×.

## Bill of materials

| # | Part | Spec | Est. | Notes |
|---|---|---|---|---|
| 1 | Display + MCU | Yellow TPM408-2.8, ESP32-WROOM + ILI9341, 240×320 | owned | current USB demo target; USB serial |
| 2 | MCU alternative | ESP32-C6-DevKitC-1 *or* ESP32-S3-Zero | $8–12 | alternative for a future custom build |
| 3 | Battery | 200 mAh LiPo, 3.7 V, 402030 | $5 | measure the pouch before printing |
| 4 | Charger | TP4056 module with protection | $2 | or use a devkit with onboard charging |
| 5 | Power switch | SPDT slide, 3 mm | $1 | hard off beats sleep for shipping |
| 6 | Button | 6 mm tactile, or side-mount | $1 | next-animation / next-frame |
| 7 | Passives | 2× 10 kΩ, 1× 100 µF | $1 | button pull-up, rail smoothing |
| 8 | Filament | PLA or PETG, ~15 g | $1 | PETG if it lives on keys |
| 9 | Hardware | keyring + 1.5 mm cord/loop | $2 | |

**Total: roughly $25–30** for one keychain, less per unit in a batch.

### Display alternatives

| Panel | Size | Trade-off |
|---|---|---|
| **ILI9341** (current demo) | 2.8", 240×320 | TPM408-2.8 rectangular color display |
| GC9A01 round IPS | 1.28", 240×240 | optional future jewel-style enclosure |
| ST7789 rect IPS | 1.14", 135×240 | cheaper, easier bezel, less charm |
| SSD1306 OLED | 0.96", 128×64 | ~10 mA, tiny, monochrome-ish (2-bit) |
| 2.13" e-paper | 2.13", 250×122 | zero draw when static, but 1–2 s refresh kills animation |

The current demo uses the TPM408-2.8. The enclosure/product concept can still use a round GC9A01 panel as a future variant.

## Power math

- Display + MCU while animating: ~35–45 mA
- At 10 fps with 6 frames and a 200 mAh cell: ~200 / 40 ≈ **5 h continuous**; a motion/idle sleep that stops drawing pushes a week of occasional glances.
- Always-on loop should be capped: if nothing changed since last frame, skip the SPI push entirely. That one check is most of the battery story.

## Enclosure

Parametric, driven by `display_diameter`, `pcb_stack_height`, `battery_thickness`:

```
 ┌─────────────── bezel (print in accent colour, snap-fit) ───────────────┐
 │   ○ 1.28" window, 0.4 mm lip overlapping the panel                     │
 └───────────────────────────────────────────────────────────────────────┘
 ┌─────────────── body (print in base colour) ────────────────────────────┐
 │  display pocket · 12 mm main cavity · USB-C cutout · button window     │
 │  battery bed (pouch lies flat, no pressure on the tabs)                │
 └───────────────────────────────────────────────────────────────────────┘
        lanyard loop: 4 mm throat, printed with the body, 3 walls
```

Print settings that worked on similar parts:

- Nozzle 0.4 mm, layer 0.16 mm, 3 walls, 20% gyroid infill
- Snap-fit lip tolerance **0.25 mm** per side — print a 10 mm test coupon before committing to the full bezel
- Bezel print face-down on a textured sheet for a matte front
- PETG if it will be dropped; PLA is fine for the pitch model
- ~15 g, ~40 min per keychain on a modern printer

## Assembly order

1. Solder header/leads to the display, test it on a breadboard **before** gluing anything.
2. Flash the "connect me" frame; confirm the panel lights.
3. Dry-fit the display into the body; the lip should click, not squeeze the ribbon.
4. Battery into its bed, tabs facing away from the bezel, then charger board.
5. Glue only the charger board. Everything else stays friction-fit so it can be reopened.
6. Slide the bezel on last — it should need a firm press, never a hammer.

## Open questions

- Is a 240×240 panel overkill when we draw 120×120? **No** — 2× nearest-neighbour is exactly why it looks like pixel art instead of a blurry photo.
- Charge via USB-C or pogo pins? USB-C for v1; pogo pins would need a dock, which is a second print.
- Button on the side or the front? Side — front stays a clean lens.
