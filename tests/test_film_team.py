"""Video, Image and Higgsfield skills work on one project folder, and the previs kit's camera does what the scene file says. No Blender needed."""
from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
TEAM = ["clawpod-video-studio", "clawpod-image-studio", "clawpod-higgsfield"]
KIT = SKILLS / "clawpod-video-studio" / "previs" / "previs.py"
EXAMPLES = sorted((SKILLS / "clawpod-video-studio" / "examples").glob("*/previs/scene.json"))

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("clawpod_previs", KIT)
previs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previs)

STANDING = {"가": {"at": [0, 0], "face": "south"}, "나": {"at": [2, 1], "face": "south"}}


def scene(camera: dict, act: dict | None = None, seconds: float = 3, **more) -> "previs.Scene":
    return build({"cast": {"가": {"height": 1.7}, "나": {"height": 1.7}}, "places": {"": {"kind": "open"}}, "shots": [{"seconds": seconds, "camera": camera, "act": act or STANDING}], **more})


def build(data: dict) -> "previs.Scene":
    data, stop, _ = previs.tidy(data)
    assert not stop, stop
    return previs.Scene(data)


def body_seen(film, shot, name: str) -> float:
    """How much of a standing person is in the picture, measured from below the top of the head, by looking at points of the body one by one."""
    base, _, tall, _ = film.body(shot, name, 0)
    cam = shot["cam"][0]
    visible = [k for k in range(201) if film.project(cam, (base[0], base[1], base[2] + tall * k / 200))[1] >= -1]
    return (200 - min(visible)) / 200


def path(film, shot=None) -> list[dict]:
    """The camera without the shake of a hand."""
    shot = shot or film.shots[0]
    return [film.state(shot, f / film.fps, shake=False) for f in range(shot["frames"])]


def speeds(cams: list[dict]) -> list[float]:
    return [math.dist(a["pos"], b["pos"]) * 24 for a, b in zip(cams, cams[1:])]


def turns(cams: list[dict]) -> list[float]:
    ahead = [previs.apply(c["rot"], (0, 0, -1)) for c in cams]
    return [math.degrees(math.acos(max(-1, min(1, previs.dot(a, b))))) * 24 for a, b in zip(ahead, ahead[1:])]


class ProjectFolderTests(unittest.TestCase):
    def test_the_shared_part_is_the_same_in_all_three(self) -> None:
        parts = []
        for name in TEAM:
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertEqual(text.count("## The film's project folder"), 1, name)
            start = text.index("## The film's project folder")
            end = text.index("just do it.\n", start)
            parts.append(text[start:end])
        self.assertEqual(len(set(parts)), 1)

    def test_each_names_the_other_two(self) -> None:
        for name in TEAM:
            text = "".join(p.read_text(encoding="utf-8") for p in (SKILLS / name).rglob("*.md") if "examples" not in p.parts)
            for other in TEAM:
                self.assertIn(other, text, name)


