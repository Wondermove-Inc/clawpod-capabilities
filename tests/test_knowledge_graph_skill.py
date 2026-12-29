"""knowledge-graph: documents in, facts with their sentences, joined names, answers, and nothing lost on the way."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/knowledge-graph"
sys.path.insert(0, str(SKILL / "scripts"))
from kglib import code, readers, search, text  # noqa: E402
from kglib.store import Finder, Graph  # noqa: E402

CONTRACT = """# 공급 계약서 GR-1

한빛물류 주식회사(Hanbit Logistics)(이하 "갑")와 주식회사 가온(이하 "을")은 계약을 체결한다.

제1조 (금액) 계약 금액은 3억 5천만 원으로 한다.

제2조 (물품) 을은 로봇 GX-1을 공급한다.

계약일: 2025년 3월 2일
"""
PARTS = "부품,제품,업체\n베어링 CB-12,GX-1,세라테크\n모터 NM-8,GX-1,누리모터스\n"
FACTS = """```
## p1
+ GR-1 공급 계약 | 계약 | GR-1
+ 한빛물류 | 회사 | Hanbit Logistics, 갑
GR-1 공급 계약 | 발주한 곳 | 한빛물류 | 2025-03-02 | 계약을 체결한다
GR-1 공급 계약 | 금액 | = 350,000,000원 | 2025-03-02 | 계약 금액은 3억 5천만 원
GR-1 공급 계약 | 물품 | GX-1 | | 로봇 GX-1을 공급
GR-1 공급 계약 | 위약금 | = 1억 원 | | 위약금은 일억 원으로 한다
갑 | 담당 | 김민수
## p2
베어링 CB-12 | 만드는 곳 | 세라테크
GX-1 | 쓰는 부품 | 베어링 CB-12
```"""


class KnowledgeGraph(unittest.TestCase):
    def setUp(self) -> None:
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.docs = self.root / "자료"
        self.docs.mkdir()
        (self.docs / "계약.md").write_text(CONTRACT, encoding="utf-8")
        (self.docs / "부품.csv").write_text(PARTS, encoding="utf-8")
        self.kg("add", "시험", str(self.docs))
        self.ids = {re.sub(r"\W", "", Path(r["name"]).name): r["id"] for r in self.graph().q("select p.id, d.name from passages p join docs d on d.id=p.doc")}

    def kg(self, *args: str, ok: bool = True) -> str:
        r = subprocess.run([sys.executable, str(SKILL / "scripts/kg.py"), *args], capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "KG_HOME": str(self.root / "그래프"), "PYTHONIOENCODING": "utf-8"})
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return r.stdout + r.stderr

    def graph(self) -> Graph:
        g = Graph(self.root / "그래프/시험")
        self.addCleanup(g.db.close)
        return g

    def learn(self, body: str = FACTS) -> str:
        body = body.replace("## p1\n", f"## p{self.ids['계약md']}\n").replace("## p2\n", f"## p{self.ids['부품csv']}\n")
        f = self.root / "x.facts"
        f.write_text(body, encoding="utf-8")
        return self.kg("learn", "시험", str(f))

    def test_facts_keep_their_sentence_and_doubtful_ones_are_named(self) -> None:
        out = self.learn()
        g = self.graph()
        facts = {(r["subject"], r["relation"]): r for r in g.q("select * from fact")}
        self.assertEqual(facts[("GR-1 공급 계약", "금액")]["number"], 350_000_000)
        self.assertIn("근거 문장을 원문에서 못 찾은 사실 1개", out)
        self.assertIn("위약금", out)
        self.assertIn('"갑" 대신 실제 이름', out)
        self.assertEqual(g.lookup("갑"), [])
        self.assertEqual(g.lookup("Hanbit Logistics Co., Ltd.")[0]["name"], "한빛물류")
        quote = g.one("select quote from evidence e join facts f on f.id=e.fact where relation='만드는 곳'")
        self.assertIn("세라테크", quote)

    def test_a_chain_over_two_documents_is_found_and_answers_carry_sources(self) -> None:
        self.learn()
        out = self.kg("path", "시험", "세라테크", "한빛물류")
        self.assertRegex(out.splitlines()[0], "세라테크 → 베어링 CB-12 → GX-1 → GR-1 공급 계약 → 한빛물류")
        self.assertIn("부품.csv", out)
        self.assertIn("베어링 CB-12", self.kg("find", "시험", "세라테크가 멈추면?"))
        self.assertIn("350,000,000", self.kg("sql", "시험", "select sum(number) from fact where relation='금액'"))
        self.assertIn("fact(id, subject", self.kg("sql", "시험", "select nothing from fact", ok=False))
        self.kg("sql", "시험", "delete from facts", ok=False)
        self.assertEqual(self.graph().one("select count(*) from facts"), 6)

    def test_learning_twice_changes_nothing(self) -> None:
        self.learn()
        before = [tuple(r) for r in self.graph().q("select * from fact")]
        self.learn()
        self.assertEqual(before, [tuple(r) for r in self.graph().q("select * from fact")])

    def test_a_name_the_document_itself_explains_is_joined(self) -> None:
        out = self.learn("## p2\n+ Hanbit Logistics | 회사\nHanbit Logistics | 산 것 | GX-1\n+ 김민수 | 사람\n## p1\n+ 한빛물류 | 회사 | Hanbit Logistics\n+ 박서준 | 사람 | 김민수\n한빛물류 | 산 것 | GX-1\n")
        g = self.graph()
        self.assertIn("한빛물류 = Hanbit Logistics", out)
        self.assertEqual([tuple(r) for r in g.q("select subject, sources from fact")], [("한빛물류", 2)])
        self.assertEqual(g.one("select count(*) from things where kind='사람'"), 2)

    def test_join_split_and_undo(self) -> None:
        self.learn("## p1\n한빛물류 | 담당 | 김민수\n가온 | 구매 담당 | 김민수\nHBL | 대표 | 박서준\n")
        f = self.root / "fix.txt"
        f.write_text("한빛물류 <= HBL\n관계: 구매 담당 => 구매를 맡은 사람\n", encoding="utf-8")
        self.kg("fix", "시험", str(f))
        g = self.graph()
        self.assertEqual({r["subject"] for r in g.q("select subject from fact where object='박서준'")}, {"한빛물류"})
        fid = g.one("select id from fact where relation='구매를 맡은 사람'")
        f.write_text(f"f{fid} @ 김민수 => 김민수 (가온)\n", encoding="utf-8")
        self.kg("fix", "시험", str(f))
        self.assertEqual({r["object"] for r in self.graph().q("select object from fact where relation in ('담당', '구매를 맡은 사람')")}, {"김민수", "김민수 (가온)"})
        self.kg("undo", "시험")
        self.assertEqual({r["object"] for r in self.graph().q("select object from fact where relation in ('담당', '구매를 맡은 사람')")}, {"김민수"})

    def test_a_changed_document_keeps_what_still_stands(self) -> None:
        self.learn()
        (self.docs / "계약.md").write_text(CONTRACT, encoding="utf-8")
        self.assertIn("그대로 2", self.kg("add", "시험", str(self.docs)))
        (self.docs / "부품.csv").write_text(PARTS.replace("세라테크", "태성금속"), encoding="utf-8")
        self.assertIn("바뀐 문서 1", self.kg("add", "시험", str(self.docs)))
        g = self.graph()
        self.assertEqual(g.one("select count(*) from fact where relation='만드는 곳'"), 0)
        self.assertEqual(g.one("select count(*) from fact where relation='금액'"), 1)
        self.kg("remove", "시험", "계약.md")
        self.assertEqual(self.graph().one("select count(*) from facts"), 0)
        self.assertEqual(self.graph().one("select count(*) from look_facts"), 0)

    def test_reading_files_carry_rules_plan_and_known_names(self) -> None:
        self.learn("## p1\n+ 한빛물류 | 회사 | Hanbit Logistics\n한빛물류 | 하는 일 | = 물류\n")
        (self.root / "plan.md").write_text("관계\n- 금액 (계약 → = 값) [하나]\n", encoding="utf-8")
        self.kg("plan", "시험", str(self.root / "plan.md"))
        self.kg("read", "시험", "--again", "--batches", "3")
        sheets = sorted((self.root / "그래프/시험/read").glob("*.md"))
        self.assertIn("[하나]", sheets[-1].read_text(encoding="utf-8"))
        self.assertIn(str(sheets[-1].with_suffix(".facts").resolve()), sheets[-1].read_text(encoding="utf-8"))
        self.assertIn("한빛물류 (회사)", "".join(self.kg("read", "시험", "--passages", f"p{self.ids['계약md']}")))

    def test_map_is_one_file_and_text_cannot_break_out(self) -> None:
        self.learn("## p1\n한빛물류 | 메모 | = </script><b>x\n한빛물류 | 거래 | 가온\n가온 | 거래 | GX-1\n")
        self.kg("map", "시험")
        html = (self.root / "그래프/시험/지식그래프.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("</script>"), 1)
        self.assertNotRegex(html, r"https?://")
        data = json.loads(re.search(r"const D = (.*);\n", html).group(1))
        self.assertEqual(len(data["nodes"]), 3)

    def test_clashes_are_told_from_changes(self) -> None:
        self.learn("## p1\n가온 | 매출 | = 3억 원 | 2024-01\n가온 | 매출 | = 4억 원 | 2025-01\n가온 | 직원 | = 30명\n가온 | 직원 | = 45명\n")
        found = {(r, same) for same, _, r, _ in search.clashes(search.Net(self.graph()))}
        self.assertEqual(found, {("매출", False), ("직원", True)})

    def test_one_value_in_two_spellings_is_one_fact_and_now_is_the_latest(self) -> None:
        self.learn("## p1\n가온 | 금액 | = 3억 5천만 원\n가온 | 금액 | = 350,000,000원 | 2025-03-02\n가온 | 금액 | = 4억 원 | 2025-05-01\n가온 | 금액 | = 9억 원 | 2025-06-01 | | 계획\n")
        self.assertIn("\n400,000,000 | 1\n", self.kg("sql", "시험", "select sum(number), count(*) from now where relation='금액'"))
        g = self.graph()
        self.assertEqual(g.one("select count(*) from fact where nature=''"), 2)
        (self.root / "plan.md").write_text("- 발주한 곳 (계약 → 회사) [하나], 금액 (계약 → = 값) [하나]: 때는 계약일\n", encoding="utf-8")
        self.kg("plan", "시험", str(self.root / "plan.md"))
        self.assertIn("(계획)", self.kg("review", "시험").split("확정된 답과 다른")[1])
        (self.root / "fix.txt").write_text(f"성격: f{g.one('select id from fact where number=900000000')} => 사실\n", encoding="utf-8")
        self.kg("fix", "시험", str(self.root / "fix.txt"))
        self.assertEqual(self.graph().one("select number from now where relation='금액'"), 900_000_000)

    def test_the_row_of_a_table_that_names_both_is_the_source(self) -> None:
        (self.docs / "부품2.csv").write_text("부품,제품\n라이다 LM,GX-1\n라이다 LM,GX-2\n모터 NM,GX-1\n", encoding="utf-8")
        self.kg("add", "시험", str(self.docs))
        p = self.graph().one("select p.id from passages p join docs d on d.id=p.doc where d.name='자료/부품2.csv'")
        out = self.learn(f"## p{p}\nGX-2 | 쓰는 부품 | 라이다 LM | | 부품: 라이다 LM\nGX-2 | 쓰는 부품 | 모터 NM | | 부품: 모터 NM\n")
        quotes = {r["o"]: (r["quote"], r["found"]) for r in self.graph().q("select f.object o, e.quote, e.found from fact f join evidence e on e.fact=f.id")}
        self.assertEqual(quotes["라이다 LM"], ("부품: 라이다 LM · 제품: GX-2", 1))
        self.assertEqual(quotes["모터 NM"][1], 0, out)

    def test_a_wrong_passage_number_is_put_right_and_facts_beat_company_in_a_text(self) -> None:
        out = self.learn("## p2\nGR-1 | 금액 | = 3억 5천만 원 | | 계약 금액은 3억 5천만 원\n가온 | 산 것 | 모터 NM-8\n모터 NM-8 | 만드는 곳 | 누리모터스\n누리모터스 | 다툰 곳 | 한빛물류\n가온 | 아는 곳 | 한빛물류회\n")
        self.assertNotIn("금액 → 3억", out)
        self.assertEqual(self.graph().one("select passage from evidence e join facts f on f.id=e.fact where relation='금액'"), self.ids["계약md"])
        self.assertNotIn("함께 나올 뿐", self.kg("path", "시험", "가온", "한빛물류"))

    def test_what_differs_stays_apart(self) -> None:
        self.learn("## p1\n" + "".join(f"가온 | 기한{i} | = {a} | 2025-01\n가온 | 기한{i} | = {b} | 2025-01\n" for i, (a, b) in enumerate([("3~5일", "3~7일"), ("1.2.3", "2.2.3"), ("3시 30분", "3시 45분")])))
        self.assertEqual(self.graph().one("select count(*) from facts"), 6)
        for a, b in [("Clause 1.1", "Clause 11"), ("C++", "C#"), ("C++", "C"), ("v1.0", "v10"), ("제조물책임", "제조물"), ("손해배상 책임", "손해배상"), ("사무실 이사", "사무실"), ("변호사 선임", "변호사")]:
            self.assertNotEqual(text.key(a), text.key(b), (a, b))
        self.assertEqual(text.key("김민수 팀장"), text.key("김민수"))
        self.assertEqual(text.key("GR-2025-001"), text.key("gr 2025 001"))

    def test_a_first_name_two_people_share_points_to_neither(self) -> None:
        (self.docs / "글.txt").write_text("Sam said no.", encoding="utf-8")
        self.learn("## p1\n+ Sam Altman | 사람 | Sam\n+ Sam Bankman-Fried | 사람 | Sam\nSam Altman | 안 사이 | Sam Bankman-Fried\n")
        self.kg("add", "시험", str(self.docs))
        self.assertEqual(self.graph().one("select count(*) from mentions m join passages p on p.id=m.passage where p.text like 'Sam said%'"), 0)
        (self.root / "fix.txt").write_text("별명 빼기: Sam @ Sam Altman\n", encoding="utf-8")
        self.assertIn("뺀 별명 1", self.kg("fix", "시험", str(self.root / "fix.txt")))
        self.assertEqual([r["name"] for r in self.graph().lookup("Sam")], ["Sam Bankman-Fried"])

    def test_t1_in_a_document_is_a_name_not_a_number(self) -> None:
        self.learn("## p1\n가온 | 설치 장소 | T1\n가온 | 산 것 | 고객\n+ 고객 | 회사\n")
        self.assertEqual([r["object"] for r in self.graph().q("select object from fact")], ["T1"])
        self.assertEqual(self.graph().one("select count(*) from things"), 2)

    def test_remove_takes_only_the_document_that_is_meant(self) -> None:
        other = self.root / "메일"
        other.mkdir()
        for f in (self.docs / "GR-1.md", self.docs / "GR-10.md", other / "GR-1.md"):
            f.write_text(f"내용 {f}", encoding="utf-8")
        self.kg("add", "시험", str(self.docs), str(other))
        self.assertIn("빼지 않았습니다", self.kg("remove", "시험", "GR-1.md"))
        self.assertIn("뺀 문서: 메일/GR-1.md", self.kg("remove", "시험", "메일/GR-1.md"))
        self.assertEqual({r["name"] for r in self.graph().q("select name from docs where name like '%GR-%'")}, {"자료/GR-1.md", "자료/GR-10.md"})

    def test_undo_never_takes_later_work_and_a_second_facts_file_counts(self) -> None:
        (self.root / "fix.txt").write_text("관계: 없음 => 있음\n", encoding="utf-8")
        self.kg("fix", "시험", str(self.root / "fix.txt"))
        self.learn()
        self.assertIn("되돌릴 것이 없습니다", self.kg("undo", "시험", ok=False))
        read = self.root / "그래프/시험/read"
        read.mkdir(exist_ok=True)
        for who in ("김민수", "박서준"):
            (read / "0001.facts").write_text(f"## p{self.ids['계약md']}\n가온 | 담당 | {who}\n", encoding="utf-8")
            self.kg("learn", "시험")
        self.assertEqual(self.graph().one("select count(*) from fact where relation='담당'"), 2)

    def test_now_knows_the_date_of_the_document_and_leaves_lists_alone(self) -> None:
        (self.docs / "메일.txt").write_text("날짜: 2025-06-01\n담당은 박지영입니다", encoding="utf-8")
        self.kg("add", "시험", str(self.docs))
        (self.root / "plan.md").write_text("- 담당 (회사 → 사람) [하나]\n", encoding="utf-8")
        self.kg("plan", "시험", str(self.root / "plan.md"))
        p = self.graph().one("select id from passages order by id desc limit 1")
        self.learn(f"## p1\n가온 | 담당 | 김민수 | 2025-03-02\n가온 | 산 것 | GX-1 | 2025-01\n가온 | 산 것 | GX-2 | 2025-02\n## p{p}\n가온 | 담당 | 박지영\n")
        self.assertEqual({r["object"] for r in self.graph().q("select object from now")}, {"박지영", "GX-1", "GX-2"})

    def test_numbers_dates_and_names(self) -> None:
        for s, n in {"3억 5천만 원": 350e6, "금 삼억오천만원정": 350e6, "△1,200": -1200, "$3.2 million": 3.2e6, "1.2조": 1.2e12, "12.5%": 12.5, "없음": None, "5 m": 5, "5M 케이블": None, "$5M": 5e6, "만 60세": 60, "제12조": 12, "이천 공장": None, "이천 명": 2000, "150만": 1.5e6, "1억2,000만 원": 1.2e8}.items():
            self.assertEqual(text.number(s), n, s)
        self.assertEqual(text.same("3억 5천만 원"), text.same("350,000,000원 (부가세 별도)"))
        self.assertNotEqual(text.same("350,000,000원"), text.same("350,000,001원"))
        self.assertEqual(text.period("2025.3.2~2025.9"), ("2025-03-02", "2025-09"))
        self.assertEqual(text.date("'25. 3. 2."), "2025-03-02")
        for s, d in {"2025년 3분기": "2025-07", "20250302": "2025-03-02", "March 2, 2025": "2025-03-02", "2 Mar 2025": "2025-03-02", "October 2023": "2023-10"}.items():
            self.assertEqual(text.date(s), d, s)
        self.assertEqual(text.period("2024년 12월 31일까지"), ("", "2024-12-31"))
        self.assertEqual(text.period("2025년 3월부터 5월까지"), ("2025-03", "2025-05"))
        self.assertEqual(text.sentences("납기는 2023. 10. 5. 이다. 끝."), ["납기는 2023. 10. 5. 이다.", "끝."])
        self.assertEqual(text.period("2025-03-02~05"), ("2025-03-02", "2025-03-05"))
        self.assertEqual(text.key("㈜한빛 정보"), text.key("한빛정보 주식회사"))
        self.assertNotEqual(text.key("1차 계약"), text.key("2차 계약"))
        found = [t for _, t in Finder([("한빛", 1), ("한빛물류", 2), ("AI", 3)])("한빛물류가 said 새한빛 AI를")]
        self.assertEqual(found, [2, 3])

    def test_files_of_many_kinds(self) -> None:
        a = "http://schemas.openxmlformats.org/drawingml/2006/main"
        with zipfile.ZipFile(self.root / "d.pptx", "w") as z:
            z.writestr("ppt/slides/slide1.xml", f'<s xmlns:a="{a}"><a:p><a:r><a:t>분기 실적</a:t></a:r></a:p></s>')
        with zipfile.ZipFile(self.root / "h.hwpx", "w") as z:
            z.writestr("Contents/section0.xml", '<s xmlns:hp="x"><hp:p><hp:run><hp:t>사업 개요</hp:t></hp:run></hp:p></s>')
        (self.root / "m.eml").write_bytes("From: a@x.example\nTo: b@x.example\nSubject: hi\nDate: Tue, 02 Dec 2025 09:00:00 +0900\nContent-Type: text/plain; charset=utf-8\n\n담당이 바뀝니다".encode())
        (self.root / "k.txt").write_bytes("옛 문서입니다".encode("cp949"))
        self.assertEqual(readers.read(self.root / "d.pptx")[0][0][::2], ("슬라이드 1", "분기 실적"))
        self.assertEqual(readers.read(self.root / "h.hwpx")[0][0][2], "사업 개요")
        body, when, _ = readers.read(self.root / "m.eml")
        self.assertEqual(when, "2025-12-02")
        self.assertIn("담당이 바뀝니다", body[0][2])
        self.assertEqual(readers.read(self.root / "k.txt")[0][0][2], "옛 문서입니다")
        long = readers.parts("가나다라마바사. " * 900)
        self.assertEqual(re.sub(r"\s", "", "".join(p[2] for p in long)), "가나다라마바사." * 900)
        self.assertEqual(len(readers.rows([["이름", "값"], *[[f"n{i}", "가" * 40] for i in range(100)]])[0][2].split("\n")) > 5, True)

    def test_one_bad_file_does_not_stop_the_rest(self) -> None:
        (self.docs / "깨짐.xlsx").write_bytes(b"no")
        (self.docs / "사진.png").write_bytes(b"\x89PNG")
        (self.docs / "새 글.txt").write_text("새 글입니다", encoding="utf-8")
        out = self.kg("add", "시험", str(self.docs))
        self.assertIn("새 문서 1", out)
        self.assertIn("clawpod-ocr", out)

    def repo(self) -> None:
        for name, body in {
            "api/index.ts": "import { Hono } from 'hono';\nimport orders from './routes/orders';\nconst app = new Hono();\napp.route('/api/orders', orders);\n",
            "api/routes/orders.ts": "import { Hono } from 'hono';\nimport { createOrder } from '../services/order';\nconst orders = new Hono();\norders.post('/:id/pay', async (c) => {\n  return c.json(await createOrder(c.req.param('id')));\n});\nexport default orders;\n",
            "api/services/order.ts": "import { chargeCard as pay } from './pay';\nexport async function createOrder(id: string): Promise<{ ok: Order }> {\n  await db.query(`insert into orders (id) values ($1)`, [id]);\n  // chargeOld(id)\n  return pay(id);\n}\n",
            "api/services/pay.ts": "export const chargeCard = async (id: string) => {\n  return id;\n};\nexport class Order {}\n",
            "api/tests/order.test.ts": "import { createOrder } from '../services/order';\ntest('x', () => { createOrder('1'); });\n",
            "web/pay-button.tsx": "export function PayButton({ id }) {\n  const go = () => fetch(`/api/proxy/api/orders/${id}/pay`, { method: 'POST' });\n  return <button onClick={go} />;\n}\n",
            "db/1.sql": "create table users (id text);\ncreate table orders (id text, user_id text references users(id));\n",
            "docs/결정.md": "# 결정\n\nchargeCard는 두 번 부르지 않는다. 중복 결제 사고 때문이다.\n",
        }.items():
            f = self.root / "shop" / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")
        self.kg("add", "가게", str(self.root / "shop"))

    def test_a_change_in_code_is_followed_to_the_address_and_the_screen(self) -> None:
        self.repo()
        out = self.kg("impact", "가게", "chargeCard")
        for part in ("createOrder (api/services/order.ts) — 부름 → chargeCard", "POST /api/orders/{}/pay", "PayButton (web/pay-button.tsx)", "api/tests/order.test.ts"):
            self.assertIn(part, out)
        self.assertIn("createOrder", self.kg("impact", "가게", "orders"))
        flow = self.kg("flow", "가게", "PayButton").splitlines()
        self.assertEqual([x.split(" (")[0].strip() for x in flow[:5]], ["PayButton", "⇒ POST /api/orders/{}/pay", "→ createOrder", "→ chargeCard", "▤ orders"])
        db = Graph(self.root / "그래프/가게")
        self.addCleanup(db.db.close)
        self.assertEqual([tuple(r) for r in db.q("select subject, object from fact where relation='가리키는 표'")], [("orders", "users")])
        self.assertEqual(db.one("select count(*) from fact where object like 'Order (%' and relation='부름'"), 0)      # Promise<Order> is no call
        self.assertEqual(db.one("select d.name from mentions m join things t on t.id=m.thing join passages p on p.id=m.passage join docs d on d.id=p.doc where t.name like 'chargeCard%'"), "shop/docs/결정.md")

    def test_changed_code_is_read_again_and_nothing_else_moves(self) -> None:
        self.repo()
        db = Graph(self.root / "그래프/가게")
        self.addCleanup(db.db.close)
        p = db.one("select p.id from passages p join docs d on d.id=p.doc where d.name like '%결정.md'")
        charge = db.one("select name from things where name like 'chargeCard%'")
        (self.root / "y.facts").write_text(f"## p{p}\n중복 결제 사고 | 바꾼 것 | {charge}\n", encoding="utf-8")
        self.kg("learn", "가게", str(self.root / "y.facts"))
        (self.root / "shop/api/services/order.ts").write_text("export function createOrder() { return 1; }\n", encoding="utf-8")
        self.kg("add", "가게", str(self.root / "shop"))
        self.assertEqual(db.one("select count(*) from fact where relation='부름' and object like 'chargeCard%'"), 0)
        self.assertEqual(db.one("select count(*) from fact where relation='바꾼 것' and object=?", charge), 1)

    def add_code(self, name: str, files: dict[str, str]) -> Graph:
        for f, body in files.items():
            f = self.root / name / f
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")
        self.added = self.kg("add", name, str(self.root / name))
        g = Graph(self.root / "그래프" / name)
        self.addCleanup(g.db.close)
        return g

    def test_odd_source_neither_vanishes_nor_hangs(self) -> None:
        g = self.add_code("odd", {
            "long.py": f"ALLOWED = '{'example.com,' * 60}'\ndef send_mail():\n    pass\ndef notify_user():\n    return send_mail()\n",
            "bad.py": "print 'x'\n", "blob.kt": 'val x = """\n' + "a" * 60000 + '\n"""\nfun first() { second() }\nfun second() { }\n',
            "in/side/er.py": "def bill_customer():\n    pass\n"})
        self.assertIn("문법 오류", self.added)
        self.assertEqual({(r["subject"].split(" (")[0], r["object"].split(" (")[0]) for r in g.q("select * from fact where relation='부름'")}, {("notify_user", "send_mail"), ("first", "second")})
        nested = self.root / "odd/in/side"
        subprocess.run(["git", "init", "-q", str(self.root / "odd")], check=True)
        subprocess.run(["git", "init", "-q", str(nested)], check=True)
        self.assertIn(nested / "er.py", {Path(x) for x in readers.files([self.root / "odd"])})
        loop = self.root / "loop"
        loop.mkdir()
        (loop / "a.txt").write_text("a", encoding="utf-8")
        (loop / "l1").symlink_to(loop)
        (loop / "l2").symlink_to(loop)
        self.assertEqual(len(list(readers.files([loop]))), 1)

    def test_links_of_pages_are_no_requests_and_clients_no_servers(self) -> None:
        g = self.add_code("web", {
            "app.ts": "import express from 'express';\nconst app = express();\napp.get('/orders', (q, r) => r.json(1));\n",
            "client.ts": "export const api = axios.create({});\nexport function loadOrders() { return api.get('/orders'); }\n",
            "nav.tsx": "export function Nav() { return <Link href=\"/orders\">x</Link>; }\n", "log.ts": "export function dir() { return '/orders'; }\n"})
        self.assertEqual({(r["subject"].split(" (")[0].split("/")[-1], r["relation"], r["nature"]) for r in g.q("select * from fact where object='GET /orders'")},
                         {("app.ts", "받는 주소", ""), ("loadOrders", "부르는 주소", ""), ("dir", "부르는 주소", "추측")})

    def test_foreign_keys_without_semicolons_and_ordinary_words(self) -> None:
        g = self.add_code("db", {
            "a.sql": "CREATE TABLE users (id int)\nGO\nCREATE TABLE orders (id int)\nGO\nCREATE TABLE audit_log (id int)\nGO\nALTER TABLE users ADD note varchar(10)\nGO\nALTER TABLE audit_log ADD CONSTRAINT fk FOREIGN KEY (id) REFERENCES orders(id)\nGO\n",
            "n.md": "Customer requests a refund, users react badly and orders are late, says the audit_log.\n", "d.py": "import requests\n"})
        self.assertEqual([(r["subject"], r["object"]) for r in g.q("select * from fact where relation='가리키는 표'")], [("audit_log", "orders")])
        self.assertEqual([r["name"] for r in g.q("select t.name from mentions m join things t on t.id=m.thing")], ["audit_log"])

    def test_corrections_of_code_outlive_the_next_add(self) -> None:
        g = self.add_code("fix", {"a.py": "def low():\n    pass\ndef mid():\n    low()\ndef top():\n    mid()\n"})
        fid = g.one("select id from fact where relation='부름' and object like 'low%'")
        (self.root / "f.txt").write_text(f"이름: mid (fix/a.py) => 가운데 일\n지우기: f{fid}\n", encoding="utf-8")
        self.kg("fix", "fix", str(self.root / "f.txt"))
        self.add_code("fix", {"a.py": "# new\ndef low():\n    pass\ndef mid():\n    low()\ndef top():\n    mid()\n"})
        self.assertEqual([(r["subject"].split(" (")[0], r["object"]) for r in g.q("select * from fact where relation='부름'")], [("top", "가운데 일")])

    def test_calls_in_many_languages(self) -> None:
        for name, body, caller, callee in [
            ("a.py", "import os\nclass Cart:\n    def total(self):\n        return self.tax(1)\n    def tax(self, x):\n        return os.path.join(x)\n", "Cart.total", "Cart.tax"),
            ("A.java", "public class Cart {\n  private int total(List<Item> a) {\n    return addTax(1);\n  }\n  static int addTax(int x) { return x; }\n}\n", "Cart.total", "Cart.addTax"),
            ("a.go", "package cart\nfunc (c *Cart) Total(a int) int {\n\treturn addTax(a)\n}\nfunc addTax(a int) int { return a }\n", "Cart.Total", "addTax"),
            ("a.rs", "impl Cart {\n    pub fn total(&self) -> i32 {\n        add_tax(1)\n    }\n}\nfn add_tax(x: i32) -> i32 { x }\n", "Cart.total", "add_tax"),
            ("A.kt", "class Cart {\n  fun total(a: Int): Int {\n    return addTax(a)\n  }\n  private fun addTax(a: Int) = a\n}\n", "Cart.total", "Cart.addTax"),
            ("a.php", "<?php\nclass Cart {\n  public function total($a) {\n    return $this->addTax($a);\n  }\n  function addTax($a) { return $a; }\n}\n", "Cart.total", "Cart.addTax"),
            ("a.rb", "class Cart\n  def total(a)\n    add_tax(a)\n  end\n  def add_tax(a)\n    a\n  end\nend\n", "Cart.total", "Cart.add_tax"),
            ("A.cs", "public class Cart {\n  public async Task<int> Total(int a) {\n    return AddTax(a);\n  }\n  int AddTax(int a) { return a; }\n}\n", "Cart.Total", "Cart.AddTax"),
            ("a.cpp", "int addTax(int a) {\n  return a;\n}\nint Cart::total(int a) {\n  return addTax(a);\n}\n", "Cart.total", "addTax"),
            ("a.swift", "class Cart {\n  func total(_ a: Int) -> Int {\n    return addTax(a)\n  }\n  func addTax(_ a: Int) -> Int { return a }\n}\n", "Cart.total", "Cart.addTax"),
        ]:
            with self.subTest(name):
                calls = {(s[1], o[1]) for s, r, o, *_ in code.structure([code.Source(name, body)]) if r == "부름"}
                self.assertEqual(calls, {(f"{caller} ({name})", f"{callee} ({name})")})

    def test_nothing_is_left_out_of_a_scan_and_documents_open_whole(self) -> None:
        self.assertIn("문장 1개, 문서 1개", self.kg("scan", "시험", "세라테크"))
        self.assertIn("제2조", self.kg("open", "시험", "계약"))
        self.learn()
        (self.docs / "계약 메모.md").write_text("한빛물류 한빛물류 한빛물류 건은 가온이 맡는다.", encoding="utf-8")
        (self.docs / "로봇 메모.md").write_text("GX-1 GX-1 GX-1 개발은 가온이 한다.", encoding="utf-8")
        self.kg("add", "시험", str(self.docs))
        ids = {r["name"]: r["id"] for r in self.graph().q("select p.id, d.name from passages p join docs d on d.id=p.doc")}
        self.learn(f"## p{ids['자료/계약 메모.md']}\n가온 | 맡은 일 | 한빛물류\n## p{ids['자료/로봇 메모.md']}\n가온 | 개발 | GX-1\n")
        self.assertIn("- 가온", self.kg("common", "시험", "한빛물류", "GX-1"))
        self.assertIn("자료/계약.md", self.kg("find", "시험", "한빛물류 계약 금액"))


if __name__ == "__main__":
    unittest.main()
