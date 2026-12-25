---
paths:
  - "mods/**"
---

# Rules for mod script

## Limits

- **Every construct has a source.** Look it up in this order: `vanilla/` (the game's own files), `.cwtools/*.cwt` (CWTools' rules for CK2, from 2019, with every parameter), `reference/emf/` (a large mod, for working examples; its `EMF+Vanilla/` folder holds vanilla's files, changed), then the wiki pages in `docs/references.md`, fetched, not recalled. The `ck2-syntax` skill has the searches. Protects against script the game skips in silence.
- **Two mods never hold a file at the same path.** The game would load one and drop the other. Lint checks it.

## Defaults

- **History first** (owner, 2026-11-14): how the thing worked in reality, with sources; then what the game allows; then balance for one player and for several. `README.md`, "Design principles".
- **Use the mod's prefix** (`mods/<folder>/PREFIX`, 2 to 8 characters) for file names, the event namespace, localisation keys, modifiers, decisions and flags. Keeps mods from colliding with the game and each other.
- **Add files; don't override vanilla's.** An override breaks other mods. If there is no other way, say so in the mod's README. Copying a vanilla event's id into a file of your own does not work (`docs/ck2-notes/events-and-scopes.md`).
- **Add, don't remove or rename,** so that saves still load. Nothing is logged when a save holds a name the mod no longer has. Otherwise label the pull request `save-breaking`.
- **Files are Windows-1252 with LF line ends**, script in ASCII where possible. Localisation is `localisation/<prefix>_*.csv`, header `#CODE;ENGLISH;FRENCH;GERMAN;;SPANISH;;;;;;;;;x`, each line ending in `;x`, and no `;` inside a text, which would cut it off.
- **Conditions go in scripted triggers and steps in scripted effects,** and each step logs a line that starts with the prefix. So the tests run what players run (`docs/test-pipeline.md`, "Writing testable mods").
- **Generated files start with a line that says so.** Change the table in `tools/gen/` and run it again; an edit by hand is lost at the next run.
- **Think of two players:** both sides of a deal, an event that must not reach the AI, and a label that changes. Every player needs the same version. Label `mp-checksum` when the main menu's code differs from vanilla's.

## The mod's README

It covers what, why, how, balance and caveats (`README.md`, "Documenting a mod"), plus one table, **What must hold**: at most ten promises taken from the design and the owner's decisions, for each the check that goes red when it breaks, and what that check would not notice. Read the test before you name it: its title can promise more than it looks at. "Nothing yet" is an honest entry, and those rows become checks or go to #97's play-test list. Keep it true in the pull request that changes a rule or a check.

## Checking

- `python3 tools/lint.py <folder>` also follows references: events that exist, flags set and read, event targets saved, decisions with texts.
- `--cwtools` adds CWTools (30 to 40 s, needs `vanilla/`). Its findings are warnings, since its rules misread some valid script. Check each against `vanilla/`, and put a proven false alarm in `tools/cwtools_ignore.txt` with the file that disproves it.
- New mod: the `new-mod` skill. Test checklist, DLC and multiplayer: the `test-round` skill.
