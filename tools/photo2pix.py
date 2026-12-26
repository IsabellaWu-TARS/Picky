"""photo2pix — turn a photo into a Picky ``.pix`` (16-colour, background removed).

    python3 tools/photo2pix.py photo.jpg --width 160 --height 120 \
        --crop 0,110,717,648 --out out/toothless

What it does
    1. Gradient flood-fill from the photo's border marks the background
       (a smooth studio/wall backdrop flows; a sharp rim light stops it).
    2. Everything not connected to the main subject is dropped, so specks and
       leaks do not survive.
    3. The subject is flattened onto the background's median colour, resized to
       the grid, quantised to <= 16 colours (median cut, no dithering).
    4. Encoded with tools/pixfmt.py and written as ``.pix`` + a ``.png``
       preview at 4x nearest-neighbour.

The output grid is the *logical* size: pick one that divides the screen
(160x120 at 2x fills the CYD's 320x240).
"""

from __future__ import annotations

import argparse
import os
import warnings
from collections import Counter, deque

from PIL import Image

warnings.filterwarnings("ignore", category=DeprecationWarning)  # Pillow's getdata() notice

import pixfmt


def _lum(c) -> int:
    return (299 * c[0] + 587 * c[1] + 114 * c[2]) // 1000


def _is_warm_rim(c) -> bool:
    """True for orange rim-light on dark fur: warm (g well above b) and red-led,
    but not the pastel peach of a sunset backdrop (which is far less saturated)."""
    r, g, b = c
    return (g - b) >= 35 and (r - g) >= 85


def background_mask(im: Image.Image, tol: int = 30, lum_min: int = 120, seed_lum: int = 135) -> bytearray:
    """1 = background. Gradient flood-fill seeded from every bright border pixel.

    Only bright pixels (luminance >= lum_min) can be flooded, so the fill walks
    the pale backdrop but never enters dark fur — even where the shading is
    smooth. Warm rim light on the silhouette is never treated as backdrop.
    """
    w, h = im.size
    px = im.load()
    bg = bytearray(w * h)
    dq: deque = deque()

    def seed(x, y):
        i = y * w + x
        if not bg[i] and _lum(px[x, y]) >= seed_lum and not _is_warm_rim(px[x, y]):
            bg[i] = 1
            dq.append((x, y))

    for x in range(w):
        seed(x, 0)
        seed(x, h - 1)
    for y in range(h):
        seed(0, y)
        seed(w - 1, y)

    while dq:
        x, y = dq.popleft()
        c = px[x, y]
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                i = ny * w + nx
                if bg[i]:
                    continue
                n = px[nx, ny]
                if _lum(n) < lum_min or _is_warm_rim(n):
                    continue
                if max(abs(n[0] - c[0]), abs(n[1] - c[1]), abs(n[2] - c[2])) <= tol:
                    bg[i] = 1
                    dq.append((nx, ny))
    return bg


def main_subject(bg: bytearray, w: int, h: int) -> bytearray:
    """1 = subject. Keeps only the largest non-background connected component."""
    subj = bytearray(1 - b for b in bg)
    seen = bytearray(w * h)
    best: list = []

    for start in range(w * h):
        if not subj[start] or seen[start]:
            continue
        comp = []
        stack = [start]
        seen[start] = 1
        while stack:
            i = stack.pop()
            comp.append(i)
            x, y = i % w, i // w
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h:
                    j = ny * w + nx
                    if subj[j] and not seen[j]:
                        seen[j] = 1
                        stack.append(j)
        if len(comp) > len(best):
            best = comp

    out = bytearray(w * h)
    for i in best:
        out[i] = 1
    return out


