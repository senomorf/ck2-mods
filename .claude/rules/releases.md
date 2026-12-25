---
paths:
  - "mods/*.mod"
  - "tools/package.py"
  - ".github/workflows/release.yml"
---

# Rules for releases

## Limits

- **Release only a version the owner asked for.** Players of a multiplayer game all need the same one.
- **Never move or reuse a tag.** Two zips under one name can't be told apart.

## Defaults

- **Tags:** `<mod>-v<version>` for one mod, `bundle-v<version>` for all of them in one zip, always on `main`.
- **Start the `release` workflow by hand** with `tag` and `commit`. It makes the tag, the zip and the release. Sessions can't push tags (2026-11-18).
- **Release from the head of `main`.** The workflow can't tag a commit whose `.github/workflows/` differ from main's (2026-11-18). For an older commit, ask the owner to push the tag.
- **Put the main menu's version label in the release notes** (`version.png` in the smoke job's artifact). Players compare it before they host.

`python3 tools/package.py <folder>` or `--bundle` builds the zip in `dist/` for a look.
