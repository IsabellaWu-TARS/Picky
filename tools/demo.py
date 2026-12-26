"""Generate the reference demo animation: a beating heart, 32x32, 6 frames.

    python3 tools/demo.py            # writes out/demo.pix + out/demo.png
    python3 tools/demo.py --size 64  # bigger grid, same maths

Also prints per-frame checksums, which the C host test must reproduce
(tools/host_test.c).
"""

from __future__ import annotations

import argparse
import math
import os
import struct
import zlib

import pixfmt

# A 16-colour palette with room for skin, ink and two accents. Index 0 is the
# background so a frame can start with "everything is background".
PALETTE = [
    (11, 11, 18),  # 0  background, near-black
    (43, 10, 30),  # 1  deep plum
    (122, 16, 48),  # 2  wine
    (216, 30, 74),  # 3  red
    (255, 92, 122),  # 4  warm pink
    (255, 179, 193),  # 5  highlight
    (255, 209, 102),  # 6  butter
    (6, 214, 160),  # 7  mint
    (17, 138, 178),  # 8  ocean
    (7, 59, 76),  # 9  deep teal
    (248, 249, 250),  # 10 paper
    (173, 181, 189),  # 11 grey
    (108, 117, 125),  # 12 slate
    (58, 12, 163),  # 13 indigo
    (114, 9, 183),  # 14 violet
    (247, 37, 133),  # 15 magenta
]

BG = 0
BANDS = (1, 2, 3, 4, 5)  # outline, then bottom-to-top shading


def heart_mask(size: int, scale: float) -> list:
    """Boolean mask for a heart of the given scale (0.0-1.3)."""
    mask = [[False] * size for _ in range(size)]
    for py in range(size):
        for px in range(size):
            # Normalise to [-1.35, 1.35] with y flipped, then the classic
            # implicit heart: (x^2 + y^2 - 1)^3 - x^2*y^3 <= 0
            x = (px + 0.5) / size * 2.7 - 1.35
            y = 1.35 - (py + 0.5) / size * 2.7
            x /= scale
            y /= scale
            if (x * x + y * y - 1.0) ** 3 - x * x * y * y * y <= 0.0:
                mask[py][px] = True
    return mask


def heart_frame(size: int, scale: float) -> list:
    """Flat row-major indices: dark outline, vertical shading, no gradients."""
    mask = heart_mask(size, scale)
    grid = [BG] * (size * size)
    for py in range(size):
        for px in range(size):
            if not mask[py][px]:
                continue
            edge = (
                px == 0
                or py == 0
                or px == size - 1
                or py == size - 1
                or not mask[py][px - 1]
                or not mask[py][px + 1]
                or not mask[py - 1][px]
                or not mask[py + 1][px]
            )
            if edge:
                grid[py * size + px] = BANDS[0]
                continue
            # Top of the heart is lit, the point is deep — 4 bands, no dithering.
            band = 4 - int((py + 0.5) / size * 3.2)
            band = max(1, min(4, band))
            grid[py * size + px] = BANDS[band]
    return grid


def pulse(size: int, frames: int = 6) -> tuple:
    """Six frames: a heartbeat (two quick beats, then rest)."""
    pattern = [0.86, 0.95, 1.06, 0.93, 0.88, 0.84]
    return tuple(heart_frame(size, pattern[i % len(pattern)]) for i in range(frames))


