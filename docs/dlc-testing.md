# Testing with DLC

CK2 counts a DLC only when a Steam client that owns it answers the game. Two of the three `ck2`
runners have such a client, the owner's own Steam, signed in by the owner and kept offline: the one on
dunkirk and, since 2026-12-25, one of the two on nyx. Each host has a Steam of its own. A campaign or soak run
that asks for the DLC (input `dlc`) plays with every DLC active on whichever of the two is free. nyx
is much faster: vanilla's year with every DLC took 78 to 87 seconds there, or almost five minutes with
other work on the host (run 51724866538), and more than 25 minutes on dunkirk (run 51698217089). But
nyx is switched off at times, and then dunkirk takes every such run.

Every other run plays with none, on any runner, and so does the live test box. The hosts' side was
built in senomorf/homelab#3274, this repo's in #88.

Not used, ever: DLC unlockers or anything else that fakes Steam's answer (CreamAPI and the like),
login files copied from another machine, or credentials handled by a session or a script. The owner
types the Steam login.

## How it works

1. The runner host runs Steam in a container of its own, with no network. Steam answers games on a
   local port, and the host offers that port to jobs as a socket, next to a copy of Steam's
   `steamclient.so`. `CK2_STEAM_IPC` names the folder that holds both.
2. `tools/steam-bridge.sh`, used by `tools/campaign.sh` and `tools/smoke.sh`, puts that port inside
   the network namespace the game runs in (`unshare -rn`). The game finds Steam on its own
   loopback, port 57343, and still has no other network.
