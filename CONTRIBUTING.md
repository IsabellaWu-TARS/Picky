# Contributing

Hackathon rules: small commits, one working branch, no long-lived side branches.

## Branches

- `main` — always demoable.
- `feat/<area>` — one branch per workstream (`feat/editor`, `feat/firmware`, `feat/enclosure`). Merge back into `main` when the demo path still runs.

## Commits

Conventional-ish, imperative, scoped by area:

```
format: add per-frame delay override
editor: palette picker with 16 slots
firmware: double-buffer the framebuffer
hardware: bezel snap-fit tolerance 0.25mm
```

## Before you push

```bash
python3 tools/test_pixfmt.py
```

If you touch `firmware/pixfmt.h`, also run the host test:

```bash
python3 tools/demo.py && clang -O2 -std=c11 -o /tmp/pixcheck tools/host_test.c && /tmp/pixcheck out/demo.pix
```

## Ground rules for the format

`.pix` is the contract between editor, AI pipeline and firmware. Changing it means changing three decoders:

1. `tools/pixfmt.py`
2. `firmware/pixfmt.h`
3. the spec in `docs/PIXEL-FORMAT.md`

Bump `version` if an old file would decode wrong, not if it just decodes slower.