class CameraTests(unittest.TestCase):
    def test_numbers_are_taken_as_given(self) -> None:
        film = scene({"on": "가", "from": 90, "height": 1.1, "distance": 2.5, "lens": 85, "roll": 6})
        cam, shot = path(film)[0], film.shots[0]
        facts = film.facts(shot, 0)
        self.assertAlmostEqual(cam["pos"][2], 1.1, places=3)
        self.assertAlmostEqual(math.hypot(*cam["pos"][:2]), 2.5, places=2)
        self.assertAlmostEqual(facts["side"], 90, delta=.5)
        self.assertAlmostEqual(facts["fov"], 23.9, delta=.1)
        self.assertAlmostEqual(facts["roll"], 6)

    def test_sizes_cut_the_body_where_their_name_says(self) -> None:
        cuts = {"cowboy": (.60, .82), "medium": (.42, .60), "medium close": (.29, .40), "close": (.18, .28)}  # knee, waist, chest, shoulder
        for size, (least, most) in cuts.items():
            for aspect in ("16:9", "9:16", "1:1", "4:5"):
                for frame in ("center", "lower"):
                    film = scene({"on": "가", "size": size, "frame": frame}, aspect=aspect)
                    shown = body_seen(film, film.shots[0], "가")
                    self.assertTrue(least <= shown <= most, (size, aspect, frame, shown))
                    self.assertEqual(film.facts(film.shots[0], 0)["size"], size)
        film = scene({"on": "가", "size": "full"}, aspect="9:16")
        self.assertEqual(body_seen(film, film.shots[0], "가"), 1)

    def test_a_prompt_never_gives_two_sizes(self) -> None:
        words = {"knee-up": "from the knees up", "medium shot": "from the waist up", "medium close-up": "from the chest up", "full shot": "whole body", "wide shot": "whole body"}
        for aspect in ("16:9", "9:16"):
            for on in ("가", ["가", "나"]):
                film = scene({"on": on, "size": "medium"}, {"가": {"at": [0, 0]}, "나": {"at": [-.2, .8]}}, aspect=aspect)
                line, shot = " ".join(film.placement_words(film.shots[0], 0, False)), film.shots[0]
                named = [crop for size, crop in words.items() if size in line]
                for name in [on] if isinstance(on, str) else on:
                    for crop in named:
                        self.assertIn(crop, film.words(shot, name, 0))

    def test_angle_looks_up_and_down(self) -> None:
        for word, degrees in (("low", 14), ("high", -28), ("worm", 34)):
            film = scene({"on": "가", "size": "full", "angle": word})
            self.assertAlmostEqual(film.facts(film.shots[0], 0)["tilt"], degrees, delta=1)

    def test_dolly_covers_its_distance_and_stops(self) -> None:
        film = scene({"on": "가", "distance": 3, "moves": [{"do": "hold", "for": .5}, {"do": "dolly in", "by": 1.2, "for": 2}, "hold"]})
        cams = path(film)
        self.assertAlmostEqual(math.dist(cams[0]["pos"], cams[-1]["pos"]), 1.2, places=3)
        v = speeds(cams)
        self.assertLess(v[0] + v[-1], .001)
        self.assertLess(max(abs(b - a) for a, b in zip(v, v[1:])), max(v) * .2)

    def test_speed_never_jumps_at_a_joint(self) -> None:
        film = scene({"on": "가", "moves": [{"do": "truck right", "by": 1, "for": 1, "ease": "none"}, {"do": "truck left", "by": .4, "for": 1, "ease": "none"}, {"do": "arc left", "by": 30}]})
        cams = path(film)
        steps = [tuple((b - a) * 24 for a, b in zip(p["pos"], q["pos"])) for p, q in zip(cams, cams[1:])]
        self.assertLess(max(math.dist(a, b) for a, b in zip(steps, steps[1:])), .45)

    def test_following_keeps_distance_speed_and_composition(self) -> None:
        walk = {"가": {"at": [-3, 0], "to": [3, 0]}, "나": None}
        film = scene({"on": "가", "from": "front-left", "size": "full", "frame": "left", "moves": ["follow"]}, walk, 4)
        shot, v = film.shots[0], speeds(path(film))
        self.assertAlmostEqual(min(v), 1.5, delta=.03)
        self.assertAlmostEqual(max(v), 1.5, delta=.03)
        across = [film.project(shot["cam"][f], film.head(shot, "가", f / 24))[0] for f in range(0, 96, 6)]
        self.assertLess(max(across) - min(across), .01)

    def test_following_round_a_bend_stays_on_the_same_side(self) -> None:
        bend = {"가": {"path": [[-4, 0], [0, 0], [1, 4]], "by": 4}, "나": None}
        for where, keeps in (("front-left", True), ("south", False)):
            film = scene({"on": "가", "from": where, "size": "full", "moves": ["follow"]}, bend, 4)
            shot = film.shots[0]
            sides = [film.facts(shot, t)["side"] for t in (.3, 3.7)]
            self.assertEqual(abs(sides[0] - sides[1]) < 12, keeps, (where, sides))
            walked = shot["steps"]["가"][0]["path"][-1][1] / 4
            said = float(re.search(r"at ([\d.]+) m/s", film.camera_lines(shot)[0])[1])
            self.assertAlmostEqual(said, walked, delta=.12)

    def test_camera_in_somebodys_face_and_through_a_wall_is_said(self) -> None:
        film = scene({"on": "가", "size": "medium", "moves": [{"do": "dolly zoom in", "by": 1.6}]})
        self.assertTrue(any("붙습니다" in h for h in film.check()))
        film = build({"cast": {"가": {}}, "places": {"방": {"kind": "room", "size": [4, 4, 3]}}, "shots": [{"seconds": 4, "camera": {"on": "가", "from": "south", "distance": 1.5, "moves": [{"do": "dolly out", "by": 3}]}, "act": {"가": {"at": [0, 0]}}}]})
        self.assertTrue(any("벽을 지나" in h for h in film.check()))

    def test_hidden_people_are_called_hidden(self) -> None:
        row = {"가": {"at": [0, 0], "face": "south"}, "나": {"at": [0, 2], "face": "south"}}
        film = scene({"on": "가", "from": "south", "size": "full", "height": 1.2}, row)
        shot = film.shots[0]
        self.assertIn("hidden behind 가", film.words(shot, "나", 1))
        self.assertTrue(any(h.startswith("샷 1: 나의 얼굴이 가에 가립니다") for h in film.check()))
        self.assertIn("Exactly 1 person", film.prompts())

    def test_falling_is_down_and_not_away(self) -> None:
        film = build({"props": [{"kind": "tumbler", "name": "컵", "words": "a cup"}], "shots": [{"seconds": 4, "camera": {"pos": [0, -1.5, .4], "look": [0, 0, .3]}, "act": {"컵": {"at": [0, 0, 1], "to": [0, 0, 0]}}}]})
        self.assertIn("moving straight down", film.prompts())
        self.assertNotIn("background", film.prompts().split("```text")[1].split("Everything else")[1].split("Camera")[1])

    def test_dolly_zoom_keeps_the_size_of_the_subject(self) -> None:
        film = scene({"on": "가", "size": "medium", "moves": [{"do": "dolly zoom in", "by": .8}]})
        shot = film.shots[0]
        high = [film.project(c, c["aim"][:2] + (c["aim"][2] + .3,))[1] for c in (shot["cam"][0], shot["cam"][36], shot["cam"][-1])]
        self.assertLess(max(high) - min(high), .02)
        self.assertLess(shot["cam"][-1]["lens"], shot["cam"][0]["lens"] * .7)

    def test_whip_pan_lands_on_the_other_one(self) -> None:
        film = scene({"on": "가", "size": "medium", "from": "front", "moves": [{"do": "whip pan", "to": "나", "t": [1, 1.4]}]})
        shot = film.shots[0]
        x, y, _ = film.project(shot["cam"][-1], film.head(shot, "나", 3))
        self.assertLess(math.hypot(x, y), .02)
        self.assertLess(turns(path(film))[-1], .01)

    def test_a_move_can_wait_for_an_event(self) -> None:
        act = {"가": {"at": [0, 0]}, "나": {"at": [5, 0], "to": [1, 0], "by": 2}}
        film = scene({"on": "가", "moves": [{"do": "pedestal up", "by": .5, "when": ["나", "가", 2], "for": .5}]}, act)
        shot = film.shots[0]
        self.assertAlmostEqual(film.body(shot, "나", shot["phases"][0]["t0"])[0][0], 2, delta=.12)

    def test_horizon_stays_level_unless_asked(self) -> None:
        film = scene({"on": "가", "angle": "low", "frame": "left", "moves": [{"do": "arc right", "by": 70}, {"do": "crane up", "by": 1, "with": True}]})
        self.assertLess(max(abs(c["rot"][2][0]) for c in path(film)), .001)

    def test_people_are_only_capsules_with_a_pale_face(self) -> None:
        body, head = previs.capsule("lime")
        self.assertEqual({colour for _, _, colour in body}, {"lime"})
        (verts, _, back), (_, front, pale) = head
        self.assertEqual((back, pale), ("lime", previs.FACE))
        self.assertLess(max(math.dist(v, (0, 0, 0)) for v in verts), .126)  # a plain ball: nothing sticks out
        self.assertTrue(all(sum(verts[i][0] for i in face) > 0 for face in front))
        for kind in previs.KINDS:
            self.assertLessEqual(len({c for _, _, c in previs.shape({"kind": kind})}), 3, kind)

    def test_piled_up_moves_and_a_crossed_line_get_a_hint_only(self) -> None:
        film = scene({"on": "가", "moves": [{"do": m, "for": .9} for m in ("dolly in", "arc left", "crane up")]})
        self.assertTrue(any("3가지" in h for h in film.check()))
        two = {"가": {"at": [0, 0], "face": "나"}, "나": {"at": [1.2, 0], "face": "가"}}
        film = build({"cast": {"가": {}, "나": {}}, "shots": [{"seconds": 3, "camera": {"on": ["가", "나"], "from": side}, "act": two} for side in ("south", "north")]})
        self.assertTrue(any("180도" in h for h in film.check()))


