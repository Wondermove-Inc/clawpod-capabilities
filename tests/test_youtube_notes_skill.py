import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1] / "skills/youtube-notes"
TEXT = (ROOT / "SKILL.md").read_text(encoding="utf-8")
spec = importlib.util.spec_from_file_location("yt", ROOT / "kit/yt.py")
yt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yt)


def test_every_linked_file_exists():
    for f in [ROOT / "SKILL.md", *ROOT.glob("references/*.md")]:
        for link in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", f.read_text(encoding="utf-8")):
            assert (f.parent / link).exists(), (f.name, link)
    for sample, preview in re.findall(r"\| `(\w+)`[^|]*\| `(\w+\.jpg)` \|", TEXT):
        assert (ROOT / "kit/samples" / sample / "note.js").exists()
        assert (ROOT / "references/previews" / preview).exists()


def test_samples_have_their_video_and_frames():
    for note in ROOT.glob("kit/samples/*/note.js"):
        text = note.read_text(encoding="utf-8")
        lengths = {}
        for f in note.parent.glob("yt/*/video.json"):
            v = json.loads(f.read_text(encoding="utf-8"))
            assert v["link"] == f"https://youtu.be/{v['id']}?t=" and v["id"] in text
            lengths[v["id"]] = v["length"]
        assert lengths
        for t in re.findall(r"\[(?:\w+ )?(\d{1,2}(?::\d{2}){1,2})", text):
            assert yt.seconds(t) <= max(lengths.values()), (note, t)
        for t in re.findall(r"(?:scene|image|frame)\(?:? ?\{ at: '([\d:]+)'|frame: '([\d:]+)'", text):
            t = "".join(t)
            assert list(note.parent.glob(f"yt/*/frames/{t.replace(':', 'm')}s.jpg")), (note, t)


def test_links_and_times():
    for link in ("https://www.youtube.com/watch?v=RaskWhy5pYE&t=33s", "https://youtu.be/RaskWhy5pYE?si=x", "https://www.youtube.com/shorts/RaskWhy5pYE",
                 "https://m.youtube.com/watch?app=desktop&v=RaskWhy5pYE", "https://www.youtube.com/live/RaskWhy5pYE", "RaskWhy5pYE"):
        assert yt.youtube_id(link) == "RaskWhy5pYE", link
    assert yt.youtube_id("https://www.youtube.com/@NASA") is None
    assert [yt.seconds(x) for x in ("1:02:03", "12:30", "750", "12m30s", "0:01,500")] == [3723, 750, 750, 750, 1.5]
    assert yt.clock(3723) == "1:02:03" and yt.clock(65.9) == "1:05"


def test_transcripts_of_every_shape():
    srt = "1\n00:00:01,000 --> 00:00:03,000\n첫 문장\n\n2\n00:00:03,000 --> 00:00:05,000\n둘째 문장\n"
    rolling = "WEBVTT\n\n00:01.000 --> 00:03.000\nhello there\n\n00:03.000 --> 00:05.000\nhello there general\n"
    auto = "WEBVTT\n\n00:00.320 --> 00:02.230\n \nhello<00:00.640><c> and</c><c> welcome</c>\n\n00:02.230 --> 00:02.240\nhello and welcome\n \n\n00:02.240 --> 00:04.550\nhello and welcome\nto<c> the</c><c> show</c>\n"
    inline = "김민수 0:03 지난주부터 보겠습니다.\n\n이서연 0:07 네, 오류가 늘었습니다.\n"
    panel = "Chapter 1: 시작\n0:09\n9초\n안녕하세요\n1:02\n1분 2초\n다음입니다\n"
    zoom = "김도윤 00:12\n안녕하세요.\n이서연 01:15\n네, 시작하죠.\n"
    json3 = json.dumps({"events": [{"tStartMs": 1000, "dDurationMs": 900, "segs": [{"utf8": "one "}, {"utf8": "two"}]}, {"tStartMs": 1500}]})
    assert [(r["t"], r["text"]) for r in yt.parse(srt)] == [(1, "첫 문장"), (3, "둘째 문장")]
    assert [r["text"] for r in yt.parse(rolling)] == ["hello there", "general"]
    assert [r["text"] for r in yt.parse(auto)] == ["hello and welcome", "to the show"]
    assert [(r["t"], r["text"]) for r in yt.parse(inline)] == [(3, "김민수: 지난주부터 보겠습니다."), (7, "이서연: 네, 오류가 늘었습니다.")]
    assert [(r["t"], r["text"]) for r in yt.parse(panel)] == [(9, "안녕하세요"), (62, "다음입니다")]
    assert [(r["t"], r["text"]) for r in yt.parse(zoom)] == [(12, "김도윤: 안녕하세요."), (75, "이서연: 네, 시작하죠.")]
    assert [r["text"] for r in yt.parse(json3)] == ["one two"]
    assert [r["t"] for r in yt.parse("[12:30] 하나\n[1:02:03] 둘")] == [750, 3723]
    assert yt.parse("시각 없는 글\n둘째 줄")[0]["t"] is None


def test_the_spoken_language_wins_over_dubbing():
    tracks = [("en", False, 1), ("id", False, 2), ("ko", False, 3)]
    assert yt.choose(tracks, "ko")[0][2] == 3
    pick, korean = yt.choose([("en", False, 1), ("en-US", True, 2), ("ko", True, 3)], "en")
    assert pick[2] == 2 and korean[2] == 3


def test_quotes_are_found_with_their_time():
    s = yt.Speech([{"t": 10, "d": 4, "text": "금년은 어 그것을 1.8%로 좀"}, {"t": 14, "d": 4, "text": "줄였습니다. 감사합니다"}])
    a, b, mended = s.exact("그것을 1.8%로 줄였습니다")[0]
    assert 10 < a < 14 < b < 18 and not mended
    assert s.exact("금년은 … 줄였습니다")
    assert not s.exact("그것을 2.8%로 줄였습니다")


