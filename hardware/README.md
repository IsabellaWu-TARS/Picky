# hardware/

Enclosure sources and print settings. Not started — parametric design spec is in [`../docs/HARDWARE.md`](../docs/HARDWARE.md).

## Plan

1. `bezel.scad` — parametric: display diameter, window lip, snap-fit tolerance, wall count.
2. `body.scad` — display pocket, cavity, USB-C cutout, button window, battery bed, lanyard loop.
3. Render STLs into `stl/` (git-tracked so a judge can print without installing OpenSCAD).
4. `print-settings.md` — verified slicer profile, per part.

## Constraints

- Snap-fit lip tolerance 0.25 mm per side; test coupon before printing the bezel.
- Nothing may press on the battery pouch or the display ribbon.
- Lanyard loop printed with the body, 4 mm throat, 3 walls — never glued on.
- Whole part must print without supports.

## Why parametric

Changing the display (GC9A01 → ST7789 → e-paper) should be a parameter edit, not a redesign. Same for a thicker battery. That is the "print it" half of the pitch, and it only holds if the model is code.
