"""The video-studio skill is documentation an agent copies edits from: keep every edit readable, every pointer alive, and the file share working."""
from __future__ import annotations

import importlib.util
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

EXAMPLE = SKILL / "examples" / "koch-interview"
MEDIA_TOOLS = bool(shutil.which("ffmpeg") and shutil.which("ffprobe") and importlib.util.find_spec("numpy"))

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("clawpod_cut", SKILL / "scripts" / "cut.py")
cut = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cut)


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


HEARD = [[0.0, 0.3, "어", .5], [0.3, 0.8, "반품이", 1], [0.8, 1.2, "절빈으로", .6], [1.2, 1.8, "줄었어요.", 1], [2.6, 3.0, "정말", 1], [3.0, 3.6, "놀랐죠.", 1]]


class PaperEditTests(unittest.TestCase):
    def test_struck_and_missing_words_go_and_a_corrected_word_stays(self) -> None:
        keep, shown, extra, alike = cut.spoken("~~어~~ 반품이 절반으로 줄었어요. (쉼 0.8) 놀랐죠.", HEARD)
        self.assertEqual(keep, [False, True, True, True, False, True])
        self.assertEqual([t for _, _, t in shown], ["반품이", "절반으로", "줄었어요.", "놀랐죠."])
        self.assertEqual(shown[1][:2], [0.8, 1.2])
        self.assertEqual(extra, [])
        self.assertGreater(alike, .7)

    def test_a_word_nobody_heard_is_named_and_gets_a_time(self) -> None:
        _, shown, extra, _ = cut.spoken("어 반품이 절반으로 확실하게 줄었어요. 정말 놀랐죠.", HEARD)
        self.assertEqual(extra, ["확실하게"])
        times = [t for word in shown for t in word[:2]]
        self.assertEqual(times, sorted(times))
        self.assertLess(cut.spoken("배송은 평균 이틀 안에 도착합니다.", HEARD)[3], .5)

    def test_strikes_and_times_as_people_write_them(self) -> None:
        self.assertEqual(cut.cell("<del>음</del> 네"), "~~음~~ 네")
        self.assertEqual(cut.cell("~음~ 네, 30~40% 정도"), "~~음~~ 네, 30~40% 정도")
        for text, value in (("0:31,7", 31.7), ("31.7초", 31.7), ("1분 3초", 63), ("1:02:03.5", 3723.5)):
            self.assertAlmostEqual(cut.seconds(text), value)
        with self.assertRaises(ValueError):
            cut.seconds("처음")

    def test_captions_are_phrases(self) -> None:
        def lines(text: str, room: float, rows: int) -> list[str]:
            at, spoken = 0.0, []
            for word in text.split():
                long = max(.16, len(cut.plain(word)) / 6.2)
                spoken.append([at, at + long, word])
                at += long + (.45 if word[-1] in ".?!" else .02)
            return [t for *_, t in cut.caption_lines(spoken, room, rows)]
        text = "제가 대원 7기 시험을 볼 때 너무 붙고 싶은 거예요. 퇴근하고 나서 혼자 공부를 해 보려고 했는데 생각보다 쉽지 않더라고요."
        for room, rows in ((11, 2), (27, 1)):
            found = lines(text, room, rows)
            self.assertEqual(" ".join(found).replace("\n", " "), text)
            for line in (part for t in found for part in t.split("\n")):
                self.assertLessEqual(cut.wide(line), room)
                self.assertFalse(line.endswith(("붙고", "볼", "해", "쉽지", "싶은")), line)
            self.assertTrue(any(t.endswith("거예요.") for t in found))
        self.assertEqual(lines("너무 반가운 거예요. 어우, 안녕하세요! 뵙고 싶었어요!", 11, 2)[0], "너무 반가운 거예요.")

    def test_screen_column(self) -> None:
        sources = {"A": {"free": False}, "B": {"free": False}, "S": {"free": False}, "매장": {"free": True}}
        self.assertEqual(cut.screen("B, 115%, 이름: 김하늘 / 모락 대표", sources)["name"], ["김하늘", "모락 대표"])
        self.assertEqual(cut.screen("B, 115%", sources)["scale"], 1.15)
        self.assertEqual(cut.screen("매장 1:03.0-1:06.5", sources)["cover"], ("매장", 63.0, 66.5))
        self.assertEqual(cut.screen("S+A, 얼굴 60 30", sources)["beside"], "A")
        self.assertEqual(cut.screen("제목: 여섯 주 뒤 / 2026년 4월, 서울", sources)["title"], ["여섯 주 뒤", "2026년 4월, 서울"])

    def test_a_reel_keeps_clear_of_the_buttons(self) -> None:
        for slide in (None, .74):
            place = cut.layout(1080, 1920, {"머리글": "너무 붙고 싶었던 / **성우 공채 시험날**", "바탕": "#101820"}, slide)
            self.assertEqual([bright for _, bright, *_ in place["head"]], [False, True])
            top = min(y - size / 2 for _, _, y, size in place["head"])
            captions = 1920 - place["foot"] - place["em"] * 1.45 * 2, 1920 - place["foot"]
            self.assertGreater(top, 220)
            self.assertGreaterEqual(captions[0], place["pic"][1] + place["pic"][3])
            self.assertLess(captions[1], 1600)

    def test_the_view_stays_inside_the_part_that_is_kept(self) -> None:
        source = {"region": (0, 0, 854, 379), "real": (854, 480), "face": (.46, .27)}
        for box, scale in (((0, 508, 1080, 782), 1), ((0, 0, 1080, 1920), 1.14), ((0, 0, 1920, 1080), 1)):
            x, y, w, h = cut.view(source, box, scale, None)
            self.assertTrue(x >= 0 and y >= 0 and x + w <= 854.01 and y + h <= 379.01)
            self.assertAlmostEqual(w / h, box[2] / box[3], places=3)

    def test_the_example_says_what_was_said(self) -> None:
        tables = cut.read_paper(EXAMPLE / "paper.md")
        heard = json.loads((EXAMPLE / "words" / "koch.json").read_text(encoding="utf-8"))["words"]
        self.assertEqual(sum(bool(row["chapter"]) for row in tables["rows"]), 4)
        for row in tables["rows"]:
            if row["말"]:
                a, b = cut.seconds(row["처음"]), cut.seconds(row["끝"])
                found = [w for w in heard if a - .15 <= (w[0] + w[1]) / 2 <= b + .15]
                self.assertEqual(cut.spoken(row["말"], found)[2], [], row["순서"])

    @unittest.skipUnless(MEDIA_TOOLS, "needs ffmpeg and numpy")
    def test_a_small_film(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            home, words = Path(folder), []
            for n in range(6):  # a "word" is a tone of 0.4 s, then 0.2 s of quiet
                words.append([round(n * .6, 2), round(n * .6 + .4, 2), f"말{n}", 1])
            tone = "aevalsrc='0.3*sin(2*PI*700*t)*lt(mod(t,0.6),0.4)+0.001*random(0)':s=48000:d=4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=4", "-f", "lavfi", "-i", tone, "-pix_fmt", "yuv420p", str(home / "a.mp4")], check=True)
            (home / "words").mkdir()
            (home / "words" / "a.json").write_text(json.dumps({"words": words}))
            run = [sys.executable, str(SKILL / "scripts" / "grade.py"), "bake", "eq=contrast=1", "same.cube"]
            subprocess.run(run, cwd=home, check=True, capture_output=True)
            table = [list(map(float, line.split())) for line in (home / "same.cube").read_text().splitlines()[2:]]
            self.assertEqual(len(table), 33 ** 3)
            self.assertLess(max(abs(x - y) for x, y in zip(table[1], [1 / 32, 0, 0])), .01)  # red runs fastest
            (home / "paper.md").write_text("| 이름 | 파일 | 맞춤 | 색 |\n|---|---|---|---|\n| A | a.mp4 | | same.cube |\n\n## 처음\n\n| 파일 | 처음 | 끝 | 말 | 화면 |\n|---|---|---|---|---|\n"
                                           "| #102030 | 0 | 1 | | 제목: 시험 |\n| A | 0:00 | 0:03.6 | 말0 말1 ~~말2 말3~~ 말4 말5 | 이름: 김하늘 / 대표 |\n", encoding="utf-8")
            subprocess.run([sys.executable, str(SKILL / "scripts" / "cut.py"), "film", "paper.md", "out"], cwd=home, check=True, capture_output=True)
            seen = subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.5", "-i", str(home / "out" / "film.mp4"), "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24,crop=20:20:20:20,scale=1:1:flags=area", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
            self.assertLessEqual(max(abs(x - y) for x, y in zip(seen, (0x10, 0x20, 0x30))), 3)  # the card keeps its colour
            info = cut.probe(home / "out" / "film.mp4")
            self.assertAlmostEqual(info["length"], 1 + 2.4, delta=.35)
            commands = [json.loads(line) for line in (home / "out" / "edit.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(commands[-1]["id"], "file.exportMedia")
            sound = cut.Sound(home / "out" / "film.mp4")
            self.assertTrue(all((sound.at(t, t + .3) > sound.voice).mean() > .7 for t in (1.1, 1.7)))


if __name__ == "__main__":
    unittest.main()