class SceneFileTests(unittest.TestCase):
    BASE = {"cast": {"가": {}, "나": {}}, "shots": [{"seconds": 4, "camera": {"on": "가", "size": "medium"}, "act": {"가": {"at": [0, 0]}, "나": {"at": [1, 0]}}}]}

    def read(self, change) -> tuple[dict, list[str], list[str]]:
        data = json.loads(json.dumps(self.BASE))
        change(data)
        return previs.tidy(data)

    def test_other_film_words_are_understood(self) -> None:
        for said, meant in {"push in": "dolly in", "orbit": "arc right", "orbit left": "arc left", "crane": "crane up", "pull back": "dolly out", "track": "follow", "static": "hold", "swish pan": "whip pan", "rack focus": "focus"}.items():
            data, stop, _ = self.read(lambda d: d["shots"][0]["camera"].update(moves=[said]))
            self.assertEqual((data["shots"][0]["camera"]["moves"][0]["do"], stop), (meant, []), said)
        data, stop, _ = self.read(lambda d: d["shots"][0]["camera"].update(size="Medium Close-Up", angle="low angle", moves=["handheld", "push in"]))
        camera = data["shots"][0]["camera"]
        self.assertEqual((camera["size"], camera["angle"], camera["mount"], len(camera["moves"]), stop), ("medium close", "low", "handheld", 1, []))

    def test_slips_are_read_as_meant_and_said(self) -> None:
        for change in (lambda d: d["shots"][0]["camera"].update(sieze="close"), lambda d: d["shots"][0]["camera"].update(move=["push in"]), lambda d: d["cast"]["가"].update(color="chartreuse"), lambda d: d["shots"][0]["camera"].update(lens=0), lambda d: d.update(clips=[[1, 2]]), lambda d: d["shots"][0].update(mood="sad")):
            data, stop, notes = self.read(change)
            self.assertEqual((stop, len(notes)), ([], 1 + ("push in" in str(notes))))  # `move` for `moves`, and "push in" for "dolly in"
            previs.Scene(data)

    def test_translated_words_are_said(self) -> None:
        for change, said in ((lambda d: d["shots"][0]["camera"].update(moves=["push in"]), "push in"), (lambda d: d["shots"][0]["camera"].update(moves=["orbit"]), "orbit"), (lambda d: d["shots"][0]["camera"].update(moves=["crane"]), "crane"), (lambda d: d["shots"][0]["camera"].update(moves=["다가가기"]), "다가가기"), (lambda d: d["cast"]["가"].update(color="purple"), "purple")):
            self.assertEqual([said in n for n in self.read(change)[2]], [True], said)
        for size in ("MS", "Close", "medium shot"):  # the same word, only written another way
            self.assertEqual(self.read(lambda d: d["shots"][0]["camera"].update(size=size))[2], [])

    def test_two_places_may_use_the_same_name(self) -> None:
        def change(d):
            chair = [{"kind": "chair", "name": "의자", "at": [1, 1]}]
            d["places"] = {"집": {"kind": "room", "items": chair}, "회사": {"kind": "room", "items": [{**chair[0], "at": [-1, -1]}]}}
            d["shots"] = [{"seconds": 4, "place": place, "camera": {"on": "가"}, "act": {"가": {"on": "의자"}}} for place in ("집", "회사")]
        data, stop, _ = self.read(change)
        film = previs.Scene(data)
        self.assertEqual(stop, [])
        self.assertEqual([film.body(shot, "가", 0)[0][:2] for shot in film.shots], [(1, 1), (-1, -1)])

    def test_everything_that_stops_is_said_at_once(self) -> None:
        def change(d):
            d["shots"][0].pop("seconds")
            d["shots"][0]["camera"]["on"] = "다"
            d["shots"][0]["act"]["가"]["to"] = "문"
        self.assertEqual(len(self.read(change)[1]), 3)

    def test_every_shot_gets_a_clip(self) -> None:
        def change(d):
            d["shots"] = d["shots"] * 4
            d["clips"] = [[2, 3]]
        self.assertEqual(self.read(change)[0]["clips"], [[1], [2, 3], [4]])

    def test_pace_holds_when_a_shot_gets_shorter(self) -> None:
        for seconds in (4, 2.5):
            film = scene({"on": "가", "size": "wide"}, {"가": {"at": [-6, 0], "to": [9, 0], "pace": 3.9}, "나": None}, seconds)
            self.assertAlmostEqual(film.shots[0]["steps"]["가"][0]["speed"], 3.9, places=2)
        run = lambda far: {"가": {"at": [0, 0], "to": [far, 0]}, "나": None}
        film = build({"cast": {"가": {}, "나": {}}, "shots": [{"seconds": 4, "camera": {"on": "가", "from": "south", "size": "wide"}, "act": run(12)}, {"seconds": 4, "camera": {"on": "가", "from": "south", "size": "full", "moves": ["follow"]}, "act": run(20)}]})
        self.assertTrue(any("pace" in h for h in film.check()))

    def test_the_look_decides_what_the_shapes_become(self) -> None:
        for change, word in ((lambda d: None, "living people"), (lambda d: d.update(medium="anime"), "hand-drawn"), (lambda d: d.update(style="Claymation, warm lamps"), "clay puppets"), (lambda d: d.update(style="2D anime film look, no photorealism"), "hand-drawn"), (lambda d: d.update(medium="pixel art"), "pixel art")):
            text = previs.Scene(self.read(change)[0]).prompts()
            self.assertIn(word, text)
            self.assertEqual("living people" in text, word == "living people")
            self.assertIn("The pale side of each head is only a sign for where the face is.", text)

    def test_project_page_follows_the_scene_and_keeps_what_people_wrote(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(EXAMPLES[0].parents[1], Path(folder, "film"))
            page, file = Path(folder, "film", "project.md"), Path(folder, "film", "previs", "scene.json")
            text = page.read_text(encoding="utf-8")
            row = next(line for line in text.splitlines() if line.startswith("| 08 |"))
            page.write_text(text.replace(row, row.replace("|  |  |  |  | 만들기 전 |", "| Seedance | 08-a, 08-b | 08-b, 0.4초부터 | 24 | 완료 |")), encoding="utf-8")
            run = lambda: subprocess.run([sys.executable, "-B", str(KIT), str(file), str(Path(folder, "film", "previs", "out"))], capture_output=True, text=True, check=True).stdout
            self.assertNotIn("project.md:", run())  # nothing changed in the scene
            data = json.loads(file.read_text(encoding="utf-8"))
            data["shots"][7]["seconds"] = 5
            file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            self.assertIn("project.md:", run())
            new = page.read_text(encoding="utf-8")
            self.assertIn("| 08 | 8 | 5 |", new)
            self.assertIn("| Seedance | 08-a, 08-b | 08-b, 0.4초부터 | 24 | 완료 · 프리비즈 바뀜, 다시 확인 |", new)
            self.assertIn("| 30 | 9 | 09-10 | 0 |", new)  # the shots after it moved on the timeline
            self.assertEqual(new.split("## 결정")[1], text.split("## 결정")[1])


    def film(self, folder: str):
        """The umbrella film with takes for clips 08 and 09-10, and a way to change its scene and run the kit: (page after it, what the kit said)."""
        shutil.copytree(EXAMPLES[0].parents[1], Path(folder, "film"))
        page, file = Path(folder, "film", "project.md"), Path(folder, "film", "previs", "scene.json")
        text = page.read_text(encoding="utf-8")
        for number, made in (("08", "| Kling | 08-a, 08-b | b, 0.4초부터 | 24 | 완료 |"), ("09-10", "| Seedance | 09-10-a | 09-10-a | 12 | 완료 |")):
            row = next(line for line in text.splitlines() if line.startswith(f"| {number} |"))
            text = text.replace(row, row.replace("|  |  |  |  | 만들기 전 |", made))
        page.write_text(text, encoding="utf-8")

        def run(change):
            data = json.loads(file.read_text(encoding="utf-8"))
            change(data)
            file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            said = subprocess.run([sys.executable, "-B", str(KIT), str(file), str(Path(folder, "film", "previs", "out"))], capture_output=True, text=True, check=True).stdout
            return page.read_text(encoding="utf-8"), said
        return run

    def test_a_made_clip_is_flagged_when_only_its_camera_changed(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            run = self.film(folder)

            def wider(d):
                move = next(m for m in d["shots"][7]["camera"]["moves"] if m["do"].startswith("arc"))
                move["by"] = 40
            new, said = run(wider)
            self.assertIn("| Kling | 08-a, 08-b | b, 0.4초부터 | 24 | 완료 · 프리비즈 바뀜, 다시 확인 |", new)
            self.assertIn("| Seedance | 09-10-a | 09-10-a | 12 | 완료 |", new)
            self.assertNotIn("참고:", said)

    def test_takes_move_along_when_a_shot_is_put_in_or_taken_out(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            run = self.film(folder)

            def put_in(d):
                d["shots"].insert(6, {"seconds": 4, "place": "거리", "what": "빈 정류장 표지판에 빗물이 흐른다.", "camera": {"on": "민재", "size": "wide"}, "act": {"민재": {"at": [0, 0]}}})
                d["clips"] = [[n + (n > 6) for n in clip] for clip in d["clips"]] + [[7]]
            new, said = run(put_in)
            row = lambda page, start: next(line for line in page.splitlines() if line.startswith(start))
            self.assertIn("|  |  |  |  | 만들기 전 |", row(new, "| 08 | 8 |"))  # the old shot 7, never made
            self.assertTrue(row(new, "| 09 | 9 |").endswith("| Kling | 08-a, 08-b | 08-b, 0.4초부터 | 24 | 완료 |"))
            self.assertTrue(row(new, "| 10-11 | 10, 11 |").endswith("| Seedance | 09-10-a | 09-10-a | 12 | 완료 |"))
            self.assertIn("| 9 | 09 (08-b) |", new)
            self.assertIn("| 10 | 10-11 (09-10-a) |", new)
            self.assertEqual(said.count("참고:"), 1)
            self.assertIn("08 → 09, 09-10 → 10-11", said)
            again, said = run(lambda d: None)
            self.assertEqual((again, "project.md:" in said), (new, False))

            def take_out(d):
                d["shots"].pop(8)
                d["clips"] = [[n - (n > 9) for n in clip] for clip in d["clips"] if clip != [9]]
            new, said = run(take_out)
            self.assertIn("| 옛 09 |", new)
            self.assertIn("| Kling | 08-a, 08-b |", row(new, "| 옛 09 |"))
            self.assertTrue(row(new, "| 09-10 | 9, 10 |").endswith("| Seedance | 09-10-a | 09-10-a | 12 | 완료 |"))
            self.assertIn("| 9 | 09-10 |", new)  # file and number are the same again
            self.assertEqual(run(lambda d: None)[0], new)


class WordTests(unittest.TestCase):
    """What the prompt says about who is where."""

    def test_somebody_who_has_just_arrived_is_not_running_off(self) -> None:
        film = scene({"on": "가", "from": "south", "size": "wide", "moves": ["watch"]}, {"가": {"path": [[-6, 0], [6, 0]], "by": 3}, "나": None}, 4)
        shot = film.shots[0]
        self.assertIn("moving", film.doing(shot, "가", 1.5))
        for t in (2.95, 3.0):
            self.assertIn("moving toward screen right", film.doing(shot, "가", t))
        self.assertNotIn("moving", film.doing(shot, "가", 3.1))

    def test_a_wall_hides_who_stands_behind_it(self) -> None:
        for opened, seen in ([], False), (["north"], True):
            film = build({"cast": {"가": {"en": "GA"}, "나": {"en": "NA"}}, "places": {"방": {"kind": "room", "size": [6, 5, 2.7], "open": opened}}, "shots": [{"seconds": 4, "place": "방", "camera": {"on": "가", "from": "south", "size": "wide"}, "act": {"가": {"at": [0, 0]}, "나": {"at": [1.5, 4]}}}]})
            self.assertEqual(film.blocked(film.shots[0], "나", 1), None if seen else "벽")
            self.assertIsNone(film.blocked(film.shots[0], "가", 1))
            self.assertEqual("NA" in film.prompts(), seen)

    def test_a_sharp_bend_that_swings_the_camera_is_said(self) -> None:
        for way, sharp in ([[0, 0], [10, 0], [0, .5]], True), ([[0, 0], [20, 0]], False):
            for keep in ({}, {"keep": "compass"}):
                film = scene({"on": "가", "from": "right", "size": "full", "moves": [{"do": "follow", **keep}]}, {"가": {"path": way}, "나": None}, 6)
                self.assertEqual(any("휘둘립니다" in h for h in film.check()), sharp and not keep)

    def test_near_people_and_drivers_are_described_by_what_shows(self) -> None:
        film = scene({"on": "가", "over": "나", "size": "medium"}, {"가": {"at": [0, 0], "face": "나"}, "나": {"at": [.5, -1.5], "face": "가"}}, 4)
        self.assertIn("in the foreground, back to the camera", film.prompts())
        film = build({"cast": {"가": {}}, "places": {"길": {"kind": "street"}}, "props": [{"name": "차", "kind": "car"}], "shots": [{"seconds": 4, "place": "길", "camera": {"on": "차", "size": "full", "from": "front-left"}, "act": {"차": {"at": [0, -2]}, "가": {"in": "차"}}}]})
        self.assertIn("head and shoulders above the car body", film.prompts())

    def test_places_say_which_shot_they_belong_to(self) -> None:
        place = lambda words: {"kind": "room", "words": words}
        film = build({"cast": {"가": {}}, "places": {"집": place("a home"), "회사": place("an office")}, "clips": [[1, 2]], "shots": [{"seconds": 4, "place": p, "camera": {"on": "가"}, "act": {"가": {}}} for p in ("집", "회사")]})
        self.assertIn("Place of SHOT 1: a home.", film.prompts())
        self.assertIn("Place of SHOT 2: an office.", film.prompts())


class SkillTests(unittest.TestCase):
    def test_descriptions_are_short(self) -> None:
        for name in ("clawpod-video-studio", "clawpod-image-studio", "clawpod-higgsfield"):
            meta = json.loads((SKILLS / name / "capability.json").read_text(encoding="utf-8"))
            self.assertLessEqual(len(meta["description"]), 240, name)
            self.assertIn(f'description: "{meta["description"]}"', (SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))

    def test_every_windows_line_stands_alone(self) -> None:
        block = (SKILLS / "clawpod-video-studio" / "SKILL.md").read_text(encoding="utf-8").split("```bat\n")[1].split("```")[0]
        for line in block.strip().splitlines():
            self.assertRegex(line, r'^cmd /c "cd /d %USERPROFILE%\\Videos[^"]*"$')
            self.assertEqual("curl" in line, "http://100.x.y.z:PORT/KEY/" in line)


class ExampleTests(unittest.TestCase):
    def test_examples_are_smooth_simple_and_up_to_date(self) -> None:
        self.assertGreaterEqual(len(EXAMPLES), 2)
        for file in EXAMPLES:
            film = previs.load(file)
            self.assertEqual(film.check(), [], file.parent.parent.name)
            self.assertEqual((file.parent / "prompts.md").read_text(encoding="utf-8"), film.prompts())
            page = (file.parent.parent / "project.md").read_text(encoding="utf-8")
            for table in previs.tables(film).split("\n## ")[1:]:
                self.assertIn(table.split("\n", 2)[2].strip(), page)
            for shot in film.shots:
                self.assertLessEqual(len([p for p in shot["phases"] if p["do"] != "hold"]), 2)
                cams = path(film, shot)
                self.assertLess(max(abs(c["rot"][2][0]) for c in cams), .001)
                if not any(p["ease"] in ("snap", "whip") for p in shot["phases"]):
                    v = speeds(cams)
                    self.assertLess(max(abs(b - a) for a, b in zip(v, v[1:])), .15, (file, shot["id"]))

    def test_every_picture_the_prompts_attach_is_planned(self) -> None:
        for file in EXAMPLES:
            page = (file.parent.parent / "project.md").read_text(encoding="utf-8")
            for ref in {part for line in (file.parent / "prompts.md").read_text(encoding="utf-8").splitlines() if line.startswith("붙일 것") for part in line.split("`") if part.startswith("refs/")}:
                self.assertIn(ref, page)

    def test_scene_and_cameras_in_the_guides_work(self) -> None:
        guides = SKILLS / "clawpod-video-studio" / "references"
        block = re.search(r"```json\n(.*?)```", (guides / "previs.md").read_text(encoding="utf-8"), re.S)[1]
        example = json.loads(block)
        example["clips"] = [[1]]
        self.assertEqual(build(example).check(), [])
        cameras = re.findall(r'^"camera": (\{.*\})$', (guides / "camera.md").read_text(encoding="utf-8"), re.M)
        moves = re.findall(r'^"moves": (\[.*\])$', (guides / "camera.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual((len(cameras), len(moves)), (2, 1))
        for camera in cameras:
            scene({**json.loads(camera.replace("지안", "가")), "moves": json.loads(moves[0])})
        table = (guides / "camera.md").read_text(encoding="utf-8")
        for do in previs.MOVES:
            self.assertIn(do.split()[0], table)

    def test_place_recipes_work(self) -> None:
        rows = re.findall(r"^\| ([\w ]+) \| `(\{.*?\})` \|", (SKILLS / "clawpod-video-studio" / "references" / "places.md").read_text(encoding="utf-8"), re.M)
        self.assertGreaterEqual(len(rows), 9)
        for name, block in rows:
            data, stop, notes = previs.tidy({"cast": {"가": {}}, "places": {name: json.loads(block)}, "shots": [{"seconds": 4, "camera": {"on": "가", "size": "full"}, "act": {"가": {"at": [0, -.5]}}}]})
            self.assertEqual((stop, notes), ([], []), name)
            previs.Scene(data).prompts()
        film = build({"cast": {"가": {}}, "shots": [{"seconds": 4, "camera": {"on": "가"}, "act": {"가": {"path": [[0, -3], [0, 0, 1]]}}}]})
        self.assertEqual(film.body(film.shots[0], "가", 0)[0], (0, -3, 0))

    def test_animation_sample_is_up_to_date(self) -> None:
        page = (EXAMPLES[0].parent / "clip-08-2d.md").read_text(encoding="utf-8")
        prompt = (EXAMPLES[0].parent / "prompts.md").read_text(encoding="utf-8")
        camera = [line for line in prompt.split("## 클립 08")[1].split("## 클립 09")[0].splitlines() if line.startswith("  Camera")]
        self.assertTrue(camera and all(line in page for line in camera))
        self.assertIn("hand-drawn", page)

    def test_kit_runs_without_blender(self) -> None:
        with tempfile.TemporaryDirectory() as out:
            run = subprocess.run([sys.executable, "-B", str(KIT), str(EXAMPLES[0]), out], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual({p.name for p in Path(out).iterdir()}, {"prompts.md", "prompts-short.md", "project-tables.md", "hints.txt"})
            broken = Path(out, "broken.json")
            broken.write_text(json.dumps({"shots": [{"seconds": 2, "act": {"없는 사람": {"at": [0, 0]}}}]}), encoding="utf-8")
            run = subprocess.run([sys.executable, "-B", str(KIT), str(broken), out], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("STOP", run.stdout)


if __name__ == "__main__":
    unittest.main()
