"""tools/steam-bridge.sh against a stand-in for the runner's Steam: a socket that answers each
connection with a greeting. The real one is on the fleet's dunkirk runner only (docs/dlc-testing.md)."""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import steam_check  # noqa: E402

GREETING = b"hello from steam"


def can_bridge() -> bool:
    if not all(shutil.which(t) for t in ("bash", "socat", "ip", "setpriv", "unshare")):
        return False
    return subprocess.run(["unshare", "-rn", "ip", "link", "set", "lo", "up"], capture_output=True).returncode == 0


class SteamBridgeTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home, self.ipc = Path(tmp.name) / "home", Path(tmp.name) / "ipc"
        self.home.mkdir()
        self.ipc.mkdir()

    def bash(self, script: str, ipc: str | None) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "CK2_STEAM_IPC"}
        env["HOME"] = str(self.home)
        if ipc is not None:
            env["CK2_STEAM_IPC"] = ipc
        return subprocess.run(["bash", "-euo", "pipefail", "-c", ". tools/steam-bridge.sh\n" + script],
                              cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)

    def test_off_without_ipc(self) -> None:
        """Runners without Steam start the game as before, and nothing is written to HOME."""
        for ipc in (None, ""):
            r = self.bash('steam_start test; echo "$steam: ${in_net[*]}"', ipc)
            self.assertEqual((r.returncode, r.stdout), (0, "off: setsid unshare -rn\n"), r.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_missing_steam(self) -> None:
        """A runner that should have Steam and doesn't: a plain message, status 1, still runnable."""
        r = self.bash('steam_start test || echo "failed, $steam: ${in_net[*]}"', str(self.ipc))
        self.assertEqual(r.stdout, "failed, off: setsid unshare -rn\n")
        self.assertIn("test: this runner's Steam is not running", r.stderr)

    @unittest.skipUnless(can_bridge(), "needs unshare -rn")
    def test_game_signals_its_group(self) -> None:
        """A game that is told to end and passes that on to its process group, as ck2 does with Steam,
        reaches neither the script that started it nor, on a runner, the runner's own processes."""
        game = "trap \"trap - TERM; kill -TERM 0\" TERM; echo up; while :; do sleep 0.1; done"
        script = (". tools/steam-bridge.sh\nsteam_start test\n"
                  f"(exec \"${{in_net[@]}}\" bash -c '{game}') > \"$HOME/out\" &\npid=$!\n"
                  "until grep -q up \"$HOME/out\"; do sleep 0.1; done\n"
                  "kill $pid; wait $pid || echo \"game ended with $?\"; sleep 0.5; echo 'the script lives'")
        env = {k: v for k, v in os.environ.items() if k != "CK2_STEAM_IPC"} | {"HOME": str(self.home)}
        # In a session of its own, so that without the fix only this script is hit, not the tests.
        r = subprocess.run(["bash", "-c", script], cwd=ROOT, env=env, capture_output=True, text=True,
                           timeout=60, start_new_session=True)
        self.assertEqual((r.returncode, r.stdout), (0, "game ended with 143\nthe script lives\n"), r.stderr)

    @unittest.skipUnless(can_bridge(), "needs socat, ip, setpriv and unshare -rn")
    def test_bridge(self) -> None:
        """The game reaches Steam's port from its own network, keeps its pid, and leaves no bridge."""
        (self.ipc / "steamclient.so").write_text("library")
        server = socket.socket(socket.AF_UNIX)
        self.addCleanup(server.close)
        server.bind(str(self.ipc / "steam.sock"))
        server.listen()

        def serve() -> None:
            while True:
                try:
                    c, _ = server.accept()
                except OSError:
                    return
                c.sendall(GREETING)
                c.close()

        threading.Thread(target=serve, daemon=True).start()
        game = ('echo "game $$"; kill -0 "$(cat "$HOME/.steam/steam.pid")" && echo "steam.pid $(cat "$HOME/.steam/steam.pid")"; '
                'cat < /dev/tcp/127.0.0.1/57343; echo; ip -o link | wc -l')
        # Twice: campaign.sh starts the game several times on one steam_start.
        r = self.bash(f"steam_start test; echo $steam\nfor _ in 1 2; do\n"
                      f"(exec \"${{in_net[@]}}\" bash -c '{game}') &\npid=$!; wait $pid; echo \"started $pid\"\ndone", str(self.ipc))
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "on", r.stderr)
        self.assertEqual((self.home / ".steam/sdk64/steamclient.so").read_text(), "library")
        self.assertEqual(len(lines), 11, r.stdout + r.stderr)
        for run in (lines[1:6], lines[6:11]):
            self.assertEqual(run[0].split()[1], run[4].split()[1])  # the pid the script holds is the game's
            self.assertEqual(run[2], GREETING.decode())
            self.assertEqual(run[3], "1")  # loopback only: still no way out
            pid = int(run[1].split()[1])
            for _ in range(50):
                if not self.running(pid):
                    break
                time.sleep(0.1)
            self.assertFalse(self.running(pid), "the inner bridge outlived the game")

    @staticmethod
    def running(pid: int) -> bool:
        """Whether pid runs: a zombie whose new parent has not reaped it yet has ended."""
        try:
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
        except OSError:
            return False