def test_numbers_and_words_are_whole_and_mended_words_are_named():
    s = yt.Speech([{"t": 0, "d": 9, "text": "the budget was 5.3 percent, not 13 percent, of 1,200 parts"}])
    assert s.exact("budget was 5.3% , not") and s.exact("of 1200 parts")
    for wrong in ("budget was 53 percent", "3 percent, not", "200 parts", "art"):
        assert not s.exact(wrong), wrong
    assert s.exact("the [whole] budget was")[0][2] == [("whole", "")]
    assert s.exact("the budget [is] 5.3 percent")[0][2] == [("is", "was")]


def test_long_transcripts_are_split_without_losing_the_end(tmp_path):
    rows = [{"t": i * 5, "d": 5, "text": f"문장 {i}번은 조금 길게 말합니다."} for i in range(2000)]
    v = {"title": "t", "chapters": [], "caption": {"kind": "자동 자막", "lang": "ko"}}
    parts = yt.write_transcript(tmp_path, v, rows)
    joined = "".join((tmp_path / p["file"]).read_text(encoding="utf-8") for p in parts)
    assert len(parts) > 2 and all(f"문장 {i}번" in joined for i in (0, 1000, 1999))
    assert parts[-1]["to"] == 10000 and all(a["to"] == b["from"] for a, b in zip(parts, parts[1:]))


def video(tmp_path, name="RaskWhy5pYE", link="https://youtu.be/RaskWhy5pYE?t="):
    folder = tmp_path / "yt" / name
    folder.mkdir(parents=True)
    yt.save(folder / "video.json", {"id": name, "title": "강연", "length": 3600, "link": link, "caption": {"lang": "ko"}})
    yt.save(folder / "transcript.json", [{"t": 60, "d": 5, "text": "보고는 걸러지지 않아야 합니다"}, {"t": 1800, "d": 5, "text": "바꾸면 모두에게 알립니다"}])
    return folder


def told(tmp_path, folder, text, capsys):
    note = tmp_path / "note.md"
    note.write_text(text, encoding="utf-8")
    assert yt.check(note, [folder]) == 0
    return capsys.readouterr().out


def test_check_tells_wrong_quotes_times_and_gaps(tmp_path, capsys):
    folder, at = video(tmp_path), "https://youtu.be/RaskWhy5pYE?t="
    out = told(tmp_path, folder, f"“보고는 걸러지지 않아야 합니다” [1:00]({at}60)\n“바꾸면 모두에게 알립니다” [2:00]({at}120)\n“이런 말은 한 적이 없습니다” [1:00]({at}60)\n", capsys)
    assert "인용 1/3개" in out and "시각이 다른 인용" in out and "30:00" in out and "대본에 없는 인용" in out and "없는 구간 2:00~1:00:00" in out
    out = told(tmp_path, folder, f"앞의 말. [1:28]({at}888)\n출처가 따로 있는 “다른 책에서 가져온 말”[@](https://example.com)\n링크 없는 줄의 \"지어낸 말도 찾아낸다\"\n", capsys)
    assert "글자는 1:28인데 링크는 14:48" in out and "지어낸 말도" in out and "다른 책" not in out


def test_check_reads_plain_times_and_says_when_nothing_was_checked(tmp_path, capsys):
    folder = video(tmp_path, "주간-회의", None)
    out = told(tmp_path, folder, "“보고는 걸러지지 않아야 합니다” [1:00]\n끝 [1:10:00]\n", capsys)
    assert "링크 없는 것 2개" in out and "인용 1/1개" in out and "영상 길이" in out
    assert "확인된 것이 없다" in told(tmp_path, folder, "시각도 인용도 없는 글\n", capsys)


def test_files_of_one_name_do_not_share_a_folder(tmp_path):
    for d, text in (("a", "0:01 하나\n0:05 둘\n"), ("b", "0:01 셋\n0:05 넷\n")):
        (tmp_path / d).mkdir()
        (tmp_path / d / "회의.txt").write_text(text, encoding="utf-8")
        a = yt.argparse.Namespace(dir=str(tmp_path / "yt"), again=False, transcript=None, lang=None, listen=False, no_listen=True, fast=False, cookies=None)
        assert yt.get(str(tmp_path / d / "회의.txt"), a) == 0
    found = [json.loads(f.read_text(encoding="utf-8"))[0]["text"] for f in sorted((tmp_path / "yt").glob("*/transcript.json"))]
    assert sorted(found) == ["셋", "하나"]


def test_a_broadcast_is_not_recorded_and_a_block_is_not_called_missing_captions(tmp_path, monkeypatch, capsys):
    info = {"id": "RaskWhy5pYE", "title": "생방송", "live_status": "is_live"}
    a = lambda: yt.argparse.Namespace(dir=str(tmp_path), again=True, transcript=None, lang=None, listen=False, no_listen=False, fast=False, cookies=None)

    def refuse(*_, **__):
        raise RuntimeError("HTTP Error 429: Too Many Requests")

    monkeypatch.setattr(yt, "dlp", lambda *_, **__: json.dumps(info))
    for name in ("by_api", "by_dlp", "by_browser", "listen"):
        monkeypatch.setattr(yt, name, refuse)
    assert yt.get("RaskWhy5pYE", a()) == 1 and "지금 방송 중" in capsys.readouterr().out
    info["live_status"] = "not_live"
    assert yt.get("RaskWhy5pYE", a()) == 1
    out = capsys.readouterr().out
    assert "자막을 받지 못해" in out and "자막이 없어" not in out
