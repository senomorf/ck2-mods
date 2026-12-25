# CK2 notes: tests

Starting, driving and measuring the game from outside, saves and DLC. What belongs here and how to add a line: [the index](../ck2-notes.md).

## Starting the game

| Fact | Source | Confirmed |
| --- | --- | --- |
| Launch options `-startgame -start_date=1066.9.15` open the new-game character selection at that date without the main menu; `-startgame` alone stays on the main menu | live test box probes (senomorf/homelab#2440's box, CK2 3.3.5.1 Linux) | checked 2026-11-13 |
| `-startgame -start_save=<file>` (a file in `save games/`) loads that save straight into the game, paused, without the menus: `game.log` logged `Launching SINGLEPLAYER-game` with `Start-date: 1067.1.1`, `Country: No Character` 34 s after launch and the map showed 5 s later, still in observe mode | live test box probes (senomorf/homelab#2440's box, CK2 3.3.5.1 Linux) | checked 2026-11-13 |
| Single Player > Continue loads the newest save, here a vanilla autosave made in observe mode: it opens paused on its date, still in observe mode, also with a mod enabled that the save was made without | the campaign test's [green run](https://github.com/senomorf/ck2-mods/actions/runs/43468936925/job/132035403675), `allied_fleets` screenshots | checked 2026-11-13 |
| An empty user folder stops at a "Choose language" dialog; `settings.txt` `gui = { language=l_english has_set_language=yes }` skips it, `language="l_english"` alone does not | `tools/smoke.sh` header; measured on the fleet runner | reported in #10, 2026-11-13 |
| `settings.txt` `has_disabled_welcome_screen=yes` skips the main menu's welcome dialog; `hints=no` does not stop the "Welcome to Crusader Kings II!" splash at the start of a new game (`common/hints.txt` `splash_screen`) | PR #15 probe runs | checked 2026-11-13 |
| The Linux build without a Steam client logs `SteamAPI_Init() failed` and carries on only with no network; with one it asks to be started through Steam and exits 1 | `tools/smoke.sh` header; measured on the fleet runner | reported in #10, 2026-11-13 |
| Without Steam there is no multiplayer, not even on a local network: two copies that started with no network, and got one between them afterwards, both ran on and opened the multiplayer window, but its "Host Game" and "Join Game" stayed grey and "Refresh LAN" found nothing. So two-player checks need two people with Steam | [fourth probe](https://github.com/senomorf/ck2-mods/actions/runs/51835129193), screenshots `mp/late` in its reports | checked 2026-12-25 |
| Linux 3.3.5.1 logs `After first history execution` to `game.log` once a boot reaches the main menu | `tools/smoke.sh` header; measured on the fleet runner | reported in #10; seen in the [smoke job](https://github.com/senomorf/ck2-mods/actions/runs/43420436244/job/131868779709) 2026-11-13 |
| `system.log` names `mod/<folder>` when the game loads that mod | `tools/smoke.sh` header; measured on the fleet runner | reported in #10; seen in the [smoke job](https://github.com/senomorf/ck2-mods/actions/runs/43420436244/job/131868779709) 2026-11-13 |
| `game.log` lines to wait on while starting a game: `Human <name> set as primary local` when the lobby takes a character (the random-character button), `[[ Launching SINGLEPLAYER-game ]]` after Game Rules' Start Game or a `-start_save` load, and `unset as primary local` when the console's `observe` takes effect. The map and the lobby animate, so whole-screen screenshots never settle to two equal ones | live test box probes (senomorf/homelab#2440's box, CK2 3.3.5.1 Linux) | checked 2026-11-13 |

## Clicks, keys and the clock

| Fact | Source | Confirmed |
| --- | --- | --- |
| Under Xvfb with no window manager, xdotool clicks land only when the pointer moved to the spot about 2 s before the click; otherwise they hit the screen centre | PR #15 probe runs on the fleet runner, CK2 3.3.5.1 Linux | checked 2026-11-13 |
| Under Xvfb with no window manager, key presses reach the game only after `xdotool windowfocus` on its window (named `ck2`) | PR #15 probe runs 4 and 11 (ignored), [probe run 12](https://github.com/senomorf/ck2-mods/actions/runs/43464003497/job/132018129442) (console opened) | checked 2026-11-13 |
| A new game starts paused; clicking the date in the top bar unpauses. The console command `observe` drops the player's character (portrait "?") and the game runs with no input | [probe run 12](https://github.com/senomorf/ck2-mods/actions/runs/43464003497/job/132018129442) | checked 2026-11-13 |
| The top bar's speed sign, right of the date (about 1207-1214, 47-53 at 1280x720), is a red `\|\|` while the game is paused (46 pixels with red above 150 and green and blue below 100) and beige bars with no such pixel while it runs. Just after a `-start_save` load, the date's pixels change while the top bar finishes drawing, with the game still paused | live test box campaign runs 4 and 5 (`steps.log` looks, screenshots), CK2 3.3.5.1 Linux | checked 2026-11-14 |
| After console `save_without_ironman`, the game menu sometimes opens and pauses the game (after the third of four saves in one run); closing it and clicking the date resumes | box probe 6, screenshot | checked 2026-11-14 |

## Console

| Fact | Source | Confirmed |
| --- | --- | --- |
| Console `run FILE` runs the effects in FILE, read relative to the user folder (`CK2_USER_DIR`; Documents/Paradox Interactive/Crusader Kings II on Windows), subfolders allowed; the console answers `FILE executed`. An absolute path does nothing, with no message. It works in observe mode with no player character, and its `log` lines reach `game.log` (`EVENT [1067.1.1]:...`) | live test box probes F and G, `-debugscripts` | checked 2026-11-13 |
| Console `helplog` writes every console command with its arguments and help to `game.log` (`== HELP LOG ==`); `run_commands_from_file` (`rcff`) runs a .txt file of console commands, one per line | live test box probe F | checked 2026-11-13 |
| Console `save_without_ironman NAME` writes `save games/NAME.ck2`; `game_speed 5` sets the fastest speed and `game_paused false` unpauses (the console answers `Set gamespeed to 5`, `Toggled paused state to false`). In probe F the game menu opened after these, and the game ran on behind it | live test box probe F | checked 2026-11-13 |
| Console `play <id>` makes that character the player's, also from observe mode (`game.log`: "unset as primary local", then "set as primary local"); `hello <id>` opens a character's screen (or a title's, given a title name); `helplog` also lists `decision [decision id] [<Character ID>]`, "Executes a decision" (not tried) | live test box, `helplog` and probe runs for #38 step 7, CK2 3.3.5.1 Linux | checked 2026-11-14 |

## Saves and the checksum

| Fact | Source | Confirmed |
| --- | --- | --- |
| The yearly autosave (`autosave="YEARLY"`, the default) writes `save games/autosave.ck2`. After the second one, `oldautosave.ck2` (21 MB) carried the first one's write time and `autosave.ck2` was 24 MB, so the previous autosave is kept under that name (inferred from write times, contents not read) | [probe run 12](https://github.com/senomorf/ck2-mods/actions/runs/43464003497/job/132018129442) | checked 2026-11-13 |
| The multiplayer checksum code shows only on the main menu's bottom-left label, `3.3.5.1 (SOHY)` for vanilla 3.3.5.1 Linux; with `allied_fleets` it read `QNGH`, and `TENS` with its test copy. No log has it (`-fullchecksum` added nothing), and the `checksum=` line at a save's end changes with the game's state (the same data gave different values for different saves), so it is not that code | live test box, smoke boots and save probes | checked 2026-11-14 |
| The cached game files in `vanilla/` (uploaded from the owner's Steam copy, labelled 3.3.3) are CK2 3.3.5.1: all 5,558 script files under `common`, `decisions`, `events`, `history`, `interface`, `localisation` and `map/*.txt\|csv\|map` are byte-identical to the 3.3.5.1 Linux game's, and 3.3.5.1's own `ChangeLog.txt` stops at 3.3.3. Rows on these pages that say 3.3.3 mean these files | sha256 of each file, `vanilla/` against the live test box's `/game` | checked 2026-11-14 |
| `error.log` is Windows-1252. `grep` in a UTF-8 shell drops the lines with a letter outside ASCII, so a comparison reports them as new: use `LC_ALL=C grep` | box run of 2026-11-19 | checked 2026-11-19 |

## DLC

| Fact | Source | Confirmed |
| --- | --- | --- |
| The game counts a DLC as active only when Steam answers that it is installed, not merely owned: with an offline Steam that owned every DLC but had no CK2 installed, `has_dlc` was false for all 16 names vanilla checks; with CK2 installed in that Steam's library it was true for all 16, for a game started from another folder (`docs/dlc-testing.md`) | measured on the runner's host, reported in #88 | checked 2026-12-05, CK2 3.3.5.1 Linux |
| On the live test box, `has_dlc` is false for "Zeus", "Conclave", "Way of Life", "Jade Dragon" and "Holy Fury", although `/game/dlc` holds their `.dlc` files (dlc050 Way of Life, dlc062 Conclave, dlc073 Jade Dragon, dlc074 Holy Fury). Vanilla content behind `has_dlc` can't be seen running there. [Inference] The DLCs need the Steam client, which the box runs without | box probe, issue #74 | checked 2026-11-27 |
| On the fleet runner (no DLC active), vanilla's Way of Life events do not run when a script fires them: `letter_event = { id = WoL.4000 days = 7 }` left the guest's `carousing_invite` flag set three weeks later, and `character_event = { id = WoL.4010 days = 120 }` left the host's `inviting_guests_to_party_timer` flag (which WoL.4010 clears) set at day 125, while the mod's own events fired on the same days. [Inference] Event files of an inactive DLC are not loaded, or their events are blocked, so DLC events can't be tested there | carousing_invites campaign test, [run](https://github.com/senomorf/ck2-mods/actions/runs/46164578497/job/141039177585), CK2 3.3.5.1 Linux | checked 2026-11-28 |
| A game connected to a signed-in Steam that gets SIGTERM sends SIGTERM to every process in its process group; without Steam it does not (9 games). Not known: whether the game or Steam's `steamclient.so` does it. So start it with `setsid` (`tools/steam-bridge.sh`) | signals recorded on the runner's host, senomorf/homelab#3274 | checked 2026-12-25, CK2 3.3.5.1 Linux |
| Every `.dlc` file in the 3.3.5.1 Linux game's `dlc/` (73 files, dlc001 to dlc078, expansions included) says `affects_checksum = no` | `grep affects_checksum /game/dlc/*.dlc` on the live test box | checked 2026-11-28 |
| Playing a merchant republic without The Republic ends the game at once ("You have become the ruler of a Republic and are therefore no longer allowed to continue playing"): console `play 7800` (the doge of Venice) on the box, which has no DLC | box UI run, 2026-11-18 | checked 2026-11-18, CK2 3.3.5.1 |

## Speed

| Fact | Source | Confirmed |
| --- | --- | --- |
| On the fleet runner (llvmpipe), observe mode at the fastest speed took 686 s from the 1067 autosave to the 1068 one with map decorations on, and 475 s with water, trees, rivers, sky, post-effects and city sprawl off in `settings.txt` `mapRenderingOptions` (different runs, so the speed-up is not isolated) | [probe run 12](https://github.com/senomorf/ck2-mods/actions/runs/43464003497/job/132018129442) (write times), the campaign test's [green run](https://github.com/senomorf/ck2-mods/actions/runs/43468936925/job/132035403675) (`steps.log`) | measured 2026-11-13 |
| Twenty years (1067 to 1087) in observe mode on the live test box took 6,723 s with vanilla and 6,528 s with Allied Fleets v0.2.1, without a crash. The one new `error.log` line, `Building 'ct_wall_2' constructed in 'b_birjand' while the building it upgrades from is missing`, names no mod; [Inference] it is the game's own | box run of 2026-11-19 | checked 2026-11-19, CK2 3.3.5.1 Linux, no DLC |

## CWTools

| Fact | Source | Confirmed |
| --- | --- | --- |
| CWTools CLI 0.6.0-alpha with the 2019 rules reports ~28,000 errors on vanilla 3.3.3, so its findings are hints, not facts | `cwtools ... --scope all validate errors` on `vanilla/` | checked 2026-11-12 |