def smiley_frame(size: int, mode: str) -> list:
    """A round smiley face. mode: 'open' | 'blink' | 'wink'."""
    grid = [BG] * (size * size)
    c = (size - 1) / 2.0
    radius = size * 0.42
    face, ink, outline, blush = 6, 0, 1, 4

    def put(x, y, colour):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < size and 0 <= y < size:
            grid[y * size + x] = colour

    mask = [
        [(px - c) ** 2 + (py - c) ** 2 <= radius * radius for px in range(size)]
        for py in range(size)
    ]
    for py in range(size):
        for px in range(size):
            if not mask[py][px]:
                continue
            edge = (
                px == 0
                or py == 0
                or px == size - 1
                or py == size - 1
                or not mask[py][px - 1]
                or not mask[py][px + 1]
                or not mask[py - 1][px]
                or not mask[py + 1][px]
            )
            grid[py * size + px] = outline if edge else face

    # blush, two pixels square on each cheek
    for side in (-1, 1):
        bx = int(c + side * size * 0.27)
        by = int(c + size * 0.13)
        for dx in range(2):
            for dy in range(2):
                put(bx + dx, by + dy, blush)

    # eyes
    eye_y = c - size * 0.10
    for side in (-1, 1):
        ex = c + side * size * 0.18
        if mode == "blink":
            for dx in range(-2, 3):
                put(ex + dx, eye_y, ink)
        elif mode == "wink" and side > 0:
            for dx in range(-3, 4):  # a little "^"
                put(ex + dx, eye_y + abs(dx) - 1, ink)
        else:
            er = size * 0.075
            for py in range(size):
                for px in range(size):
                    if (px - ex) ** 2 + (py - eye_y) ** 2 <= er * er:
                        put(px, py, ink)

    # mouth
    if mode == "wink":
        mx, my = c, c + size * 0.08  # open smile: lower half of an ellipse
        for py in range(size):
            for px in range(size):
                if (
                    ((px - mx) / (size * 0.19)) ** 2 + ((py - my) / (size * 0.16)) ** 2 <= 1.0
                    and py >= my
                ):
                    put(px, py, ink)
    else:
        mr = size * 0.23
        my = c - size * 0.05
        for py in range(size):
            for px in range(size):
                d = (px - c) ** 2 + (py - my) ** 2
                if (mr - 0.9) ** 2 <= d <= (mr + 0.9) ** 2 and py >= my + 1:
                    put(px, py, ink)
        for side in (-1, 1):
            put(c + side * mr * 0.92, my + 1, ink)
    return grid


def smiley_frames(size: int) -> tuple:
    """Eight frames: hold, blink, hold, wink."""
    modes = ("open", "open", "open", "blink", "open", "open", "wink", "wink")
    return tuple(smiley_frame(size, m) for m in modes)


def write_png(path: str, size: int, frames, scale: int = 6) -> None:
    """Minimal RGB PNG writer (no Pillow), frames laid out in a row."""
    width = size * scale * len(frames)
    height = size * scale
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter: none
        sy = y // scale
        for x in range(width):
            fx = x // (size * scale)
            sx = (x % (size * scale)) // scale
            r, g, b = PALETTE[frames[fx][sy * size + sx]]
            raw += bytes((r, g, b))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=32, help="grid size (square)")
    parser.add_argument("--out", default="out", help="output directory")
    parser.add_argument(
        "--art",
        choices=("heart", "smiley"),
        default="heart",
        help="which demo animation to generate",
    )
    args = parser.parse_args()

    frames = smiley_frames(args.size) if args.art == "smiley" else pulse(args.size)
    name = "demo" if args.art == "heart" else f"demo_{args.art}"
    blob = pixfmt.encode(frames, args.size, args.size, PALETTE, delay_ms=120)

    os.makedirs(args.out, exist_ok=True)
    pix_path = os.path.join(args.out, f"{name}.pix")
    png_path = os.path.join(args.out, f"{name}.png")
    with open(pix_path, "wb") as fh:
        fh.write(blob)
    write_png(png_path, args.size, frames)

    decoded = pixfmt.decode(blob)
    raw = args.size * args.size * 2 * len(frames)
    print(f"grid      {args.size}x{args.size}, {len(frames)} frames @ 120 ms")
    print(f"blob      {len(blob)} bytes ({raw} bytes raw, {len(blob) / raw:.0%} of raw)")
    print(f"wrote     {pix_path}")
    print(f"wrote     {png_path}")
    for i in range(decoded.frame_count):
        print(f"frame {i}  checksum {pixfmt.frame_checksum(decoded, i):08x}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
