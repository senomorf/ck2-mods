---
name: new-mod
description: Start a new CK2 mod in this repo: pick folder and prefix, scaffold from the template, write its design README, and open a draft PR.
---

# Starting a new mod

Before any script, the owner gets one page: the history behind the idea, how the game could carry it, questions, and a recommendation. Write it on the mod's issue. Wait for the answers (owner, 2026-12-25): script built on a guess gets thrown away.

1. Agree the folder name (lowercase, underscores) and a 2-8 character prefix not used by any `mods/*/PREFIX` or by vanilla (`grep -rl "namespace = <prefix>$" vanilla/events` should find nothing).
2. Run `python3 tools/new_mod.py <folder> --prefix <prefix> --name "<Display Name>"`.
3. Write `mods/<folder>/README.md` in your own words (README.md, "Documenting a mod"; never paste the owner's messages):
   - What the mod adds, fixes or improves, in player terms, and why: the problem and the history behind it.
   - How it works, in a few plain sentences for a player who doesn't know CK2's internals.
   - Balance choices and their reasons; caveats, limits and DLC needed.
   - What must hold: a table of at most ten promises and for each the check that goes red and what it misses ("nothing yet" at first).
   - Files it adds and any vanilla file it overrides (ideally none).
   - Save compatibility: does it load into an existing save? Why.
   - Multiplayer: all players need the same version; checksum changes.
   - Open design questions for the user.
4. Delete the template's example event and its localisation if the mod doesn't need them.
5. Run `python3 tools/lint.py <folder>`, commit on a branch, open a draft PR. The PR body includes the test checklist from the `test-round` skill.
