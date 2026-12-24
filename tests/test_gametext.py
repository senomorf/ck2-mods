"""Tests for tools/gametext.py, with a made-up three-letter font. Run: python3 -m unittest discover -s tests"""
from __future__ import annotations

import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gametext  # noqa: E402

GLYPHS = {
    "A": ["..##..", ".#..#.", "#....#", "######", "#....#", "#....#", "#....#", "#....#"],
    "B": ["#####.", "#....#", "#....#", "#####.", "#....#", "#....#", "#....#", "#####."],
    "C": [".####.", "#....#", "#.....", "#.....", "#.....", "#.....", "#....#", ".####."],
}


def make_font(folder: Path) -> gametext.Font:
    w, h = 32, 8
    alpha = [[0] * w for _ in range(h)]
    lines = ['info face="Test" size=8', "common lineHeight=10 base=8", 'page id=0 file="vic_18.tga"']
    for n, (c, rows) in enumerate(GLYPHS.items()):
        for j, row in enumerate(rows):
            for i, v in enumerate(row):
                alpha[j][n * 8 + i] = 255 if v == "#" else 0
        lines.append(f"char id={ord(c)} x={n * 8} y=0 width=6 height=8 xoffset=0 yoffset=1 xadvance=8 page=0")
    lines.append("char id=32 x=0 y=0 width=0 height=0 xoffset=0 yoffset=0 xadvance=4 page=0")
    lines.append("kerning first=65 second=66 amount=-1")
    (folder / "vic_18.fnt").write_text("\n".join(lines))
    body = b"".join(bytes((255, 255, 255, a)) for row in reversed(alpha) for a in row)
    (folder / "vic_18.tga").write_bytes(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 8) + body)
    return gametext.Font(folder / "vic_18.fnt")


def screen(font: gametext.Font, words, ink=230, paper=40, w=200, h=80) -> tuple[int, int, bytes]:
    px = [[paper + (x * 7 + y * 13) % 30 for x in range(w)] for y in range(h)]
    for text, x, y in words:
        for i, j in font.draw(text)[2]:
            px[y + j][x + i] = ink
    return w, h, b"".join(bytes((v, v, v)) for row in px for v in row)


class GameText(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.font = make_font(self.dir)

    def test_finds_each_place_topmost_first(self) -> None:
        shot = screen(self.font, [("CAB", 120, 50), ("CAB", 10, 5), ("CBA", 60, 30)])
        w, h = self.font.draw("CAB")[:2]
        self.assertEqual(w, 8 + 7 + 6)  # kerning pulls B one closer to A
        self.assertEqual(gametext.find(shot, "CAB", [self.font]),
                         [(10 + w // 2, 5 + h // 2, "vic_18"), (120 + w // 2, 50 + h // 2, "vic_18")])

    def test_dark_text_on_light_paper(self) -> None:
        shot = screen(self.font, [("AB C", 30, 20)], ink=20, paper=190)
        self.assertEqual(len(gametext.find(shot, "AB C", [self.font])), 1)

    def test_missing_cut_off_or_covered_text_is_not_found(self) -> None:
        shot = screen(self.font, [("CAB", 10, 5)])
        self.assertEqual(gametext.find(shot, "CAC", [self.font]), [])
        w, h, rgb = shot
        row = w * 3
        covered = b"".join(rgb[y * row:y * row + 25 * 3] + bytes([60]) * (row - 75) for y in range(h))
        self.assertEqual(gametext.find((w, h, covered), "CAB", [self.font]), [])
        self.assertEqual(len(gametext.find((w, h, covered), "CA", [self.font])), 1)

    def test_one_wrong_letter_is_not_found(self) -> None:
        """In a long text one letter is a small share of the pixels, so each is checked by itself."""
        shot = screen(self.font, [("ABCABCABCABCABB", 10, 5)])
        self.assertEqual(gametext.find(shot, "ABCABCABCABCABC", [self.font]), [])
        self.assertEqual(len(gametext.find(shot, "ABCABCABCABCABB", [self.font])), 1)

    def test_a_letter_may_sit_one_pixel_off(self) -> None:
        first = self.font.draw("CBACBACBA")[0]
        shot = screen(self.font, [("CBACBACBA", 10, 5), ("C", 10 + first + 2 + 1, 5)])
        self.assertEqual(len(gametext.find(shot, "CBACBACBAC", [self.font])), 1)
        shot = screen(self.font, [("CBACBACBA", 10, 5), ("C", 10 + first + 2 + 3, 5)])
        self.assertEqual(gametext.find(shot, "CBACBACBAC", [self.font]), [])

    def test_red_and_green_text(self) -> None:
        w, h, rgb = screen(self.font, [("CAB", 10, 5)], ink=255, paper=0)
        for keep in ((1, 0, 0), (0, 1, 0)):
            shot = w, h, bytes(v * keep[i % 3] for i, v in enumerate(rgb))
            self.assertEqual(len(gametext.find(shot, "CAB", [self.font])), 1)

    def test_command_reads_ppm_and_png(self) -> None:
        w, h, rgb = screen(self.font, [("BAC", 40, 33)])
        ppm, png = self.dir / "s.ppm", self.dir / "s.png"
        ppm.write_bytes(b"P6\n%d %d\n255\n" % (w, h) + rgb)
        raw, prev = b"", bytes(w * 3)  # filters 0 to 2, the simple ones
        for y in range(h):
            row = rgb[y * w * 3:(y + 1) * w * 3]
            left = bytes(3) + row[:-3]
            raw += bytes([y % 3]) + [row, bytes((a - b) & 255 for a, b in zip(row, left)),
                                     bytes((a - b) & 255 for a, b in zip(row, prev))][y % 3]
            prev = row
        chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))  # noqa: E731
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
        for shot in (ppm, png):
            r = subprocess.run([sys.executable, "tools/gametext.py", "find", str(shot), "BAC", "--fonts", str(self.dir)],
                               cwd=ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual((r.returncode, r.stdout.split()[2:]), (0, ["vic_18"]), r.stderr)
        r = subprocess.run([sys.executable, "tools/gametext.py", "find", str(ppm), "ABBA", "--fonts", str(self.dir)],
                           cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual((r.returncode, r.stdout), (1, ""))


if __name__ == "__main__":
    unittest.main()