class FakeSteam:
    """libsteam_api.so's calls that tools/steam_check.py makes, answered from sets of app ids."""

    def __init__(self, init=True, owned=(), installed=(), online=False, pipe=0, user=0):
        yes = {"BIsSubscribedApp": owned, "BIsAppInstalled": installed, "BIsDlcInstalled": installed}
        for name, ids in yes.items():
            setattr(self, f"SteamAPI_ISteamApps_{name}", lambda _apps, app, ids=ids: app.value in ids)
        self.SteamAPI_Init = lambda: init
        self.SteamAPI_Shutdown = lambda: None
        self.SteamApps = self.SteamUser = lambda: 1
        self.SteamAPI_ISteamUser_BLoggedOn = lambda _user: online
        self.CreateInterface = lambda _version, _code: 1
        self.SteamAPI_ISteamClient_CreateSteamPipe = lambda _client: pipe
        self.SteamAPI_ISteamClient_ConnectToGlobalUser = lambda _client, _pipe: user


class SteamCheckTest(unittest.TestCase):
    def check(self, lib: FakeSteam, visible: bool = True) -> tuple[bool, str]:
        return steam_check.verdict(steam_check.ask(lib, [1, 2], wait=0, load=lambda: lib), 2, visible)

    def test_verdicts(self) -> None:
        ck2 = steam_check.CK2
        ok, line = self.check(FakeSteam(owned={ck2, 1, 2}, installed={ck2, 1}))
        self.assertTrue(ok)
        self.assertEqual(line, "CK2 owned and installed; of 2 DLC ids, 2 owned and 1 installed; Steam is offline")
        for lib, visible, why in (
            (FakeSteam(init=False), True, "nothing answers on its port"),
            (FakeSteam(init=False, pipe=1), True, "gives no signed-in user (this job sees Steam's"),
            (FakeSteam(init=False, pipe=1), False, "(this job doesn't see Steam's"),
            (FakeSteam(init=False, pipe=1, user=1), True, "library still won't start"),
            (FakeSteam(), False, "doesn't see Steam's processes"),
            (FakeSteam(), True, "sign-in has probably lapsed"),
            (FakeSteam(owned={ck2, 1, 2}), True, "not installed in that Steam's library"),
            (FakeSteam(owned={ck2}, installed={ck2}), True, "calls no DLC installed"),
        ):
            ok, line = self.check(lib, visible)
            self.assertFalse(ok)
            self.assertIn(why, line)

    def test_no_steam_library(self) -> None:
        def missing():
            raise OSError("no steamclient.so")
        self.assertEqual(steam_check.ask(FakeSteam(init=False, pipe=1), [], load=missing),
                         {"init": False, "pipe": False, "user": False})

    def test_dlc_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dlc = Path(tmp) / "dlc"
            dlc.mkdir()
            (dlc / "dlc001.dlc").write_text('name = "A"\r\nsteam_id = "203772"\r\n')
            (dlc / "dlc002.dlc").write_text('steam_id = "354331"\n')
            (dlc / "dlc003.dlc").write_text('steam_id = "354331"\n')
            self.assertEqual(steam_check.dlc_ids(Path(tmp)), [203772, 354331])


if __name__ == "__main__":
    unittest.main()
