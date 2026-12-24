"""tools/steam-bridge.sh against a stand-in for the runner's Steam: a socket that answers each
connection with a greeting. The real one is on the fleet's dunkirk runner only (docs/dlc-testing.md)."""
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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
            self.assertEqual((r.returncode, r.stdout), (0, "off: unshare -rn\n"), r.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_missing_steam(self) -> None:
        """A runner that should have Steam and doesn't: a plain message, status 1, still runnable."""
        r = self.bash('steam_start test || echo "failed, $steam: ${in_net[*]}"', str(self.ipc))
        self.assertEqual(r.stdout, "failed, off: unshare -rn\n")
        self.assertIn("test: this runner's Steam is not running", r.stderr)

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


if __name__ == "__main__":
    unittest.main()
