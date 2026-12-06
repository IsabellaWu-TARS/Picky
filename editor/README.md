# editor/

Browser editor for Picky. Not started — scaffold lands at M1.

## Responsibilities

- 120×120 indexed pixel canvas, 16-slot palette
- Tools: pencil, eraser, fill, eyedropper, dither brush, onion-skin for animation
- Frame timeline: add / duplicate / delete / reorder, per-frame delay
- AI step: photo → grid, prompt → grid (result always lands in the grid, editable)
- Export: encode `.pix` and hand it to the device

## Constraints

- The grid is `Uint8Array(width*height)` of palette indices — same model as the device. No RGBA canvas as the source of truth; the canvas is a view.
- Encoder must match `docs/PIXEL-FORMAT.md` byte for byte.
- No account, no upload to a server, no persistence beyond `localStorage`.

## Stack

Undecided. Current lean: Vite + TypeScript, plain canvas 2D for the grid (not WebGL — 14k cells does not need a GPU), WebSerial for transfer. Confirm before scaffolding.
