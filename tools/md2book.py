#!/usr/bin/env python3
"""md2book.py — turn a markdown article into a page-perfect e-book for the CYD.

    python3 tools/md2book.py ARTICLE.md --title "My Book" --out firmware/picky_reader

What it does
------------
1. Cleans the markdown: drops YAML front-matter, image lines and URLs, unwraps
   [links](...), strips **bold** / `code` markers and every non-ASCII glyph
   (the panel fonts are ASCII-only: curly quotes and emoji are replaced or
   dropped).
2. Wraps the text to the exact pixel width of the FreeSans 12pt font using the
   font's own glyph tables (same numbers Adafruit_GFX uses), so a line never
   overflows the 320 px screen.
3. Lays the lines out on 320x240 pages: 12 px side margins, 8-9 lines a page,
   headings bold + pink, a little space between paragraphs, a 24 px footer
   strip for the page number / progress bar.
4. Writes ``book_text.h``: one C string where each line ends with '\\n', each
   heading line starts with '#', and pages are separated by '\\f' (form feed).
   The firmware just walks that string; no font measurement on the board.

With --preview OUTDIR it also draws PNGs of a few pages (rough font, for a
quick look) — the real panel font is the FreeSans 12pt bitmap font.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GFX_FONTS = os.path.expanduser(
    "~/Documents/Arduino/libraries/Adafruit_GFX_Library/src/Fonts"
)

# ---- screen layout (must match firmware/picky_reader/picky_reader.ino) -------
SCREEN_W, SCREEN_H = 320, 240
MARGIN_X = 12
TOP_Y = 10              # first line's glyph top
BOTTOM_Y = 240 - 26     # footer strip starts here (progress bar + page number)
PARA_GAP = 7            # extra pixels between paragraphs
H1_SPACE_BEFORE, H1_SPACE_AFTER = 10, 6


# ---- font metrics straight from the Adafruit_GFX font headers ---------------
def load_font(name: str) -> dict:
    """Parse FreeSans<x>pt7b.h -> {char: (xAdvance, height, yOffset)}, yAdvance."""
    path = os.path.join(GFX_FONTS, name + ".h")
    src = open(path, encoding="utf-8").read()
    rows = re.findall(
        r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(-?\d+),\s*(-?\d+)\s*\}",
        re.search(r"Glyphs\[\][^{]*\{(.*?)\};", src, re.S).group(1),
    )
    glyphs = {
        0x20 + i: (int(xa), int(h), int(yo))
        for i, (_bo, _w, h, xa, _xo, yo) in enumerate(rows)
    }
    ascent = max(-g[2] for g in glyphs.values())
    descent = max(g[1] + g[2] for g in glyphs.values())
    return {"glyphs": glyphs, "ascent": ascent, "descent": descent,
            "line": ascent + descent + 1}


BODY_FONT = "FreeSans12pt7b"
BOLD_FONT = "FreeSansBold12pt7b"


# ---- 1. markdown -> paragraphs ----------------------------------------------
def ascii_only(s: str) -> str:
    repl = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
            "\u2013": "-", "\u2014": " - ", "\u2026": "...", "\u2192": "->"}
    for k, v in repl.items():
        s = s.replace(k, v)
    return s.encode("ascii", "ignore").decode("ascii")


def clean_inline(s: str) -> str:
    s = re.sub(r"\\([\\`*_{}\[\]()#+\-.!])", r"\1", s)              # \* \1 \\ escapes
    s = ascii_only(s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)                       # images
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)",
               lambda m: "" if m.group(1).startswith("http") else m.group(1), s)
    s = re.sub(r"https?://\S+", "[link]", s)
    s = s.replace("**", "").replace("__", "")
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"^\s*[-*]\s+", "- ", s)                              # bullets
    return re.sub(r"\s+", " ", s).strip()


def markdown_to_paras(text: str):
    """Return [(kind, text)] — kind in {'h1','h2','body','sub'}."""
    m = re.match(r"^---\n.*?\n---\n", text, re.S)
    meta, body = (text[: m.end()], text[m.end():]) if m else ("", text)

    title = re.search(r'^title:\s*"?(.*?)"?\s*$', meta, re.M)
    author = re.search(r'^author:\s*\n?\s*-\s*"?\[?\[?([^\]"\n]+)', meta, re.M)
    date = re.search(r"^published:\s*(\S+)", meta, re.M)

    paras = []
    if title:
        paras.append(("h1", clean_inline(title.group(1))))
    sub = []
    if author:
        sub.append("by " + clean_inline(author.group(1)).lstrip("@").strip())
    if date:
        sub.append("published " + date.group(1))
    if sub:
        paras.append(("sub", " | ".join(sub)))

    in_code = False
    buf = []

    def flush():
        if buf:
            t = clean_inline(" ".join(buf))
            if t:
                paras.append(("body", t))
            buf.clear()

    for raw in body.splitlines():
        line = raw.rstrip()
        if line.strip().startswith("```"):
            flush()
            in_code = not in_code
            continue
        if in_code:
            flush()
            t = clean_inline(line)
            if t:
                paras.append(("body", t))
            continue
        if not line.strip():
            flush()
            continue
        if line.startswith("!["):
            continue
        if line.startswith("#"):
            flush()
            level = len(line) - len(line.lstrip("#"))
            t = clean_inline(line.lstrip("# ").strip())
            if t:
                paras.append(("h1" if level == 1 else "h2", t))
            continue
        if line.lstrip().startswith(">"):
            flush()
            t = clean_inline(line.lstrip()[1:])
            if t:
                paras.append(("body", t))
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", line):
            flush()
            t = clean_inline(re.sub(r"^\s*\d+\.\s+", lambda m: m.group(0).strip() + " ", line))
            if t:
                paras.append(("body", t))
            continue
        buf.append(line.strip())
    flush()
    return paras


# ---- 2. wrap + 3. paginate --------------------------------------------------
def text_width(s: str, glyphs) -> int:
    return sum(glyphs.get(ord(c), (0, 0, 0))[0] for c in s)


def wrap(par: str, font: dict, max_w: int):
    g = font["glyphs"]
    words, lines = par.split(), []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, g) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
            cur = ""
        while text_width(w, g) > max_w:           # a single monster word
            cut = 1
            while cut < len(w) and text_width(w[: cut + 1], g) <= max_w:
                cut += 1
            lines.append(w[:cut])
            w = w[cut:]
        cur = w
    if cur:
        lines.append(cur)
    return lines


def paginate(paras, body: dict, bold: dict, max_w: int):
    """Flow the paragraphs into pages. Returns [[(style, text), ...], ...].

    Styles: 'H1' big heading, 'H2' small heading, 'SUB' byline, 'B' body and
    'GAP' (an empty line = PARA_GAP pixels of air). Gaps are real entries so the
    firmware only has to walk the lines: blank line -> add GAP, text -> draw.
    A page never starts with a gap.
    """
    line_adv = body["line"] + 1                 # 25 px: same for both fonts
    flow = []
    for i, (kind, text) in enumerate(paras):
        font = bold if kind in ("h1", "h2") else body
        style = {"h1": "H1", "h2": "H2", "sub": "SUB", "body": "B"}[kind]
        if i:
            flow.append(("GAP", ""))            # one blank line between paragraphs
        for ln in wrap(text, font, max_w):
            flow.append((style, ln))
        if kind == "h1":
            flow.append(("GAP", ""))            # extra air after a big heading

    pages, page, y = [], [], TOP_Y
    for style, text in flow:
        h = PARA_GAP if style == "GAP" else line_adv
        if style == "GAP" and not page:
            continue                            # no leading gap on a page
        if y + h > BOTTOM_Y:
            if page:
                pages.append(page)
            page, y = [], TOP_Y
            if style == "GAP":
                continue                        # gap fell on the page break
        page.append((style, text))
        y += h
    if page:
        pages.append(page)
    return pages


# ---- 4. output ---------------------------------------------------------------
def c_escape(s: str) -> str:
    return (s.replace("\\", "\\\\").replace('"', '\\"')
             .replace("\n", "\\n").replace("\f", "\\f"))


def write_header(pages, out_dir: str, title: str) -> tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    prefixes = {"H1": "#", "H2": "="}
    stream = "\f".join(
        "\n".join(prefixes.get(st, "") + t for st, t in pg) for pg in pages
    )   # GAP pages entries have text "" -> a blank line in the stream
    # trailing line: the last page ends with \f too so the firmware can count pages
    stream += "\f"
    chunks = []
    step = 96
    for i in range(0, len(stream), step):
        chunks.append('    "' + c_escape(stream[i:i + step]) + '"')
    header = (
        "// book_text.h - generated by tools/md2book.py. Do not edit by hand.\n"
        f"// Book: {ascii_only(title)}\n"
        f"// {len(pages)} pages, {len(stream)} chars. Lines end with \\n, pages with \\f,\n"
        "// heading lines start with '#' (big heading) or '=' (small heading).\n"
        "#pragma once\n"
        "#include <stdint.h>\n\n"
        f'static const char BOOK_TITLE[] = "{c_escape(ascii_only(title))}";\n'
        "static const char BOOK_TEXT[] =\n"
        + "\n".join(chunks)
        + ";\n"
    )
    path = os.path.join(out_dir, "book_text.h")
    open(path, "w", encoding="ascii").write(header)
    return path, stream


def preview(pages, out_dir, title, n=3):
    """Rough PNG of the first pages using a system font (look only)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as e:  # pragma: no cover
        print("preview skipped:", e)
        return
    try:
        f_body = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18)
        f_bold = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 18)
    except Exception:
        f_body = f_bold = ImageFont.load_default()
    os.makedirs(out_dir, exist_ok=True)
    for pi in range(min(n, len(pages))):
        im = Image.new("RGB", (SCREEN_W, SCREEN_H), (250, 246, 238))
        d = ImageDraw.Draw(im)
        y = TOP_Y
        for st, ln in pages[pi]:
            if st == "GAP":
                y += PARA_GAP
                continue
            font = f_bold if st in ("H1", "H2") else f_body
            col = {"H1": (194, 24, 91), "H2": (43, 58, 103), "SUB": (120, 114, 104),
                   "B": (28, 27, 34)}[st]
            d.text((MARGIN_X, y + 1), ln, font=font, fill=col)
            y += 25
        d.line([(MARGIN_X, 224), (SCREEN_W - MARGIN_X, 224)], fill=(225, 219, 208), width=1)
        d.text((MARGIN_X, 226), f"{pi + 1} / {len(pages)}", font=f_bold, fill=(130, 124, 112))
        im.save(os.path.join(out_dir, f"page-{pi + 1:03d}.png"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("article")
    ap.add_argument("--title", default=None)
    ap.add_argument("--out", default=os.path.join(HERE, "..", "firmware", "picky_reader"))
    ap.add_argument("--preview", default=None, metavar="DIR")
    ap.add_argument("--max-pages", type=int, default=0, help="keep only the first N pages (test builds)")
    a = ap.parse_args()

    raw = open(a.article, encoding="utf-8").read()
    title = a.title
    if title is None:
        m = re.search(r'^title:\s*"?(.*?)"?\s*$', raw, re.M)
        title = m.group(1) if m else os.path.splitext(os.path.basename(a.article))[0]

    body_f, bold_f = load_font(BODY_FONT), load_font(BOLD_FONT)
    max_w = SCREEN_W - 2 * MARGIN_X
    paras = markdown_to_paras(raw)
    pages = paginate(paras, body_f, bold_f, max_w)
    if a.max_pages:
        pages = pages[: a.max_pages]
    path, stream = write_header(pages, a.out, title)

    words = sum(len(t.split()) for _, t in paras)
    print(f"font      {BODY_FONT}: line {body_f['line']}px (ascent {body_f['ascent']}, descent {body_f['descent']}), "
          f"text width {max_w}px")
    print(f"paragraphs {len(paras)}  words {words}")
    print(f"pages     {len(pages)}   chars in stream {len(stream)}")
    if pages:
        pl = [ln for _, ln in pages[0]]
        print(f"page 1    {len(pl)} lines; sample: {pl[:3]}")
    print(f"wrote     {path}")
    if a.preview:
        preview(pages, a.preview, title)
        print(f"preview   {a.preview}/page-001.png ...")
    return 0


if __name__ == "__main__":
    sys.exit(main())