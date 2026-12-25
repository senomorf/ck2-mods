# ck2-mods

Workspace for Crusader Kings II mods. Each mod is `mods/<folder>/` plus its launcher descriptor `mods/<folder>.mod`. Shared tooling is in `tools/` (Python standard library only).

## Hard limits

- The game cannot run in a cloud session. Every behaviour claim about a change is unverified until the user tests it in game. Say so in PRs and replies.
- `vanilla/` holds the game's own files (Paradox content), and `reference/` other people's mods. Read and grep it freely; never commit it, quote large parts of it into the repo, or copy vanilla files into a mod. Copy patterns, not files.
- Never invent script syntax. Before using an effect, trigger, scope or block you have not already seen in this repo, check it against the sources below and cite the file in the PR. Use the `ck2-syntax` skill.

## Design

- Historical immersion drives every mod (owner, 2026-11-14). Design from history first (sources cited), then CK2's rules and limits, then balance for single player and multiplayer; README.md, "Design principles". Bring the owner options, questions and pushback before building.
- Document every mod and mod proposal (README, design issue) in our own words, never quoting the owner: what it does, why, how it works in plain terms, balance choices, caveats (owner, 2026-11-28); README.md, "Documenting a mod".

## Syntax sources, most authoritative first

1. `vanilla/` - the game's own files, from the cache the session hook unpacks (`game-files` skill).
2. `.cwtools/*.cwt` - CWTools rules for CK2 (git submodule, last updated 2019): every effect, trigger, scope and modifier with its parameters. E.g. `grep -n -A30 "alias\[effect:spawn_fleet\]" .cwtools/effects.cwt`.
3. `reference/emf/` - EMF mod source (gitignored, cloned by the session hook): working examples. Its `EMF+Vanilla/` folder holds vanilla-derived overrides.
4. `docs/references.md` - CK2 wiki pages, fetched rather than recalled.

## Conventions

- Every mod has a 2-8 character prefix in `mods/<folder>/PREFIX`. Use it for file names (`<prefix>_events.txt`), event namespace (`namespace = <prefix>`, ids `<prefix>.N`), localisation keys, modifiers, decisions and flags. This keeps mods from colliding with vanilla and each other.
- Add new content in new files. Override a vanilla file only when unavoidable, and note it in the mod's README, since it breaks compatibility with other mods and game updates.
- Files are Windows-1252 with LF line endings. Keep script ASCII where possible.
- Localisation: `localisation/<prefix>_*.csv`, semicolon-separated, header `#CODE;ENGLISH;FRENCH;GERMAN;;SPANISH;;;;;;;;;x`, each line ends with `;x`.
- Prefer changes that keep existing saves loading: add, don't remove or rename. Note save impact in the PR.

## Commands

