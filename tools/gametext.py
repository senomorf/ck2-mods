#!/usr/bin/env python3
"""Find text on a screenshot of the game, by drawing it with the game's own fonts (#49).

find SHOT TEXT [--fonts DIR] [--font NAME]...
        print "X Y FONT" for each place SHOT shows TEXT, X Y its centre, topmost first; exit 1
        when it shows nowhere. SHOT is a PNG or a binary PPM, or - for a PPM on stdin.
        DIR defaults to $CK2_GAME_DIR/gfx/fonts (/game/gfx/fonts).

CK2 draws its interface with bitmap fonts: a .fnt file (BMFont's text format) says where each
character sits on a texture. So a word looks the same wherever it is drawn, and TEXT can be drawn here
once and compared with every position on the screen: nearly all of its solid pixels must be light
and the gaps between them dark, or the other way round for dark text. Then each letter must fit by
itself, so that Hold a Fair is not found in Hold a Feast. A button is found by its label wherever
a menu puts it, and text that is missing, cut off or covered is not found. Letters that differ by
a few pixels, such as C and G, still pass for each other.
Exact text only, on one line: a long text that the game wraps is found by a piece of it.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import re
import struct
import sys
import zlib
from pathlib import Path

# The fonts the interface uses, commonest first. Arial12: the small window that shows a notification's text.
FONTS = ("vic_18", "vic_22", "vic_36", "Arial12")
SOLID = 170               # a texture's alpha: from here up is ink, 0 is a gap
LEVEL = (130, 160, 100)   # a screen pixel is light when its red or green is above this; tried in turn
# The share of ink and gap pixels that may differ, in the whole text and in each letter. On 41 texts read
# off real screenshots (2026-12-24) the worst letter missed 12%; with one letter changed, at least 15%,
# but for C and G. The game can draw a letter one pixel to the side of where the font says (the date did).
MISSES, LETTER = 0.10, 0.14


def read_ppm(data: bytes) -> tuple[int, int, bytes]:
    m = re.match(rb"P6\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+255\s", data)
    if not m:
        raise ValueError("not a binary PPM with 8-bit colours")
    w, h = int(m[1]), int(m[2])
    return w, h, data[m.end():m.end() + w * h * 3]


def read_png(data: bytes) -> tuple[int, int, bytes]:
    """An 8-bit RGB or RGBA PNG, not interlaced (what pnmtopng writes), as RGB."""
    pos, idat, head = 8, b"", None
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", data[pos + 8:pos + 8 + n])
        elif kind == b"IDAT":
            idat += data[pos + 8:pos + 8 + n]
        pos += n + 12
    if head is None or head[2] != 8 or head[3] not in (2, 6) or head[6]:
        raise ValueError("not an 8-bit RGB PNG")
    w, h, bpp = head[0], head[1], 3 if head[3] == 2 else 4
    raw, stride, prev, out = zlib.decompress(idat), w * bpp, bytearray(w * bpp), bytearray()
    for y in range(h):
        f = raw[y * (stride + 1)]
        row = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride if f else 0):
            a = row[i - bpp] if i >= bpp else 0
            b, c = prev[i], prev[i - bpp] if i >= bpp else 0
            if f == 1:
                p = a
            elif f == 2:
                p = b
            elif f == 3:
                p = (a + b) // 2
            else:
                da, db, dc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                p = a if da <= db and da <= dc else b if db <= dc else c
            row[i] = (row[i] + p) & 255
        prev = row
        if bpp == 4:
            del row[3::4]
        out += row
    return w, h, bytes(out)


def read_tga_alpha(data: bytes) -> tuple[int, int, bytes]:
    """The alpha of a 32-bit TGA, plain or run-length coded, top row first."""
    idlen, _, kind = data[0], data[1], data[2]
    w, h, bits, desc = struct.unpack("<HHBB", data[12:18])
    if kind not in (2, 10) or bits != 32:
        raise ValueError(f"TGA type {kind} with {bits} bits: want 32-bit true colour")
    pos, px = 18 + idlen, bytearray()
    if kind == 2:
        px += data[pos:pos + w * h * 4]
    while len(px) < w * h * 4:
        n = (data[pos] & 127) + 1
        if data[pos] & 128:
            px += data[pos + 1:pos + 5] * n
            pos += 5
        else:
            px += data[pos + 1:pos + 1 + 4 * n]
            pos += 1 + 4 * n
    alpha = bytes(px[3::4])
    if not desc & 32:  # stored bottom row first
        alpha = b"".join(alpha[y * w:(y + 1) * w] for y in range(h - 1, -1, -1))
    return w, h, alpha


class Font:
    def __init__(self, fnt: Path) -> None:
        self.name, self.chars, self.kern, page = fnt.stem, {}, {}, None
        for line in fnt.read_text(encoding="latin-1").splitlines():
            tag, _, rest = line.strip().partition(" ")
            v = {k: q or n for k, q, n in re.findall(r'(\w+)=(?:"([^"]*)"|(\S+))', rest)}
            if tag == "char":
                self.chars[int(v["id"])] = tuple(
                    int(v[k]) for k in ("x", "y", "width", "height", "xoffset", "yoffset", "xadvance"))
            elif tag == "kerning":
                self.kern[int(v["first"]), int(v["second"])] = int(v["amount"])
            elif tag == "page":
                page = v.get("file")
        texture = next(p for p in ([fnt.parent / page] if page else []) + [fnt.with_suffix(".tga")] if p.is_file())
        self.width, self.height, self.alpha = read_tga_alpha(texture.read_bytes())

    def draw(self, text: str) -> tuple[int, int, list, list, list]:
        """TEXT's width and height, its ink and its gaps, as (x, y) from its top left corner, and the
        ink and gaps of each letter."""
        seen: dict[tuple[int, int], int] = {}
        boxes = []
        x, last = 0, 0
        for c in text.encode("cp1252"):
            if c not in self.chars:
                raise ValueError(f"{self.name} has no character {chr(c)!r}")
            cx, cy, w, h, dx, dy, step = self.chars[c]
            x += self.kern.get((last, c), 0)
            boxes.append([(x + dx + i, dy + j) for j in range(h) for i in range(w)])
            for j in range(h):
                for i in range(w):
                    a = self.alpha[(cy + j) * self.width + cx + i]
                    if a:
                        at = x + dx + i, dy + j
                        seen[at] = max(a, seen.get(at, 0))
            x, last = x + step, c
        if not seen:
            raise ValueError("nothing to draw")
        x0, y0 = min(p[0] for p in seen), min(p[1] for p in seen)
        w, h = max(p[0] for p in seen) - x0 + 1, max(p[1] for p in seen) - y0 + 1
        def split(places) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
            return ([(i - x0, j - y0) for i, j in places if seen.get((i, j), 0) >= SOLID],
                    [(i - x0, j - y0) for i, j in places if not seen.get((i, j), 0)])

        ink, gaps = split([(x0 + i, y0 + j) for j in range(h) for i in range(w)])
        return w, h, ink, gaps, [pair for pair in map(split, boxes) if pair[0]]


def bitmaps(w: int, h: int, rgb: bytes, level: int) -> list[int]:
    """One number per row: bit w-1-x is set where the red or the green at x is above LEVEL, so that
    white, yellow, green and red text are all light."""
    table = bytes(49 if v > level else 48 for v in range(256))
    red, green = rgb[0::3].translate(table), rgb[1::3].translate(table)
    return [int(red[y * w:(y + 1) * w], 2) | int(green[y * w:(y + 1) * w], 2) for y in range(h)]


def places(rows: list[int], w: int, tw: int, th: int, ink, gaps) -> list[tuple[int, int, int]]:
    """(misses, x, y) of each place where the drawn text fits light on dark within MISSES.

    Every x of a row is compared at once: planes[k] holds bit k of the misses counted so far at
    each x, so adding one pixel's row of misses is a ripple of a few operations on whole rows. Ink
    and gaps are taken in turn, each in a mixed order, so the first N pixels are a sample in which an
    empty place misses half: a row ends early once every x has more misses in the sample than a place
    within MISSES would, by 5 standard deviations."""
    total = len(ink) + len(gaps)
    limits = {n: int(MISSES * n + 5 * math.sqrt(MISSES * (1 - MISSES) * n)) for n in range(32, total, 16)}
    full = (1 << w) - 1
    valid = full & ~((1 << (tw - 1)) - 1)  # the text's right edge stays on the screen
    mixed = random.Random(1)
    turns = sorted((n, dx, dy, flip) for part, flip in ((ink, full), (gaps, 0))
                   for n, (dx, dy) in enumerate(mixed.sample(part, len(part))))
    found = []

    def within(planes: list[int], limit: int) -> int:
        """The x where the count is at most LIMIT, compared highest bit first."""
        over, equal = 0, full
        for k in range(max(len(planes), limit.bit_length()) - 1, -1, -1):
            p = planes[k] if k < len(planes) else 0
            if not limit >> k & 1:
                over |= equal & p
                equal &= ~p
            else:
                equal &= p
        return valid & ~over

    for y in range(len(rows) - th + 1):
        planes: list[int] = []
        for n, (_, dx, dy, flip) in enumerate(turns):
            if n in limits and not within(planes, limits[n]):
                break
            carry = ((rows[y + dy] << dx) & full) ^ flip
            for k, p in enumerate(planes):
                planes[k], carry = p ^ carry, p & carry
                if not carry:
                    break
            else:
                if carry:
                    planes.append(carry)
        else:
            fits = within(planes, int(MISSES * total))
            while fits:
                bit = fits.bit_length() - 1
                fits ^= 1 << bit
                count = sum((p >> bit & 1) << k for k, p in enumerate(planes))
                found.append((count, w - 1 - bit, y))
    return found


def spelled(rows: list[int], w: int, x: int, y: int, letters) -> bool:
    """Whether each letter of the text at x, y fits by itself, up to one pixel to either side."""
    def misses(ink, gaps, side: int) -> int:
        def light(at) -> int:
            i, j = x + at[0] + side, y + at[1]
            return rows[j] >> (w - 1 - i) & 1 if 0 <= i < w else 0
        return sum(not light(at) for at in ink) + sum(light(at) for at in gaps)

    return all(min(misses(ink, gaps, side) for side in (0, -1, 1)) <= LETTER * (len(ink) + len(gaps)) for ink, gaps in letters)


def find(shot: tuple[int, int, bytes], text: str, fonts: list[Font]) -> list[tuple[int, int, str]]:
    """Centres of TEXT on the screen, topmost first, from the first font and level that show it."""
    w, h, rgb = shot
    for font in fonts:
        try:
            tw, th, ink, gaps, letters = font.draw(text)
        except ValueError:
            continue
        for level in LEVEL:
            light = bitmaps(w, h, rgb, level)
            for rows in (light, [r ^ ((1 << w) - 1) for r in light]):
                best: list[tuple[int, int, int]] = []
                for miss, x, y in sorted(places(rows, w, tw, th, ink, gaps)):
                    if all(abs(x - bx) > 3 or abs(y - by) > 3 for _, bx, by in best) and spelled(rows, w, x, y, letters):
                        best.append((miss, x, y))
                if best:
                    return [(x + tw // 2, y + th // 2, font.name) for _, x, y in sorted(best, key=lambda b: (b[2], b[1]))]
    return []


def main() -> int:
    ap = argparse.ArgumentParser(description="Find text on a screenshot of the game.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("shot")
    f.add_argument("text")
    f.add_argument("--fonts", default=os.path.join(os.environ.get("CK2_GAME_DIR", "/game"), "gfx", "fonts"))
    f.add_argument("--font", action="append")
    a = ap.parse_args()
    data = sys.stdin.buffer.read() if a.shot == "-" else Path(a.shot).read_bytes()
    shot = read_png(data) if data[:4] == b"\x89PNG" else read_ppm(data)
    files = [Path(a.fonts) / f"{n}.fnt" for n in a.font or FONTS]
    fonts = [Font(p) for p in files if p.is_file()]
    if not fonts:
        print(f"gametext: no {', '.join(p.name for p in files)} in {a.fonts}", file=sys.stderr)
        return 2
    hits = find(shot, a.text, fonts)
    for x, y, name in hits:
        print(x, y, name)
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
