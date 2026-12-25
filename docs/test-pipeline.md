# Test pipeline

How a mod change gets checked, from cheapest to closest to the real game, and what each self-hosted
runner must provide. Host setup (installing runners, game files, isolation) is done from the owner's
homelab repo; this file is the contract those hosts must meet. Each section says what is verified.

Host work is tracked in the homelab repo: senomorf/homelab#2320 (public-repo decision),
senomorf/homelab#2321 (Windows runner on Polaris: closed, none planned), senomorf/homelab#2322
(Linux headless game: the runner exists). This repo's half of the Linux runner: #10.

## Layers

| Layer | Where | What it catches | Status |
| --- | --- | --- | --- |
| Lint (`tools/lint.py`) | CI on GitHub-hosted runners, cloud sessions | encoding, braces, duplicate ids, localisation format | working |
| Cross-references (`tools/xref.py`, part of lint) | same | fired events that don't exist, flags set but never read, unsaved event targets, decisions without text | working; in CI only names with the mod's prefix (no `vanilla/` there) |
| CWTools (`lint.py --cwtools`) | cloud sessions (needs `cwtools` and `vanilla/`) | unknown effects, triggers, scopes, traits | working; warnings only, noisy on vanilla |
| Static with the game's files (`linux static` job) | the fleet runner, against its game copy at `/game` | the same lint and cross-references, with all of vanilla's names; CWTools in CI | working: lint, cross-references and CWTools `--strict` (red run on #14: `CW262` for an unknown effect) |
| Linux smoke (`tools/smoke.sh`) | the homelab fleet's runner, `linux smoke` job | anything the game itself logs at boot: parse errors, unknown keys, broken references | working: green and red runs on same-repo PRs (#10); see [Linux runner](#linux-runner) |
| Linux campaign (`tools/campaign.sh`) | the fleet runner, `linux campaign` job (`campaign.yml`) | errors the game logs while it plays a year with the mod, and loading a save made without it. Not runtime script faults: dividing by a zero variable and an unsaved event target logged nothing ([red run](https://github.com/senomorf/ck2-mods/actions/runs/43486984204/job/132097929990) on #17); in-game tests catch what those break | working: [green run](https://github.com/senomorf/ck2-mods/actions/runs/43468936925/job/132035403675) on #15 with `allied_fleets`, and red for a broken check on #17; see [Campaign test](#campaign-test) |
| All mods together (`--together` in `tools/campaign.sh` and `tools/smoke.sh`) | the fleet runner, a step of the `linux campaign` and `linux smoke` jobs | mods that work alone but break each other: every mod loaded in one game, each with its in-game tests | see [All mods together](#all-mods-together) (#84) |
| Windows smoke (`tools/smoke.ps1`) | the owner's PC (Polaris), by hand | same, on the Windows build | script written; launch arguments unverified; no runner planned |
| In-game tests (`tools/harness.py`, `tests/game/<mod>/`) | the `linux campaign` job, in each mod's run | events that never fire, effects that don't do what they should: test events check the mod's state and log pass or fail | working: first [run](https://github.com/senomorf/ck2-mods/actions/runs/43475355959) (#18) fired all 3 `allied_fleets` events (afl.1 20 times, afl.2 15, afl.3 5) and passed 35 checks; the [red run](https://github.com/senomorf/ck2-mods/actions/runs/43486984204/job/132097929990) on #17 failed on a deliberately broken check, 20 times |
| UI tests (`tests/game/<mod>/ui/`) | the `linux campaign` job, with every mod loaded | a decision missing from its menu, disabled or not reacting to a click, windows and tooltips (screenshots) | see [UI tests](#ui-tests) |

Why runners: the game can't run in a Claude cloud session. The agent proxy carries neither the
WebSocket nor the raw TCP connections Steam login needs (`/root/.ccr/README.md`, "Not supported
through the proxy"), and a several-GB game install doesn't belong in a session. The fleet runner
keeps a copy of the game instead.

## Workflow

`.github/workflows/smoke.yml` has two jobs:

| Job | Runs on | Switched on by |
| --- | --- | --- |
| `linux static` | `[self-hosted, linux, ck2]`, the fleet runner | always. Links `vanilla/` to `/game`, runs `tools/lint.py`, then `tools/cwtools_check.py --strict` when `cwtools` is installed; a missing tool skips its step with a warning |
| `linux smoke` | `[self-hosted, linux, ck2]`, the fleet runner | always (no variable: sessions can't set repository variables) |
| `windows smoke` | `[self-hosted, windows, ck2]` | repository variable `CK2_SMOKE_WINDOWS=true`; unset, the job is skipped rather than left queued. No Windows runner is planned |

Jobs run on pushes to `main`,
pull requests **from branches of this repository only** (`head.repo.full_name == github.repository`), except Renovate's (author `renovate[bot]` or branch `renovate/*`),
and by hand (`workflow_dispatch`). A push that changes pages alone (`docs/`, a README) starts none (#127). The job-level `if` is evaluated before a runner is assigned, so a fork's
pull request never reaches a self-hosted runner. See [Security](#security).

So a Renovate update to an action in `smoke.yml` first runs on the fleet runner after it merges, on `main`.
Watch that run, and revert the update if it fails there.

Each job smokes every mod the push or pull request changed, and every mod on a manual run. The
Linux job also smokes every mod when `tools/smoke.sh`, what it uses (`install.sh`, `package.py`, `steam-bridge.sh`) or the workflow changed,
or when git can't tell what changed, and skips the boot when no mod changed. A mod's `README.md` does
not count as a change, here or in the campaign test: the game never reads it. Each job uploads its
reports as an artifact (`smoke-linux`, `smoke-windows`) and fails on any new `error.log` line.
The Linux job also reads the multiplayer checksum: the main menu's version label, e.g.
`3.3.5.1 (SOHY)`, is the only place the game shows it, so each boot saves the label as
`version.png` and the report says whether a mod's label differs from vanilla's. One that differs
changes the checksum: label the pull request `mp-checksum`, and every multiplayer player needs the
same release. It warns rather than fails, since most gameplay mods change it.

## Windows runner contract

| Need | Detail |
| --- | --- |
| Labels | `self-hosted`, `windows`, `ck2` |
| Registration | repository runner for `senomorf/ck2-mods` only, ephemeral preferred |
| Session | an **interactive desktop session**. CK2 is a DirectX game and needs a desktop, so the runner can't be a Windows service in session 0. Start `run.cmd` from a logon task in the session that will run the game |
| Game | CK2 installed by Steam, path in env `CK2_GAME_DIR` (default `C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings II`) |
| User dir | env `CK2_USER_DIR`. `smoke.ps1` writes there: it links the mod into `mod\`, deletes and copies `logs\`. Use a user dir that isn't the owner's play profile if possible |
| Steam | [Unverified] whether CK2 starts without the Steam client running. The first run must find out |
| Exclusivity | one CK2 at a time: `smoke.ps1` refuses when `CK2game.exe` already runs. The runner should be online only while nobody uses the PC, like the homelab transcode encoder's idle gate |
| Baseline | `smoke.ps1 -Baseline` after every game update and on first setup; it is stored in `%LOCALAPPDATA%\ck2-mods\smoke\_baseline\` |
| Tools | Windows PowerShell 5.1, git. No Python needed |

To verify on the first run, then record in `docs/ck2-notes/tests.md`:

1. Does `CK2game.exe -skiplauncher` boot straight to the main menu?
2. Does `-mod=mod/<folder>.mod` load the mod? Check the in-game mod list, or a deliberate error in the mod showing in `error.log`.
3. Does `error.log` stop growing once the main menu is up? That is the "booted" signal `smoke.ps1` waits for.
4. How long does a boot take?

## Linux runner

The homelab fleet runs it (senomorf/homelab#2322); what it provides, per #10:

| Need | Detail |
| --- | --- |
| Runner | Three repository runners for `senomorf/ck2-mods` on two hosts (a second one on the faster host since 2026-12-25; senomorf/homelab#2524), ephemeral (a fresh container per job). A job goes to whichever is free, so a campaign job and a smoke job can run at once. Their names end in a random suffix: nothing here should match a runner name. One can be off, and a job that lands on it fails: re-run the job, don't change the workflow |
| Labels | `ck2` on both, plus the defaults `self-hosted`, `Linux`, `X64`; the jobs ask for `[self-hosted, linux, ck2]` |
| Game | CK2 3.3.5.1, native Linux build, read-only at `/game` (`CK2_GAME_DIR` defaults to it) |
| User dir | env `CK2_USER_DIR`, set by the runner |
| Display | Xvfb plus Mesa's software OpenGL (llvmpipe) |
| Network | public only |
| Tools | `python3` 3.12.3, Xvfb, `xwd` and netpbm, `xdotool`, the CWTools CLI 0.6.0-alpha on the .NET 10 runtime with `DOTNET_ROLL_FORWARD=Major` (no SDK; senomorf/homelab#2411). A `cwtools_check.py` run peaked at 2.28 GiB RSS in a cloud session (2026-11-13); the job is capped at 3 GiB |

What `tools/smoke.sh` relies on, measured on that runner (#10, 2026-11-13):

- **Booted** means `game.log` gains `After first history execution`. A boot took 20 to 30 s under
  llvmpipe, 70 s once with the host busy. The script keeps the game running 15 s more, then kills it.
- **Language dialog**: an empty user folder stops at "Choose language" and waits for a click.
  `settings.txt` with `gui = { language=l_english has_set_language=yes }` skips it;
  `language="l_english"` alone does not. The script writes that file when it lacks `has_set_language`.
- **No Steam client, no network** (the runner with Steam: `docs/dlc-testing.md`): the game logs `SteamAPI_Init() failed` and carries on, but only
  without a network. With one it prints "Please start Crusader Kings II through steam for your
  first time start-up" and exits 1 after about 16 s. So the game runs in its own network namespace
  (`unshare -rn`, only a downed loopback), while the job keeps its network for GitHub.
- **Xvfb runs with `-noreset`**. Without it Xvfb resets when its last client disconnects, and a
  connection made meanwhile fails. One boot right after the baseline's died at once with
  "Failed to initialize SDL! SDL_Error: No available video device"
  ([run](https://github.com/senomorf/ck2-mods/actions/runs/43421049097/job/131870832530)). A
  close-then-reopen test in a cloud session (Xvfb 21.1) failed 5 of 600 times without `-noreset`
  and 0 of 600 with it.
- **Baseline**: the runner keeps nothing between jobs, so each run boots vanilla first and compares
  each mod's `error.log` with it, ignoring the leading `[file:line]` tags.
- **Mod loaded**: `system.log` names `mod/<folder>` when the game loads the mod, and a vanilla boot
  doesn't. A mod whose name is missing fails even with no new errors.
- The script refuses (exit 2) without an executable `ck2`, Xvfb, or `unshare -rn`, or when `ck2`
  already runs. It saves `report.txt`, `new-errors.txt` and the logs per mod in `smoke-reports/`,
  plus `screen.png` (with `xwd` and netpbm) when a boot fails.

Tested in the runner image before the job existed (#10): a clean `allied_fleets` gave 0 new error
lines, a copy with an unknown effect 4. In the job, 2026-11-13: [green](https://github.com/senomorf/ck2-mods/actions/runs/43420436244/job/131868779709) on #7 (booted after
24 s, mod named, 0 new lines) and [red](https://github.com/senomorf/ck2-mods/actions/runs/43420596435/job/131869314332) on throwaway #12, whose one new line was
`Unknown effect-type: "afl_no_such_effect" at  file: events/afl_events.txt line: 16`.

## When the game runs start

Three runners on two machines serve every pull request and the live test box, so the game runs (`linux smoke`,
`linux static`, `linux campaign`) wait until a change is complete (#97):

- **Draft pull request:** GitHub's own runners lint it. The game does not run.
- **Marked ready:** the game runs start, and start again on every push after that. Push in batches.
- **One step at a time:** the runs of a workflow on one pull request share a group, and a newer one cancels
  the one before it, even when the newer only skips its jobs. So a push in the same second as "ready" can
  leave the pull request without game runs (51807107549, 51807108566, 2026-12-25): wait until the push's own
  runs are listed. Runs started by hand on a branch are a group of their own: the second cancels the first
  (51809821813), a push does not.
- **By hand:** `gh api -X POST repos/senomorf/ck2-mods/actions/workflows/campaign.yml/dispatches
  -f ref=<branch> -f 'inputs[mods]=<folder>'` (or `smoke.yml`) runs the mods named on any branch, for a
  draft that needs the game. With no `mods` it runs all of them together. `-F 'inputs[dlc]=true'` waits
  for a runner that has the DLC (`docs/dlc-testing.md`).
- **Several changes at once:** when many pull requests wait, put their commits on one branch and run
  that (owner, 2026-12-24: joint testing first). One run tests them all, each thread gets its mod's
  failures, and one merge brings them in.

The campaign job plays the game with every mod first, then clicks through the UI tests. It then plays
alone only the mods whose checks failed in that year, which tells a mod's own fault from one that
another mod brings; none when the game itself died, since that is no mod's check (to look for a
culprit, run the job by hand with `mods`). On `main` it plays every changed mod alone
too, from a save made with its previous version as well.

**When a runner stops.** It takes the reports with it, and the job's log: GitHub had neither for run
51674997576, whose machine stopped in the middle (2026-12-24). So the job uploads the year's reports
before the UI tests start (artifact `campaign-linux-year`), and prints each mod's checks as soon as the
year is over and each UI test's result as it ends, for whoever watches the job on GitHub meanwhile. The
artifact `campaign-linux`, uploaded at the end, holds everything.

CI goes before the test box, which pauses while a job runs on its host.

## All mods together

Each mod is released on its own, but they are meant to be played together (owner, 2026-11-28), so
whenever a job runs any mod it also runs all of them at once (#84), except in a run by hand that names
its mods:

- `tools/smoke.sh --together` builds the bundle's zip (`tools/package.py --bundle`), unpacks it into
  the user folder as a player does, boots the game with every mod in it, and fails on a missing mod
  or any new `error.log` line. Its version label (`smoke-linux` artifact, `all-mods/_together/version.png`) is the one that
  multiplayer players see with the bundle installed.
- `tools/campaign.sh --together` loads vanilla's save with every mod and plays the same year. All
  the mods' in-game tests run in that one game, so they also meet each other's events, wars and
  modifiers. Then each mod gets its own checks, from the shared logs and save: error lines that name
  it, its harness report, its log checks and its save checks. Reports are in the `campaign-linux`
  artifact, `all-mods/_together/`, one folder per mod (a mod played alone: `alone/<mod>/`). The harness names the mod in each test line
  (`CK2TEST:<mod> pass <check>`), so one mod's failure never shows up in another's report.
- `tools/lint.py` fails when two mods hold a file at the same path, for example an override of the
  same vanilla file: the game would load one and silently drop the other.

A mod that passes alone and fails here is a compatibility problem, or a test that assumes nothing
else happens in the game. Fix the first in the mod and the second in the test.

Two mods' tests must not share a ruler: Allied Fleets' tests once killed the ruler that Rival Corsairs'
tests were still watching (campaign run 51647984195). So a test that takes a ruler sets the character
flag `ck2test_ruler` on it, and only takes rulers without that flag. A test that changes a ruler's faith,
land or wars puts it back, and logs the ruler's name, so a failure elsewhere can be traced to it.

Free rulers are scarce: with eight mods and six joint tests in one game, several tests found no
independent ruler at war or with ships left (campaign run 51692278671). So a test clears the flag when it
is done with a ruler, takes a vassal where any ruler will do, and starts a war of its own when it needs
one and finds none.

**Joint tests** cover what two or more mods do to each other on purpose, such as a loan and a ship
charter between the same two rulers (the list is in #97). Each is a folder `tests/game/_joint/<case>/`,
laid out like a mod's tests (`events/`, `common/`, `log_checks.txt`, `save_checks.txt`), plus a `mods.txt`
that names the mod folders it needs, one per line. `tools/campaign.sh --together` installs it as a small
mod of its own when all of them are loaded, and checks and reports it like a mod; no other run has it. So
its events can call any of those mods' effects and triggers. Its files start with the case's name, and so
does its event namespace. `CK2TEST pass`, `fail` and `done` work as in "Writing testable mods" below. Lint
checks the names, since a wrong one in `mods.txt` would leave the test out of every run.

## The long game

`tools/campaign.sh --soak YEARS` plays all the mods together for many years, without their tests, so
only what happens in play runs them (#97). It looks for what a one-year run can't show: a crash years
in, a script error in an event that seldom fires, state that piles up in the save, and a game that
slows down. Then it starts the game from the save it ended with and plays one more year.

- **Start it** from the `soak` workflow (`gh api -X POST
  repos/senomorf/ck2-mods/actions/workflows/soak.yml/dispatches -f ref=main -f 'inputs[years]=20'`).
  Nothing starts it by itself: it holds a runner for most of an hour on nyx, longer on dunkirk
  [Inference: from its year times], and vanilla's same years come first on a host that has not played them yet.
- **With DLC:** the input `dlc` (`-F 'inputs[dlc]=true'`) waits for a runner that has them.
- **Another start date:** the input `from` (`-f 'inputs[from]=1337.1.1'`), or `CAMPAIGN_FROM` for the
  script. Rulers, titles and wars differ from 1066's, and the vanilla side is played and cached per date.
  1337.1.1 is the last bookmark. The first two runs from there stopped in the lobby (51771304583 without DLC,
  51780649899 with it): the lobby's panels were still sliding in, so the click on "Play" fell on the map. The steps
  now go through "Play" and "Start Game" in rounds, each with another ruler.
- **It fails** when the game stops short, when an `error.log` line names a mod, or when the last save
  does not load and play on.
- **Read by hand:** milliseconds per game day in each year next to vanilla's; how often each event,
  option, decision and scripted effect ran, where a 0 is an event 20 years of AI play never reached;
  and each mod's names in the save after one year and at the end, where a count that only grows is a
  leak.

First real run: 20 years with every mod and DLC, 2026-12-25 (51771206778): 39 minutes on nyx, no error line that
names a mod, the last save loaded and played on. A game day took 0.85 to 1.35 times vanilla's in eight of the nine
years that could be compared, and 1.66 times in 1073.

## Campaign test

`tools/campaign.sh` plays the game for a year (#13, step 2). `.github/workflows/campaign.yml` runs it
on the fleet runner for pushes to `main` and same-repo pull requests that change a mod, the script,
its steps files or `tools/install.sh`, and by hand. It picks mods the way the smoke job does.

1. Vanilla: a new 1066 game (`tools/campaign/new_game.txt`: launch options `-startgame
   -start_date=1066.9.15` open the character selection, skipping the menus), the console command
   `observe` so no character waits for input, the fastest speed, run to the first yearly autosave
   (1067.1.1). That save is kept, and the game runs on to the next one (1068.1.1). With slow menus
   the 1067.1.1 autosave can come while the steps still run (it counts) or be passed: then the
   first save after it is kept, a later run logs `vanilla's start save is dated ...`, and every run
   counts its year from that save's date. (Before this, `main`'s run 43530660714 kept 1068.1.1 and
   its report still said 1067.1.1.)
2. Each mod: the kept save is put back as the only save, and the game boots with the mod straight
   into it (`tools/campaign/continue.txt`: `-startgame -start_save=<save>`); it runs to 1068.1.1. So each
   mod plays the same year vanilla did, from a save made without it, which also checks that an
   existing save loads with the mod.
   When the push or pull request changes a mod that its base commit already has, the base's
   version of the mod plays that year first, and this version loads the save it made and plays the
   next year (to 1069.1.1). So a save holding the old version's flags, modifiers and characters
   must load with the new one (`.claude/rules/mod-script.md`). The base version's run is
   in `<mod>.base/` in the artifact; if it fails, this version loads vanilla's save instead. It adds
   about 12 minutes per such mod. Manual runs have no base, so they skip it.
3. New `error.log` lines against the vanilla run are split by whether they name the mod (its
   folder, prefix or a file name). Those fail the job; the rest are listed as warnings, because
   the game's own runtime errors differ from run to run. A mod whose name `system.log` lacks fails.
   `error.log` shows what the game finds wrong while loading files and some runtime problems, but
   not script mistakes that run without complaint: on #17 an event that divided by a zero
   variable and scoped to a never-saved event target ran 348 times and logged nothing, in
   `error.log` or any other log. Behaviour needs in-game tests (below).

In each mod's run the mod is a copy made by `tools/harness.py install`, not install.sh's link. The
copy gets trace lines (#38, step 1): `CK2TEST fired <id> root=<character id>` at the start of every
event's `immediate` block (one is added where an event has none), `CK2TEST chose <id> <option>` at
the start of every option, `CK2TEST took <decision>` in every decision's `effect`, and `CK2TEST ran
<effect>` in every scripted effect. `root=` and `from=` come from `[Root.GetID]` and
`[From.GetID]`, and are written only where that scope is a character. Each `game.log` line carries
the game date (`EVENT [1067.1.2]:CK2TEST fired afl.1 root=<id>`). The copy also gets the files
under `tests/game/<mod>/`, laid out like the mod (`events/`, `common/on_actions/`). Those are test
events: they set up a situation, fire the mod's events, and log `CK2TEST pass <check>` or `CK2TEST
fail <check>`, then `CK2TEST done` (the copy adds the mod's name, `CK2TEST:<mod> pass <check>`). A check's name is the text before the first `: `, so a failure
can add values after it (`CK2TEST fail gold moves: [Root.afltest_paid.GetValue]`). A check that a
test file names but that never reports fails the run (#38, step 2). `tests/game/<mod>/log_checks.txt`
adds checks on the counts: `count fired afl.2 == count chose afl.1 EVTOPTA_afl_1`, `count chose
afl.1 EVTOPTB_afl_1 >= 1`, or `count line <text> >= 1` for the mod's own log lines (format in
`tools/harness.py`). An event no test can reach (one that needs years of play) is listed as `untested <id> # reason`:
the report names it with the reason instead of failing on it, and says how many were excused beside
the count that fired, so keep the list short. `untested <id> without <DLC> # reason` excuses it only
in a run where that DLC is off; with the DLC on, it has to fire. The `log` effect writes to `game.log` under `-debugscripts`
(`vanilla/ChangeLog.txt`). `tools/harness.py report` turns those lines into `harness.txt`: how
often each event fired and each option was chosen, for how many characters, from what date; each
decision and scripted effect; and each check. A failed check fails the run. For a mod with tests,
so does a missing `done`, an event that never fired, an option never chosen, a scripted effect
that never ran, a check that never reported or a failed log check. Decisions are only counted, since no script can take a decision. A mod without
tests only gets its traces counted. `on_startup` starts the tests: it fires for every
character when a save loads (`.cwtools/on_actions.cwt`), so test events guard with a global flag.

`report.txt` also gives the mod's speed: the milliseconds a game day took against vanilla's, as a
ratio, with a warning annotation above 1.5 (`CAMPAIGN_SLOW_RATIO`). It never fails the run, since
both share the host with whatever else runs there: the live test box and the runner are on the
same machine, and on #27's run, with box runs going at the same time, vanilla's year took 545 s
against 134 s on #24's. The two must be measured alike:

- **Same stretch of game time.** A game-day clock (`tools/campaign/ticks`, hidden events that log
  `CK2TEST tick` every 30 game days) goes into each mod's copy, after the harness's tracing, and
  vanilla's timed run loads it as a mod of its own. `campaign.sh` notes the wall time each tick line
  reaches `game.log` (`ticks.txt` in the run's report folder) and divides the seconds from the
  first tick on or after 1 July to the last one before the year's end by the game days between
  them. Both ends are dates the game sets, half a year after the load, when the game runs at full
  speed on every host. Timing whole years didn't work: on the faster host a year at full speed
  takes 23 to 29 s, and about 45 s more go to the steps after the unpause click at lower speeds,
  so a mod that touched every character 15 times a day read 0.86 (#40).
- **Same method.** Vanilla's own year runs in the game it started and each mod's from a freshly
  loaded save; timed that way, the ratio swung from 0.86 (#31's run) to 2.79 (#34's). So after its
  new game, vanilla loads its start save the way each mod does and plays the year again, with the
  clock, and that is the figure the mods are compared with.
- **Same machine.** The `ck2` runners sit on different hosts: since 2026-11-14 a year took 32 to 43 s
  on one and 213 to 284 s on the other (#40). The workflow keys the campaign cache on a signature
  of the host's hardware (CPU count and model, memory), so vanilla's cached figure comes from the
  same machine.
- **Same job, when in doubt.** Above the threshold, if vanilla's figure came from the cache, vanilla
  plays the year again in this job, and that ratio counts. Still above it, the mod plays its year
  again too, from the same save, and the faster of its two readings counts: other work on the host
  slows a year, never speeds it up. On `main` the same mod had read 2.66 and 1.70 in two jobs and 0.70
  to 1.22 in others (#89). Only that last ratio warns. `report.txt` gives every reading; the second
  run's logs are in `<mod>.again/`.

A failure that is the machine's says so: a step that stopped because the game was gone reads "the game
ended by itself", and `campaign.sh` watches the disk and names one that came down to its last GiB, on
the result line and as an annotation. In run 51670162728 the disk had 74 MB left, the game aborted
while loading, and all six mods read as failed with no word on why.

For information, `report.txt` also gives the year's wall seconds and the game's CPU seconds for it (user and
system, all its threads, from `/proc`), and `steps.log` has a line per year with the host's load
average, available memory, the job's cgroup CPU limit and how long that limit held the job back.
They are not gated on.

After the year, `tools/ck2save.py` reads the run's last autosave (plain Clausewitz text, since the
script sets `compress_autosaves=no`) into `save-checks.txt`:

- `tests/game/<mod>/save_checks.txt`, if there is one: checks on the state the year left, one per
  line, `present NAME` / `absent NAME` (a flag, modifier, earmark or event id anywhere in the save),
  `count PATH OP N` (`count character/*/flags/afl_test_requester >= 1`) or `every PATH OP VALUE`
  (each value at PATH, as numbers when both are). A PATH part may filter blocks by a key inside
  them: `every character/*/dmn/navy/sub_unit[earmark=afl_lent_ships]/troops/ga == 20` checks that
  each lent fleet holds 20 galleys (a save keeps a fleet's ships as `troops={ ga=20.000 }` next to
  its `earmark`). A failed check fails the run. The harness does not copy this file into the mod.
- When this version loaded the base version's save: the names with the mod's prefix that save holds
  and that this version's files (and tests) no longer mention. Any fails the run, since the game
  logs nothing for them (#20: a deleted modifier that old saves held loaded and ran without a line).
  Keep what old saves hold, or label the pull request `save-breaking`.

`python3 tools/ck2save.py SAVE info|get PATH|names PREFIX|check FILE|dangling PREFIX DIR...` does
the same by hand, on a save from the artifact or the owner's game.

### Writing testable mods

A campaign run tests what its test events can reach, so a mod is laid out for that (#38). New
mods start this way (`tools/new_mod.py` copies `mods/_template/` and `tests/game/_template/`);
`allied_fleets` is the worked example.

- **Conditions in scripted triggers, steps in scripted effects.** A decision's `allow` and an
  option's effects call `<prefix>_..._trigger = yes` and `<prefix>_..._effect = yes`
  (`common/scripted_triggers/`, `common/scripted_effects/`), and the tests call the same ones. So
  the tests run the code players run, and can take each option of an event on purpose instead of
  waiting for the AI's random pick. Write them for one scope and pass other characters as event
  targets (`event_target:afl_requester`), not FROM or PREV, so a test can call them from anywhere.
- **No script can take a decision.** Test its trigger and its effect; the decision itself only
  joins them. The harness counts decisions but never fails on one.
- **Each step logs a line** that starts with the prefix and names who did what, with ids:
  `log = "afl: lent 20 galleys from [This.GetBestName] ([This.GetID]) to ..."`. Lines reach
  `game.log` only under `-debugscripts` or `-scriptlog`, so players see nothing, and a player's bug
  report can include them (`test-round`). `log_checks.txt` can count them (`count line afl: lent`).
- **Tests build their own case.** Pick characters with `random_independent_ruler` and a `limit`,
  save them as event targets, set what the case needs (gold, flags), run the step, and check the
  result. Measure before and after with `export_to_variable` into `global_` variables and print
  them in the failure (`[global_afltest_paid.GetValue]`). Check each condition of a trigger alone:
  everything else true, that one false. A war between AI rulers can end any day (Norway's against
  England did, six days into campaign run 51670162728), so a test that joins one starts again with
  another pair, or runs two (`tests/game/allied_contingents/events/alctest_events.txt`).
- **Name each check once, values after `: `.** `CK2TEST pass <name>` and `CK2TEST fail <name>:
  <values>`. A check that never reports fails the run, so a branch the test never reached shows.
- **Time.** `character_event = { id = ... days = N }` checks something later (the lent fleet five
  days after peace). The run plays one year.
- **What the run can't show:** a decision's button and tooltips, since the run has no player
  (a UI test can: "UI tests" below), and multiplayer. Those stay in
  the owner's `test-round` checklist. DLC content runs only in a run started with `dlc`, so a check
  on it needs a "not checked" branch for the others (`docs/dlc-testing.md`). The same goes for a check that
  finds no ruler to try it on: `CK2TEST pass <name>: not checked, <why>` is listed with its reason, and is no
  pass.

### Trying effects by hand

The console's `run FILE` runs a file of effects (`docs/ck2-notes/tests.md`). With the live test box (`docs/test-box.md`) a
session can load a save, fire a mod's event or run its effects, and read the result in about a
minute, instead of a campaign run:

```
tools/box-run.sh env CAMPAIGN_PROBE_SAVE=.box/start.ck2 CAMPAIGN_PROBE_EFFECTS=.box/fx.txt \
  CAMPAIGN_PROBE_MOD=allied_fleets tools/campaign.sh --steps tools/campaign/run_effects.txt
```

`tools/box-run.sh` copies the working tree's `tools/`, `mods/` and `tests/`, plus the gitignored
`.box/` folder for saves and scratch files, to the box, runs the command there and brings
`campaign-reports/` back. A save to start from: any yearly autosave in a campaign run's artifact.
`ssh ck2box box-stop` when done, since the box shares the CI runner's memory.

The effects run in no character's scope (observe mode), so start them with a scope such as
`random_independent_ruler = { ... }`, and add `log = "..."` lines to see what happened in
`campaign-reports/probe/game.log`. With a mod, the harness copy logs `CK2TEST fired <id>` for each of
its events, and its in-game tests start too (from the save's first day), unless
`CAMPAIGN_PROBE_TESTS=no`.

### UI tests

A UI test plays a character and clicks through the mod's interface as a player would, so it checks
what a year in observe mode cannot: that a decision shows in the right menu, with its tooltip, and
that a click takes it (#38, step 7). It is a steps file, `tests/game/<mod>/ui/<test>.txt`. The
harness never copies `ui/` into the mod.

**When they run (#49).** After the all-mods year, in a step of their own (`tools/campaign.sh --together
--ui all`), with every mod loaded, since that is how the mods are played: the changed mods' tests on a pull request, every mod's in a run by hand that names no
mods, and none on `main`, where the pull request has just run them. A run by hand that names mods runs their tests with each mod alone. The job's log gets
a line for each as it ends, such as `UI test request_ships: ok (95s)`, and so does
`ui/<mod>.ui-tests.txt` in the artifact. A failed step fails
the run, and so does an `error.log` line that names the mod. Screenshots are in the artifact,
`ui/<mod>.ui.<test>/`.

**What each starts from.** The game anew, from the same save: vanilla's first day, 1066.9.15, paused
in observe mode. `tools/campaign/day_one.txt` makes it from a new game once, and the campaign cache
keeps it. Every character of the 1066 start is alive then, and Harold is at war. A yearly autosave
can't promise that: it holds whatever the observe run did. The mods are harness copies without their
test events.

**An example.** `allied_fleets`' `request_ships` runs an effects file that makes King Svend II of
Denmark the ally of King Harold II of England, then types `play 122` and `hello 101515` in the console
(play Harold, open Svend's character screen), right-clicks Svend's portrait for the diplomacy menu,
clicks Ask for Ships, clicks the window's "Do it!" and waits for the harness's
`CK2TEST took afl_ask_war_loan root=101515 from=122`. A decision that is missing, disabled or broken
never logs that line, so the `until` step that waits for it fails.

**Click words, not places.** Where a menu entry or a decision's button lands depends on what else the
menu offers: the other mods, the DLC, the character's gold. (With Harold under 50 gold, Request Ships
moved to the end of its list and a fixed click hit Declare War.) So these steps look for text on the
screen, drawn in the game's own fonts by `tools/gametext.py`, and wait until it shows. A tooltip under
the pointer can cover it, so `rclick` and `clicktext` move the pointer off the windows after the
click, and `clicktext` and `movetext` also when their first look misses. Elsewhere, do it with `move
1110 481` (the frame above the minimap).

**A slow machine can lose a click.** The game takes in the pointer, the clicks and the keys once per screen
it draws, and on a busy runner it can stand still for seconds. Stopped on purpose (runs 51836548680 and
51842890943, #133), it took a click that came with the move at the pointer's old place, so a menu closed and
nothing was done; and a click on the map and an F6 in one screen left the province on top of the Military
window. So `click`, `rclick`, `clicktext`, `clickuntil` and `hold` wait until the screen has changed twice
before they click, and they and `key` again after it; `clicktext` first waits until its button lights up
under the pointer. Each wait takes 6 s at most. When one runs out, `steps.log` says so: the game was slow,
or the screen stood still (the lobby's do), or the text is no button. Until 2026-12-25 the wait compared
whole `xwd` dumps, which differ even for one picture, and so never waited; now it compares the pixels, and
the campaign stops at the start if two looks at the empty screen differ.

**Or half a command.** In run 51687711269 the console took more than 3 s to open, so the first letters
of `run ck2test_effects.txt` went to the map, where the space started the clock, and the console
answered "Unknown command". So `key grave` waits until the console shows or is gone, 20 s at most.

| Step | Does |
|---|---|
| `seetext SECONDS TEXT` | fails if TEXT is not on the screen within SECONDS (15 when SECONDS is less, here and in the next two) |
| `clicktext SECONDS TEXT` | clicks TEXT |
| `clicktext SECONDS +X+Y TEXT` | clicks X right and Y down of TEXT's middle (`+0-24` is 24 above it) |
| `clicktext SECONDS @X TEXT` | clicks level with TEXT, X from the screen's left edge: a button at the end of TEXT's row |
| `movetext SECONDS [+X+Y or @X] TEXT` | moves the pointer there, for a tooltip |
| `scrolltext SECONDS X Y TEXT` | for a list longer than its box: if TEXT is not in sight, the mouse wheel over X,Y takes the list to its top, then down until TEXT shows; past SECONDS it goes on while the list still moves |

TEXT is one line exactly as the screen shows it, upper and lower case included. Text the game breaks
over two lines, or cuts short, is not found: use the part that stays on one line. Give a whole label
rather than one short word, which may show elsewhere too: Call is found in Galley, since the game's C
and G differ by a few pixels. When TEXT shows more than once, the topmost is taken. A look that finds
nothing takes a few seconds. Fixed places (`click X Y`) are fine for the game's own frame, such as a
portrait or a tab.

The decisions list (Intrigue, F7) shows seven rows and every mod's decisions share it, so reach one
with `scrolltext 60 250 200 TEXT`, then `clicktext 5 @470 TEXT`: the button that takes a decision is
at the right end of its row.

**Writing one:**

1. Copy `tests/game/allied_fleets/ui/request_ships.txt` and its `request_ships_effects.txt`. The
   effects build the case (an alliance, gold, a war); the steps file's `effects FILE` line names the
   file, `run ck2test_effects.txt` in the console runs it, and it ends with a `log` line that the test
   waits for. Its name must end in `_effects.txt`, which keeps it from being run as a test.
2. Pick characters by id from the 1066 start (`vanilla/history/characters/`), and `play <id>`.
3. After each click, wait for what it does with `until SECONDS PATTERN` (a `game.log` line: the
   harness logs `CK2TEST took <decision> root=<id> from=<id>`, `CK2TEST fired <event>` and
   `CK2TEST chose <event> <option>`) or with `seetext`. A test whose last step is a click proves nothing.
4. If the menu needs a DLC, say so with a line such as `dlc Way of Life`, right after the wait for
   `Launching SINGLEPLAYER-game`. On a runner without it the test ends there as `not run: needs Way of
   Life, which is not active`; where `CK2_EXPECT_DLC` promises it (`docs/dlc-testing.md`), it fails.
   Names are `DLC_NAMES` in `tools/harness.py`.
5. If the clock must run for more than a few days, expect messages to the player ("You have a new Heir",
   a law passed), which pause the game. Let it run in rounds with `repeat`, as `war_loan.txt` does with
   `war_loan_clock.steps`: each round closes such a window first.
   A battle report of a ruler at war does not pause the game, but covers the middle of the screen: before
   the next clicks, pause and close it (its Ok is at 746, 499), as `found_company.txt` does.
6. Add `shot NAME` where a person would want to look.
7. Run it, in CI or on the live test box, and look at the screenshots. In CI, start the `campaign`
   workflow by hand on the branch with `ui` set to the mod's folder, then any test names: it plays no
   year, only those tests, with every mod loaded. On the box, a `CAMPAIGN_CACHE` outside
   `~/ck2-mods`, which each `box-run.sh` replaces, keeps the first day's save between runs:

```
tools/box-run.sh env CAMPAIGN_CACHE=/tmp/ck2-cache tools/campaign.sh --ui allied_fleets request_ships
tools/box-run.sh env CAMPAIGN_CACHE=/tmp/ck2-cache tools/campaign.sh --together --ui allied_fleets
```

The runner keeps nothing between jobs, so the workflow keeps `.campaign-cache/` in `actions/cache`
(`CAMPAIGN_CACHE`), keyed on the host's signature and the hash of `tools/campaign.sh` and
`tools/campaign/**`: vanilla's 1067.1.1 save, its normalised `error.log` lines and its year's
duration (milliseconds per game day, and wall and CPU seconds, from the start save), the UI tests'
first-day save, and each base version's save under the hash of that version's files. The game never changes (3.3.5.1 is final), so a run
with a warm cache skips vanilla, and skips a base version it has seen. The cache is saved even when
a mod fails, and a change to the script or its steps files starts a new one.

The steps files are xdotool clicks, keys and waits, with a screenshot at each `shot`; a `launch`
line in a steps file adds launch options. The game writes few `game.log` lines, but enough to wait
on instead of timers: `clickuntil` clicks until a line appears (the lobby's random-character button
until "set as primary local"), and `repeat` follows a short steps file until one does (Play and Start
Game until "Launching SINGLEPLAYER-game"; closing the start splash and typing `observe`
until "unset as primary local"). Unpausing has no log line, so `clickchange` clicks the date until
its pixels change between two screenshots 5 s apart, and again over the next 5 s: a click while the
loaded map was still drawing was lost on PR #27's
[run 43531833583](https://github.com/senomorf/ck2-mods/actions/runs/43531833583), and the game sat
paused until the timeout. One change was not enough: on a box run (2026-11-14) the region changed
once 11 s after launch, likely the top bar's first draw, while the game stayed paused at 1067.1.1
for 25 minutes. A running date keeps changing. Two changes were not enough either: on a later box
run they passed after one click while the date's pixels were the same in every screenshot of the
run, and the game again sat paused. So the region also takes in the speed sign, which is red while
paused and has no red while running, and the last two looks must have no red pixel. A failed
screenshot is not a change. Each look's hash and red count go to `steps.log`. The fixed waits left are margins of a few seconds. On the live test
box (2026-11-13) a new game was running at full speed 123 s after launch, against 381 s on #15's
run through the menus. The artifact
`campaign-linux` holds them with `steps.log`, the logs and `report.txt` per run. What the steps
rely on, measured on PR #15's probe runs, is in `docs/ck2-notes/tests.md`: clicks need the pointer moved
about 2 s before, and keys need the window focused. On the [green run](https://github.com/senomorf/ck2-mods/actions/runs/43468936925/job/132035403675) (#15, 2026-11-13) the menus
took 7.5 minutes, vanilla reached 1067.1.1 at 10 minutes and 1068.1.1 at 18, and `allied_fleets`
took 12.3 minutes from boot to 1068.1.1: 30 minutes for one mod, plus about 12 for each further mod.
The game used up to 2 GiB of the job's 3 GiB on the runner's 4 CPUs. `tools/campaign.sh --steps FILE` follows one steps file from a vanilla boot and
keeps everything, for working out new steps.

## Security

The repository is **public**. GitHub's documentation has recommended against self-hosted runners on
public repositories, because a fork's pull request can run its code on the runner (older wording,
quoted in [this thread](https://github.community/t/self-hosted-runner-security-with-public-repositories/17860);
current page: [adding runners](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners)). Defences, in order:

1. The workflow's job-level `if` admits only pushes, same-repository pull requests and manual runs.
2. Repository setting: Actions > General > "Require approval for all external contributors".
3. The runner account is separate from the owner's, with no access to the owner's files or credentials, and egress limited to what the job needs (GitHub).
4. Or make the repository private, which removes the fork risk. It's the owner's decision.

The workflow file can be edited by anyone who can push a branch here. That's only the owner and
agent sessions acting for them.

## Game files in cloud sessions

Script files only (no binaries), CK2 3.3.5.1, are cached in the Claude project's shared files and
unpacked into `vanilla/` by the session hook. They are enough for lint, cross-references and CWTools, not for running the game.
See the `game-files` skill.
