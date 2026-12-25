import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import lint  # noqa: E402


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)


class ToolsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = "zz_selftest"
        self.mod = ROOT / "mods" / self.folder
        self.descriptor = ROOT / "mods" / f"{self.folder}.mod"
        self.addCleanup(shutil.rmtree, self.mod, ignore_errors=True)
        self.addCleanup(self.descriptor.unlink, missing_ok=True)
        self.tests = ROOT / "tests" / "game" / self.folder
        self.addCleanup(shutil.rmtree, self.tests, ignore_errors=True)
        r = run("tools/new_mod.py", self.folder, "--prefix", "zzt", "--name", "Self Test")
        self.assertEqual(r.returncode, 0, r.stderr)

    def lint(self) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = lint.main([self.folder])
        return code, out.getvalue()

    def test_new_mod_scaffold(self) -> None:
        self.assertTrue((self.mod / "events" / "zzt_events.txt").exists())
        self.assertIn('path = "mod/zz_selftest"', self.descriptor.read_text())
        self.assertIn("namespace = zzt", (self.mod / "events" / "zzt_events.txt").read_text())
        self.assertIn("zzt_example_effect = {", (self.mod / "common" / "scripted_effects" / "zzt_effects.txt").read_text())
        self.assertIn("zzt_example_trigger = {", (self.mod / "common" / "scripted_triggers" / "zzt_triggers.txt").read_text())
        test_events = (self.tests / "events" / "zzttest_events.txt").read_text()
        self.assertIn("namespace = zzttest", test_events)
        self.assertIn("zzt_example_effect = yes", test_events)
        self.assertIn("zzttest.1", (self.tests / "common" / "on_actions" / "zzttest_on_actions.txt").read_text())
        self.assertIn("count ran zzt_example_effect == 1", (self.tests / "log_checks.txt").read_text())
        self.assertNotIn("{{", test_events)

    def test_scaffold_report(self) -> None:
        """The scaffold's own traces and checks pass the harness report (#38, step 6)."""
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "game.log"
            log.write_text("".join(f"[effectimplementation.cpp:1]: EVENT [1067.1.1]:{line}\n" for line in (
                "CK2TEST pass the example trigger holds for a ruler", "CK2TEST ran zzt_example_effect",
                "zzt: example effect for Someone (12)", "CK2TEST fired zzt.1 root=12",
                "CK2TEST chose zzt.1 EVTOPTA_zzt_1 root=12", "CK2TEST done",
            )))
            r = run("tools/harness.py", "report", self.folder, str(log))
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_dlc_probe(self) -> None:
        """Every install adds the DLC probe; CK2_EXPECT_DLC decides whether DLC can fail a run."""
        import harness

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / self.folder
            r = run("tools/harness.py", "install", self.folder, str(dest))
            self.assertEqual(r.returncode, 0, r.stderr)
            events = (dest / "events" / "ck2test_dlc_events.txt").read_text(encoding="latin-1")
            self.assertEqual(events.count("{"), events.count("}"))
            self.assertIn('if = { limit = { has_dlc = "Way of Life" } log = "CK2TEST dlc Way of Life on" }', events)
            self.assertIn("ck2test_dlc.1", (dest / "common" / "on_actions" / "ck2test_dlc_on_actions.txt").read_text())
            self.assertFalse((self.mod / "events" / "ck2test_dlc_events.txt").exists())
            log = Path(tmp) / "game.log"
            base = ["CK2TEST pass the example trigger holds for a ruler", "CK2TEST ran zzt_example_effect",
                    "zzt: example effect for Someone (12)", "CK2TEST fired zzt.1 root=12",
                    "CK2TEST chose zzt.1 EVTOPTA_zzt_1 root=12", "CK2TEST done"]
            dlc = [f"CK2TEST dlc {n} {'on' if n == 'Way of Life' else 'off'}" for n in harness.DLC_NAMES]
            env = {k: v for k, v in os.environ.items() if k != "CK2_EXPECT_DLC"}

            def report(lines: list[str], expect: str | None) -> subprocess.CompletedProcess:
                log.write_text("".join(f"[effectimplementation.cpp:1]: EVENT [1067.1.1]:{x}\n" for x in lines))
                e = dict(env, **({"CK2_EXPECT_DLC": expect} if expect is not None else {}))
                return subprocess.run([sys.executable, "tools/harness.py", "report", self.folder, str(log)],
                                      cwd=ROOT, capture_output=True, text=True, env=e)

            r = report(base, None)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("DLC active: not reported", r.stdout)
            r = report(base + dlc, None)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn(f"DLC active: 1 of {len(harness.DLC_NAMES)}: Way of Life", r.stdout)
            self.assertEqual(report(base + dlc, "Way of Life").returncode, 0)
            r = report(base + dlc, "all")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("expected DLC not active: The Sword of Islam", r.stdout)
            r = report(base, "Way of Life")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("the probe did not report", r.stdout)
            self.assertIn("unknown DLC", report(base + dlc, "Way of Lyfe").stdout)

            # The DLC alone (tools/campaign.sh, watch_dlc): nothing until every name is in the log.
            def count(expect: str) -> subprocess.CompletedProcess:
                return subprocess.run([sys.executable, "tools/harness.py", "dlc", str(log)],
                                      cwd=ROOT, capture_output=True, text=True, env=dict(env, CK2_EXPECT_DLC=expect))

            report(base + dlc[:-1], None)
            r = count("all")
            self.assertEqual((r.returncode, r.stdout), (3, ""), r.stderr)
            report(base + dlc, None)
            r = count("")
            self.assertEqual((r.returncode, r.stdout), (0, f"DLC active: 1 of {len(harness.DLC_NAMES)}: Way of Life\n"))
            r = count("all")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("expected DLC not active: The Sword of Islam", r.stdout)

    def test_dlc_probe_mod(self) -> None:
        """The probe as a mod of its own (tools/campaign.sh --dlc) holds what every install adds."""
        import harness

        with tempfile.TemporaryDirectory() as tmp:
            r = run("tools/harness.py", "probe", str(Path(tmp) / "ck2dlc"))
            self.assertEqual(r.returncode, 0, r.stderr)
            files = {str(f.relative_to(Path(tmp) / "ck2dlc")): f.read_text(encoding="latin-1")
                     for f in (Path(tmp) / "ck2dlc").rglob("*") if f.is_file()}
            self.assertEqual(files, harness.dlc_probe_files())
            self.assertIn('path = "mod/ck2dlc"', (Path(tmp) / "ck2dlc.mod").read_text())

    def test_template_lints_clean(self) -> None:
        code, out = self.lint()
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s)", out)

    def test_unbalanced_braces(self) -> None:
        (self.mod / "events" / "zzt_bad.txt").write_text("namespace = zzt\ncharacter_event = {\n\tid = zzt.2\n")
        code, out = self.lint()
        self.assertEqual(code, 1)
        self.assertIn("unclosed", out)

    def test_github_annotations(self) -> None:
        (self.mod / "events" / "zzt_dup.txt").write_text("character_event = {\n\tid = zzt.1\n}\n")
        r = subprocess.run([sys.executable, "tools/lint.py", self.folder], cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, "GITHUB_ACTIONS": "true"})
        self.assertEqual(r.returncode, 1, r.stdout)
        m = re.search(r"(?m)^::error file=(mods/zz_selftest/events/zzt_[a-z]+\.txt),line=(\d+)::line \2: duplicate event id zzt\.1", r.stdout)
        self.assertIsNotNone(m, r.stdout)
        self.assertRegex((ROOT / m[1]).read_text().splitlines()[int(m[2]) - 1], r"^\s*id = zzt\.1$")
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
        r = subprocess.run([sys.executable, "tools/lint.py", self.folder], cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertNotIn("::error", r.stdout)

    def test_brace_in_comment_and_string_ignored(self) -> None:
        (self.mod / "events" / "zzt_ok.txt").write_text('# { not code\nx = "a { b"\n')
        code, out = self.lint()
        self.assertEqual(code, 0, out)

    def test_duplicate_event_id(self) -> None:
        (self.mod / "events" / "zzt_dup.txt").write_text("character_event = {\n\tid = zzt.1\n}\n")
        code, out = self.lint()
        self.assertEqual(code, 1)
        self.assertIn("duplicate event id zzt.1", out)

    def test_wrong_prefix_warns(self) -> None:
        (self.mod / "events" / "zzt_other.txt").write_text("character_event = {\n\tid = abc.1\n}\n")
        _, out = self.lint()
        self.assertIn("does not use prefix zzt", out)

    def test_missing_loc_key_warns(self) -> None:
        (self.mod / "events" / "zzt_loc.txt").write_text("character_event = {\n\tid = zzt.3\n\tdesc = EVTDESC_zzt_3\n}\n")
        _, out = self.lint()
        self.assertIn("EVTDESC_zzt_3 not found", out)

    def test_semicolon_inside_a_text(self) -> None:
        loc = self.mod / "localisation" / "zzt_more.csv"
        loc.write_text("#CODE;ENGLISH;FRENCH;GERMAN;;SPANISH;;;;;;;;;x\nzzt_a;Two came, one left" + ";" * 13 + "x\n")
        code, out = self.lint()
        self.assertEqual(code, 0, out)
        loc.write_text("zzt_a;Two came; one left" + ";" * 13 + "x\n")
        code, out = self.lint()
        self.assertEqual(code, 1)
        self.assertIn("line 1: 15 ';' separators, not 14", out)

    def test_invalid_encoding(self) -> None:
        (self.mod / "events" / "zzt_enc.txt").write_bytes(b"x = \x81\n")
        code, out = self.lint()
        self.assertEqual(code, 1)
        self.assertIn("not valid Windows-1252", out)

    def test_package(self) -> None:
        r = run("tools/package.py", self.folder)
        self.assertEqual(r.returncode, 0, r.stderr)
        import zipfile

        out = ROOT / "dist" / f"{self.folder}.zip"
        self.addCleanup(out.unlink, missing_ok=True)
        names = zipfile.ZipFile(out).namelist()
        self.assertIn("zz_selftest.mod", names)
        self.assertIn("zz_selftest/events/zzt_events.txt", names)
        self.assertNotIn("zz_selftest/PREFIX", names)

    def test_package_bundle(self) -> None:
        r = run("tools/package.py", "--bundle")
        self.assertEqual(r.returncode, 0, r.stderr)
        import zipfile

        out = ROOT / "dist" / "ck2-mods-bundle.zip"
        self.addCleanup(out.unlink, missing_ok=True)
        names = zipfile.ZipFile(out).namelist()
        self.assertEqual(len(names), len(set(names)))
        for mod in (p.name for p in (ROOT / "mods").iterdir() if p.is_dir() and not p.name.startswith("_")):
            self.assertIn(f"{mod}.mod", names)
        # Every file of every mod, but for the two kinds that only the repository needs.
        files = {p.relative_to(ROOT / "mods").as_posix() for p in (ROOT / "mods").rglob("*") if p.is_file()}
        self.assertEqual(set(names), {f for f in files if not f.startswith("_") and Path(f).name not in ("PREFIX", ".gitkeep")})

    def test_same_file_in_two_mods(self) -> None:
        other = ROOT / "mods" / "zz_selftest2"
        self.addCleanup(shutil.rmtree, other, ignore_errors=True)
        (other / "events").mkdir(parents=True)
        (other / "README.md").write_text("not a game file\n")
        code, out = self.lint()
        self.assertEqual(code, 0, out)
        # Windows and the game's own lookups ignore case.
        (other / "events" / "ZZT_events.txt").write_text("namespace = zzo\n")
        code, out = self.lint()
        self.assertEqual(code, 1, out)
        self.assertIn("zzt_events.txt: same path in another mod", out)
        self.assertIn("mods/zz_selftest2/events/ZZT_events.txt", out)

    def test_errorlog_filter(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as f:
            f.write("[eventmanager.cpp:1]: Unknown event zzt.9\n[x.cpp:2]: unrelated\n[eventmanager.cpp:1]: Unknown event zzt.9\n")
        self.addCleanup(Path(f.name).unlink)
        r = run("tools/errorlog.py", f.name, self.folder)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("2x", r.stdout)
        self.assertNotIn("unrelated", r.stdout)
    def test_xref_fired_event_missing(self) -> None:
        (self.mod / "events" / "zzt_x.txt").write_text(
            "namespace = zzt\ncharacter_event = {\n\tid = zzt.2\n\tdesc = EVTDESC_zzt_1\n"
            "\toption = { name = EVTOPTA_zzt_1 character_event = { id = zzt.99 } }\n}\n")
        code, out = self.lint()
        self.assertEqual(code, 1, out)
        self.assertIn("fires event zzt.99", out)

    def test_xref_warnings(self) -> None:
        (self.mod / "events" / "zzt_x.txt").write_text(
            "namespace = zzt\ncharacter_event = {\n\tid = zzt.2\n\tdesc = EVTDESC_zzt_1\n"
            "\tis_triggered_only = yes\n"
            "\toption = { name = EVTOPTA_zzt_1 set_character_flag = zzt_set_only\n"
            "\t\tevent_target:zzt_nowhere = { has_character_flag = zzt_never_set }\n"
            "\t\tcharacter_event = { id = zzt.1 } }\n}\n")
        (self.mod / "decisions" / "zzt_decisions.txt").write_text(
            "decisions = {\n\tzzt_do_thing = {\n\t\teffect = { has_earmarked_regiments = zzt_nomark }\n\t}\n}\n")
        code, out = self.lint()
        self.assertEqual(code, 0, out)
        for needle in ("zzt.2 is_triggered_only but nothing", "zzt_set_only is set but never",
                       "zzt_never_set is checked or cleared but never set", "event_target:zzt_nowhere",
                       "no localisation key zzt_do_thing", "earmark zzt_nomark"):
            self.assertIn(needle, out)
        self.assertNotIn("zzt.1 is_triggered_only", out)

    def test_xref_parse(self) -> None:
        import xref
        nodes = xref.parse('a = { b = "x y" # c = 1\n d >= 2 { 1 2 } }')
        self.assertEqual(nodes[0].key, "a")
        inner = nodes[0].value
        self.assertEqual([(n.key, n.value) for n in inner[:2]], [("b", "x y"), ("d", "2")])
        self.assertEqual([n.key for n in inner[2].value], ["1", "2"])


class CwtoolsCheckTest(unittest.TestCase):
    def test_skips_without_cwtools(self) -> None:
        import cwtools_check
        from unittest import mock
        with mock.patch("shutil.which", return_value=None), mock.patch("builtins.print") as p:
            self.assertEqual(cwtools_check.main(["--strict", "_template"]), 0)
        self.assertIn("skipped", p.call_args[0][0])


if __name__ == "__main__":
    unittest.main()


class HarnessTest(unittest.TestCase):
    def test_instrument(self) -> None:
        import harness

        text = (
            "namespace = zzt\n"
            "# character_event = { id = zzt.0 }\n"
            "character_event = {\n\tid = zzt.1\n\tdesc = \"a { b\"\n\timmediate = {\n\t\twealth = 1\n\t}\n\toption = { name = OK }\n}\n"
            "province_event = { id = zzt.2 option = { name = OK } }\n"
            "narrative_event = {\n\tid = zzt.3\n\toption = { name = OK immediate = { } }\n}\n"
        )
        out, ids = harness.instrument(text)
        self.assertEqual(ids, ["zzt.1", "zzt.2", "zzt.3"])
        self.assertIn('immediate = {\n\t\tlog = "CK2TEST fired zzt.1 root=[Root.GetID]"', out)
        # A province event's ROOT is a province: no character id.
        self.assertIn('immediate = { log = "CK2TEST fired zzt.2" }', out)
        self.assertIn('log = "CK2TEST chose zzt.2 OK" # tools/harness.py', out)
        self.assertIn('log = "CK2TEST chose zzt.1 OK root=[Root.GetID]"', out)
        # zzt.3's only immediate is inside an option, so the event gets its own.
        self.assertIn('\timmediate = { log = "CK2TEST fired zzt.3 root=[Root.GetID]" } # tools/harness.py', out)
        self.assertIn('log = "CK2TEST chose zzt.3 OK root=[Root.GetID]" # tools/harness.py\n name = OK immediate = { } }', out)
        self.assertNotIn("zzt.0", ids)
        self.assertEqual(out.count("CK2TEST"), 6)
        self.assertEqual(out.count("{") - out.count("}"), text.count("{") - text.count("}"))

    def test_instrument_options_decisions_effects(self) -> None:
        import harness

        text = "character_event = { id = zzt.1 option = { } option = { name = A } option = { name = A } }\n"
        out, _ = harness.instrument(text)
        for label in ("option1", "A", "A#3"):
            self.assertIn(f'"CK2TEST chose zzt.1 {label} root=[Root.GetID]"', out)
        dec = (
            "decisions = { zzt_a = { potential = { } effect = { wealth = 1 } } zzt_b = { allow = { } } }\n"
            "targeted_decisions = { zzt_c = { effect = { } } }\n"
            "title_decisions = { zzt_d = { effect = { } } }\n"
        )
        out, names = harness.instrument_decisions(dec)
        self.assertEqual(names, ["zzt_a", "zzt_b", "zzt_c", "zzt_d"])
        self.assertIn('"CK2TEST took zzt_a root=[Root.GetID]"', out)
        self.assertIn('"CK2TEST took zzt_c root=[Root.GetID] from=[From.GetID]"', out)
        self.assertIn('"CK2TEST took zzt_d from=[From.GetID]"', out)
        self.assertEqual(out.count("CK2TEST"), 3)  # zzt_b has no effect block
        out, names = harness.instrument_effects("zzt_one_effect = { wealth = 1 }\nzzt_two_effect = { }\n")
        self.assertEqual(names, ["zzt_one_effect", "zzt_two_effect"])
        self.assertIn('log = "CK2TEST ran zzt_one_effect"', out)

    def test_install_leaves_ui_tests_out(self) -> None:
        """ui/ holds steps for campaign.sh --steps, not script; --no-tests leaves all tests out."""
        mod, tests = ROOT / "mods" / "zz_harnessui", ROOT / "tests" / "game" / "zz_harnessui"
        for d in (mod, tests):
            self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        (mod / "events").mkdir(parents=True)
        (mod / "events" / "zzu_events.txt").write_text("namespace = zzu\ncharacter_event = { id = zzu.1 }\n")
        (tests / "events").mkdir(parents=True)
        (tests / "events" / "zzutest_events.txt").write_text('immediate = { log = "CK2TEST pass a" }\n')
        (tests / "ui").mkdir()
        (tests / "ui" / "click.txt").write_text('click 1 2\n# log = "CK2TEST pass b"\n')
        (tests / "log_checks.txt").write_text("count fired zzu.1 >= 0\n")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "zz_harnessui"
            r = run("tools/harness.py", "install", "zz_harnessui", str(dest))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("1 test file(s) added", r.stdout)
            self.assertTrue((dest / "events" / "zzutest_events.txt").is_file())
            self.assertFalse((dest / "ui").exists())
            self.assertFalse((dest / "log_checks.txt").exists())
            r = run("tools/harness.py", "install", "zz_harnessui", str(dest), "--no-tests")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("0 test file(s) added", r.stdout)
            self.assertFalse((dest / "events" / "zzutest_events.txt").exists())
            self.assertIn('log = "CK2TEST fired zzu.1', (dest / "events" / "zzu_events.txt").read_text())
        import harness
        self.assertEqual(harness.declared_checks(tests), {"a"})

    def test_no_two_checks_share_a_name(self) -> None:
        """A check's name ends at the first ': '. Two checks alike up to there count as one, and when one of
        them never runs, the report stays green. Values and "not checked" may follow a name. A name logged in
        two places is let through: some checks have a second chance."""
        import harness
        games = ROOT / "tests" / "game"
        for tests in sorted([*games.glob("[!_]*/"), *games.glob("_joint/*/")]):
            details: dict[str, set[str]] = {}
            for f in tests.rglob("*.txt"):
                for m in re.finditer(r'log\s*=\s*"CK2TEST pass ([^"]*)"', f.read_text(encoding="latin-1")):
                    name, more = harness.check_name(m.group(1))
                    if "[" not in more and not more.startswith("not checked"):
                        details.setdefault(name, set()).add(more)
            for name, found in details.items():
                with self.subTest(test=tests.name, check=name):
                    self.assertLessEqual(len(found - {""}), 1, sorted(found))

    def test_reports_of_mods_run_together(self) -> None:
        """In one game with several mods, each report reads its own tests' lines only."""
        for name in ("zz_one", "zz_two"):
            mod, tests = ROOT / "mods" / name, ROOT / "tests" / "game" / name
            for d in (mod, tests):
                self.addCleanup(shutil.rmtree, d, ignore_errors=True)
            (mod / "events").mkdir(parents=True)
            (tests / "events").mkdir(parents=True)
            (tests / "events" / f"{name}_events.txt").write_text(
                'immediate = { log = "CK2TEST pass a: [This.GetID]" log = "CK2TEST fail b" log = "CK2TEST done" }\n')
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "zz_one"
            r = run("tools/harness.py", "install", "zz_one", str(dest))
            self.assertEqual(r.returncode, 0, r.stderr)
            text = (dest / "events" / "zz_one_events.txt").read_text()
            self.assertIn('log = "CK2TEST:zz_one pass a: [This.GetID]" log = "CK2TEST:zz_one fail b" log = "CK2TEST:zz_one done"', text)
            log = Path(tmp) / "game.log"
            log.write_text("".join(f"[effectimplementation.cpp:1]: EVENT [1067.1.2]:{line}\n" for line in (
                "CK2TEST:zz_one pass a: 7", "CK2TEST:zz_one pass b", "CK2TEST:zz_one done",
                "CK2TEST:zz_two pass a: 8", "CK2TEST:zz_two fail b")))
            r = run("tools/harness.py", "report", "zz_one", str(log))
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertNotIn("(x2)", r.stdout)
            quiet = Path(tmp) / "quiet.log"   # a long game: no test events, so only counts
            quiet.write_text("")
            self.assertEqual(run("tools/harness.py", "report", "zz_one", str(quiet)).returncode, 1)
            r = run("tools/harness.py", "report", "zz_one", str(quiet), "--no-tests")
            self.assertEqual(r.returncode, 0, r.stdout)
            r = run("tools/harness.py", "report", "zz_two", str(log))
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("FAIL: b", r.stdout)
            self.assertIn("did not log CK2TEST done", r.stdout)

    def test_joint_test(self) -> None:
        """A joint test installs as a mod of its own and is reported like one; lint checks its mods."""
        case = ROOT / "tests" / "game" / "_joint" / "zz_pair"
        self.addCleanup(lambda: case.parent.exists() and not any(case.parent.iterdir()) and case.parent.rmdir())
        self.addCleanup(shutil.rmtree, case, ignore_errors=True)
        (case / "events").mkdir(parents=True)
        (case / "mods.txt").write_text("# both lend\nallied_fleets\nzz_nomod\n")
        (case / "log_checks.txt").write_text("count pass a == 1\n")
        (case / "events" / "zz_pair_events.txt").write_text('immediate = { log = "CK2TEST pass a" log = "CK2TEST done" }\n')
        (case / "events" / "other.txt").write_text("a = {\n")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "zz_pair"
            r = run("tools/harness.py", "install", "zz_pair", str(dest))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('path = "mod/zz_pair"', (Path(tmp) / "zz_pair.mod").read_text())
            self.assertFalse((dest / "mods.txt").exists())
            self.assertIn("CK2TEST:zz_pair pass a", (dest / "events" / "zz_pair_events.txt").read_text())
            log = Path(tmp) / "game.log"
            log.write_text("CK2TEST:zz_pair pass a\nCK2TEST:zz_pair done\nCK2TEST:zz_one fail b\n")
            r = run("tools/harness.py", "report", "zz_pair", str(log))
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("tests in tests/game/_joint/zz_pair", r.stdout)
            log.write_text("")
            self.assertEqual(run("tools/harness.py", "report", "zz_pair", str(log)).returncode, 1)
        out = run("tools/lint.py", "allied_fleets").stdout
        self.assertIn("no mod zz_nomod in mods/", out)
        self.assertIn("file name must start with zz_pair", out)
        self.assertIn("1 unclosed '{'", out)
        self.assertNotIn("needs two mods", out)

    def test_ui_steps(self) -> None:
        """Every UI test loads the first day's save, its effects file is there and none is unused, and
        the DLC it needs is one the harness's probe reports."""
        import harness
        for ui in sorted((ROOT / "tests" / "game").glob("*/ui")):
            named, setups = set(), {p.name for p in ui.glob("*_effects.txt")}
            for steps in sorted(set(ui.glob("*.txt")) - {ui / n for n in setups}):
                lines = [ln.split("#")[0].split() for ln in steps.read_text(encoding="latin-1").splitlines()]
                self.assertIn(["launch", "-startgame", "-start_save=%SAVE%"], lines, steps)
                named |= {ln[1] for ln in lines if ln[:1] == ["effects"]}
                self.assertLessEqual({" ".join(ln[1:]) for ln in lines if ln[:1] == ["dlc"]}, set(harness.DLC_NAMES), steps)
            self.assertEqual(named, setups, ui)

    def test_report(self) -> None:
        mod, tests = ROOT / "mods" / "zz_harnesstest", ROOT / "tests" / "game" / "zz_harnesstest"
        for d in (mod, tests):
            self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        (mod / "events").mkdir(parents=True)
        (mod / "events" / "zzh_events.txt").write_text(
            "namespace = zzh\ncharacter_event = { id = zzh.1 option = { name = A } option = { name = B } }\n"
            "character_event = { id = zzh.2 }\n"
        )
        (mod / "decisions").mkdir()
        (mod / "decisions" / "zzh_decisions.txt").write_text("decisions = { zzh_d = { effect = { } } }\n")
        (mod / "common" / "scripted_effects").mkdir(parents=True)
        (mod / "common" / "scripted_effects" / "zzh_effects.txt").write_text("zzh_e = { }\n")
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "game.log"

            def report(*lines: str) -> subprocess.CompletedProcess:
                log.write_text("".join(f"[effectimplementation.cpp:1]: EVENT [1067.1.2]:{line}\n" for line in lines))
                return run("tools/harness.py", "report", "zz_harnesstest", str(log))

            # No tests: traces are only counted.
            r = report("CK2TEST fired zzh.1 root=7", "CK2TEST chose zzh.1 A root=7")
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("events fired: 1 of 2; options chosen: 1 of 2", r.stdout)
            self.assertIn("zzh.1: 1 (1 character(s), first 1067.1.2)", r.stdout)
            tests.mkdir(parents=True)
            r = report("CK2TEST fired zzh.1", "CK2TEST pass a")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("never fired: zzh.2", r.stdout)
            self.assertIn("never chosen: zzh.1 A, zzh.1 B", r.stdout)
            self.assertIn("never ran: zzh_e", r.stdout)
            self.assertIn("did not log CK2TEST done", r.stdout)
            done = (
                "CK2TEST fired zzh.1 root=7", "CK2TEST chose zzh.1 A root=7", "CK2TEST chose zzh.1 B root=8",
                "CK2TEST fired zzh.2 root=9", "CK2TEST ran zzh_e", "CK2TEST pass a", "CK2TEST done",
            )
            # The decision was never taken, and that is not a failure.
            r = report(*done)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("zzh_d: 0", r.stdout)
            # A check that could not run is no pass, and says why; another ruler's pass or fail counts.
            why = "CK2TEST pass b: not checked, no doge is free"
            r = report(*done, why)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("not checked: b (no doge is free)", r.stdout)
            self.assertNotIn("pass: b", r.stdout)
            self.assertIn("result: ok (1 check(s) not checked)", r.stdout)
            self.assertIn("pass: b", report(*done, why, "CK2TEST pass b").stdout)
            self.assertEqual(report(*done, "CK2TEST fail b", why).returncode, 1)
            r = report(*done, "CK2TEST fail b")
            self.assertEqual(r.returncode, 1, r.stdout)
            # A check is named by the text before ': '; the rest is shown with the failure.
            r = report(*done, "CK2TEST fail b: got 40", "CK2TEST fail b: got 30", "CK2TEST pass b")
            self.assertIn("FAIL: b (x2): got 40 | got 30", r.stdout)
            # Checks the test files name but that never report fail the run.
            (tests / "events").mkdir()
            (tests / "events" / "zzhtest_events.txt").write_text(
                'immediate = { log = "CK2TEST pass a" log = "CK2TEST fail c: value [Root.x.GetValue]" }\n'
            )
            r = report(*done)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("NOT RUN: c", r.stdout)
            self.assertIn("1 check(s) never reported", r.stdout)
            r = report(*done, "CK2TEST pass c")
            self.assertEqual(r.returncode, 0, r.stdout)
            # Log checks compare counts with a number or with another count.
            (tests / "log_checks.txt").write_text(
                "# comment\ncount chose zzh.1 A == count chose zzh.1 B   # one each\n"
                "count ran zzh_e >= 2\ncount line mod says hi == 1\nbogus\n"
            )
            r = report(*done, "CK2TEST pass c", "zzh: mod says hi")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("pass: count chose zzh.1 A == count chose zzh.1 B (1 vs 1)", r.stdout)
            self.assertIn("FAIL: count ran zzh_e >= 2 (1)", r.stdout)
            self.assertIn("pass: count line mod says hi == 1 (1)", r.stdout)
            self.assertIn("FAIL: bogus (not understood", r.stdout)
            self.assertIn("2 log check(s) failed", r.stdout)
            self.assertIn("FAIL: b", r.stdout)
            # An event marked untested may stay unfired, and its options unchosen.
            (tests / "log_checks.txt").write_text("untested zzh.2   # needs a four-year war\n")
            r = report(*done[:3], *done[4:], "CK2TEST pass c")
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("untested: zzh.2 (needs a four-year war)", r.stdout)
            # The report says it was excused, and never counts it as fired.
            self.assertIn("events fired: 1 of 2 (1 marked untested); options chosen: 2 of 2", r.stdout)
            # `without DLC` excuses the event only while that DLC is off or unknown.
            (tests / "log_checks.txt").write_text("untested zzh.2 without Way of Life   # gated\n")
            unreached = (*done[:3], *done[4:], "CK2TEST pass c")
            r = report(*unreached)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("untested: zzh.2 (Way of Life is not active, gated)", r.stdout)
            self.assertEqual(report(*unreached, "CK2TEST dlc Way of Life off").returncode, 0)
            r = report(*unreached, "CK2TEST dlc Way of Life on")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("never fired: zzh.2", r.stdout)
            self.assertIn("events fired: 1 of 2; options chosen: 2 of 2", r.stdout)
            (tests / "log_checks.txt").write_text("untested zzh.2 without Way of Lyfe\n")
            self.assertIn("FAIL: untested zzh.2 without Way of Lyfe (not understood", report(*unreached).stdout)
            (tests / "log_checks.txt").write_text("untested zzh.1\n")
            r = report(*done[3:], "CK2TEST pass c")
            self.assertEqual(r.returncode, 0, r.stdout)