def parse_crop(spec: str | None, size: tuple, grid: tuple, y_bias: float = 0.18) -> tuple:
    """Return (x0, y0, x1, y1). Default: crop to the grid's aspect.

    Horizontal crops are centred; vertical crops are biased towards the top
    (y_bias) because faces sit in the upper part of portraits.
    """
    w, h = size
    gw, gh = grid
    if spec:
        x0, y0, x1, y1 = (int(v) for v in spec.split(","))
        return (max(0, x0), max(0, y0), min(w, x1), min(h, y1))
    target = gw / gh
    if w / h > target:  # source wider than grid -> crop sides
        cw = int(round(h * target))
        x0 = (w - cw) // 2
        return (x0, 0, x0 + cw, h)
    ch = int(round(w / target))
    y0 = int((h - ch) * max(0.0, min(1.0, y_bias)))
    return (0, y0, w, y0 + ch)


def convert(path: str, grid: tuple, colors: int, crop: str | None, tol: int, bg_hex: str | None = None,
            keep_bg: bool = False, y_bias: float = 0.18, rotate: int = 0, quant: str = "auto"):
    src = Image.open(path).convert("RGB")
    if rotate % 360:
        src = src.rotate(-rotate, expand=True)  # clockwise degrees (PIL turns counter-clockwise)
    box = parse_crop(crop, src.size, grid, y_bias)
    src = src.crop(box)
    w, h = src.size

    if keep_bg:
        bg = bytearray(w * h)
        subj = bytearray(b"\x01" * (w * h))
    else:
        bg = background_mask(src, tol=tol)
        subj = main_subject(bg, w, h)

    px = src.load()
    bg_pixels = [px[x, y] for y in range(h) for x in range(w) if not subj[y * w + x]]
    if bg_hex:
        bg_flat = tuple(int(bg_hex.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    elif bg_pixels:
        bg_pixels.sort(key=_lum)
        bg_flat = bg_pixels[len(bg_pixels) // 2]  # median by luminance
    else:
        bg_flat = (0, 0, 0)

    flat = Image.new("RGB", (w, h))
    fpx = flat.load()
    for y in range(h):
        for x in range(w):
            fpx[x, y] = px[x, y] if subj[y * w + x] else bg_flat

    mask_small = Image.frombytes("L", (w, h), bytes(255 * v for v in subj))
    mask_small = mask_small.resize(grid, Image.Resampling.BOX)
    small = flat.resize(grid, Image.Resampling.LANCZOS)

    # palette: exact dominant colours for flat art, median cut for photos
    idx, palette, bg_idx, _mode = _quantise(small, colors, quant, bg_flat)
    mpx = mask_small.load()
    gw, gh = grid
    for y in range(gh):
        for x in range(gw):
            if mpx[x, y] < 128:
                idx[y * gw + x] = bg_idx

    return idx, palette, bg_flat, bg_idx


def _nearest(palette, c) -> int:
    return min(range(len(palette)), key=lambda i: sum((palette[i][k] - c[k]) ** 2 for k in range(3)))


def quantize_exact(small: Image.Image, colors: int, must_include=None, merge_tol: int = 12):
    """Palette = the most common exact colours, counted in RGB565 (what the panel
    can actually show). Flat artwork keeps its real colours: near-duplicates
    (JPEG noise, anti-aliasing) are merged within merge_tol so they do not waste
    palette slots, and everything else maps to the nearest palette entry."""
    px = list(small.getdata())
    hist = Counter(pixfmt.to_rgb565(*c) for c in px)

    chosen: list = []
    for v, _n in hist.most_common():
        back = pixfmt.from_rgb565(v)
        if all(max(abs(back[k] - pixfmt.from_rgb565(o)[k]) for k in range(3)) > merge_tol for o in chosen):
            chosen.append(v)
        if len(chosen) >= colors:
            break

    if must_include is not None:
        mv = pixfmt.to_rgb565(*must_include)
        mb = pixfmt.from_rgb565(mv)
        if all(max(abs(mb[k] - pixfmt.from_rgb565(o)[k]) for k in range(3)) > merge_tol for o in chosen):
            if len(chosen) < colors:
                chosen.append(mv)
            else:
                chosen[-1] = mv

    palette = [pixfmt.from_rgb565(v) for v in chosen]
    idx = [_nearest(palette, c) for c in px]
    return idx, palette


def pick_quant(small: Image.Image, colors: int) -> str:
    """'exact' for flat art (few dominant colours), 'mediancut' for photos."""
    px = list(small.getdata())
    hist = Counter(pixfmt.to_rgb565(*c) for c in px)
    top = sum(n for _, n in hist.most_common(colors))
    return "exact" if top >= 0.6 * len(px) else "mediancut"


def _quantise(small: Image.Image, colors: int, quant: str, bg_flat):
    """Return (idx, palette, bg_idx) with bg_flat guaranteed as a palette entry."""
    mode = pick_quant(small, colors) if quant == "auto" else quant
    if mode == "exact":
        idx, palette = quantize_exact(small, colors, must_include=bg_flat)
        bg_idx = _nearest(palette, bg_flat)
        palette[bg_idx] = bg_flat
    else:
        q = small.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        palette = [tuple(q.getpalette()[i * 3 : i * 3 + 3]) for i in range(colors)]
        idx = list(q.getdata())
        bg_idx = _nearest(palette, bg_flat)
        palette[bg_idx] = bg_flat
    return idx, palette, bg_idx, mode


def write_preview(path: str, indices, palette, grid, scale: int = 4) -> None:
    gw, gh = grid
    im = Image.new("RGB", (gw * scale, gh * scale))
    p = im.load()
    for y in range(gh):
        for x in range(gw):
            r, g, b = palette[indices[y * gw + x]]
            for dy in range(scale):
                for dx in range(scale):
                    p[x * scale + dx, y * scale + dy] = (r, g, b)
    im.save(path)


def orient_canvas(photo: str, force: str = "auto", rotate: int = 0) -> tuple:
    """Full logical canvas for the photo's orientation: 160x120 or 120x160."""
    with Image.open(photo) as im:
        w, h = im.size
    if rotate % 180:
        w, h = h, w
    if force == "landscape":
        portrait = False
    elif force == "portrait":
        portrait = True
    else:
        portrait = h > w
    return (120, 160) if portrait else (160, 120)


def convert_contain(path: str, grid: tuple, colors: int, bg_hex: str | None = None, rotate: int = 0, quant: str = "auto"):
    """Fit the WHOLE photo inside the grid (letterbox, no cropping, no background
    removal) on a flat canvas. For tall pictures shown on the horizontal screen."""
    src = Image.open(path).convert("RGB")
    if rotate % 360:
        src = src.rotate(-rotate, expand=True)
    w, h = src.size
    gw, gh = grid
    s = min(gw / w, gh / h)
    cw, ch = max(1, int(round(w * s))), max(1, int(round(h * s)))
    content = src.resize((cw, ch), Image.Resampling.LANCZOS)

    if bg_hex:
        bg_flat = tuple(int(bg_hex.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    else:
        px = src.load()
        edge = [px[x, 0] for x in range(w)] + [px[x, h - 1] for x in range(w)]
        edge.sort(key=_lum)
        bg_flat = edge[len(edge) // 2]

    canvas = Image.new("RGB", (gw, gh), bg_flat)
    canvas.paste(content, ((gw - cw) // 2, (gh - ch) // 2))

    idx, palette, bg_idx, _mode = _quantise(canvas, colors, quant, bg_flat)
    return idx, palette, bg_flat, bg_idx


def auto_grid(photo: str, force: str = "auto", rotate: int = 0) -> tuple:
    """Logical grid that fills the screen edge to edge: 160x120 landscape, or
    120x160 portrait for tall photos (the firmware turns the panel 90 degrees,
    so a portrait grid also fills every pixel).

    convert() then crops the photo to this 4:3 shape (centre crop, slightly
    top-biased) — never stretches it and never letterboxes it. Square and
    16:9 pictures therefore lose a little of their edges instead of leaving
    black bars on the board.
    """
    with Image.open(photo) as im:
        w, h = im.size
    if rotate % 180:
        w, h = h, w
    if force == "landscape":
        portrait = False
    elif force == "portrait":
        portrait = True
    else:
        portrait = h > w
    return (120, 160) if portrait else (160, 120)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("photo")
    ap.add_argument("--width", type=int, default=160, help="logical grid width (default 160)")
    ap.add_argument("--height", type=int, default=120, help="logical grid height (default 120)")
    ap.add_argument("--orient", choices=("fixed", "auto", "landscape", "portrait"), default="fixed",
                    help="auto: pick landscape/portrait grid from the photo's shape, fitted inside the screen (ignores --width/--height)")
    ap.add_argument("--fit", choices=("cover", "contain"), default="cover",
                    help="cover: fill the grid (crops); contain: fit the whole photo inside the grid, letterboxed, no background removal")
    ap.add_argument("--rotate", type=int, choices=(0, 90, 180, 270), default=0,
                    help="turn the photo clockwise by 90/180/270 degrees before fitting (90 turns a tall picture sideways)")
    ap.add_argument("--quantize", choices=("auto", "exact", "mediancut"), default="auto",
                    help="auto: exact dominant colours for flat art, median cut for photos")
    ap.add_argument("--colors", type=int, default=16, help="max palette size (<= 16)")
    ap.add_argument("--crop", default=None, help="x0,y0,x1,y1 in source pixels (default: centre crop)")
    ap.add_argument("--tol", type=int, default=28, help="background flood tolerance (default 30)")
    ap.add_argument("--bg", default=None, help="flat background colour as #rrggbb (default: median of the backdrop)")
    ap.add_argument("--keep-bg", action="store_true", help="do not remove the background at all")
    ap.add_argument("--crop-y", type=float, default=0.18, help="auto-crop vertical bias, 0=top 1=bottom (default 0.18)")
    ap.add_argument("--out", default="out", help="output base path (default out/<name>)")
    args = ap.parse_args()

    out = args.out
    if os.path.isdir(out) or out.endswith(os.sep):
        out = os.path.join(out, os.path.splitext(os.path.basename(args.photo))[0])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)

    if args.fit == "contain":
        grid = orient_canvas(args.photo, args.orient if args.orient != "fixed" else "auto", args.rotate)
        gw, gh = grid
        idx, palette, bg_flat, bg_idx = convert_contain(args.photo, grid, min(args.colors, pixfmt.MAX_PALETTE), args.bg, args.rotate, args.quantize)
    else:
        if args.orient == "fixed":
            grid = (args.width, args.height)
        else:
            grid = auto_grid(args.photo, args.orient, args.rotate)
        gw, gh = grid
        idx, palette, bg_flat, bg_idx = convert(args.photo, grid, min(args.colors, pixfmt.MAX_PALETTE), args.crop, args.tol, args.bg, args.keep_bg, args.crop_y, args.rotate, args.quantize)

    blob = pixfmt.encode([idx], gw, gh, palette, delay_ms=0)
    pix = pixfmt.decode(blob)  # self-check: must survive a round trip
    assert pix.width == gw and pix.height == gh and pix.frame_count == 1

    with open(out + ".pix", "wb") as fh:
        fh.write(blob)
    write_preview(out + ".png", idx, palette, grid)

    used = len(set(idx))
    shape = "portrait (tall) -> board turns its screen upright" if gh > gw else "landscape (wide) -> board turns its screen sideways"
    print(f"source    {args.photo}")
    print(f"grid      {gw}x{gh} logical, {shape}")
    print(f"colours   {used}/{len(palette)} used, background = {bg_flat} (index {bg_idx})")
    print(f"blob      {len(blob)} bytes")
    print(f"wrote     {out}.pix")
    print(f"wrote     {out}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
