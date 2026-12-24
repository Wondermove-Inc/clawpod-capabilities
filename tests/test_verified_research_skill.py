import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).parents[1] / "skills/verified-research"
TEXT = (ROOT / "SKILL.md").read_text(encoding="utf-8")


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "kit" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_triggers_are_declared():
    for phrase in ("factual research", "source verification", "fact checking", "citations", "casual brainstorming", "pure editing", "fiction", "no research"):
        assert phrase in TEXT


def test_every_linked_file_exists():
    for f in [ROOT / "SKILL.md", *ROOT.glob("references/*.md")]:
        for link in re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", f.read_text(encoding="utf-8")):
            assert (f.parent / link).exists(), (f.name, link)
    for name in re.findall(r"^\|[^|]*\| `(\w+)` \(", TEXT, re.M):
        assert (ROOT / "kit/samples" / name / "report.js").exists()
        assert (ROOT / "references/previews" / f"{name}.jpg").exists()


def test_samples_cite_only_sources_with_link_and_quote():
    check = load("check")
    for sample in (ROOT / "kit/samples").iterdir():
        _, sources = check.notes(sample / "notes.md")
        cited = set(re.findall(r"\[@([\w-]+)\]", (sample / "report.js").read_text(encoding="utf-8")))
        assert cited and cited <= set(sources), (sample.name, cited - set(sources))
        for sid, s in sources.items():
            assert s.get("링크", "").startswith("http"), sid
            assert s["quotes"] or s.get("확인"), sid


def test_check_reads_pages_and_numbers():
    check = load("check")
    page = "<html><style>a{}</style><td>음·식료품</td>\n<td>38,041,110</td><p>“가장&nbsp;길다”</p></html>".encode()
    body = check.squeeze(check.readable(page))
    assert check.squeeze("음·식료품 | 38,041,110") in body and check.squeeze('"가장 길다"') in body
    assert check.squeeze("없는 문장") not in body
    assert check.numbers("2025년 52.7조 원, 1,833시간.") == {"2025", "52.7", "1833"}


def test_check_follows_law_pages_and_doubts_short_quotes():
    check = load("check")
    shell = '<title>영유아보육법 시행령</title><input id="lsiSeq" value="291915" /> [시행 2026. 11. 5.]'.encode()
    assert check.law(shell) == "https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq=291915&efYd=20261105"
    assert check.law(b"<html>other</html>") is None
    assert "짧아" in check.look(("x", {"링크": "https://example.com", "quotes": ["500명"]}))[1]


def test_workbook_input_names_that_look_like_cells_are_renamed():
    source = (ROOT / "kit/xlsx.py").read_text(encoding="utf-8")
    scope = {"re": re}
    exec(source[source.index("def safe_names"):source.index("def build")], scope)  # the module itself needs openpyxl
    sheets = [{"inputs": [["환율", 1400, "fx26"], ["배", 2, "R"], ["단가", 5, "price"]], "rows": [["a", '=C{r}*fx26*R*price&"fx26"', "fx26"]]}]
    scope["safe_names"](sheets)
    assert [i[2] for i in sheets[0]["inputs"]] == ["in_fx26", "in_R", "price"]
    assert sheets[0]["rows"][0] == ["a", '=C{r}*in_fx26*in_R*price&"fx26"', "fx26"]
