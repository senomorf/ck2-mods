# Testing with DLC

Status (2026-11-28): **not working yet**. The fleet runners and the live test box run CK2 with no
Steam client, so the game counts every DLC as inactive (`docs/ck2-notes.md`, rows on `has_dlc` and
on Way of Life events). Mods that need a DLC (Carousing Invitations #81, the pirate rework #82, the
manuscripts idea #75) can't have their DLC parts tested in CI. This page is the plan, what is built
so far, and what the host setup must find out.

## Approach

The owner owns every CK2 DLC on Steam. The runner gets the real Steam client, signed in to the
owner's account once, and then kept in **offline mode**. The game asks the local Steam client which
DLC the account owns, the same way it does on the owner's PC.

Not used, ever: DLC unlockers or anything else that fakes Steam's ownership answer (CreamAPI and
the like), copies of another machine's Steam login files, or credentials handled by a session or a
script. The owner types the Steam login themselves, on the box's screen.

## What the owner sees

- **Friends don't see the box.** In offline mode the Steam client doesn't connect to the Steam
  network, so it shows no presence and no "playing Crusader Kings II" [Unverified: Valve's
  description of offline mode and community reports; the host probe checks it from a friend's
  view]. The box is online only for the one-time login and for a rare refresh (below). For those,
  the owner sets their status to Invisible before signing in, and the game never runs while the
  box's Steam is online.
- **Playing on polaris while tests run.** Steam's servers don't know about a client in offline
  mode, so the owner's own game on polaris gets no "playing on another computer" warning and
  neither session is cut off [Unverified: community reports of two machines on one account, one of
  them offline; the probe checks it].
- **If the box is online by mistake** and the owner starts the game on polaris, Steam warns them.
  The rule is that the owner always wins: they choose to play, Steam ends the box's session, and
  the pipeline reports that run as *interrupted, the account is in use elsewhere*, never as a mod
  failure, and doesn't retry until a later run. Nothing in the pipeline ever answers that warning
  or takes the session back. [Unverified] How the game reacts when Steam ends its session (exits,
  or carries on with DLC off) is for the probe to find out; the DLC check below catches the second
  case.

## Guarantees the host gives

These are for the host setup (senomorf/homelab), so they don't rest on Steam's settings alone:

1. During test runs the Steam client has no route to Steam's servers. The game already runs with
   no network (`unshare -rn`, `docs/test-pipeline.md`); the Steam client needs the same, by the
   host's firewall or a network namespace. Then a run can't make the account show online, can't
   take a session from the owner, and can't trigger an update.
2. Going online is a manual step the owner starts (the login, a refresh), never a job's.
3. The Steam login stays on the host. Jobs get a read-only copy of the Steam home, so a job can't
   change or leak it, and nothing about it goes into this public repo.

## What the pipeline does

Built (this PR):

- **DLC probe.** `tools/harness.py install` adds two files to every mod copy it installs: an
  `on_startup` event (`ck2test_dlc.1`) that logs `CK2TEST dlc <name> on|off` once per load for each
  DLC vanilla's own script checks (`DLC_NAMES` in `tools/harness.py`: the expansions and the
  content packs that gate gameplay). The harness report prints `DLC active: N of 16: ...`, so every
  campaign run shows which DLC the game saw. Today that is 0 of 16.
- **DLC expectation.** With env `CK2_EXPECT_DLC` set (a comma-separated list of those names, or
  `all`), the report fails when one of them is off or the probe never reported. The campaign
  workflow passes the repository variable `CK2_EXPECT_DLC`, unset today, so DLC never fails a run
  until a runner has it. Once a runner has DLC, this is what stops a run from silently passing with
  DLC off (Steam not running, an expired offline login, the account in use elsewhere).

After the host setup (follow-up):

- `tools/campaign.sh` (and `tools/smoke.sh`) start the Steam client in offline mode before the
  game, or attach to the one the host runs, and refuse to start it online.
- DLC-gated test checks stop reporting "not checked" (e.g. `tests/game/carousing_invites`, the
  WoL.4000 letter and the WoL.4010 party), and a test asserts `has_dlc = "Way of Life"` is true.
- DLC jobs go to runners labelled for it, if only some hosts get Steam.

## Open questions for the host probe

1. Does the game's `SteamAPI_Init()` succeed against a Steam client in offline mode when the game
   is started from `/game` (it has `steam_appid.txt` = 203770), or must CK2 be installed in that
   Steam client's own library?
2. Does it still work with the game in its own network namespace (`unshare -rn`)? [Inference] The
   client and the game talk through files and shared memory under the user's home and `/dev/shm`,
   not the network, so it should; not tested.
3. Does `has_dlc` come out true for the owned DLC in offline mode? The probe above answers it.
4. How long does offline mode last? Valve says indefinitely; some users report being asked to go
   online after two weeks to three months [Unverified]. When it lapses the DLC check fails, and the
   owner does a refresh.
5. Steam on Linux refuses to run as root, and the runner containers are ephemeral and can run two
   jobs at once: where the Steam home lives and how each job gets its copy.

## Refresh

When the DLC check fails with every DLC off on a runner that had them, or the probe reports that
offline mode needs a login: the owner sets Invisible, takes the box's Steam online once (the host
issue documents how they reach its screen), lets it sign in, sets offline mode again, and closes
Steam cleanly (a killed client can lose what offline mode needs [Unverified, community reports]).

## Sources

- Steam offline mode, intended to last indefinitely: [PC Gamer](https://pcgamer.com/steam-client-should-allow-you-to-run-in-offline-mode-for-as-long-as-you-like-say-valve),
  [PCGamesN](https://pcgamesn.com/steam-offline-mode-designed-be-indefinite-valve-are-working-make-it-more-robust).
- One account on two machines, one in offline mode: [Steam forum](https://steamcommunity.com/discussions/forum/1/1744478429686109412),
  [Steam forum](https://steamcommunity.com/discussions/forum/1/601897727418212675/?l=english).
- Offline mode versus Invisible status: [How-To Geek](https://www.howtogeek.com/791866/how-to-appear-offline-on-steam/).
- The game folder's Steam files and `.dlc` names: the live test box's `/game`, 2026-11-28.
