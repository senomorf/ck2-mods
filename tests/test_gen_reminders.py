import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "gen"))

import reminders  # noqa: E402

MODIFIERS = ROOT / "vanilla" / "common" / "event_modifiers"


class RemindersTest(unittest.TestCase):
    def test_generated_files_match_the_table(self) -> None:
        for path, text in reminders.outputs().items():
            with self.subTest(path=path.name):
                self.assertTrue(path.read_text("cp1252") == text, "run python3 tools/gen/reminders.py")

    def test_table(self) -> None:
        keys = [a.key for a in reminders.ACTIONS]
        self.assertEqual(len(keys), len(set(keys)))
        cats = {c for c, _, _ in reminders.CATS}
        for a in reminders.ACTIONS:
            with self.subTest(action=a.key):
                self.assertIn(a.cat, cats)
                # an action with nothing to wait for could otherwise never be announced
                self.assertTrue(a.waiting or a.first)
                for t in a.timers:
                    self.assertIn(t[2:], a.waiting)

    @unittest.skipUnless(MODIFIERS.is_dir(), "needs vanilla/")
    def test_modifiers_exist_in_vanilla(self) -> None:
        text = "".join(p.read_text("cp1252", errors="replace") for p in MODIFIERS.glob("*.txt"))
        defined = set(re.findall(r"^\s*(\w+)\s*=\s*\{", text, re.M))
        for a in reminders.ACTIONS:
            used = re.findall(r"has_character_modifier = (\w+)", " ".join((a.relevant, a.waiting, a.ready)))
            with self.subTest(action=a.key):
                self.assertEqual([m for m in used if m not in defined], [])


if __name__ == "__main__":
    unittest.main()
