"""The video-studio skill is documentation an agent copies edits from: keep every edit readable, every pointer alive, and the file share working."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "clawpod-video-studio"
PAGES = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]


# Stands in for the FilmCraft app: answers on its control port and finishes an export on the second look.
FAKE_APP = f"""#!{sys.executable}
import json, socket, sys
server = socket.create_server(("127.0.0.1", int(sys.argv[sys.argv.index("--control") + 1])))
stream = server.accept()[0].makefile("rw")
looks = 0
for line in stream:
    command = json.loads(line)["params"]["command"]
    reply = {{"id": command, "ok": command != "nope", "result": None}}
    if command == "file.exportMedia":
        reply["result"] = {{"job": 1, "poll": "jobs.list"}}
    if command == "jobs.list":
        looks += 1
        reply["result"] = [{{"id": 1, "finished": looks > 1, "status": "Done", "result": {{"frames": 24}}}}]
    print(json.dumps(reply), file=stream, flush=True)
"""


def blocks(kind: str) -> list[str]:
    return [block for page in PAGES for block in re.findall(rf"```{kind}\n(.*?)```", page.read_text(encoding="utf-8"), re.S)]


class VideoStudioSkillTests(unittest.TestCase):
    def test_filmcraft_lines_are_commands(self) -> None:
        lines = [json.loads(line) for block in blocks("jsonl") for line in block.splitlines()]
        self.assertGreater(len(lines), 40)
        for line in lines:
            self.assertLessEqual(set(line), {"id", "params"})

    def test_fcpxml_references_are_defined(self) -> None:
        (document,) = blocks("xml")
        root = ET.fromstring(document.encode("utf-8"))
        defined = {node.get("id") for node in root.iter() if node.get("id")}
        used = {node.get("ref") for node in root.iter() if node.get("ref")}
        self.assertLessEqual(used, defined)

    def test_referenced_files_exist_and_are_reachable(self) -> None:
        skill = PAGES[0].read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"references/([\w-]+\.md)", skill)), {page.name for page in PAGES[1:]})
        text = "".join(page.read_text(encoding="utf-8") for page in PAGES)
        self.assertEqual(set(re.findall(r"scripts/([\w.]+\.(?:py|sh|mjs))", text)), {path.name for path in (SKILL / "scripts").iterdir() if path.is_file()})

    def test_share_fetches_sends_and_stays_in_its_folder(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            folder = Path(parent, "film")
            folder.mkdir()
            Path(parent, "private.txt").write_text("private")
            (folder / "cut1.mp4").write_bytes(b"clip" * 1000)
            share = subprocess.Popen([sys.executable, str(SKILL / "scripts" / "share_folder.py"), str(folder), "1"], stdout=subprocess.PIPE, text=True)
            try:
                address = share.stdout.readline().strip()
                with urllib.request.urlopen(f"{address}/cut1.mp4") as reply:
                    self.assertEqual(reply.read(), b"clip" * 1000)
                with urllib.request.urlopen(urllib.request.Request(f"{address}/final.mp4", data=b"film", method="PUT")) as reply:
                    self.assertEqual(reply.status, 201)
                self.assertEqual((folder / "final.mp4").read_bytes(), b"film")
                for wrong in (f"{address}/%2e%2e/private.txt", f"{address.rsplit('/', 1)[0]}/other/cut1.mp4"):
                    with self.assertRaises(urllib.error.HTTPError) as missing:
                        urllib.request.urlopen(wrong)
                    self.assertEqual(missing.exception.code, 404)
                    missing.exception.close()
            finally:
                share.kill()
                share.wait()
                share.stdout.close()

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_app_run_waits_for_exports_and_stops_at_a_failing_line(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            app, script = Path(folder, "app"), Path(folder, "edit.jsonl")
            app.write_text(FAKE_APP)
            app.chmod(0o755)
            script.write_text('{"id":"file.exportMedia","params":{}}\n{"id":"nope"}\n{"id":"file.save"}\n')
            run = subprocess.run(["node", str(SKILL / "scripts" / "filmcraft_app_run.mjs"), str(script)], env={**os.environ, "FILMCRAFT_APP": str(app)}, capture_output=True, text=True, timeout=30)
            replies = [json.loads(line) for line in run.stdout.splitlines()]
            self.assertEqual([(reply["id"], reply["ok"]) for reply in replies], [("file.exportMedia", True), ("nope", False)])
            self.assertEqual(replies[0]["result"], {"frames": 24})
            self.assertEqual(run.returncode, 1)


if __name__ == "__main__":
    unittest.main()
