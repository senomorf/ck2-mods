"""Reminders' conditions are vanilla's: tools/gen/reminders_vanilla.py says how they are compared."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "gen"))

import reminders  # noqa: E402
import reminders_vanilla as rv  # noqa: E402
from reminders_differences import DIFFERENCES, NOT_COMPARED, SHARED_ONLY  # noqa: E402


def read(text):
    return rv.clauses(rv.Reader({"ROOT": "player"}).read(rv.parse(text)))


class RemindersVanillaTest(unittest.TestCase):
    def test_conditions_are_vanillas(self) -> None:
        expected = rv.digests()
        self.assertEqual(sorted(expected), sorted(a.key for a in rv.compared()))
        for a in rv.compared():
            with self.subTest(action=a.key):
                mine, gone = rv.taken_back(a)
                self.assertEqual(gone, [], "listed in reminders_differences.py, but not there")
                self.assertEqual(rv.digest(mine), expected[a.key],
                                 f"not what vanilla asks in {a.source}: run python3 tools/gen/reminders_vanilla.py "
                                 f"{a.key} where there is a vanilla/. The mod asks:\n  " + "\n  ".join(sorted(mine)))

    @unittest.skipUnless(rv.VANILLA.is_dir(), "needs vanilla/")
    def test_digests_are_vanillas(self) -> None:
        decisions = rv.vanilla_decisions()
        found = {a.key: rv.digest(rv.vanilla_clauses(a, decisions)) for a in rv.compared()}
        self.assertEqual(found, rv.digests(), "run python3 tools/gen/reminders_vanilla.py")

    def test_lists_name_actions(self) -> None:
        keys = {a.key for a in reminders.ACTIONS}
        for listed in (DIFFERENCES, NOT_COMPARED, SHARED_ONLY):
            self.assertEqual(set(listed) - keys, set())

    def test_same_meaning(self) -> None:
        for a, b in (
            ("society_rank > 2", "society_rank >= 3"),
            ("society_rank == 4", "NOT = { society_rank < 4 }"),
            ("NAND = { war = yes prisoner = yes }", "OR = { war = no prisoner = no }"),
            ("NOT = { war = yes prisoner = yes }", "war = no prisoner = no"),
            ("trigger_if = { limit = { war = yes } wealth = 5 }", "OR = { war = no wealth = 5 }"),
            ("wealth = 100 wealth = 200", "wealth = 200"),
            ("custom_tooltip = { text = x war = no }", "war = no"),
            ("ai = no is_playable = yes prisoner = no", "prisoner = no"),
            ("liege = { any_child = { liege = { character = PREV } } }", "liege = { any_child = { liege = { character = PREV } } }"),
            ("any_child = { liege = { character = PREVPREV } }", "any_child = { liege = { character = ROOT } }"),
            ("NOT = { liege = { war = yes } }", "liege = { war = no }"),
        ):
            with self.subTest(a=a):
                self.assertEqual(read(a), read(b))

    def test_other_meaning(self) -> None:
        for a, b in (
            ("society_rank > 2", "society_rank >= 2"),
            ("wealth = 200", ""),
            ("wealth = 200", "wealth = 199"),
            ("NOT = { any_child = { war = yes } }", "any_child = { war = no }"),
            ("OR = { war = yes prisoner = yes }", "war = yes prisoner = yes"),
            ("any_war = { any_attacker = { war = yes } any_defender = { war = yes } }",
             "any_war = { any_attacker = { war = yes } } any_war = { any_defender = { war = yes } }"),
            ("liege = { character = ROOT }", ""),
            ("liege = { liege = { war = yes } }", "liege = { war = yes }"),
            ("NOT = { religion_head = { war = yes } }", "religion_head = { war = no }"),   # there may be none
        ):
            with self.subTest(a=a):
                self.assertNotEqual(read(a), read(b))

    def test_unknown_block_is_an_error(self) -> None:
        with self.assertRaises(AssertionError):
            read("some_new_scope = { war = yes }")


if __name__ == "__main__":
    unittest.main()
