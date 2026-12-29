import collections
import importlib.util
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/typesafe-ai"
SCRIPT = SKILL / "scripts/classify.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL / "scripts"))


def module(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / f"scripts/{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


xlsx, standin, classify = module("xlsx_lite"), module("standin_server"), module("classify")

DEFINITION = {
    "send": ["내용"], "id": "번호",
    "questions": {
        "팀": {"type": "choice", "instructions": "어느 팀인가?", "criteria": {"배송": "배송 도착 택배", "결제": "결제 카드 청구", "보류": "알 수 없음"}, "hold": ["보류"]},
        "급함": {"type": "noul", "instructions": "급한가?"},
    },
}


def answers(team="배송", p=0.95, noul=0.05):
    rest = [t for t in ("배송", "결제", "보류") if t != team]
    return {"팀": {"type": "choice", "choice": team, "confidence": (p - 1 / 3) / (2 / 3), "probabilities": {team: p, rest[0]: round((1 - p) * 0.8, 4), rest[1]: round((1 - p) * 0.2, 4)}},
            "급함": {"type": "noul", "noul": noul}}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.write(DEFINITION)

    def write(self, definition):
        (self.dir / "d.json").write_text(json.dumps(definition, ensure_ascii=False), encoding="utf-8")

    def data(self, rows, name="t.csv", encoding="utf-8-sig", head="번호,내용,전화"):
        (self.dir / name).write_text("\n".join([head, *rows]), encoding=encoding)
        return self.dir / name

    def server(self, **k):
        s = standin.start(**k)
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        return s

    def run_cli(self, command, data, server, *extra, key="k", out="out.xlsx"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("TYPESAFE")}
        env |= {"TYPESAFE_BASE_URL": server.url if server else "http://127.0.0.1:9", "TYPESAFE_API_KEY": key}
        p = subprocess.run([sys.executable, "-B", str(SCRIPT), command, str(data), str(self.dir / "d.json"), "-o", str(self.dir / out), *extra], capture_output=True, text=True, env=env, cwd=self.dir, timeout=110)
        return p

    def sheet(self, name, out="out.xlsx"):
        rows = xlsx.read(self.dir / out, name)[0]
        head = next(i for i, (_, c) in enumerate(rows) if "행" in c.values())
        names = rows[head][1]
        return [{names[c]: v for c, v in cells.items() if c in names} for _, cells in rows[head + 1:]]


class RunTests(Base):
    def test_only_named_columns_leave_and_masking_is_asked_for(self):
        s = self.server(key="k")
        text = "택배가 안 와요 010-1234-5678 kim@a.co.kr 900101-1234567 카드 4111-1111-1111-1111 주문 1234-5678-9012-3456"
        f = self.data([f"1,{text},02-111-2222"])
        self.assertIn("그대로 나가는 정보: 이메일 1건, 주민등록번호 1건, 카드번호 1건, 전화번호 1건", self.run_cli("estimate", f, s).stdout)
        self.run_cli("run", f, s)
        self.assertEqual(json.loads(s.seen.pop()[1])["state"], {"내용": text})
        self.write(DEFINITION | {"mask": True})
        p = self.run_cli("run", f, s)
        self.assertEqual(p.returncode, 0, p.stderr)
        body = json.loads(s.seen[0][1])
        self.assertEqual(body["state"], {"내용": "택배가 안 와요 [전화번호] [이메일] [주민등록번호] 카드 [카드번호] 주문 1234-5678-9012-3456"})
        self.assertEqual(set(body["questions"]["팀"]), {"type", "instructions", "criteria"})

    def test_transient_errors_are_retried_and_a_bad_row_is_listed(self):
        s = self.server(faults=[(429, [("Retry-After", "0")]), 503, "drop", "garbage", 529], script=lambda b: answers(),
                        reject=lambda b: (400, "bad row") if "나쁨" in b["state"]["내용"] else None)
        p = self.run_cli("run", self.data(["1,택배,", "2,나쁨,", "3,,", "4,카드,"]), s, "--workers", "1")
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = {r["번호"]: r for r in self.sheet("결과")}
        self.assertEqual([rows[i]["처리"] for i in (1, 2, 3, 4)], ["기준 이상", "실패", "실패", "기준 이상"])
        self.assertEqual(rows[1]["팀"], "배송")
        self.assertEqual({r["번호"]: r["이유"] for r in self.sheet("실패")}, {2: "서버가 이 요청을 받지 않음 (400): bad row", 3: "보낼 내용이 비어 있음"})

    def test_slow_answer_times_out_then_succeeds(self):
        s = self.server(faults=[2.0], script=lambda b: answers())
        p = self.run_cli("run", self.data(["1,택배,"]), s, "--timeout", "0.7")
        self.assertIn("실패 0", p.stdout)
        self.assertEqual(len(s.seen), 2)

    def test_errors_that_hit_every_row_stop_sending_but_still_write_the_file(self):
        rows = [f"{i},글 {i}," for i in range(50)]
        for k in (dict(key="other"), dict(reject=lambda b: (422, [{"loc": ["body", "questions"], "msg": "bad", "type": "x"}]))):
            s = self.server(**k)
            p = self.run_cli("run", self.data(rows), s, "--workers", "2", "--fresh")
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertIn("분류된 행이 하나도 없습니다", p.stderr)
            self.assertLess(len(s.seen), 6)
            self.assertEqual(len(self.sheet("실패")), 50)

    def test_resume_asks_only_what_is_missing_and_new_threshold_asks_nothing(self):
        s = self.server(script=lambda b: answers(p=0.85), reject=lambda b: (400, "x") if "2" in b["state"]["내용"] else None)
        f = self.data(["1,글 1,", "2,글 2,", "3,글 1,"])
        self.run_cli("run", f, s)
        self.assertEqual(len(s.seen), 2)  # 같은 내용은 한 번만
        journal = self.dir / "out.answers.jsonl"
        journal.write_text(journal.read_text() + '\n{"key": "잘린')
        s.reject = lambda b: None
        self.run_cli("run", f, s)
        self.assertEqual(len(s.seen), 3)
        self.run_cli("run", f, s, "--auto", "0.9")
        self.assertEqual(len(s.seen), 3)
        self.assertEqual({r["처리"] for r in self.sheet("결과")}, {"사람 확인"})
        self.assertNotIn("글 1", journal.read_text())

    def test_confirmed_answers_survive_a_rerun_and_the_source_is_never_overwritten(self):
        s = self.server(script=lambda b: answers(p=0.5))
        f = self.data(["1,글 1,", "2,글 2,"])
        self.run_cli("run", f, s)
        z = zipfile.ZipFile(self.dir / "out.xlsx")
        parts = {n: z.read(n) for n in z.namelist()}
        z.close()
        text = parts["xl/worksheets/sheet3.xml"].decode()
        text, n = re.subn(r'<c r="J3" s="(\d+)"/>', r'<c r="J3" s="\1" t="inlineStr"><is><t>결제</t></is></c>', text)
        self.assertEqual(n, 1)
        parts["xl/worksheets/sheet3.xml"] = text.encode()
        with zipfile.ZipFile(self.dir / "out.xlsx", "w") as z:
            for k, v in parts.items():
                z.writestr(k, v)
        for auto in ("0.8", "0.3"):  # 기준을 낮춰 다시 써도 사람이 정한 답이 이긴다
            self.run_cli("run", f, s, "--auto", auto)
            self.assertEqual([r["팀"] for r in self.sheet("결과")][0], "결제")
            self.assertEqual(self.sheet("결과")[0]["처리"], "확인 완료")
        p = self.run_cli("run", self.dir / "out.xlsx", s, "--sheet", "결과")
        self.assertIn("out_2.xlsx", p.stdout)

    def test_confirmed_answers_follow_moved_rows_and_zero_counts(self):
        self.write({"send": ["내용"], "id": "번호", "questions": {"점": {"type": "choice", "instructions": "?", "criteria": {"0": "a", "1": "b"}}}})
        s = self.server(script=lambda b: {"점": {"type": "choice", "choice": "1", "confidence": 0.2, "probabilities": {"0": 0.4, "1": 0.6}}})
        self.run_cli("run", self.data(["가,첫 글,", "나,둘째 글,", "다,셋째 글,"]), s)
        rows = xlsx.read(self.dir / "out.xlsx", "사람이 볼 것")[0]
        z = zipfile.ZipFile(self.dir / "out.xlsx")
        parts = {n: z.read(n) for n in z.namelist()}
        z.close()
        for r, value in ((3, 0), (4, 1)):  # 엑셀은 0과 1을 숫자로 저장한다
            parts["xl/worksheets/sheet3.xml"] = re.sub(rf'<c r="J{r}" s="(\d+)"/>'.encode(), rf'<c r="J{r}" s="\1"><v>{value}</v></c>'.encode(), parts["xl/worksheets/sheet3.xml"])
        with zipfile.ZipFile(self.dir / "out.xlsx", "w") as z:
            for k, v in parts.items():
                z.writestr(k, v)
        p = self.run_cli("run", self.data(["라,새 글,", "나,둘째 글 고침,", "가,첫 글,"]), s)
        self.assertEqual({r["번호"]: r["점"] for r in self.sheet("결과")}, {"라": "확인 필요", "나": "1", "가": "0"})
        self.assertFalse((self.dir / "out_이전.xlsx").exists(), p.stdout)
        p = self.run_cli("run", self.data(["라,새 글,"]), s)
        self.assertIn("2건", p.stdout)
        self.assertTrue((self.dir / "out_이전.xlsx").exists())

    def test_the_same_refusal_ten_times_stops_and_the_next_run_starts_elsewhere(self):
        s = self.server(script=lambda b: answers(), reject=lambda b: (400, "bad") if int(b["state"]["내용"].split()[1]) < 15 else None)
        f = self.data([f"{i},글 {i}," for i in range(40)])
        p = self.run_cli("run", f, s, "--workers", "1")
        self.assertEqual((p.returncode, len(s.seen)), (1, 10))
        self.assertIn("모두 같은 이유로 거절", p.stdout)
        self.run_cli("run", f, s, "--workers", "1")
        self.assertEqual(collections.Counter(r["처리"] for r in self.sheet("결과")), {"기준 이상": 25, "실패": 15})

    def test_an_answer_of_the_wrong_shape_is_not_paid_for_again(self):
        def script(b):
            return {"팀": {"type": "choice", "choice": "딴것", "confidence": 1, "probabilities": {"딴것": 1}}, "급함": {"type": "noul", "noul": 0.1}} if "나쁨" in b["state"]["내용"] else answers()
        s = self.server(script=script)
        self.run_cli("run", self.data(["1,나쁨,", "2,좋음,"]), s)
        self.assertEqual(len(s.seen), 2)
        self.assertEqual({r["번호"]: r["처리"] for r in self.sheet("결과")}, {1: "실패", 2: "기준 이상"})

    def test_run_says_when_the_model_changed_since_check(self):
        s = self.server(script=lambda b: answers())
        (self.dir / "d.check.json").write_text('{"model": ["jev-1.14.0"]}')
        real = standin.MODEL
        standin.MODEL = "jev-1.16.0"
        self.addCleanup(setattr, standin, "MODEL", real)
        p = self.run_cli("run", self.data(["1,글,"]), s)
        self.assertIn("check로 기준을 확인한 모델은 jev-1.14.0", p.stdout)
        self.assertIn("jev-1.16.0", str(xlsx.read(self.dir / "out.xlsx", "요약")[0]))

    def test_missing_key_says_so_and_never_calls(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("TYPESAFE")}
        p = subprocess.run([sys.executable, "-B", str(SCRIPT), "run", str(self.data(["1,a,"])), str(self.dir / "d.json")], capture_output=True, text=True, env=env, cwd=self.dir)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("exec.useSecrets", p.stderr)

    def test_a_dependent_answer_waits_for_the_first_one(self):
        d = json.loads(json.dumps(DEFINITION))
        d["questions"]["팀"]["when"] = {"급함": ["예"]}
        self.write(d)
        noul = {"가": 0.95, "나": 0.6, "다": 0.05}
        p = self.run_cli("run", self.data(["1,가,", "2,나,", "3,다,"]), self.server(script=lambda b: answers(noul=noul[b["state"]["내용"]])))
        self.assertEqual([r["팀"] for r in self.sheet("결과")], ["배송", "확인 필요", "–"], p.stderr)
        self.assertIn("팀: 배송 1, 확인 필요 1", p.stdout)
        self.assertIn("갈림", self.sheet("사람이 볼 것")[0]["왜 봐야 하나"])

    def test_a_trial_run_is_spread_over_the_file_and_shows_its_answers(self):
        p = self.run_cli("run", self.data([f"{i},글 {i}," for i in range(1, 101)]), self.server(script=lambda b: answers()), "--limit", "10")
        self.assertEqual(sum("→" in l for l in p.stdout.splitlines()), 10)
        self.assertIn("글 91", p.stdout)

    def test_label_as_csv_goes_into_check_and_mistakes_are_printed(self):
        f = self.data([f"{i},{chr(0xac00 + i * 97) * 6} 관련 문의 {i}," for i in range(1, 31)])
        s = self.server(script=lambda b: answers())
        self.run_cli("label", f, s, "-n", "20", out="정답.csv")
        import csv
        with open(self.dir / "정답.csv", encoding="utf-8-sig") as h:
            rows = list(csv.DictReader(h))
        self.assertEqual(len(rows), 20)
        for i, r in enumerate(rows):
            r["정답_팀"] = "결제" if i == 0 else "배송"
        with open(self.dir / "정답.csv", "w", encoding="utf-8-sig", newline="") as h:
            w = csv.DictWriter(h, rows[0])
            w.writeheader()
            w.writerows(rows)
        p = self.run_cli("check", self.dir / "정답.csv", s, out="점검.xlsx")
        self.assertIn("20행 중 19행 맞음", p.stdout, p.stderr)
        self.assertIn(f"[정답 결제, 답 배송 95%] {rows[0]['내용']}", p.stdout)

    def test_a_busy_server_costs_time_not_rows(self):
        import collections as c, time
        seen, lock = c.deque(), __import__("threading").Lock()

        def reject(body):
            with lock:
                now = time.monotonic()
                while seen and now - seen[0] > 1:
                    seen.popleft()
                if len(seen) >= 12:
                    return 429, "rate"
                seen.append(now)
        p = self.run_cli("run", self.data([f"{i},글 {i}," for i in range(60)]), self.server(reject=reject, script=lambda b: answers()))
        self.assertIn("실패 0", p.stdout, p.stderr)

    def test_quotes_in_an_answer_and_scores_of_questions_that_fell_away(self):
        d = json.loads(json.dumps(DEFINITION))
        d["questions"]["팀"] |= {"criteria": {'24"': "큰 것", "보류": "모름"}, "hold": [], "watch": {'24"': 0.2}}
        d["questions"]["급함"]["when"] = {"팀": ["보류"]}
        d["total"] = {"name": "점수", "weights": {"급함": 1}}
        self.write(d)
        a = {"팀": {"type": "choice", "choice": '24"', "confidence": 0.9, "probabilities": {'24"': 0.95, "보류": 0.05}}, "급함": {"type": "noul", "noul": 0.9}}
        p = self.run_cli("run", self.data(["1,글,"]), self.server(script=lambda b: a))
        self.assertEqual(p.returncode, 0, p.stderr)
        row = self.sheet("결과")[0]
        self.assertEqual((row["팀"], row["급함"], row["점수"]), ('24"', "–", 0))
        with zipfile.ZipFile(self.dir / "out.xlsx") as z:
            formulas = re.findall(r"<f>([^<]*24[^<]*)</f>", z.read("xl/worksheets/sheet2.xml").decode())
        self.assertTrue(formulas and all('24""' in f.replace("&quot;", '"') for f in formulas))

    def test_connect_says_what_to_do(self):
        def go(server=None, key=""):
            env = {k: v for k, v in os.environ.items() if not k.startswith("TYPESAFE")} | {"TYPESAFE_API_KEY": key, "TYPESAFE_BASE_URL": server.url if server else "http://127.0.0.1:9"}
            p = subprocess.run([sys.executable, "-B", str(SCRIPT), "connect"], capture_output=True, text=True, env=env, timeout=60)
            return p.returncode, p.stdout + p.stderr
        code, text = go()
        self.assertTrue(code and "console.typesafe.ai/keys" in text)
        s = self.server(key="right")
        code, text = go(s, "wrong")
        self.assertTrue(code and "401" in text and "wrong" not in text)
        code, text = go(s, "right")
        self.assertEqual(code, 0, text)
        self.assertIn("연결됨", text)

    def test_pairs_finds_the_look_alikes_and_nothing_else(self):
        f = self.data(["1,㈜한빛전자,서울 금천구 가산로 1", "2,한빛 전자 주식회사,서울시 금천구 가산로 1", "3,동해수산,속초시 중앙로 15", "4,동해수산물유통,속초시 중앙로 15", "5,푸른약국,광주 북구 용봉로 77"], head="번호,이름,주소")
        p = subprocess.run([sys.executable, "-B", str(SKILL / "scripts/pairs.py"), str(f), "이름", "주소", "-o", str(self.dir / "p.csv")], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = [r.split(",") for r in (self.dir / "p.csv").read_text(encoding="utf-8-sig").splitlines()]
        self.assertEqual(rows[0][:4], ["왼쪽 행", "오른쪽 행", "왼쪽 이름", "왼쪽 주소"])
        self.assertEqual({(r[2], r[4]) for r in rows[1:]}, {("㈜한빛전자", "한빛 전자 주식회사"), ("동해수산", "동해수산물유통")})
        f = self.data(["0,한빛전자,서울 금천구 가산로 1"] * 60 + [f"{i},{chr(0xac00 + i * 53) * 4}상사,{chr(0xb000 + i * 31) * 5}로 {i}" for i in range(90)], head="번호,이름,주소")
        subprocess.run([sys.executable, "-B", str(SKILL / "scripts/pairs.py"), str(f), "이름", "주소", "-o", str(self.dir / "p.csv")], check=True, capture_output=True, timeout=60)
        rows = [r.split(",") for r in (self.dir / "p.csv").read_text(encoding="utf-8-sig").splitlines()][1:]
        self.assertEqual(len({x for r in rows if "한빛전자" in r for x in r[:2]}), 60)

    def test_standin_answers_are_marked_on_every_sheet_and_kept_apart(self):
        f = self.data(["1,택배 도착,", "2,카드 청구,"])
        p = self.run_cli("run", f, None, "--standin")
        self.assertIn("모의 결과", p.stdout)
        for name in xlsx.sheet_names(self.dir / "out.xlsx"):
            self.assertIn("모의 결과", str(xlsx.read(self.dir / "out.xlsx", name)[0][0][1]))
        s = self.server(script=lambda b: answers())
        self.run_cli("run", f, s)
        self.assertEqual(len(s.seen), 2)  # 모의 답을 실제 답으로 다시 쓰지 않는다


class JudgeTests(Base):
    def verdict(self, extra, a, name="팀"):
        d = json.loads(json.dumps(DEFINITION))
        for q, more in extra.items():
            d["questions"].setdefault(q, {}).update(more)
        self.write(d)
        return classify.judge(classify.load_definition(self.dir / "d.json"), a)[name]

    def test_threshold_hold_watch_fit_and_when(self):
        self.assertIsNone(self.verdict({}, answers()).why)
        self.assertIn("기준 80%", self.verdict({}, answers(p=0.7)).why)
        self.assertIsNone(self.verdict({"팀": {"auto": {"*": 0.9, "배송": 0.6}}}, answers(p=0.7)).why)
        self.assertIn("비슷함", self.verdict({}, answers(p=0.52)).why)
        self.assertIn("보류", self.verdict({}, answers("보류")).why)
        self.assertIn("결제 24%", self.verdict({"팀": {"watch": {"결제": 0.2}, "auto": 0.5}}, answers(p=0.7) | {"팀": {"choice": "배송", "confidence": 0, "probabilities": {"배송": 0.7, "결제": 0.24, "보류": 0.06}}}).why)
        fit = {"팀": {"fits": "맞음"}, "맞음": {"type": "noul", "instructions": "?"}}
        v = self.verdict(fit, answers() | {"맞음": {"type": "noul", "noul": 0.1}})
        self.assertEqual((v.text, v.second, v.why), ("해당 없음", "배송", None))
        self.assertIn("불확실", self.verdict(fit, answers() | {"맞음": {"type": "noul", "noul": 0.5}}).why)
        self.assertTrue(self.verdict({"급함": {"when": {"팀": "결제"}}}, answers(noul=0.5), "급함").skip)
        self.assertFalse(self.verdict({"급함": {"when": {"팀": "결제"}}}, answers(p=0.6, noul=0.05), "급함").skip)  # 앞 답도 확인 중
        self.assertIn("아니오 95%", self.verdict({"급함": {"watch": {"아니오": 0.9}}}, answers(), "급함").why)

    def test_a_watched_answer_the_model_is_sure_of_is_shown_and_counted(self):
        found = self.verdict({"팀": {"watch": {"배송": 0.2}}}, answers())
        self.assertTrue(found.found and found.held and "먼저 볼 답" in found.why)
        self.assertFalse(self.verdict({"팀": {"watch": {"배송": 0.2}}}, answers(p=0.7)).found)      # 자신이 없으면 확인 필요
        self.assertFalse(self.verdict({"팀": {"watch": {"결제": 0.02}}}, answers()).found)           # 다른 답을 골랐다
        d = json.loads(json.dumps(DEFINITION))
        d["questions"]["팀"]["watch"] = {"배송": 0.2}
        self.write(d)
        p = self.run_cli("run", self.data(["1,택배가 안 와요,"]), self.server(script=lambda body: answers()))
        self.assertIn("배송 1", p.stdout)
        self.assertEqual([(r["팀"], r["처리"]) for r in self.sheet("결과")], [("배송", "사람 확인")])
        self.assertIn("먼저 볼 답: 배송", self.sheet("사람이 볼 것")[0]["왜 봐야 하나"])

    def test_score_uses_confidence_and_counts_levels_above(self):
        q = {"위험": {"type": "score", "instructions": "?", "criteria": ["a", "b", "c", "d"], "names": ["없음", "낮음", "높음", "즉시"], "watch": {"높음": 0.3}}}
        score = lambda *p: answers() | {"위험": {"type": "score", "score": sum(i * x for i, x in enumerate(p)), "confidence": 0.7, "probabilities": {str(i): x for i, x in enumerate(p)}}}
        self.assertIsNone(self.verdict(q, score(0.8, 0.1, 0.05, 0.05), "위험").why)
        self.assertIn("높음 이상 35%", self.verdict(q, score(0.1, 0.55, 0.2, 0.15), "위험").why)


    def test_misspelled_names_are_reported_and_ignored(self):
        import contextlib, io
        d = json.loads(json.dumps(DEFINITION))
        d["questions"]["팀"] |= {"hold": ["보루"], "auto": {"배송 ": 0.5, "배숑": 0.9}, "watch": {"환불": 0.1}}
        d["questions"]["급함"]["when"] = {"팀": "택배"}
        self.write(d)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            q = classify.load_definition(self.dir / "d.json")["questions"]
        self.assertEqual([w for w in ("보루", "배숑", "환불", "택배") if f"‘{w}’" not in out.getvalue()], [])
        self.assertEqual((q["팀"]["auto"], q["팀"]["watch"], q["급함"]["when"]), ({"배송": 0.5}, {}, {}))


class InputTests(Base):
    def test_amounts_written_as_text_are_added(self):
        for text, n in (("286,000", 286000), ("-12,000", -12000), ("₩5,000", 5000), ("1,500원", 1500), ("(3,000)", -3000), ("△200", -200), ("12.5", 12.5), ("미정", None), ("1-2", None)):
            self.assertEqual(classify.won(text), n, text)
        self.write(DEFINITION | {"sum": "금액"})
        s = self.server(script=lambda b: answers())
        p = self.run_cli("run", self.data(['1,가,"286,000"', "2,나,₩5,000".replace("₩5,000", '"₩5,000"'), "3,다,미정", "4,라,"], head="번호,내용,금액"), s)
        self.assertIn("1칸(4행)", p.stdout)
        self.assertIn(291000, [v for _, cells in xlsx.read(self.dir / "out.xlsx", "요약")[0] for v in cells.values()])

    def test_csv_keeps_what_was_written(self):
        t = classify.load(self.data(["1,12.10,101", "2,3.1,102"], head="번호,날짜,호"), ["날짜"])
        self.assertEqual(t.rows[0][1], {"번호": 1, "날짜": "12.10", "호": 101})
        self.assertEqual(t.rows[1][1]["날짜"], "3.1")

    def test_odd_json_never_breaks_the_file(self):
        (self.dir / "o.jsonl").write_text('{"내용": "가", "값": NaN, "번호": 12345678901234567890}\n{"내용": 깨짐}\n["목록"]\n', encoding="utf-8")
        s = self.server(script=lambda b: answers())
        p = self.run_cli("run", self.dir / "o.jsonl", s)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = self.sheet("결과")
        self.assertEqual((rows[0]["번호"], "값" in rows[0], rows[1]["처리"]), ("12345678901234567890", False, "실패"))
        (self.dir / "w.json").write_text('{"rows": [{"내용": "가"}]}')
        self.assertEqual(classify.load(self.dir / "w.json").rows, [(1, {"내용": "가"})])

    def test_korean_csv_with_a_title_row_and_leading_zeros(self):
        f = self.dir / "k.csv"
        f.write_bytes("고객 문의 대장,,\n,,\n번호,내용,전화\n007,배송 문의,01012345678\n".encode("cp949"))
        t = classify.load(f, ["내용", "번호"])
        self.assertEqual(t.rows, [(4, {"번호": "007", "내용": "배송 문의", "전화": "01012345678"})])

    def test_written_workbook_reads_back_with_dates_and_merged_cells(self):
        import datetime as dt
        bk = xlsx.Book()
        s = bk.sheet("자료 & <표>")
        s.put(1, 1, "지점"), s.put(1, 2, "날짜"), s.put(1, 3, "값")
        s.merge(2, 1, 3, 1, "서울")
        s.put(2, 2, dt.datetime(2026, 12, 24), fmt="yyyy-mm-dd"), s.put(3, 3, 12.5, fmt="0.0")
        bk.save(self.dir / "b.xlsx")
        t = classify.load(self.dir / "b.xlsx", ["지점"])
        self.assertEqual(t.rows, [(2, {"지점": "서울", "날짜": dt.datetime(2026, 12, 24)}), (3, {"지점": "서울", "값": 12.5})])
        self.assertEqual(t.formats, {"값": "0.0"})

    def test_folder_of_mail_text_and_pictures(self):
        box = self.dir / "box"
        box.mkdir()
        (box / "a.eml").write_bytes("From: kim@a.kr\nSubject: =?utf-8?b?6rKs7KCB?=\nContent-Type: text/plain; charset=utf-8\n\n단가 문의".encode())
        (box / "b.txt").write_text("메모", encoding="utf-8")
        (box / "c.hwp").write_bytes(b"x")
        chunk = lambda k, b: struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 300, 300, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0" * 301 * 300)) + chunk(b"IEND", b"")
        (box / "d.png").write_bytes(png)
        self.write({k: v for k, v in DEFINITION.items() if k == "questions"})
        s = self.server()
        p = self.run_cli("run", box, s, "--workers", "1")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([r.get("처리") == "실패" for r in self.sheet("결과")], [False, False, True, False])
        self.assertEqual(json.loads(s.seen[0][1])["state"], {"제목": "견적", "보낸사람": "kim@a.kr", "내용": "단가 문의"})
        head, raw = s.seen[-1]
        body = json.loads(raw)
        self.assertEqual({k.lower(): v for k, v in head.items()}["typesafe-danger-zone-images"], "true")
        self.assertEqual(list(body["assets"]), [body["state"]["사진"]])


class CheckTests(Base):
    def test_accuracy_threshold_and_label_column_stays_home(self):
        rows = [f"{i},글 {i},,{'결제' if i in (3, 4) else '배송'}" for i in range(1, 41)]
        shaky = {"글 3": 0.6, "글 4": 0.97, "글 5": 0.72}
        s = self.server(script=lambda b: {k: v for k, v in answers(p=shaky.get(b["state"]["내용"], 0.96)).items() if k in b["questions"]})
        p = self.run_cli("check", self.data(rows, head="번호,내용,전화,정답_팀"), s)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("40행 중 38행 맞음 (95%)", p.stdout)
        self.assertIn("추천 기준 확률 0.80: 무작위 40행 중 38행(95%)", p.stdout)
        self.assertIn("‘결제’인데 ‘배송’으로 답함 2건 (4, 5행)", p.stdout)
        self.assertFalse(any("정답" in raw.decode() for _, raw in s.seen))
        self.assertEqual(len(s.seen), 80)  # 선택지를 뒤집어 한 번 더

    def test_label_sheet_goes_straight_into_check(self):
        f = self.data([f"{i},{chr(0xAC00 + i * 37)}{chr(0xB000 + i * 41)} 문의," for i in range(58)] + ["58,빠른 답변요,", "59,빠른답변요!!,"])
        self.run_cli("label", f, None, "-n", "25", out="l.xlsx")
        t = classify.load(self.dir / "l.xlsx", ["내용"])
        self.assertEqual(len(t.rows), 25)
        self.assertIn("정답_팀", xlsx.read(self.dir / "l.xlsx")[0][0][1].values())
        p = self.run_cli("label", f, None, out="l.xlsx")
        self.assertIn("l_2.xlsx", p.stdout)


    def test_too_few_rows_give_no_threshold_and_watched_misses_are_named(self):
        self.write({**DEFINITION, "questions": {"팀": {**DEFINITION["questions"]["팀"], "watch": {"결제": 0.3}, "words": {"결제": ["환급"]}}}})
        rows = [f"{i},글 {i}{' 환급' if i == 3 else ''},,{'결제' if i in (3, 4) else '배송'}" for i in range(1, 13)]
        s = self.server(script=lambda b: {"팀": answers(p=0.97)["팀"]})
        p = self.run_cli("check", self.data(rows, head="번호,내용,전화,정답_팀"), s)
        self.assertIn("표본 부족", p.stdout)
        self.assertNotIn("추천 기준 확률", p.stdout)
        self.assertIn("‘결제’ 2행: 모델이 0행, 낱말 목록이 1행을 잡거나 사람에게 넘김. 그냥 지나간 행 1개(5행)", p.stdout)
        self.assertFalse((self.dir / "d.check.json").exists())  # 모의 답은 확인으로 치지 않는다

    def test_label_adds_watched_rows_and_skips_near_copies(self):
        self.write({**DEFINITION, "questions": {"팀": {**DEFINITION["questions"]["팀"], "words": {"결제": ["두 번 청구"]}}}})
        body = ["빠른 답변요", "빠른답변요!!", "!!", "ㅠㅠ", "카드가 두 번 청구됐어요", "주소를 바꿔 주세요", "색이 달라요", "언제 와요", "설명서가 없네요", "문이 안 닫혀요"]
        f = self.data([f"{i},{t}," for i, t in enumerate(body * 3)])
        self.run_cli("label", f, None, "-n", "4", out="l.xlsx")
        rows = classify.load(self.dir / "l.xlsx", ["내용"]).rows
        self.assertEqual(sum("청구" in r["내용"] for _, r in rows), 1)
        self.assertEqual(sum(r["뽑은 까닭"] == "무작위" for _, r in rows), 4)
        self.assertLessEqual(sum("빠른" in r["내용"] for _, r in rows), 1)
        s = self.server(script=lambda b: answers("결제" if "주소" in b["state"]["내용"] else "배송", 0.6 if "주소" in b["state"]["내용"] else 0.95))
        self.run_cli("run", f, s)
        self.run_cli("label", f, s, "-n", "4", "--from", str(self.dir / "out.xlsx"), out="l2.xlsx")
        self.assertEqual(sum("주소" in r["내용"] for _, r in classify.load(self.dir / "l2.xlsx", ["내용"]).rows), 1)

    def test_dates_are_the_same_text_in_run_label_and_check(self):
        import datetime as dt
        bk = xlsx.Book()
        t = bk.sheet("문의")
        for c, (name, v, fmt) in enumerate((("접수일", dt.datetime(2026, 12, 1), "yyyy-mm-dd"), ("시각", dt.time(9, 30), "hh:mm"), ("내용", "배송 문의", None)), 1):
            t.put(1, c, name)
            t.put(2, c, v, fmt=fmt)
        bk.save(self.dir / "in.xlsx")
        self.write(DEFINITION | {"send": ["접수일", "시각", "내용"]})
        s = self.server()
        self.run_cli("run", self.dir / "in.xlsx", s)
        self.run_cli("label", self.dir / "in.xlsx", s, out="l.xlsx")
        rows = classify.load(self.dir / "l.xlsx", ["내용"]).rows
        want = {"접수일": "2026-12-01", "시각": "09:30", "내용": "배송 문의"}
        self.assertEqual({k: rows[0][1][k] for k in want}, want)
        self.assertEqual(json.loads(s.seen[0][1])["state"], want)


class ShippedFilesTests(Base):
    def test_every_sample_runs_labels_match_and_files_are_sound(self):
        for folder in sorted((SKILL / "samples").iterdir()):
            with self.subTest(folder.name):
                data, d = next(folder.glob("data.*")), classify.load_definition(folder / "definition.json")
                table = classify.load(data, d["send"])
                self.assertTrue(24 <= len(table.rows) <= 60)
                job = classify.Job(d, table, "x")
                self.assertEqual(set(job.labels), set(d["shown"]))
                for q, column in job.labels.items():
                    for no, row in table.rows:
                        if row.get(column) is not None:
                            self.assertIsNotNone(classify.normal(d["questions"][q], row[column]), (q, no, row[column]))
                for command in ("run", "check"):
                    out = self.dir / f"{folder.name}_{command}.xlsx"
                    p = subprocess.run([sys.executable, "-B", str(SCRIPT), command, str(data), str(folder / "definition.json"), "--standin", "-o", str(out)], capture_output=True, text=True)
                    self.assertEqual(p.returncode, 0, p.stderr)
                    self.sound(out)

    def sound(self, path):
        """겹친 병합, 없는 시트 참조처럼 엑셀이 복구를 묻는 실수가 없다."""
        from xml.etree import ElementTree as ET
        with zipfile.ZipFile(path) as z:
            self.assertEqual(len(z.namelist()), len(set(z.namelist())))
            for n in z.namelist():
                ET.fromstring(z.read(n))
                if not n.startswith("xl/worksheets/sheet"):
                    continue
                text, seen = z.read(n).decode(), set()
                for a, b, c, d in re.findall(r'<mergeCell ref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', text):
                    box = {(x, y) for x in range(xlsx._column(a), xlsx._column(c) + 1) for y in range(int(b), int(d) + 1)}
                    self.assertFalse(box & seen, (n, a, b))
                    seen |= box

    def test_curl_example_is_a_valid_request(self):
        body = json.loads(re.search(r"<<'JSON'\n(.*?)\nJSON", (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.S)[1])
        self.assertIsNone(standin.problem(body, {}))
        self.assertEqual(list(body["questions"]), ["department"])

    def test_paths_named_in_the_guides_exist(self):
        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for path in re.findall(r"`((?:scripts|references|samples)/[\w./-]+)`", doc.read_text(encoding="utf-8")):
                self.assertTrue((SKILL / path).exists(), (doc.name, path))


if __name__ == "__main__":
    unittest.main()
