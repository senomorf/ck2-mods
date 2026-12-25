# GitHub repo settings

Settings that live on GitHub, not in files. Claude sessions can't change them (the proxy blocks settings writes), so the owner applies them. Keep this file in step with what is set. A tick means that GitHub's API showed the setting on 2026-12-25.

## General > Pull Requests

- [x] Allow merge commits: off
- [x] Allow squash merging: off
- [x] Allow rebase merging: on (the only merge method)
- [x] Always suggest updating pull request branches: on
- [x] Allow auto-merge: on
- [x] Automatically delete head branches: on

## General > Features

- [ ] Wikis: off (docs live in `docs/`). Still on.
- [ ] Projects: off unless used. Still on.

## Rules > Rulesets > New branch ruleset

Name `main`, enforcement Active, target: Include default branch. Bypass list: Repository admin (for emergencies only).

- [x] Restrict deletions
- [x] Block force pushes
- [x] Require linear history
- [x] Require a pull request before merging, required approvals 0 (a solo owner can't approve their own PR)
- [x] Require status checks to pass: add `lint`; tick "Require branches to be up to date before merging"

## Advanced Security

- [ ] Dependabot alerts: on (alerts only; version updates come from Renovate, configured in `renovate.json`)
- [x] Secret scanning and push protection: on (free for public repos)

## Renovate

The Renovate app is installed. `renovate.json` updates GitHub Actions, the `.cwtools` submodule, and the DepotDownloader and CWTools CLI versions pinned in `tools/cloud_setup.sh`. Its onboarding pull request (#2) is done.

## Labels

Made by Claude; sessions can add more. Besides GitHub's own set:

| Label | For |
| --- | --- |
| `needs-in-game-test` | changed play that a person has not tried |
| `save-breaking` | may break saves made with the version before |
| `mp-checksum` | changes the main menu's version label: every player needs the update |
| `blocked-on-user` | a question only the owner can answer ([the list](https://github.com/senomorf/ck2-mods/issues?q=is%3Aissue+is%3Aopen+label%3Ablocked-on-user)) |
| `test-report` | results of a test in the game |
| `priority:high`, `priority:medium`, `priority:low` | the owner's order |
| `project:homelab` | an issue for or from the homelab project |
| `tooling`, `game-files` | tools, CI, hooks and skills; the game's files and their cache |
