---
paths:
  - ".github/**"
  - "tools/*.sh"
  - "tools/*.ps1"
  - "docs/test-pipeline.md"
  - "docs/test-box.md"
  - "docs/dlc-testing.md"
  - "docs/repo-settings.md"
  - ".claude/hooks/**"
  - "renovate.json"
---

# Rules for CI, the test box and the cloud setup

Reference: `docs/test-pipeline.md` (the jobs and scripts), `docs/test-box.md` (a live game over ssh), `docs/dlc-testing.md` (runs with DLC).

## Limits

- **No fork code on the self-hosted runners.** Keep the `if` that admits only this repo's branches in every job that runs there. The repo is public.
- **Runners, Steam and the box are set up in `senomorf/homelab`,** not from here. Don't restart or work around them: file an issue there, labelled `project:ck2-mods` and one of `defect`, `investigation`, `decision` or `upgrade`.
- **The Steam account's number stays out of logs.** The filter `steam_private` (`tools/steam-bridge.sh`) takes it out of what a job prints; print nothing of the game's own output or Steam's logs past it. After a DLC run, search its log and artifacts for the number.
- **DLC runs only by hand,** with the input `dlc`. They use the owner's Steam, and the owner's own play comes first.

## Defaults

- **Batch pushes to a ready pull request.** Each one that touches a mod (its README aside), `tests/game/` or the test tools starts a full run on machines that every thread shares. To test a draft, start the `campaign` workflow by hand with `mods` or `ui`, which is short.
- **Many pull requests waiting: test them on one joint branch** (owner, 2026-12-24).
- **When a runner stops, write down** the run, the job and the time in UTC on the homelab issue before you start it again. GitHub keeps neither its log nor its reports.
- **CI goes before the box.** The box pauses (exit 75) while a job runs on its host. Stop it when you are done: `ssh ck2box box-stop`.
- **Match no runner by its name.** Names end in a random suffix. Use the labels `ck2` and `ck2-dlc`.
- **Tool versions are pinned** as `NAME_VERSION=x.y.z` in `tools/cloud_setup.sh`, so that CI, sessions and Renovate agree. The environment's setup script only calls that file: change it here.
- **Sessions can't set repository variables** (2026-11-13). Prefer a change to the workflow; otherwise ask the owner once, with the exact setting.
- **Watch the first run on `main`** after a Renovate update to an action: its pull request can't use the self-hosted runners.

## Commands

- `tools/campaign.sh [--together] [folder ...]`, `--ui MOD [TEST...]`, `--soak YEARS`, `--steps FILE`; `tools/smoke.sh [--together] [folder ...]`. All need the game: on the box with `tools/box-run.sh`, or in CI.
- By hand: `gh api -X POST repos/senomorf/ck2-mods/actions/workflows/campaign.yml/dispatches -f ref=<branch> -f 'inputs[mods]=<folder>'`.
- A missing linter: `bash tools/cloud_setup.sh shellcheck actionlint`.
- The owner's `error.log`: `python3 tools/errorlog.py <error.log> [folder]`.
