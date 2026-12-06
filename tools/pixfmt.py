"""Picky ``.pix`` — indexed, RLE-compressed pixel animation container.

Spec: docs/PIXEL-FORMAT.md

    header (13 bytes) | palette (2 bytes x n) | frame offsets (4 bytes x n) | RLE frames

Everything is little-endian. A frame is a flat row-major list of palette
indices; runs of equal indices are stored as ``(count: u8, index: u8)``.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

MAGIC = b"PIX1"
VERSION = 1
HEADER_SIZE = 13
MAX_FRAMES = 255
MAX_PALETTE = 16
MAX_DIM = 0xFFFF


class PixError(ValueError):
    """Raised for anything malformed, on encode or decode."""


@dataclass(frozen=True)
class Pix:
    """A decoded ``.pix`` blob."""

    width: int
    height: int
    delay_ms: int
    palette: tuple  # tuple of (r, g, b), post-RGB565 quantisation
    frames: tuple  # tuple of tuple[int], flat row-major palette indices
    blob_size: int

    @property
    def frame_count(self) -> int:
        return len(self.frames)

    @property
    def pixels_per_frame(self) -> int:
        return self.width * self.height


# ---------------------------------------------------------------- colour


def to_rgb565(r: int, g: int, b: int) -> int:
    if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
        raise PixError(f"rgb out of range: {(r, g, b)}")
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def from_rgb565(value: int) -> tuple:
    r = (value >> 11) & 0x1F
    g = (value >> 5) & 0x3F
    b = value & 0x1F
    return (r * 255 // 31, g * 255 // 63, b * 255 // 31)


# ---------------------------------------------------------------- encode


def _rle(flat) -> bytearray:
    out = bytearray()
    run_index = flat[0]
    run_len = 1
    for idx in list(flat)[1:]:
        if idx == run_index and run_len < 255:
            run_len += 1
        else:
            out += bytes((run_len, run_index))
            run_index, run_len = idx, 1
    out += bytes((run_len, run_index))
    return out


def encode(frames, width: int, height: int, palette, delay_ms: int = 120) -> bytes:
    """Encode frames into a ``.pix`` blob.

    ``frames`` is a sequence of flat row-major index lists (``width * height``
    entries each); ``palette`` is a sequence of ``(r, g, b)`` tuples.
    """
    if not (1 <= width <= MAX_DIM and 1 <= height <= MAX_DIM):
        raise PixError(f"bad dimensions {width}x{height}")
    if not (1 <= len(frames) <= MAX_FRAMES):
        raise PixError(f"frame count must be 1..{MAX_FRAMES}, got {len(frames)}")
    if not (1 <= len(palette) <= MAX_PALETTE):
        raise PixError(f"palette must be 1..{MAX_PALETTE} colours, got {len(palette)}")
    if not (0 <= delay_ms <= 0xFFFF):
        raise PixError(f"delay_ms out of range: {delay_ms}")

    pal565 = [to_rgb565(*c) for c in palette]
    expected = width * height

    payloads = []
    for i, frame in enumerate(frames):
        flat = list(frame)
        if len(flat) != expected:
            raise PixError(f"frame {i}: expected {expected} pixels, got {len(flat)}")
        for idx in flat:
            if not (0 <= idx < len(pal565)):
                raise PixError(f"frame {i}: palette index {idx} out of range")
        payloads.append(_rle(flat))

    data_start = HEADER_SIZE + 2 * len(pal565) + 4 * len(payloads)

    out = bytearray(MAGIC)
    out += struct.pack("<BHHBHB", VERSION, width, height, len(payloads), delay_ms, len(pal565))
    for value in pal565:
        out += struct.pack("<H", value)

    offset = data_start
    for payload in payloads:
        out += struct.pack("<I", offset)
        offset += len(payload)

    for payload in payloads:
        out += payload
    return bytes(out)


# ---------------------------------------------------------------- decode


def _u16(blob: bytes, at: int) -> int:
    return struct.unpack_from("<H", blob, at)[0]


def _u32(blob: bytes, at: int) -> int:
    return struct.unpack_from("<I", blob, at)[0]


def decode(blob: bytes) -> Pix:
    """Decode and fully validate a ``.pix`` blob."""
    if len(blob) < HEADER_SIZE:
        raise PixError(f"blob too short for header: {len(blob)} bytes")
    if blob[:4] != MAGIC:
        raise PixError(f"bad magic: {blob[:4]!r}")

    version, width, height, frame_count, delay_ms, palette_count = struct.unpack_from(
        "<BHHBHB", blob, 4
    )
    if version != VERSION:
        raise PixError(f"unsupported version {version}")
    if not (1 <= width <= MAX_DIM and 1 <= height <= MAX_DIM):
        raise PixError(f"bad dimensions {width}x{height}")
    if frame_count < 1:
        raise PixError("frame_count is 0")
    if not (1 <= palette_count <= MAX_PALETTE):
        raise PixError(f"palette_count out of range: {palette_count}")

    table_off = HEADER_SIZE + 2 * palette_count
    data_start = table_off + 4 * frame_count
    if data_start > len(blob):
        raise PixError("truncated: offset table runs past end of blob")

    palette = tuple(from_rgb565(_u16(blob, HEADER_SIZE + 2 * i)) for i in range(palette_count))

    total = width * height
    frames = []
    for i in range(frame_count):
        at = _u32(blob, table_off + 4 * i)
        if not (data_start <= at < len(blob)):
            raise PixError(f"frame {i}: offset {at} outside frame data")

        flat = []
        pos = at
        while len(flat) < total:
            if pos + 2 > len(blob):
                raise PixError(f"frame {i}: truncated at pixel {len(flat)}/{total}")
            count = blob[pos]
            index = blob[pos + 1]
            if count == 0:
                raise PixError(f"frame {i}: zero-length run at byte {pos}")
            if index >= palette_count:
                raise PixError(f"frame {i}: index {index} >= palette {palette_count}")
            if len(flat) + count > total:
                raise PixError(f"frame {i}: runs overflow {total} pixels")
            flat.extend([index] * count)
            pos += 2

        frames.append(tuple(flat))

    return Pix(
        width=width,
        height=height,
        delay_ms=delay_ms,
        palette=palette,
        frames=tuple(frames),
        blob_size=len(blob),
    )


# ---------------------------------------------------------------- helpers


def fnv1a32(data: bytes) -> int:
    """FNV-1a 32-bit — must match the firmware host test."""
    h = 0x811C9DC5
    for byte in data:
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def frame_checksum(pix: Pix, index: int) -> int:
    """Checksum of one decoded frame expanded to RGB565, as the device sees it."""
    order = [to_rgb565(*pix.palette[i]) for i in range(len(pix.palette))]
    buf = bytearray()
    for idx in pix.frames[index]:
        buf += struct.pack("<H", order[idx])
    return fnv1a32(bytes(buf))
