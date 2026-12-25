#!/usr/bin/env python3
"""Static checks for CK2 mods in mods/.

Usage: tools/lint.py [--cwtools] [mod_folder ...]   (default: every mod except _template)

--cwtools also runs tools/cwtools_check.py (CWTools rules: unknown effects,
triggers, scopes, traits). Its findings are warnings and never fail lint.

Errors (exit 1):
  - descriptor mods/<mod>.mod missing, or its path does not point at mod/<mod>
  - script file not decodable as Windows-1252
  - unbalanced braces in a script file
  - duplicate event id, or duplicate localisation key, inside the mod
  - localisation line without ';' separators
  - the same file path in two mods: loaded together, the game keeps one of the two files and
    drops the other without a word (checked against every mod, whichever ones are linted)
  - a joint test (tests/game/_joint/<case>/) whose mods.txt names fewer than two mods or one that
    is not in mods/, whose name is a mod's, or whose files don't start with its name
Warnings:
  - non-ASCII characters (check they show correctly in game)
  - UTF-8 byte order mark
  - event id not using the mod's prefix (from mods/<mod>/PREFIX)
  - desc/name/title key not found in the mod's or vanilla localisation

Cross-reference checks (fired events exist, flags set and used, event
targets saved, decision localisation) come from tools/xref.py.

Vanilla localisation is read from vanilla/localisation when present.
This is a heuristic checker, not a full CK2 parser; the game's error.log
is still the final word.
"""
import re
import sys
from pathlib import Path

import xref
from annotate import annotate

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
JOINT = ROOT / "tests" / "game" / "_joint"
VANILLA = ROOT / "vanilla"
SCRIPT_SUFFIXES = {".txt", ".gui", ".gfx", ".lua"}
ENCODING = "cp1252"
NOT_GAME_FILES = {"README.md", "PREFIX", ".gitkeep"}
LOC_SEPARATORS = 14  # per localisation line: the key, 13 language columns, x

EVENT_ID = re.compile(r"^\s*id\s*=\s*([A-Za-z0-9_]+\.[0-9]+)\b", re.M)
LOC_REF = re.compile(r"\b(?:desc|name|title)\s*=\s*([A-Za-z][A-Za-z0-9_]*)\s*(?:#|$)", re.M)


class Report:
    def __init__(self) -> None:
        self.errors = 0
        self.warnings = 0

    def error(self, path: Path, msg: str) -> None:
        self.errors += 1
        print(f"ERROR {rel(path)}: {msg}")
        annotate("error", rel(path), msg)

    def warn(self, path: Path, msg: str) -> None:
        self.warnings += 1
        print(f"warn  {rel(path)}: {msg}")
        annotate("warning", rel(path), msg)


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def read(path: Path, rep: Report) -> str | None:
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        rep.warn(path, "starts with a UTF-8 byte order mark")
        data = data[3:]
    try:
        text = data.decode(ENCODING)
    except UnicodeDecodeError as e:
        rep.error(path, f"not valid Windows-1252 at byte {e.start}")
        return None
    if any(ord(c) > 127 for c in text):
        line = next(i for i, l in enumerate(text.splitlines(), 1) if any(ord(c) > 127 for c in l))
        rep.warn(path, f"non-ASCII characters (first on line {line}); check they show correctly in game")
    return text


def line_of(text: str, offset: int) -> int:
    """1-based line of offset; strip_comments keeps line breaks, so it matches the file."""
    return text.count("\n", 0, offset) + 1


def strip_comments(text: str) -> str:
    """Remove # comments, ignoring # inside double-quoted strings."""
    out = []
    for line in text.splitlines():
        in_str = False
        for i, c in enumerate(line):
            if c == '"':
                in_str = not in_str
            elif c == "#" and not in_str:
                line = line[:i]
                break
        out.append(line)
    return "\n".join(out)


def check_braces(path: Path, text: str, rep: Report) -> None:
    depth = 0
    in_str = False
    for n, line in enumerate(text.splitlines(), 1):
        for c in line:
            if c == '"':
                in_str = not in_str
            elif not in_str and c == "{":
                depth += 1
            elif not in_str and c == "}":
                depth -= 1
                if depth < 0:
                    rep.error(path, f"line {n}: '}}' with no matching '{{'")
                    return
        in_str = False
    if depth:
        rep.error(path, f"{depth} unclosed '{{' at end of file")


def load_loc(files: list[Path], rep: Report | None, keys: dict[str, Path]) -> None:
    for path in files:
        text = read(path, rep) if rep else path.read_bytes().decode(ENCODING, "replace")
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            if ";" not in line:
                if rep:
                    rep.error(path, f"line {n}: no ';' separator")
                continue
            key = line.split(";", 1)[0].strip()
            if rep and line.count(";") != LOC_SEPARATORS:
                rep.error(path, f"line {n}: {line.count(';')} ';' separators, not {LOC_SEPARATORS}: a ';' "
                                f"inside a text cuts it off there in the game")
            if rep and key in keys and keys[key].parent == path.parent:
                rep.error(path, f"line {n}: duplicate key {key} (also in {rel(keys[key])})")
            keys.setdefault(key, path)


