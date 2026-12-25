"""Commissioned Books' README promises prices and chances; the tables that the mod's script and its in-game
tests are generated from (tools/gen/commissioned_books.py) must hold the same numbers. The in-game tests
can't see a wrong table, since they are written from it too."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "gen"))

import commissioned_books as books  # noqa: E402

README = (ROOT / "mods" / "commissioned_books" / "README.md").read_text("utf-8")


def rows() -> dict[str, list[str]]:
    """The rows of the README's tables: the first cell without what stands in brackets, and the others."""
    out = {}
    for line in README.splitlines():
        if line.startswith("|"):
            first, *rest = [c.strip() for c in line.strip().strip("|").split("|")]
            out[re.sub(r" \(.*\)", "", first)] = rest
    return out


def number(cell: str) -> float:
    return float(re.match(r"[\d.]+", cell)[0])


class TablesTest(unittest.TestCase):
    def test_prices(self) -> None:
        table = rows()
        for grade, name in enumerate(("able author", "skilled author", "master"), 1):
            with self.subTest(author=name):
                price, fee = table[f"New work, {name}"]
                self.assertAlmostEqual(number(price), books.MATERIALS + books.FEES[grade])
                self.assertAlmostEqual(number(fee), books.FEES[grade])
        self.assertAlmostEqual(number(table["The author's request for more"][0]), books.EXTRA)
        price, share = table["Copy of a book of quality 1 / 2 / 3 / 4"]
        self.assertEqual([float(x) for x in price.split(" / ")], [books.COPY[q] for q in (1, 2, 3, 4)])
        self.assertEqual((share, books.OWNER_SHARE), ("a quarter to the owner", 0.25))
        self.assertEqual(table["Copy of your own book"][0], "three quarters of that")

    def test_limits(self) -> None:
        low, high = re.search(r"held between (\d+) and (\d+) gold times its share", README).groups()
        self.assertEqual(books.price(1), f"value = 1 min = {low} max = {high}")

    def test_chances(self) -> None:
        table = rows()
        names = {0: "A dead author's pupil", 1: "Able", 2: "Skilled", 3: "Master", 4: "Master, sent more money"}
        self.assertEqual(set(names), set(books.ODDS))
        for grade, name in names.items():
            with self.subTest(author=name):
                self.assertEqual([int(c.rstrip("%") or 0) for c in table[name]], list(books.ODDS[grade]))
                self.assertEqual(sum(books.ODDS[grade]), 100)


if __name__ == "__main__":
    unittest.main()
