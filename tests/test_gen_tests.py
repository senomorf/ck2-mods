"""The in-game tests that a script in tools/gen/ writes are what that script writes: run each into an empty
folder and compare. A test changed by hand would be lost the next time somebody runs the script."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# script in tools/gen/ -> how many files it writes
SCRIPTS = {"allied_contingents_tests": 3, "gold_loans_tests": 4, "joint_debt_war": 6, "joint_fleet_contingent": 7,
           "joint_fleet_loan": 6, "joint_gold_contingent": 7}


class GeneratedTestsTest(unittest.TestCase):
    def test_committed_files_are_what_the_scripts_write(self) -> None:
        for name, count in SCRIPTS.items():
            with self.subTest(script=name), tempfile.TemporaryDirectory() as tmp:
                subprocess.run([sys.executable, ROOT / "tools" / "gen" / f"{name}.py", tmp], check=True,
                               stdout=subprocess.DEVNULL)
                written = [p for p in Path(tmp).rglob("*") if p.is_file()]
                self.assertEqual(len(written), count)
                for p in written:
                    rel = p.relative_to(tmp)
                    self.assertTrue((ROOT / rel).is_file() and (ROOT / rel).read_bytes() == p.read_bytes(),
                                    f"{rel.as_posix()} differs: change tools/gen/{name}.py and run it")


if __name__ == "__main__":
    unittest.main()
