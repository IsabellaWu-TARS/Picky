# Concept

## The one-liner

Picky is a digital keychain you build, not buy: your photo or prompt becomes pixel art, you edit it pixel by pixel and frame by frame, and you print the shell it snaps into.

**Design it. Code it. Print it. Carry it.**

## The problem with the thing it replaces

Digital photo keychains already exist and are all the same object: a fixed LCD, a fixed plastic frame, a slideshow of JPEGs, a menu you did not choose. The photo is the only variable. Everything around it — shape, colour, behaviour, how it feels in the hand — is decided by a factory.

That leaves nothing to be proud of. The object carries a memory but no authorship.

## What Picky changes

| Fixed today | Yours in Picky |
|---|---|
| Pre-set frame colour | Your printed bezel, your filament, your lanyard loop |
| JPEG slideshow | 16-colour pixel art, drawn or AI-generated, animated frame by frame |
| No behaviour control | Frame timing, expressions, button behaviour, loop order |
| Buy it, use it | Design it, code it, print it |

## Users

- **The gift-giver** — wants something that is obviously made for one person. Uploads a photo, picks a palette, prints a shell in that person's colour.
- **The pixel-art kid** — already draws in Aseprite; wants the drawing to live in their pocket and animate.
- **The maker** — owns a printer, wants a weekend project with a real artefact at the end.
- **The classroom** — the same pipeline is a gentle on-ramp to three things at once: prompt engineering, loop-and-array thinking, and parametric CAD.

## Why it is a platform, not a product

The editor is deliberately open at the two places that matter:

1. **The pixel grid is data.** Every frame is an index buffer, so anything that can write a grid — a drawing tool, a diffusion model, a Python script, a cellular automaton — can drive the keychain.
2. **The shell is parametric.** Bezel dimensions come from the display and battery, so a different display or a chunky battery is a parameter change, not a redesign.

That means the hackathon demo can show three completely different objects made by the same pipeline: a photo-to-pixel portrait, a hand-drawn animated cat, and a generated spiral that runs as a screensaver.

## Demo narrative (90 seconds)

1. Phone photo of a friend → drop into editor → AI turns it into a 120×120 16-colour portrait. **"That is a photo of a person."**
2. Drag two pixels, change the palette to synthwave, add a second frame where they blink. **"Now it is mine."**
3. Hit *print*: bezel STL generates from the display dimensions and her chosen colour. **"Now it has a body."**
4. Flash over USB-C, clip to keys, press the button — the portrait blinks. **"Now I carry it."**

The judge should leave remembering one sentence: *the keychain is the export button.*

## Non-goals

- Not a smartwatch. No notifications, no apps, no touchscreen.
- Not a cloud service. No account required to make a keychain; AI is called from the editor, not from the device.
- Not a manufacturing business. One-off objects, printed by the person who designed them.
