from __future__ import annotations

import os
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "preview-link" / "scripts" / "preview.sh"
LINK = "https://made-up-name.trycloudflare.com"
FAKE = f"""#!/usr/bin/env bash
[ "$1" = --version ] && exit 0
echo "$@" > "$HOME/args"; echo $$ > "$HOME/tunnel"
[ -e "$HOME/busy" ] && {{ echo "failed with status 429" >&2; exit 1; }}
echo "|  {LINK}  |" >&2; exec sleep 60
"""
CURL = """#!/usr/bin/env bash
case "$*" in *doh-url*) echo x >> "$HOME/checked"; [ "$(wc -l < "$HOME/checked")" -lt 2 ] && printf 530 || printf 200 ;; *) exec /usr/bin/curl "$@" ;; esac
"""


class Picky(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200 if self.headers["Host"].startswith("localhost") else 403)
        self.end_headers()

    def log_message(self, *args: object) -> None:
        pass


def alive(pid: int) -> bool:
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


@unittest.skipIf(os.access("/workspace", os.W_OK), "would use the real /workspace")
class PreviewLinkTests(unittest.TestCase):
    """The tunnel and the outside check are stand-ins: nothing leaves this machine."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.state = self.home / ".preview-link"
        tools = self.home / "tools"
        for path, text in ((self.home / ".local/bin/cloudflared", FAKE), (tools / "curl", CURL)):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o755)
        self.env = {**os.environ, "HOME": str(self.home), "PATH": f"{tools}:{os.environ['PATH']}", "TZ": "Asia/Seoul"}
        self.site = self.home / "내 'site'"
        self.site.mkdir()
        (self.site / "index.html").write_text("첫 화면", encoding="utf-8")
        self.addCleanup(self.run_script, "stop")

    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["bash", str(SCRIPT), *args], env=self.env, cwd=self.home, capture_output=True, text=True, timeout=50)

    def fetch(self, path: str, **headers: str) -> tuple[int, str, str]:
        port = next(self.state.glob("*.port")).read_text().strip()
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers), timeout=5) as r:
            return r.status, r.headers["Content-Type"], r.read().decode()

    def test_folder_link(self) -> None:
        out = self.run_script("start", str(self.site), "--hours", "0.5")
        self.assertIn(f"{LINK}\nOpens (code 200).", out.stdout, out.stderr)
        self.assertGreaterEqual(len((self.home / "checked").read_text().split()), 2)        # waited until it opened
        left = int(next(self.state.glob("*.until")).read_text()) - __import__("time").time()
        self.assertTrue(1700 < left <= 1800, left)
        self.assertEqual(self.fetch("/any/route", Accept="text/html"), (200, "text/html; charset=utf-8", "첫 화면"))
        self.assertEqual(self.fetch("/index.html", Range="bytes=0-2")[::2], (206, "첫"))
        with self.assertRaises(urllib.error.HTTPError):
            self.fetch("/no.png")

    def test_same_link_again_and_a_change_of_readers(self) -> None:
        self.run_script("start", str(self.site), "--mail", "a@example.com")
        self.assertIn("--allowed-mail a@example.com", (self.home / "args").read_text())
        again = self.run_script("start", str(self.site), "--hours", "72").stdout
        self.assertIn("Already open", again)
        self.assertIn("only for: a@example.com", again)
        self.assertIn("end time stays", again)
        self.assertNotIn("Already open", self.run_script("start", str(self.site), "--mail", "b@example.com").stdout)

    def test_stop_really_closes_and_says_when_it_did_not(self) -> None:
        self.run_script("start", str(self.site))
        tunnel, web = int((self.home / "tunnel").read_text()), int(next(self.state.glob("*.web")).read_text())
        wrong = self.run_script("stop", "./other")
        self.assertEqual((wrong.returncode, wrong.stdout), (1, ""))
        self.assertIn(LINK, wrong.stderr)
        (self.home / "victim.txt").write_text("keep")
        self.run_script("stop", "../victim")
        self.assertTrue((self.home / "victim.txt").exists())
        self.site.rename(self.home / "moved")
        self.assertIn("Closed: ", self.run_script("stop", LINK).stdout)
        __import__("time").sleep(0.3)
        self.assertEqual((alive(tunnel), alive(web), self.run_script("list").stdout), (False, False, ""))

    def test_a_reused_pid_is_left_alone(self) -> None:
        other = subprocess.Popen(["sleep", "30"])
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        self.state.mkdir()
        (self.state / "8080.pid").write_text(str(other.pid))
        self.assertEqual(self.run_script("list").stdout, "")
        self.assertIsNone(other.poll())

    def test_times_that_make_no_sense(self) -> None:
        for args in (("--hours", "0"), ("--hours", "abc"), ("--hours",), ("--until", "2020-01-01"), ("--until", "soon-ish")):
            out = self.run_script("start", str(self.site), *args)
            self.assertEqual(out.returncode, 1, args)
            self.assertIn(args[0], out.stderr)

    def test_app_that_checks_host_names_sees_localhost(self) -> None:
        server = HTTPServer(("127.0.0.1", 0), Picky)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.run_script("start", str(server.server_port))
        self.assertIn(f"--http-host-header localhost:{server.server_port}", (self.home / "args").read_text())

    def test_cloudflare_limit_is_named(self) -> None:
        (self.home / "busy").touch()
        self.assertIn("limiting new links", self.run_script("start", str(self.site)).stderr)


if __name__ == "__main__":
    unittest.main()