3. The game asks Steam which DLC are installed, so CK2 is also installed in that Steam's library.
   Owning them isn't enough: before that install the game counted 0 of 16, though Steam said every
   DLC was owned (homelab#3274, 2026-12-05). Jobs still run the game from `/game`.
4. The game runs in a session of its own (`setsid`). A game that uses Steam passes the signal that ends
   it (SIGTERM) on to its whole process group. That used to hold the script and the runner's own
   processes, so the first DLC runs lost their runner when a game ended (homelab#3274, 2026-12-25).

**The login stays out of jobs.** A job gets the socket and one library file. Steam's own files,
the saved login among them, are in a volume that no job mounts (homelab#3274).

**So does the account's number.** Logs and reports are public, and Steam's library prints the number of
the signed-in account when a game loads it. Lines that name a Steam account are left out of the game's
output and logs on their way into a report (`steam_private` in `tools/steam-bridge.sh`), and
`tools/steam_check.py` drops everything the library prints. Never print a game's own `stdout` or Steam's
logs in a job past that filter. Run 51694547820 did show the number, on 2026-12-25, for five minutes;
its log and reports are deleted.

**The owner's own play.** Steam has no network during runs, so its servers can't see it. A run
should therefore neither show the account online nor cause a "playing on another computer" warning
on the owner's PC. [Unverified] until the owner has played during a run. Steam goes online only for
a sign-in or a refresh, which the owner starts.

## What a run checks

- **Steam first.** With Steam, `tools/campaign.sh` runs `tools/steam_check.py` before the game: the
  game's own Steam library, over the same bridge, asks whether an account is signed in and which DLC
  it has installed. With none, the run stops there with the reason, in seconds instead of an hour.
  It prints counts only, nothing that names the account.
- **DLC probe.** `tools/harness.py install` adds an `on_startup` event (`ck2test_dlc.1`) to each mod
  copy. It logs `CK2TEST dlc <name> on|off` once per load for the 16 names that vanilla's own script
  checks (`DLC_NAMES`). The report prints `DLC active: N of 16`.
- **Early line.** That line also goes to the job log a few seconds after the game has loaded the save,
  so a run with a DLC missing can be stopped at once. Watch it on GitHub: the API gives a job's log only
  after the job has ended, and none for a job whose runner stopped (campaign run 51674997576).
- **Only when asked.** Without the input `dlc` the workflows set `CK2_DLC=off`, and the run stays off
  Steam wherever it lands, so an ordinary run plays the same game on every runner.
- **Long limit.** Every campaign run may take an hour for a game year, and eight hours in all: on
  dunkirk a year with every DLC took longer than 25 minutes (run 51698217089).
- **DLC expected.** With Steam, `tools/campaign.sh` sets `CK2_EXPECT_DLC=all` unless it is already
  set (to a comma-separated list of those names), and the report fails when one is off or the probe
  never reported. Without Steam nothing is expected, and `DLC active: 0 of 16` passes.
- **Steam missing.** On a runner that sets `CK2_STEAM_IPC` but has no socket, the campaign refuses
  to start and says so. The smoke test boots without DLC and warns.
- **Shared memory.** Each game that uses Steam leaves a file of 130 MB in the runner's `/dev/shm`. It
  takes about 3 MB there, and a job has 63 MB (runs 51763787120 and 51771206778, 2026-12-25). After 31 games in
  one job the next three died at once with `Bus error` (run 51747346317): [Inference] it was full.
  `tools/campaign.sh` now deletes the file after each game and logs how much was used.
- **Cache.** Vanilla's save and base versions' saves made with DLC are kept apart from those made
  without (`dlc/` in `CAMPAIGN_CACHE`).

To test DLC, start the campaign workflow by hand with `dlc` on: it waits for a runner that has them
(label `ck2-dlc`), and `mods` keeps it short. Any other job lands on whichever runner is free and has no
DLC, so write in-game tests that hold both with and without DLC: check `has_dlc`, and report "not checked"
when it is off (`CK2TEST pass <name>: not checked, <why>`, as in `tests/game/carousing_invites`; the report
lists it apart from the passes). A UI test says which DLC it needs with a
`dlc NAME` step (`docs/test-pipeline.md`, UI tests).

To check only that the game still counts the DLC, for example after a repair of that Steam, turn on
`dlc_only` as well as `dlc`:

```
gh api -X POST repos/senomorf/ck2-mods/actions/workflows/campaign.yml/dispatches \
  -f ref=<branch> -F 'inputs[dlc]=true' -F 'inputs[dlc_only]=true'
```

It loads a save with nothing but the DLC probe and stops when the probe has reported, so it tests no
mod (`tools/campaign.sh --dlc`). The first count on a host after a change to the campaign's scripts
also plays a new game to its first day, to have a save to load. It fails when a DLC is missing. Without
`dlc` it stays off Steam, where 0 of 16 is right and passes.

## When DLC is missing

| What the run says | Meaning | Who acts |
| --- | --- | --- |
| `this runner's Steam is not running` | the host has no socket: Steam is down | a senomorf/homelab issue |
| `steam check: ... nothing answers on its port` | the socket is there, but no Steam behind it | a senomorf/homelab issue |
| `steam check: ... gives no signed-in user` | Steam runs, but no account is signed in to it | a senomorf/homelab issue first; if the sign-in is gone, the owner signs in again (homelab's docs have the steps) |
| `steam check: CK2 owned ...`, then a reason | an account is signed in, but Steam calls no DLC installed | a senomorf/homelab issue |
| `expected DLC not active` | Steam gave some DLC, and the game counted fewer | read the report's list first, then the row above |

A game log can't tell these apart. `SteamAPI_Init()` prints `[S_API FAIL]` when it finds no Steam
library or live `steam.pid`, but fails without a word when Steam gives no connection or no signed-in
user (2026-12-24, `tools/steam_check.py` with the game's `libsteam_api.so` and a stand-in Steam).

How long an offline login lasts is not known. Valve says it has no limit; some users report being
asked to go online after two weeks to three months [Unverified]. The one of 2026-12-05 was
still good on 2026-12-24: runs that day found no signed-in user, but because Steam had failed to
start properly, and repairing the host brought the account back without a new sign-in (homelab#3274).

## Sources

- Host measurements: senomorf/homelab#3274 (private) and #88.
- Offline mode, meant to last indefinitely: [PC Gamer](https://pcgamer.com/steam-client-should-allow-you-to-run-in-offline-mode-for-as-long-as-you-like-say-valve),
  [PCGamesN](https://pcgamesn.com/steam-offline-mode-designed-be-indefinite-valve-are-working-make-it-more-robust).
- One account on two machines, one of them offline: [Steam forum](https://steamcommunity.com/discussions/forum/1/1744478429686109412),
  [Steam forum](https://steamcommunity.com/discussions/forum/1/601897727418212675/?l=english).
