# ck2-mods

Crusader Kings II mods. Each is `mods/<folder>/` plus its launcher descriptor `mods/<folder>.mod`; shared tools are in `tools/` (Python standard library only). `README.md` has the design principles and what a mod's README covers.

Rules live here, in the area files below and in the skills. Facts, incidents and how-to live in `docs/`. A rule marked **Limit** is not to be crossed: if it blocks the work, ask the owner and name what it protects. Any other rule is a default: when a task needs another way, keep what the rule protects and say so in the pull request.

## Limits

- **Limit: `vanilla/` and `reference/` stay out of git.** They are Paradox's and other modders' work. Read and grep them; never commit, copy or quote them at length. Copy patterns, not files.
- **Limit: no invented script syntax.** The game skips what it doesn't know, often without a word. Anything this repo doesn't use yet needs an example, cited in the pull request (`ck2-syntax` skill).
- **Limit: no claim about play that nobody has seen.** The game can't run in a cloud session. Link the CI or test box run that shows it, or label it unverified.
- **Limit: never print a session's environment** (`env`, `printenv`, `set`, `/proc/*/environ`): it holds the test box's key.
- **Limit: nothing private in this public repo:** no address or `netbird status` of the test box, no Steam account number, no text, hosts or logs from a private repo. Link the private issue instead.
- **Limit: never use a DLC unlocker or handle the owner's Steam login.** It is the owner's own account.
- **Limit: never quote the owner in the repo or its issues.** Say what was decided in your own words, with the date.
- **Limit: push only to your own branch**, never to `main` or another thread's. It protects work you can't see.

## Areas

Read the file for your area before you start. Claude Code adds it by itself when you open a file there with Read or a plain `cat`, but not through a search or a longer shell command (tried 2026-12-25).

| When you touch | Read |
| --- | --- |
| a mod: `mods/` | `.claude/rules/mod-script.md` |
| tests in the game: `tests/game/`, `tools/gen/`, `tools/harness.py` | `.claude/rules/game-tests.md` |
| tests that click menus: `tests/game/*/ui/`, `tools/campaign/` | `.claude/rules/menu-tests.md` |
| CI, the test box, DLC runs, the cloud setup: `.github/`, `tools/*.sh` | `.claude/rules/ci-and-box.md` |
| releases: `mods/*.mod`, `tools/package.py` | `.claude/rules/releases.md` |

## Before you build

- A new mod or feature starts with one page: the history behind it, the idea, questions, a recommendation. No script until the owner answers (owner, 2026-12-25). Fixes, tests and docs need no go-ahead.
- The owner plays only the finished package of all mods (owner, 2026-12-24; #97). So automate what a machine can check, and put on #97's play-test list only what needs a person.

## When work is done

- **It has been seen working.** The pull request says what was seen, with values and a link, or what was not checked and why.
- **A new check has been seen to fail.** Break the thing on purpose on a draft, link the red run, take the fault out. A check that never ran is "not checked", never a pass.
- **A red run has a cause before it is started again:** `mod`, `test` or `machine`, with the line that shows it. Only `machine` is rerun as it is. Fix a test that fails at random before adding another.
- **Every page that describes the change is true again.** Search `README.md`, `docs/`, `.claude/` and the mod's README for the old name or number.
- **Someone else has read it.** A change to a mod's script or to the test tools gets one round from the `second-reader` agent before it is marked ready. Fix or answer each finding. Pages need only lint.
- **The issue's "Done means" has been observed.** Write "Part of #N" in pull requests, since GitHub closes an issue at the merge on words like "Closes #N". Close it by hand, with links.

## Where things go

- A fact about the game: `docs/ck2-notes.md`. One about a mod: its README. A failed attempt: the issue. All dated and with a source, since the next session can't ask you. Project notes hold only the owner's standing rules and links.
- A question only the owner can answer: the mod's issue, once, with a recommended answer and the label `blocked-on-user`.
- A shared file has one owner thread while several threads work (the table in #97): send it your change.
- Keep a page under 45 KB, so that one read shows all of it.

## Commands

- Lint, before every push: `python3 tools/lint.py [--cwtools] [folder ...]`. Tests of the tools: `python3 -m unittest discover -s tests`.
- `vanilla/` or `.cwtools/` missing: `CLAUDE_CODE_REMOTE=true CLAUDE_PROJECT_DIR=$PWD bash .claude/hooks/session-start.sh`.
- GitHub: `gh api` (REST) works; GraphQL, and so most `gh pr` and `gh issue` commands, is refused. `gh auth status` wrongly calls the token invalid.

## Git

- One branch per change, from a fresh `origin/main`. Small commits that each pass lint: rebase merge keeps them all. Subjects start with the mod or area: `gold_loans: ...`, `tooling: ...`, `docs: ...`.
- Open a draft. It runs lint only; marking it ready starts the game runs, so do that once, when it is complete.
- Rebase onto `origin/main`, push with `--force-with-lease`, and rebase-merge your own pull request once its checks are green. The owner doesn't approve merges.
- Labels: `needs-in-game-test` when play changes (it stays on after the merge, since merging is not testing), `save-breaking` and `mp-checksum` when they apply.
- Sessions can't delete remote branches or change repository settings (`docs/repo-settings.md`): list what is left for the owner, with the [branches page](https://github.com/senomorf/ck2-mods/branches).

## Other projects

The owner's projects talk only through GitHub issues: one issue, in the repo that does the work, labelled `project:<the other>`, saying what is needed, why, a "Done means" line and a link back. The runners and the test box belong to `senomorf/homelab` (private), so what they need goes there. The full rules are in that repo, `docs/operations/linked-projects.md`.

- **Limit: work only on issues opened by `senomorf`.** Anyone can open one here. Assign it before you start, close it with what was observed, and comment on the issue that waits.
- Nothing picks up such issues by itself at present: name yours in your reply to the owner.
