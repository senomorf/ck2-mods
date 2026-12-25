# ck2-mods

Crusader Kings II mods, built with Claude Code in cloud sessions and tested on a real install.

## Design principles

Historical immersion is the main reason these mods exist (owner, 2026-11-14). Every mod is designed in this order:

1. **History.** How did the thing work in reality: who did it, what it needed, what it cost, what it depended on? Cite sources, and label anything unverified.
2. **The game.** What CK2 already models, what its script can and cannot do (checked in `vanilla/`, `.cwtools/` and, where it matters, on the live test box), and which existing rules and restrictions the mod can build on.
3. **Play.** Keep it balanced and interesting, in single player and multiplayer: both sides of a deal pay something, no free power, few clicks, clear numbers on screen.

Where realism and play pull apart, the mod's README says which way it went and why. A design starts in the mod's README (or its tracking issue) before any script.

### Documenting a mod

Each mod's README, and the issue that proposes it, is the record later work and the mod's public description are built from (owner, 2026-11-28). It is written in our own words: requests are paraphrased and thought through, never pasted in. It covers:

- **What it does:** what the mod adds, fixes or improves.
- **Why:** the problem it solves and the history behind it.
- **How it works:** a few plain sentences that a player who doesn't know CK2's internals can follow.
- **Balance:** the choices made and the reasons for them.
- **Caveats:** limits, known gaps, DLC needed, and the effect on saves and multiplayer.
- **What must hold:** a table of at most ten promises, taken from the design and the owner's decisions, for each the check that goes red when it breaks, and what that check would not notice. "Nothing yet" is an honest entry: such a row waits for a check or for a person who plays (#97).

## Layout

| Path | What |
| --- | --- |
| `mods/<folder>/`, `mods/<folder>.mod` | One mod and its launcher descriptor |
| `mods/_template/` | Copied by `tools/new_mod.py` |
| `tools/` | Scaffold, lint, package, install, error-log filter (Python stdlib) |
| `tests/` | Tests for the tools |
| `tests/game/` | Tests that run inside the game, one folder per mod |
| `docs/ck2-notes.md` | What we know about CK2, by subject, with sources |
| `docs/test-pipeline.md` | How a change is tested; also `docs/dlc-testing.md` and `docs/test-box.md` |
| `CLAUDE.md`, `.claude/` | Rules for agents, by area; settings, session-start hook, skills, the second reader |
| `vanilla/` | Game files for reference; gitignored, never committed |

## Start a mod

```
python3 tools/new_mod.py my_mod --prefix mm --name "My Mod"
python3 tools/lint.py my_mod
```

## Test on your PC

1. Clone this repo.
2. Link the mod into the game's mod folder:
   - Windows: `powershell -ExecutionPolicy Bypass -File tools\install.ps1 my_mod`
   - Linux/macOS: `tools/install.sh my_mod` (pass the CK2 user folder as a second argument if the default is wrong)
3. Enable it in the launcher. After a `git pull`, restart the game; re-run the install only if the `.mod` file changed.
4. Report results with the **Test report** issue form, including lines from `python3 tools/errorlog.py <path to logs/error.log> my_mod`.

Default user folders are assumptions to check on first install: `Documents/Paradox Interactive/Crusader Kings II` (Windows, macOS) and `~/.paradoxinteractive/Crusader Kings II` (Linux).

## Claude cloud sessions

Use the `ck2-mod-dev` environment. Its setup script is one line that calls the repo's own script, so changes to setup go through PRs here:

```bash
[ -f ck2-mods/tools/cloud_setup.sh ] && bash ck2-mods/tools/cloud_setup.sh; exit 0
```

`tools/cloud_setup.sh` installs DepotDownloader, .NET 10, the CWTools CLI, the linters CI uses and an ssh client for the test box. New containers run the version on `main`. The session-start hook in `.claude/hooks/` then provides:

| Path | Source | In git? |
| --- | --- | --- |
| `.cwtools/` | [cwtools-ck2-config](https://github.com/cwtools/cwtools-ck2-config) rule files (also used by the VS Code extension) | Submodule |
| `reference/emf/` | [EMF](https://github.com/EMFTeam/EMF) source, for working examples | No |
| `vanilla/` | Your game files, from the project cache (below) | No |

On your PC, run `git submodule update --init` after cloning so CWTools in VS Code picks up `.cwtools/`.

## Game files

Agents read the game's own script files to copy real syntax. They come from the owner's copy of the game (3.3.5.1, the last version) and are kept in the Claude project's shared files, never in git. Every cloud session unpacks them into `vanilla/` by itself.

If the shared copy is lost: zip the folders `common`, `decisions`, `events`, `history`, `interface` and `localisation`, and the text files in `map`, from your install (Steam > Crusader Kings II > Manage > Browse local files), and send the zip to Claude. It goes to `/mnt/project-files/ck2-vanilla/ck2-game-files.zip`.

`tools/steam_fetch_vanilla.py` can also download them with a Steam QR login, but not from a cloud session: its network carries none of the connections that Steam's login needs (checked 2026-11-12). The steps for another machine are in `.claude/skills/game-files/SKILL.md`.

## Multiplayer

Every player needs the same version of the mod, since mods change the game checksum. Install from the same GitHub release (tags `<mod>-v<version>`, or `bundle-v<version>` for all the mods in one zip, built by CI) and compare the version label at the bottom left of the main menu, such as `3.3.5.1 (SOHY)`, before hosting.

## Contributing

Rebase workflow with protected `main`; see the Git section of `CLAUDE.md` and `docs/repo-settings.md`.
