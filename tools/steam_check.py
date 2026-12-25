#!/usr/bin/env python3
"""Ask the Steam a game would reach which DLC it gives, before spending an hour on a run without them.

Usage: steam_check.py GAME_DIR     run by tools/campaign.sh through tools/steam-bridge.sh, in the
                                   game's own network namespace, with GAME_DIR as the working
                                   folder (Steam reads the app id from its steam_appid.txt)

Uses the game's own libsteam_api.so, the way the game does, and only reads: does the account own
CK2, is CK2 installed in that Steam's library, and which of the DLC in GAME_DIR/dlc does Steam call
owned and installed. The game counts a DLC only when it is installed (docs/dlc-testing.md). Nothing
that names the account is read or printed, and what Steam's library prints by itself, the account's
number among it, goes nowhere (own_output).

Exits 0 when Steam gives at least one DLC, 1 when it gives none, with the likely reason. Whether the
game then counts each one is the harness's DLC probe's to say.
"""
from __future__ import annotations

import ctypes
import os
import re
import sys
import time
from pathlib import Path

CK2 = 203770
WAIT = 10  # seconds Steam gets to answer that the account owns CK2


def dlc_ids(game: Path) -> list[int]:
    """The Steam ids named by GAME_DIR/dlc/*.dlc (some DLC share one)."""
    ids = set()
    for f in game.glob("dlc/*.dlc"):
        m = re.search(r'^\s*steam_id\s*=\s*"?(\d+)', f.read_text(encoding="latin-1"), re.M)
        if m:
            ids.add(int(m[1]))
    return sorted(ids)


def steam_visible(proc: Path = Path("/proc")) -> bool:
    """Whether a process named steam shows here: Steam drops a game that is not in its own process
    namespace (senomorf/homelab#3274)."""
    for f in proc.glob("[0-9]*/comm"):
        try:
            if f.read_text().strip() == "steam":
                return True
        except OSError:
            pass
    return False


def steam_client() -> ctypes.CDLL:
    """Steam's own library, where the game's libsteam_api.so loads it from (tools/steam-bridge.sh)."""
    return ctypes.CDLL(os.path.expanduser("~/.steam/sdk64/steamclient.so"))


def reach(lib, load=steam_client) -> dict:
    """How far a game gets when SteamAPI_Init fails, by the two steps it takes: a pipe to Steam, then
    the user signed in to it."""
    try:
        create = load().CreateInterface
    except (OSError, AttributeError):
        return {"pipe": False, "user": False}
    create.restype = ctypes.c_void_p
    client = ctypes.c_void_p(create(b"SteamClient017", None))
    if not client.value:
        return {"pipe": False, "user": False}
    pipe = lib.SteamAPI_ISteamClient_CreateSteamPipe(client)
    user = lib.SteamAPI_ISteamClient_ConnectToGlobalUser(client, pipe) if pipe else 0
    return {"pipe": bool(pipe), "user": bool(user)}


def ask(lib, ids: list[int], wait: float = WAIT, load=steam_client) -> dict:
    """What Steam says through libsteam_api (lib): init, and then online, owned, installed, dlc_owned
    and dlc_installed, or pipe and user when init is False."""
    lib.SteamAPI_Init.restype = ctypes.c_bool
    if not lib.SteamAPI_Init():
        return {"init": False, **reach(lib, load)}
    for name in ("SteamApps", "SteamUser"):
        getattr(lib, name).restype = ctypes.c_void_p
    apps, user = ctypes.c_void_p(lib.SteamApps()), ctypes.c_void_p(lib.SteamUser())

    def yes(name: str, app: int) -> bool:
        fn = getattr(lib, f"SteamAPI_ISteamApps_{name}")
        fn.restype = ctypes.c_bool
        return bool(fn(apps, ctypes.c_uint32(app)))

    end = time.monotonic() + wait
    while not (owned := yes("BIsSubscribedApp", CK2)) and time.monotonic() < end:
        time.sleep(0.5)
    lib.SteamAPI_ISteamUser_BLoggedOn.restype = ctypes.c_bool
    facts = {
        "init": True,
        "online": bool(lib.SteamAPI_ISteamUser_BLoggedOn(user)),
        "owned": owned,
        "installed": yes("BIsAppInstalled", CK2),
        "dlc_owned": sum(yes("BIsSubscribedApp", i) for i in ids),
        "dlc_installed": sum(yes("BIsDlcInstalled", i) for i in ids),
    }
    lib.SteamAPI_Shutdown()
    return facts


def verdict(facts: dict, total: int, visible: bool) -> tuple[bool, str]:
    """Whether Steam gives DLC, and one line saying so or why not."""
    if not facts["init"]:
        if not facts["pipe"]:
            why = "nothing answers on its port, so Steam is not running or the bridge to it is broken"
        elif not facts["user"]:
            why = "Steam answers, but gives no signed-in user"
        else:
            why = "Steam answers and has a signed-in user, but the game's library still won't start"
        seen = "sees" if visible else "doesn't see"
        return False, f"the game can't connect to Steam: {why} (this job {seen} Steam's processes)"
    said = (f"CK2 {'owned' if facts['owned'] else 'not owned'} and "
            f"{'installed' if facts['installed'] else 'not installed'}; of {total} DLC ids, "
            f"{facts['dlc_owned']} owned and {facts['dlc_installed']} installed; "
            f"Steam is {'ONLINE' if facts['online'] else 'offline'}")
    if facts["dlc_installed"]:
        return True, said
    if not visible:
        why = "this job doesn't see Steam's processes, and Steam drops a game it can't see either"
    elif not facts["owned"]:
        why = "Steam knows no account that owns CK2: its offline sign-in has probably lapsed"
    elif not facts["installed"]:
        why = "CK2 is not installed in that Steam's library, so Steam calls no DLC installed"
    else:
        why = "Steam has CK2 but calls no DLC installed"
    return False, f"{said}. {why}"


def own_output() -> None:
    """Keep this script's stdout and stderr to itself: the library writes to file descriptors 1 and 2."""
    sys.stdout.flush()
    sys.stdout, sys.stderr = os.fdopen(os.dup(1), "w"), os.fdopen(os.dup(2), "w")
    null = os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    os.dup2(null, 2)


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    own_output()
    game = Path(argv[0])
    ids = dlc_ids(game)
    ok, line = verdict(ask(ctypes.CDLL(str(game / "libsteam_api.so")), ids), len(ids), steam_visible())
    print(f"steam check: {line}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