def lint_mod(folder: str, vanilla_keys: dict[str, Path], rep: Report) -> None:
    mod = MODS / folder
    if not mod.is_dir():
        rep.error(mod, "no such mod folder")
        return
    descriptor = MODS / f"{folder}.mod"
    if not descriptor.exists():
        rep.error(descriptor, "descriptor missing")
    else:
        text = read(descriptor, rep) or ""
        m = re.search(r'^\s*path\s*=\s*"([^"]+)"', text, re.M)
        if not m or m.group(1) != f"mod/{folder}":
            rep.error(descriptor, f'path must be "mod/{folder}"')
        if not re.search(r'^\s*name\s*=\s*"[^"]+"', text, re.M):
            rep.error(descriptor, "name missing")

    prefix_file = mod / "PREFIX"
    prefix = prefix_file.read_text().strip() if prefix_file.exists() else None

    mod_keys: dict[str, Path] = {}
    load_loc(sorted((mod / "localisation").glob("*.csv")), rep, mod_keys)

    event_ids: dict[str, Path] = {}
    refs: list[tuple[Path, int, str]] = []
    for path in sorted(mod.rglob("*")):
        if path.suffix not in SCRIPT_SUFFIXES or not path.is_file():
            continue
        text = read(path, rep)
        if text is None:
            continue
        code = strip_comments(text)
        check_braces(path, code, rep)
        if path.suffix != ".txt":
            continue
        if "events" in path.relative_to(mod).parts:
            for m in EVENT_ID.finditer(code):
                eid, n = m.group(1), line_of(code, m.start(1))
                if eid in event_ids:
                    rep.error(path, f"line {n}: duplicate event id {eid} (also in {rel(event_ids[eid])})")
                event_ids.setdefault(eid, path)
                if prefix and not eid.startswith(prefix + "."):
                    rep.warn(path, f"line {n}: event id {eid} does not use prefix {prefix}")
        refs += [(path, line_of(code, m.start(1)), m.group(1)) for m in LOC_REF.finditer(code)]

    for path, n, key in refs:
        if key in mod_keys or key in vanilla_keys or key in ("yes", "no"):
            continue
        if key.isupper() or "_" in key:
            where = "mod or vanilla" if vanilla_keys else "mod (vanilla/ not present)"
            rep.warn(path, f"line {n}: localisation key {key} not found in {where}")


def check_shared_files(folders: list[str], rep: Report) -> None:
    """Two mods holding a file at the same path, a vanilla override for one: only one would load.

    Paths compare without case, as Windows does. README, PREFIX and .gitkeep are not game files."""
    where: dict[str, list[Path]] = {}
    for mod in sorted(p for p in MODS.iterdir() if p.is_dir() and not p.name.startswith("_")):
        for path in sorted(mod.rglob("*")):
            if path.is_file() and path.name not in NOT_GAME_FILES:
                where.setdefault(str(path.relative_to(mod)).lower(), []).append(path)
    for paths in where.values():
        for path in paths:
            folder = path.relative_to(MODS).parts[0]
            others = [p for p in paths if p != path]
            if others and folder in folders:
                rep.error(path, "same path in another mod, so only one of them loads when both are on: "
                          + ", ".join(rel(p) for p in others))


def check_joint_tests(rep: Report) -> None:
    """Joint tests (tools/harness.py): tools/campaign.sh leaves out one whose mods aren't all loaded, so
    a wrong name in mods.txt would keep it from ever running."""
    for case in sorted(p for p in JOINT.glob("*") if p.is_dir()):
        needs = case / "mods.txt"
        if not re.fullmatch(r"[a-z0-9_]+", case.name) or (MODS / case.name).is_dir():
            rep.error(case, "a joint test's name is lower-case letters, digits and _, and no mod's")
        if not needs.is_file():
            rep.error(case, "no mods.txt with the mods this joint test needs, one folder per line")
            continue
        mods = [ln.split()[0] for ln in needs.read_text(encoding=ENCODING).splitlines() if ln.strip() and not ln.startswith("#")]
        for m in mods:
            if not (MODS / f"{m}.mod").is_file():
                rep.error(needs, f"no mod {m} in mods/")
        if len(set(mods)) < 2:
            rep.error(needs, "a joint test needs two mods or more; one mod's tests go in tests/game/<mod>/")
        for path in sorted(p for p in case.glob("*/**/*") if p.is_file()):
            if not path.name.startswith(case.name):
                rep.error(path, f"file name must start with {case.name}: files at the same path replace each other")
            if path.suffix == ".txt" and (text := read(path, rep)) is not None:
                check_braces(path, strip_comments(text), rep)


def main(argv: list[str]) -> int:
    use_cwtools = "--cwtools" in argv
    argv = [a for a in argv if a != "--cwtools"]
    folders = argv or sorted(p.name for p in MODS.iterdir() if p.is_dir() and not p.name.startswith("_"))
    vanilla_keys: dict[str, Path] = {}
    if (VANILLA / "localisation").is_dir():
        load_loc(sorted((VANILLA / "localisation").glob("*.csv")), None, vanilla_keys)
    rep = Report()
    for folder in folders:
        lint_mod(folder, vanilla_keys, rep)
        if (MODS / folder).is_dir():
            xref.check_mod(folder, lambda kind, path, line, msg: (rep.error if kind == "error" else rep.warn)(path, f"line {line}: {msg}"))
    check_shared_files(folders, rep)
    check_joint_tests(rep)
    print(f"{len(folders)} mod(s) checked: {rep.errors} error(s), {rep.warnings} warning(s)")
    if use_cwtools and folders:
        import cwtools_check
        cwtools_check.main(folders)
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