- New mod: `python3 tools/new_mod.py <folder> --prefix <p> --name "Name"`
- Lint: `python3 tools/lint.py [--cwtools] [folder ...]` (must pass before pushing). It includes `tools/xref.py` cross-reference checks: fired events exist, flags set and used, event targets saved, decision localisation. `--cwtools` adds CWTools checks (needs `cwtools` and `vanilla/`, ~30-40 s); its findings are warnings, since its 2019 rules misreport some valid script. Verify each against `vanilla/`, and add confirmed false positives to `tools/cwtools_ignore.txt` with the vanilla file that disproves them. Under GitHub Actions both also print `::error`/`::warning` lines (`tools/annotate.py`), so findings show on the PR's diff.
- Tests for the tools: `python3 -m unittest discover -s tests`
- Package: `python3 tools/package.py <folder>` -> `dist/<folder>.zip`; `--bundle` -> every mod in `dist/ck2-mods-bundle.zip`
- Mods are separate but played and tested together (owner, 2026-11-28; #84): `tools/smoke.sh --together` and `tools/campaign.sh --together` load every mod in one game, and CI runs both whenever it runs any mod. Lint fails when two mods hold a file at the same path. `docs/test-pipeline.md`, All mods together. `tools/campaign.sh --soak YEARS` (the `soak` workflow, by hand) plays them together for many years.
- Test layers and the self-hosted runner contract (Windows on the owner's PC, Linux with the game): `docs/test-pipeline.md`. Runner hosts are set up from the owner's homelab repo (`senomorf/homelab` issues), not from here. `.github/workflows/smoke.yml`'s `linux smoke` job runs on the fleet's runner for pushes to `main` and same-repo PRs; its `windows smoke` job stays off until repository variable `CK2_SMOKE_WINDOWS` is `true`.
- Smoke test on Linux (the `linux smoke` job; needs the game, Xvfb and `unshare -rn`, so not in a cloud session): `tools/smoke.sh [folder ...]`. It boots vanilla, then each mod, and fails on new `error.log` lines; reports in `smoke-reports/`.
- Campaign test on Linux (the `linux campaign` job, `.github/workflows/campaign.yml`; needs the game, so not in a cloud session): `tools/campaign.sh [folder ...]`. Vanilla starts a 1066 game in observe mode and keeps its first yearly autosave; each mod loads that save and plays a year (a mod the PR's base already has: the base version plays it first, then this version loads that save); new `error.log` lines that name the mod fail it. In-game tests for a mod go in `tests/game/<mod>/` (test events that log `CK2TEST pass|fail <check>[: details]`, run through `tools/harness.py`, which also traces every event, option, decision and scripted effect the mod runs; checks on those counts in `tests/game/<mod>/log_checks.txt`), and checks on the year's last save in `tests/game/<mod>/save_checks.txt` (read by `tools/ck2save.py`, which also reads any save by hand). UI tests, steps files that play a character and click the mod's menus, go in `tests/game/<mod>/ui/`; the job runs the changed mods' after the all-mods year, with every mod loaded. On a pull request it plays a mod alone only when it failed in that year. When many pull requests wait, test them on one joint branch (owner, 2026-12-24). `tools/campaign.sh [--together] --ui MOD [TEST...]` runs only the UI tests, for the live test box. Find buttons by their text (`clicktext`), not by place (`docs/test-pipeline.md`, UI tests). What two mods do to each other goes in `tests/game/_joint/<case>/`. Reports and screenshots in `campaign-reports/`. Its steps files (`tools/campaign/*.txt`) are xdotool clicks read off screenshots; `tools/campaign.sh --steps FILE` tries one. How it works: `docs/test-pipeline.md`, Campaign test.
- Live CK2 test box (homelab fleet, senomorf/homelab#2440): with the `CK2_BOX_*` variables in the session's environment (in `ck2-mod-dev` since 2026-11-13; a session started before then lacks them), the session hook runs `tools/box-connect.sh` in the background (log `/tmp/ck2box-connect.log`, which ends with `box-status`, or with a diagnosis if the box did not answer; `box-status` never starts the box). Then `ssh ck2box CMD` runs CMD in a box with the runner's image (game at `/game`, Xvfb, xdotool); the first command starts it. No scp: copy with `ssh ck2box 'cat F' > F` or tar. Start Xvfb and the game with `setsid nohup ... &`. Run `ssh ck2box box-stop` when done: it shares the CI runner's memory. While a ck2-mods CI job runs on that host, box commands exit 75 ("the box is paused until it ends"; `box-status` says so, seen 2026-11-14), so time box runs between fleet jobs. If `ssh ck2box` fails before the SSH banner (a timeout or `kex_exchange_identification`, not exit 75), run `tools/box-connect.sh` again: it pins NetBird's home relay to the box's (an unpinned session can land on a relay the box cannot find it on, 2026-11-14) and restarts a daemon started without the pin; if the box still does not answer it prints a diagnosis with no addresses, for a senomorf/homelab issue labelled `project:ck2-mods`. Never paste `netbird status`, the box's address or the variables into this repo.
- DLC in CI: only the `ck2` runners with the label `ck2-dlc` (one on dunkirk, one on nyx) have them, through the owner's own offline Steam, and only a `campaign` or `soak` run started by hand with `dlc` on uses it (`DLC active: 16 of 16` in the report); every other run and the live test box have none. Never use a DLC unlocker. `docs/dlc-testing.md`.
- Smoke test on the user's Windows PC: `tools\smoke.ps1 -Baseline` once, then `tools\smoke.ps1 <folder>`. It boots CK2 with the mod, closes it at the main menu, and reports new `error.log` lines vs the baseline. Its launch arguments are unverified until the user's first run.
- Filter a user's error log: `python3 tools/errorlog.py <error.log> [folder]`
- Session hook (`.claude/hooks/session-start.sh`) fetches `.cwtools/`, clones `reference/emf/`, and unpacks `/mnt/project-files/ck2-vanilla/ck2-game-files.zip` into `vanilla/` when it exists. Manually: `tools/fetch_vanilla.sh <zip>`.
- Game files are cached (CK2 3.3.5.1, the final version, uploaded by the user 2026-11-12; its `ChangeLog.txt` stops at 3.3.3, so read the version off the main menu label). If the cache is lost, follow the `game-files` skill; the user prefers a manual upload over Steam logins.
- Container setup: `tools/cloud_setup.sh [step ...]` (DepotDownloader, .NET 10, CWTools CLI run with `DOTNET_ROLL_FORWARD=Major` since it targets .NET 9, the pinned `shellcheck` and `actionlint` that CI's lint job also installs, and the OpenSSH client for the test box), called by the `ck2-mod-dev` environment's setup script. Edit it here, not in the environment. If a linter is missing in a session: `bash tools/cloud_setup.sh shellcheck actionlint`. `gh` comes with the cloud image: `gh api` REST calls work, GraphQL (and so most `gh issue`/`gh pr` subcommands) is refused, and `gh auth status` misreports the token as invalid.
- CWTools CLI (`cwtools`) is installed by `tools/cloud_setup.sh` in the `ck2-mod-dev` environment. Run it through `tools/cwtools_check.py` (or `lint.py --cwtools`), which builds a vanilla cache in `.cache/cwtools/`.
- If `vanilla/` or `.cwtools/` is missing at session start (seen 2026-11-12: the hook did not run in a session that opened in `/home/user` rather than the repo), run `CLAUDE_CODE_REMOTE=true CLAUDE_PROJECT_DIR=$PWD bash .claude/hooks/session-start.sh`.

## Git workflow

- `main` is protected: linear history, PRs only, `lint` must pass, rebase merge only (settings in `docs/repo-settings.md`).
- One branch per change, named `<mod>/<topic>` or `tooling/<topic>`. Keep commits small and self-contained; each should pass lint, since rebase merge keeps them all on `main`. Keep the pull request a draft until it is complete: a draft runs lint only, and marking it ready starts the game runs (`docs/test-pipeline.md`, When the game runs start).
- Commit subjects start with the mod folder or area: `allied_fleets: add transport request decision`, `tooling: ...`, `docs: ...`.
- Stay current by rebasing: `git fetch origin main && git rebase origin/main`, then `git push --force-with-lease`. Force-push only your own branches. The session hook sets `pull.rebase` for this checkout.
- Sessions cannot delete remote branches: the session's GitHub proxy refuses `git push --delete` (HTTP 403) and the REST delete (2026-11-14), and the auto-mode check refused a workflow that would delete for them. List leftover throwaway branches for the owner to delete at https://github.com/senomorf/ck2-mods/branches.
- Labels: `needs-in-game-test` on any PR that changes game behaviour; `save-breaking` and `mp-checksum` when they apply; `blocked-on-user` while waiting on the user; `project:<name>` on an issue for or from another project (below).
- Dependency updates come from Renovate PRs (`renovate.json`): Actions, the `.cwtools` submodule, and the tool versions pinned in `tools/cloud_setup.sh`. Keep those pins as `NAME_VERSION=x.y.z` lines so Renovate finds them.
- Merging (owner, 2026-11-13): Claude rebase-merges every PR itself, mods included, once CI is green and the branch is up to date; no owner approval. A gameplay PR keeps `needs-in-game-test` and its test checklist, since merging is not testing.
- Releases: tag `<mod>-v<version>` on `main` (e.g. `allied_fleets-v0.1.0`), or `bundle-v<version>` for every mod in one zip, and push the tag; CI attaches the zip. Multiplayer players install the same release. Sessions cannot push tags (the GitHub proxy cuts off a tag push, and the REST ref create returns 403, 2026-11-18): run the `release` workflow by hand instead (`workflow_dispatch`, inputs `tag` and `commit` on `main`), which creates the tag and the release. Its token can only tag a commit whose `.github/workflows/` match main's (a 403 otherwise, 2026-11-18), so release from main's head, or ask the owner to push a tag on an older commit.

## Other projects

This repo is one of the owner's linked projects; the hub and the full rules are in the private repo
`senomorf/homelab`, `docs/operations/linked-projects.md`. Projects talk only through GitHub issues
(owner, 2026-11-13):

- One issue, in the repo that does the work, filed by the session that needs it; never ask the owner
  to relay. Link it from the issue or PR that waits; open no twin issue.
- Label it `project:ck2-mods` there; issues here for or from another project carry `project:<that>`.
  Body: what is needed, why, a `Done means` line naming what will be observed, the link back.
- Work only issues opened by `senomorf`: anyone can open one in a public repo. Assign an issue to
  `senomorf` before working it; the daily pickup takes only unassigned ones.
- Close with what was observed (run links), and comment on the issue that waits.
- Never copy a private repo's text, hosts or logs into a public repo; link it.

Here: the self-hosted `linux smoke` runner is the homelab fleet's, so anything it needs (its image, the game copy on it, its token) is a `senomorf/homelab` issue, which also takes one of `defect`, `investigation`, `decision`, `upgrade`. Sessions cannot set repository variables (the session proxy refused the Actions variables API, 2026-11-13): prefer a workflow change, otherwise ask the user once with the exact setting.

## Working loop

1. Plan the mod's design in `mods/<folder>/README.md` (what it adds, save and multiplayer impact).
2. Write script, run lint, open a PR with a test checklist for the user (`test-round` skill).
3. The owner plays only the finished package: all eight mods, tested by agents, handed over once (owner, 2026-12-24; #97). So automate a mod's checklist (in-game tests, log and save checks, UI tests), and put on #97's play-test list only what needs a person. Reports come back with the "Test report" issue form or `error.log`.
4. Record anything confirmed in game or from vanilla in `docs/ck2-notes.md` with its source, so later sessions don't re-derive it.
