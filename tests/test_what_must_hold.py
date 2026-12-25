"""Each mod's README names the checks that keep its promises ("What must hold"); they have to exist."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = sorted(p.name for p in (ROOT / "mods").iterdir() if p.is_dir() and not p.name.startswith("_"))


def rows(readme: str) -> list[tuple[str, str]]:
    """The table's rows: the rule and what the README says checks it."""
    part = re.search(r"^## What must hold\n(.*?)(?=^## |\Z)", readme, re.M | re.S)
    lines = [x for x in part[1].splitlines() if x.startswith("|")] if part else []
    cells = [[c.strip() for c in x.strip("|").split(" | ")] for x in lines[2:]]
    return [(c[0], c[1]) for c in cells]


def names(mod: str, root: Path = ROOT) -> str:
    """Every name a check of the mod can go by: what its tests log, and its log and save checks."""
    out = []
    for d in (root / "tests" / "game" / mod, root / "tests" / "game" / "_joint"):
        for f in d.rglob("*.txt"):
            text = f.read_text("cp1252", errors="replace")
            if f.name in ("log_checks.txt", "save_checks.txt"):
                out += [x.split("#")[0] for x in text.splitlines()]
            else:
                out += re.findall(r'"CK2TEST pass ([^"]*)"', text)
    return "\n".join(out)


def missing(mod: str, check: str, known: str, root: Path = ROOT) -> list[str]:
    """The checks named in a cell that do not exist."""
    bad = []
    for name in re.findall(r"`([^`]+)`", check.split("Nothing yet")[0]):
        if name.startswith("ui/"):
            ok = (root / "tests" / "game" / mod / f"{name}.txt").is_file()
        elif name.startswith("tests/"):
            ok = (root / name).is_file()
        else:
            ok = name in known
        if not ok:
            bad.append(name)
    return bad


class WhatMustHoldTest(unittest.TestCase):
    def test_every_mod_names_checks_that_exist(self) -> None:
        for mod in MODS:
            table = rows((ROOT / "mods" / mod / "README.md").read_text("utf-8"))
            with self.subTest(mod=mod):
                self.assertTrue(1 <= len(table) <= 10, f"{len(table)} rows in \"What must hold\"")
            known = names(mod)
            for rule, check in table:
                with self.subTest(mod=mod, rule=rule):
                    self.assertTrue("`" in check or "Nothing yet" in check, "names no check")
                    self.assertEqual(missing(mod, check, known), [])


if __name__ == "__main__":
    unittest.main()
