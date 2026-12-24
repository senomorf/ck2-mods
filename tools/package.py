#!/usr/bin/env python3
"""Build dist/<mod>.zip containing <mod>.mod and <mod>/, ready to unzip into the CK2 mod folder.

Usage: tools/package.py <mod_folder>
       tools/package.py --bundle      every mod in one zip, dist/ck2-mods-bundle.zip
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
SKIP = {"PREFIX", ".gitkeep"}
BUNDLE = "ck2-mods-bundle"


def package(name: str, folders: list[str]) -> None:
    for folder in folders:
        if not (MODS / folder).is_dir() or not (MODS / f"{folder}.mod").exists():
            sys.exit(f"need mods/{folder}/ and mods/{folder}.mod")
    out = ROOT / "dist" / f"{name}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in folders:
            z.write(MODS / f"{folder}.mod", f"{folder}.mod")
            for path in sorted((MODS / folder).rglob("*")):
                if path.is_file() and path.name not in SKIP:
                    z.write(path, Path(folder) / path.relative_to(MODS / folder))
    print(f"wrote {out.relative_to(ROOT)}: {', '.join(folders)}")


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        sys.exit(__doc__)
    if argv[0] == "--bundle":
        package(BUNDLE, sorted(p.name for p in MODS.iterdir() if p.is_dir() and not p.name.startswith("_")))
    else:
        package(argv[0], argv)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
