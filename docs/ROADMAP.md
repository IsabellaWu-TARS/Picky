# Roadmap — December build

Exact hackathon dates TBD. Plan below assumes ~3 working weeks from **Dec 6** with the last 2 days reserved for the demo, not for features.

## Milestones

| Milestone | Done when | Target |
|---|---|---|
| **M0 — spine** | `.pix` format + Python encoder/decoder + C decoder + tests green | Dec 7 ✅ |
| **M1 — editor** | Draw, erase, fill, 16-slot palette, add/delete/reorder frames, play preview, export `.pix` in the browser | Dec 12 |
| **M2 — AI step** | Photo or prompt → 120×120 16-colour grid, one button, still editable pixel by pixel | Dec 16 |
| **M3 — device** | TPM408-2.8 (classic ESP32 + ILI9341) receives a photo over USB serial and displays it | Dec 20 |
| **M4 — body** | Parametric bezel generator → STL → printed, display snaps in, keys attached | Dec 23 |
| **M5 — story** | 90-second demo recorded, README case study, submission form | Dec 27 |

## Week by week

**Week 1 (Dec 6–12) — make the editor real.**
Spine is already in place. Build the canvas first (pan/zoom off, single 120×120 grid, nearest-neighbour), then tools, then frames. Resist the AI step until drawing by hand is pleasant — if hand-editing is bad, AI output has nowhere to go.

**Week 2 (Dec 13–19) — AI, then electricity.**
Photo path before prompt path: a downscale + median-cut quantiser is 80% of the "wow" and has no API dependency. Prompt path adds the model call. Then get the panel lit — one frame, no animation, no enclosure. A glowing display on a breadboard is the moment the project becomes real.

**Week 3 (Dec 20–27) — body and story.**
Print early and print ugly. First bezel will be wrong; the second one needs to exist by Dec 22 so there's a physical object in every shot. Record the demo before polishing anything.

## Demo script (90 s)

| Time | Beat |
|---|---|
| 0:00 | Keys on the table, blank keychain. "Every keychain you own was designed by someone who never met you." |
| 0:10 | Upload a photo → pixel portrait appears. "Picky did that on my laptop, in the browser, with no account." |
| 0:30 | Change palette, fix one eye pixel, add a blink frame. "Now I'm the one editing." |
| 0:50 | Click print → bezel STL appears → cut to the printed shell. "It also designed the body." |
| 1:05 | Send the image over USB, clip the board into the demo body, and show it on the screen. "Design it. Code it. Print it. Carry it." |
| 1:20 | Hold up three different keychains from the same pipeline. "This is a platform, not a keychain." |

## Risks

| Risk | Mitigation |
|---|---|
| AI pipeline eats the week | Photo-quantiser path ships without any API; prompt path is additive |
| Display/power doesn't arrive in time | Editor demo is fully credible alone; borrow any SPI panel, keep 128×128 fallback size |
| Printer unavailable | Print in two pieces at a school makerspace, or use a laser-cut acrylic sandwich as plan B |
| Scope creep into "app with accounts" | Hard non-goal in `CONCEPT.md`; no login, no cloud storage |
| Judge asks "why not a phone?" | The object is the point: pocketable, no battery anxiety, one thing that does one thing |

## Stretch (only after M5)

- Multi-keychain "collection" export (one transfer, several designs on the button).
- Cellular-automaton / generative frame mode written in the editor's script box.
- E-paper variant for a static, month-long "memory keeper".
