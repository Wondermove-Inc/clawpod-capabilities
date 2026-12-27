from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "diagram"
NODE = shutil.which("node")
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

SOURCE = """{ kind: 'process', title: '구매 절차', steps: `
요청 부서
  요청 = (구매 요청)
  검수 = 물품 검수
구매팀
  견적 = 견적 비교 | 3곳
  금액 = <500만 원 이상?>
  발주 = *발주
재무팀
  예산 = 예산 확인`, links: `
요청 => 견적 => 금액
금액 > 예산: 예
예산 > 발주
금액 => 발주: 아니오
발주 => 검수` }"""


def node(code: str) -> str:
    r = subprocess.run([NODE, "-e", f"const k = require({json.dumps(str(SKILL / 'kit'))});\n{code}"], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return r.stdout


class PackageTests(unittest.TestCase):
    def test_metadata_links_and_previews(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        description = re.search(r'^description: "(.*)"$', text, re.M)[1]
        meta = json.loads((SKILL / "capability.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["description"], description)
        self.assertTrue(description.startswith("Use when"))
        self.assertLessEqual(len(description), 240)
        for doc in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for link in re.findall(r"\]\((?!https?:)([^)#]+)", doc.read_text(encoding="utf-8")):
                self.assertTrue((doc.parent / link).exists(), f"{doc.name}: {link}")
        for row in re.findall(r"^\| .*\]\(references/\w+\.md\) \| (.*?) \| (.*?) \|$", text, re.M):
            for sample in re.findall(r"`(\w+)`", row[1]):
                self.assertTrue((SKILL / "samples" / f"{sample}.js").exists(), sample)
                self.assertTrue((SKILL / "references" / "previews" / f"{sample}.jpg").exists(), sample)


@unittest.skipUnless(NODE, "node is not installed")
class KitTests(unittest.TestCase):
    def test_kinds_named_in_skill_exist_and_samples_load(self) -> None:
        kinds = set(json.loads(node("console.log(JSON.stringify(Object.keys(k.KINDS)))")))
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for row in re.findall(r"^\| .*\]\(references/\w+\.md\) \| (.*?) \| (.*?) \|$", text, re.M):
            for kind in re.findall(r"`(\w+)`", row[0]):
                self.assertIn(kind, kinds)
        out = node(f"for (const f of require('fs').readdirSync({json.dumps(str(SKILL / 'samples'))}).filter((n) => n.endsWith('.js'))) for (const s of [].concat(require({json.dumps(str(SKILL / 'samples'))} + '/' + f))) if (!s.draw && !k.KINDS[s.kind]) console.log(f, s.kind);")
        self.assertEqual(out.strip(), "")

    def test_lines_keep_off_boxes_and_words_and_nothing_is_lost(self) -> None:
        got = json.loads(node(f"""
const {{ measure }} = require({json.dumps(str(SKILL / 'kit' / 'line.js'))}), {{ check }} = require({json.dumps(str(SKILL / 'kit' / 'check.js'))});
const S = k.scene({SOURCE})[0]; console.log(JSON.stringify({{ m: measure(S), notes: check(S), links: S.links.map((l) => [l.a, l.b, l.pts.length]) }}));"""))
        self.assertEqual(got["m"]["overlap"], 0)
        self.assertEqual(got["m"]["crossings"], 0)
        self.assertEqual(got["notes"], [])
        self.assertEqual(len(got["links"]), 6)

    def test_it_sources_are_read(self) -> None:
        sql = "CREATE TABLE grade (id INT PRIMARY KEY, name VARCHAR(20));\nCREATE TABLE `member` (`id` BIGINT NOT NULL, grade_id INT, PRIMARY KEY (`id`), CONSTRAINT f FOREIGN KEY (grade_id) REFERENCES grade(id)) COMMENT='회원';"
        got = json.loads(node(f"console.log(JSON.stringify(k.from({json.dumps(sql)})))"))
        self.assertEqual(got["kind"], "erd")
        self.assertIn("member | 회원\n  *id | BIGINT\n  grade_id > grade | INT", got["tables"])
        flow = json.loads(node(f"console.log(JSON.stringify(k.from({json.dumps('flowchart LR' + chr(10) + 'A([시작]) --> B{재고?}' + chr(10) + 'B -->|예| C[포장]' + chr(10) + 'B -.->|아니오| D[발주]')})))"))
        self.assertEqual(flow["steps"].split("\n")[:2], ["A = (시작)", "B = <재고?>"])
        self.assertEqual(flow["links"], "A > B\nB > C: 예\nB ..> D: 아니오")
        tf = 'resource "aws_vpc" "v" {\n cidr_block = "10.0.0.0/16"\n}\nresource "aws_subnet" "a" {\n vpc_id = aws_vpc.v.id\n cidr_block = "10.0.1.0/24"\n}\nresource "aws_instance" "web" {\n subnet_id = aws_subnet.a.id\n}\nresource "aws_iam_role" "r" {\n}\n'
        infra = json.loads(node(f"console.log(JSON.stringify(k.from({json.dumps(tf)})))"))
        self.assertEqual(infra["parts"], "VPC v | 10.0.0.0/16 {type:vpc}\n  a | 10.0.1.0/24 {type:private}\n    web = EC2 | web")
        self.assertEqual(infra["left"], ["aws_iam_role 1개: r"])

    def test_infrastructure_facts(self) -> None:
        source = """{ kind: 'infra', title: '구성', parts: `
고객
CloudFront
WAF
VPC | 10.0.0.0/16
  ALB
  가용 영역 A
    퍼블릭 A = 퍼블릭 | 10.0.1.0/24
      NAT 1
    앱 A = 프라이빗 | 10.0.11.0/24
      서버 1
  가용 영역 C
    퍼블릭 C = 퍼블릭 | 10.0.2.0/24
      NAT 2
    앱 C = 프라이빗 | 10.9.12.0/24
      서버 2`, links: `고객 => CloudFront => ALB => 앱 A, 앱 C` }"""
        got = json.loads(node(f"""
const {{ check }} = require({json.dumps(str(SKILL / 'kit' / 'check.js'))});
const S = k.scene({source})[0], b = (n) => {{ const i = S.nodes.get(n); return [i.x, i.y, i.x + i.w, i.y + i.h]; }};
console.log(JSON.stringify({{ alb: b('ALB'), a: b('퍼블릭 A'), c: b('퍼블릭 C'), app: b('앱 A'), notes: check(S), waf: S.nodes.has('WAF') }}));"""))
        alb = got["alb"]
        for zone in (got["a"], got["c"]):  # the balancer stands in the public subnets of both zones
            self.assertTrue(alb[0] < zone[2] and zone[0] < alb[2] and alb[1] < zone[3] and zone[1] < alb[3])
        self.assertFalse(alb[0] < got["app"][2] and got["app"][0] < alb[2] and alb[1] < got["app"][3] and got["app"][1] < alb[3])
        self.assertFalse(got["waf"])  # it is a badge on CloudFront
        self.assertTrue(any("10.9.12.0/24" in n for n in got["notes"]), got["notes"])

    def test_large_erd_becomes_overview_and_pages(self) -> None:
        got = json.loads(node(r"""
const areas = ['가', '나', '다', '라', '마', '바', '사'], tables = areas.map((a, i) => `${a}영역\n` + [1, 2, 3, 4, 5].map((n) => `  ${a}${n}\n    *id int\n    up int > ${n > 1 ? a + 1 : areas[Math.max(0, i - 1)] + 1}`).join('\n')).join('\n');
const p = k.scene({ kind: 'erd', title: 'ERD', tables }); console.log(JSON.stringify(p.map((s) => [...s.nodes.keys()].length)));"""))
        self.assertEqual(len(got), 8)
        self.assertGreaterEqual(got[2], 6)

    def test_balancer_gets_public_subnets_and_unconnected_parts_are_named(self) -> None:
        source = """{ kind: 'infra', title: '구성', parts: `
고객
VPC
  ALB
  EFS
  가용 영역 A
    앱 A = 프라이빗 | WAS
      WAS 1
      WAS 2
    데이터 A = 프라이빗 | 데이터
      DB 1
  가용 영역 C
    앱 C = 프라이빗 | WAS
      WAS 3
      WAS 4
    데이터 C = 프라이빗 | 데이터
      DB 2`, links: `고객 => ALB => 앱 A, 앱 C\\n앱 A, 앱 C => DB 1\\nDB 1 ..> DB 2: 복제` }"""
        got = json.loads(node(f"""
const {{ check }} = require({json.dumps(str(SKILL / 'kit' / 'check.js'))}), S = k.scene({source})[0], b = (n) => {{ const i = S.nodes.get(n); return [i.x, i.y, i.x + i.w, i.y + i.h]; }};
console.log(JSON.stringify({{ notes: check(S), alb: b('ALB'), app: b('앱 A'), data: b('데이터 A'), other: b('앱 C') }}));"""))
        self.assertTrue(any("선이 없는 부품: EFS" in n for n in got["notes"]), got["notes"])
        self.assertTrue(any("퍼블릭 서브넷" in n for n in got["notes"]), got["notes"])
        self.assertLess(got["alb"][3], got["app"][1])  # from the balancer down to the data, zones side by side
        self.assertLess(got["app"][3], got["data"][1])
        self.assertLess(got["app"][2], got["other"][0])
        self.assertTrue(got["alb"][0] < got["app"][2] and got["alb"][2] > got["other"][0])

    def test_sequence_frames_lie_inside_each_other(self) -> None:
        got = json.loads(node("""
const S = k.scene({ kind: 'sequence', title: '배차', actors: '서버\\n라이더', steps: 'loop 정해질 때까지\\n서버 => 라이더: 요청\\nalt 수락\\n라이더 ..> 서버: 수락\\nelse 거절\\n라이더 ..> 서버: 거절\\nend\\nend' })[0];
console.log(JSON.stringify(S.items.filter((i) => / 묶음$/.test(i.name || '')).map((i) => [i.x, i.y, i.x + i.w, i.y + i.h])));"""))
        self.assertEqual(len(got), 2)
        (a, b) = sorted(got, key=lambda r: r[1])
        self.assertTrue(a[0] < b[0] and a[1] < b[1] and a[2] > b[2] and a[3] > b[3], got)

    def test_shared_things_become_bars_with_equals_in_a_row(self) -> None:
        got = json.loads(node(r"""
const names = ['회원', '상품', '주문', '결제', '배송'];
const S = k.scene({ kind: 'arch', title: '서비스', parts: `앱\n클러스터\n  API 게이트웨이\n  서비스 묶음\n${names.map((n) => `    ${n} 서비스\n    ${n} DB`).join('\n')}\n외부\n  택배사\n  결제대행사`,
  links: `앱 => API 게이트웨이\nAPI 게이트웨이 => ${names.map((n) => `${n} 서비스`).join(', ')}\n${names.map((n) => `${n} 서비스 > ${n} DB`).join('\n')}\n결제 서비스 > 결제대행사\n배송 서비스 > 택배사` })[0];
const b = (n) => { const i = S.nodes.get(n); return [i.x, i.y, i.x + i.w, i.y + i.h]; };
console.log(JSON.stringify({ bar: b('API 게이트웨이'), row: names.map((n) => b(`${n} 서비스`)), db: names.map((n) => b(`${n} DB`)), out: [b('결제대행사'), b('택배사')], bends: S.links.filter((l) => l.a === 'API 게이트웨이' || / DB$/.test(l.b)).map((l) => l.pts.length) }));"""))
        self.assertEqual(len({round(r[1]) for r in got["row"]}), 1)  # one row, in the order of the source
        self.assertEqual([r[0] for r in got["row"]], sorted(r[0] for r in got["row"]))
        self.assertTrue(got["bar"][0] <= got["row"][0][0] + 1 and got["bar"][2] >= got["row"][-1][2] - 1)
        for service, db in zip(got["row"], got["db"]):
            self.assertLess(service[3], db[1])
            self.assertAlmostEqual((service[0] + service[2]) / 2, (db[0] + db[2]) / 2, delta=1)
        self.assertEqual(set(got["bends"]), {2})  # every line is one short vertical
        self.assertLess(got["out"][0][0], got["out"][1][0])  # outside systems in the order of their services

    def test_old_places_are_forgotten_when_the_layout_changes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = json.loads(node(f"""
const s = {{ kind: 'arch', title: 't', parts: 'A\\nB\\nC\\nD', links: 'A => B => C => D' }}, o = {{ formats: ['svg'], quiet: true }}, f = {json.dumps(d)} + '/x';
const said = (r) => r.notes.some((n) => n.includes('지난번 자리')); console.log(JSON.stringify([s, {{ ...s, subtitle: 'x' }}, {{ ...s, down: true }}].map((q) => said(k.draw(f, q, o)))));"""))
        self.assertEqual(out, [False, True, False])

    def test_thin_sources_are_asked_about_and_full_ones_not(self) -> None:
        got = json.loads(node(f"""
const notes = (s) => k.scene(s).flatMap((p) => p.advice).filter((t) => t.startsWith('생각할 점')), dir = {json.dumps(str(SKILL / 'samples'))};
const chain = (n) => Array.from({{ length: n }}, (_, i) => `  서버 ${{i + 1}}`).join('\\n');
console.log(JSON.stringify({{
  bot: notes({{ kind: 'arch', title: '챗봇', parts: '고객 | 홈페이지, 카카오톡\\n챗봇\\nLLM\\n기록과 개선 {{strip}}\\n  로그 DB\\n  주간 평가\\n  문서 수정', links: '고객 => 챗봇 => LLM => 고객\\n로그 DB ..> 주간 평가 ..> 문서 수정' }}),
  dr: notes({{ kind: 'infra', title: '센터', parts: `주센터\\n${{chain(6)}}\\n재해복구센터\\n  복구 시스템`, links: '서버 1 => 서버 2 => 서버 3\\n주센터 ..> 재해복구센터: 복제' }}),
  seq: notes({{ kind: 'sequence', title: '가입', actors: '브라우저\\n웹\\nDB\\n메일', steps: '브라우저 => 웹: 가입\\n웹 => DB: 저장\\n웹 => 메일: 인증 메일, 24시간 유효\\n메일 ..> 브라우저: 메일 도착\\n브라우저 => 웹: 링크 클릭\\n웹 ..> 브라우저: 완료' }}),
  full: ['internet_banking', 'ai_chatbot', 'sequence_signup', 'sequence_delivery', 'hospital_infra', 'microservices'].flatMap((n) => notes(require(`${{dir}}/${{n}}.js`))),
}}));"""))
        for words in ("채널이 뭉쳐", "이어지지 않았습니다", "쓰는 선이 없습니다", "고리를 닫으세요"):
            self.assertTrue(any(words in n for n in got["bot"]), (words, got["bot"]))
        self.assertTrue(any("재해복구센터" in n for n in got["dr"]), got["dr"])
        for words in ("1번 '가입'에 답이 없습니다", "답이 아니라 새로 보내는", "기한이 있는데"):
            self.assertTrue(any(words in n for n in got["seq"]), (words, got["seq"]))
        self.assertEqual(got["full"], [])

    def test_bars_stop_at_a_wait_and_no_line_runs_inside_a_bar(self) -> None:
        got = json.loads(node(f"""
const S = k.scene({{ kind: 'sequence', title: 't', actors: '이용자\\n웹', steps: '이용자 => 웹: 신청\\n웹 ..> 이용자: 접수됨\\nwait 하루\\n이용자 => 웹: 확인\\n웹 ..> 이용자: 완료' }})[0], at = (n) => S.items.filter((i) => i.name === n).map((i) => [i.y, i.y + i.h]);
const B = k.scene({{ kind: 'infra', title: 't', parts: '회선 1\\n회선 2\\n백본 {{bar}}\\n서버 1\\n서버 2\\n서버 3\\n저장 1', links: '회선 1, 회선 2 => 백본\\n백본 => 서버 1, 서버 2, 서버 3\\n서버 1 > 저장 1' }})[0], bars = B.items.filter((i) => i.barrier);
console.log(JSON.stringify({{ act: at('처리 중'), wait: at('하루'), bars: bars.length, inside: B.links.flatMap((l) => l.pts.slice(1).map((p, i) => [l.pts[i], p])).filter(([a, b]) => Math.abs(a[1] - b[1]) < 0.1 && bars.some((r) => a[1] > r.y && a[1] < r.y + r.h)).length }}));"""))
        self.assertEqual(len(got["act"]), 2)
        self.assertTrue(got["act"][0][1] < got["wait"][0][0] and got["wait"][0][1] < got["act"][1][0], got)
        self.assertEqual(got["bars"], 1)
        self.assertEqual(got["inside"], 0)

    AREAS = """const src = { kind: 'infra', title: '관제', parts: `
현장
  방범 | 카메라
  교통 | 카메라
센터 (폐쇄망)
  자가망 {bar}
  수집
  화면
  저장
  망연계
바깥
  시민
  경찰`, links: `
방범, 교통 => 자가망
자가망 => 수집
수집 => 화면, 저장
저장 > 망연계
망연계 > 시민
화면 > 경찰: 영상` };
const good = `
  방범  자가망  수집  화면  .       경찰
  교통  자가망  수집  저장  망연계  시민`, one = (areas) => k.scene({ ...src, areas })[0], box = (S, n) => S.nodes.get(n);"""

    def test_the_author_composes_and_the_kit_draws(self) -> None:
        got = json.loads(node(self.AREAS + """
const S = one(good), at = (n) => { const b = box(S, n); return [b.x, b.y, b.w, b.h].map(Math.round); }, all = Object.fromEntries(['방범', '교통', '자가망', '수집', '화면', '저장', '망연계', '시민', '경찰', '현장', '센터 (폐쇄망)', '바깥'].map((n) => [n, at(n)]));
const x = Object.values(all), A = S.area; console.log(JSON.stringify({ all, bends: Math.max(...S.links.map((l) => l.pts.length)), used: [(Math.max(...x.map((b) => b[0] + b[2])) - Math.min(...x.map((b) => b[0]))) / A.w, (Math.max(...x.map((b) => b[1] + b[3])) - Math.min(...x.map((b) => b[1]))) / A.h], notes: S.advice.filter((t) => t.includes('areas')) }));"""))
        b = got["all"]
        self.assertEqual((b["방범"][0], b["방범"][2]), (b["교통"][0], b["교통"][2]))
        self.assertEqual((b["방범"][1], b["화면"][1]), (b["경찰"][1], b["경찰"][1]))
        self.assertAlmostEqual(b["자가망"][1] + b["자가망"][3], b["교통"][1] + b["교통"][3], delta=1)  # one part over two rows
        self.assertTrue(b["방범"][0] < b["자가망"][0] < b["수집"][0] < b["화면"][0] < b["망연계"][0] < b["시민"][0])
        self.assertEqual(got["bends"], 2)  # every line is straight
        self.assertTrue(all(0.97 < v < 1.01 for v in got["used"]), got["used"])
        zone, gate = b["센터 (폐쇄망)"], b["망연계"]
        self.assertAlmostEqual(zone[0] + zone[2], gate[0] + gate[2] / 2, delta=2)  # the border runs through the device that joins the networks
        self.assertEqual(got["notes"], [])

    def test_a_dense_slide_comes_before_a_larger_sheet(self) -> None:
        got = json.loads(node(self.AREAS + """
const many = { kind: 'arch', title: 't', parts: Array.from({ length: 24 }, (_, i) => `부품${i + 1} | 설명 글`).join('\\n'), links: '부품1 => 부품2 => 부품3\\n부품13 > 부품14' }, wide = k.scene({ ...many, areas: '부품1 부품2 부품3 부품4 부품5 부품6 부품7 부품8 부품9 부품10 부품11 부품12\\n' + ('. '.repeat(12).trim() + '\\n').repeat(3) + '부품13 부품14 부품15 부품16 부품17 부품18 부품19 부품20 부품21 부품22 부품23 부품24' })[0];
const S = one(`
  방범  자가망  수집  화면  .       경찰
  방범  자가망  수집  저장  .       경찰
  교통  자가망  수집  저장  망연계  시민`), h = (n) => box(S, n).h, logs = k.scene({ kind: 'infra', title: 't', parts: '가\\n나\\n다\\n모음', links: '가 > 모음: 로그\\n나 > 모음: 로그\\n다 > 모음: 로그', areas: '가 나 다\\n. . 모음' })[0];
console.log(JSON.stringify({ page: wide.page.name, notes: wide.advice, one: [h('방범'), h('경찰'), h('화면')].map(Math.round), bar: h('자가망') > h('화면') * 2, words: logs.links.filter((l) => l.labelItem).length, doors: new Set(logs.links.map((l) => l.pts[l.pts.length - 1].map(Math.round).join())).size }));"""))
        self.assertEqual(got["page"], "slide")
        self.assertTrue(got["notes"] and got["notes"][0].startswith("먼저 블록을 접으세요") and "비어 있습니다" in got["notes"][0], got)
        self.assertEqual(len(set(got["one"])), 1, got)  # one partner: a card like the others, however often its name is written
        self.assertTrue(got["bar"])
        self.assertEqual((got["words"], got["doors"]), (1, 1))  # lines of a kind to one goal: one trunk, one word

    def test_a_block_too_large_for_a_slide_is_folded_first(self) -> None:
        got = json.loads(node("""
const ids = ['창작자', '업로드', '원본', '큐', '변환', '판정', '배포', 'CDN'], low = ['추천', '결제', '광고', '댓글', '통계'];
const src = { kind: 'arch', title: 't', parts: [...ids, 'API', ...low].map((n) => `${n} | 설명 글`).join('\\n'), links: `${ids.join(' => ')}\\nCDN > API\\nAPI <> ${low.join(', ')}` };
const S = k.scene({ ...src, areas: [`${ids.join(' ')} .`, ...low.map((n) => `. . . . . . . ${n} API`)].join('\\n') })[0], areas = /`\\n([\\s\\S]*?)\\n`/.exec(S.advice[0])[1], T = k.scene({ ...src, areas })[0];
console.log(JSON.stringify({ first: S.advice[0], cols: Math.max(...areas.split('\\n').map((l) => l.trim().split(/\\s+/).length)), larger: T.k > S.k, all: [...ids, ...low, 'API'].every((n) => T.nodes.has(n)), chain: new Set(ids.map((n) => Math.round(T.nodes.get(n).y))).size }));"""))
        self.assertTrue(got["first"].startswith("먼저 블록을 접으세요"), got)
        self.assertTrue(got["cols"] <= 8 and got["larger"] and got["all"], got)
        self.assertEqual(got["chain"], 1)  # the main chain stands in one row

    def test_a_bad_composition_gets_a_better_one_named(self) -> None:
        got = json.loads(node(self.AREAS + """
const bad = one(`
  방범  자가망  수집  저장  .       경찰
  교통  자가망  수집  화면  망연계  시민`), lost = one(`
  방범  자가망  수집  화면
  교통  자가망  저장  경찰
  교통  없는것  망연계  망연계`), free = k.scene(src)[0], text = free.advice.find((t) => t.includes('areas:')), again = one(/`\\n([\\s\\S]*)\\n`/.exec(text)[1]);
console.log(JSON.stringify({ bad: bad.advice, lost: lost.advice, there: lost.nodes.has('시민'), again: [...again.nodes.keys()].length === [...free.nodes.keys()].length }));"""))
        self.assertTrue(any(t.startswith("배치:") and "'저장'" in t and "'화면'" in t for t in got["bad"]), got["bad"])
        self.assertTrue(any("없는것" in t for t in got["lost"]) and any("시민" in t and "빈칸" in t for t in got["lost"]), got["lost"])
        self.assertTrue(got["there"] and got["again"])

    def test_a_mistyped_name_in_a_link_does_not_stop_an_it_drawing(self) -> None:
        got = json.loads(node("""
const S = [{ kind: 'arch', title: 't', parts: 'API 서버\\nDB', links: 'API서버 => DB\\nAPI 서버 > 캐시' }, { kind: 'sequence', title: 't', actors: '앱\\n서버', steps: '앱 => 서버: 요청\\n서버 ..> 앱: 답\\n서버 > 없음: 기록' },
  { kind: 'state', title: 't', states: '대기\\n완료', links: '대기 => 완료\\n대기 > 없음' }, { kind: 'classes', title: 't', classes: '주문\\n결제', links: '주문 uses 결제\\n주문 uses 없음' }, { kind: 'erd', title: 't', tables: '회원\\n  *id int\\n로그\\n  *id int', relations: '로그 > 회원\\n로그 > 없음' }].map((s) => k.scene(s)[0]);
console.log(JSON.stringify(S.map((s) => [s.nodes.size, s.advice.filter((t) => /없어/.test(t)).length])));"""))
        for size, named in got:
            self.assertGreaterEqual(size, 2)
            self.assertEqual(named, 1, got)

    def test_worked_out_values_are_right(self) -> None:
        got = json.loads(node('''
const words = (s) => k.scene(s).flatMap((S) => S.items).filter((i) => i.t).flatMap((i) => i.t.paras.map((p) => p.t ?? (p.runs || []).map((r) => r.t).join(''))), has = (s, ...w) => { const all = words(s); return w.filter((x) => !all.some((t) => t.includes(x))); };
console.log(JSON.stringify([
  has({ kind: 'pert', title: 'a', tasks: 'A = 가 | 3\\nB = 나 | 5 | {after:A}\\nC = 다 | 2 | {after:A}\\nD = 라 | 1 | {after:B+C}' }, '9일', '여유 3일', '여유 없음', '4~8일째'),
  has({ kind: 'gantt', title: 'a', year: 2027, workdays: true, tasks: '가 | 9/6 ~ 9/10\\n나 | 6일 | {after:가}' }, '9/13 – 9/20'),
  has({ kind: 'decision', title: 'a', tree: '할까?\\n  한다\\n    잘됨 | 60% | 100\\n    안됨 | 40% | -50\\n  안 한다 | 0' }, '40'),
  has({ kind: 'goals', title: 'a', items: '회사\\n  목표\\n    응답 | 9시간 → 2시간 | 5.5시간' }, '50%'),
  has({ kind: 'sankey', title: 'a', unit: '억 원', flows: '가 > 나: 30\\n가 > 다: 10' }, '40억', '75%'),
  has({ kind: 'gantt', title: 'a', year: 2027, tasks: '가 {delay:2주} | 5/1 ~ 8/31\\n나 | 8/1 ~ 11/30 | {after:가}\\n다 | 12/5 | {milestone, after:나}', ending: '확인할 일\\n가 | 만회' }, '+14일  9/14', '+14일  12/14', '+10일', '12/15', '확인할 일'),
  has({ kind: 'drivers', title: 'a', from: '전 | 12억', to: '뒤 | 9.8억', items: '방문자 | 41만 → 40만\\n구매율 | 2.9% → 2.3%\\n객단가 | 10.1만 → 10.6만', causes: '오류 | 45%' }, '−0.3억', '−2.4억', '+0.5억', '45%'),
  has({ kind: 'stages', title: 'a', items: '가 | 1개월\\n나 | 2~3개월\\n  - 할 일' }, '3개월', '2~3개월', '할 일'),
  has({ kind: 'guide', title: 'a', fact: '월 20만 원 | 열두 달', items: '확인\\n  v 무주택\\n신청\\n  = 1~20일 | 접수', contact: '문의 | 120' }, '월 20만 원', '무주택', '1~20일', '120'),
]));'''))
        self.assertEqual(got, [[], [], [], [], [], [], [], [], []])

    def test_amounts_dates_and_shares_are_read_as_written(self) -> None:
        got = json.loads(node(f"""const V = require({json.dumps(str(SKILL / 'kit' / 'values.js'))}), d = (n) => V.ymd(n).slice(0, 3).join('-'), p = (s, y, r, o) => {{ const q = V.follow(s, y, r, o); return q && [d(q[0]), d(q[1] - 1)].join('~'); }};
console.log(JSON.stringify([
  ['3천만', '1억 2천만', '5백만', '1조 2,000억', '−5', '▲2억', '△3억', '(3억)', '약 120', '2027년 62억'].map(V.amount),
  [p('12/21 ~ 1/8', 2027), p('1/11 ~ 2/5', 2027, V.day(2027, 12, 21)), p('4/31', 2027), p('2/29', 2028), p('13/1', 2027), p('-57', 2027, null, {{ years: true }}), p('372', 2027, null, {{ years: true }}), p('3세기', 2027, null, {{ years: true }})],
  [V.yearOf({{ title: '2050만 원 예산', tasks: '3/2' }}), V.yearOf({{ title: '2030 비전' }}), V.yearOf({{ title: '일정', tasks: '가 | 2031-03-02' }})],
  [V.shares([1, 1, 1], 3), V.shares([45.4, 34.3, 20.3], 100)], ['억 원', '물', '장', '3'].map(V.ro),
]));"""))
        self.assertEqual(got[0], [3e7, 1.2e8, 5e6, 1.2e12, -5, -2e8, -3e8, -3e8, 120, 6.2e9])
        self.assertEqual(got[1], ['2027-12-21~2028-1-8', '2028-1-11~2028-2-5', '2027-4-30~2027-4-30', '2028-2-29~2028-2-29', None, '-56-1-1~-56-12-31', '372-1-1~372-12-31', '201-1-1~300-12-31'])
        self.assertEqual(got[2][0], got[2][1])  # an amount and a slogan are no year
        self.assertEqual(got[2][2], 2031)
        self.assertEqual(got[3], [['33%', '33%', '33%'], ['46%', '34%', '20%']])
        self.assertEqual(got[4], ['억 원으로', '물로', '장으로', '3으로'])

    def test_plans_and_amounts_reckon_right(self) -> None:
        got = json.loads(node('''
const run = (s) => { const p = k.scene(s); return { say: p.flatMap((S) => S.advice).join(' / '), all: p.flatMap((S) => S.items), words: p.flatMap((S) => S.items).filter((i) => i.t).map((i) => i.t.paras.map((q) => q.t ?? (q.runs || []).map((r) => r.t).join('')).join(' ')) }; }, has = (s, ...w) => { const r = run(s); return w.filter((x) => !r.words.some((t) => t.includes(x))); }, said = (s, ...w) => { const r = run(s); return w.filter((x) => !r.say.includes(x)); }, not = (s, x) => (run(s).words.some((t) => t.includes(x)) ? [x] : []);
const work = { kind: 'gantt', title: 'a', year: 2027, workdays: true, off: '9/14 ~ 9/16', tasks: '가 | 9/6 ~ 9/10\\n나 | 2주 {after:가}\\n다 | 5일 {after:나, delay:1주}' };
const crit = run({ kind: 'gantt', title: 'a', year: 2027, critical: true, tasks: 'A | 3/1 ~ 3/10\\nB | 3/1 ~ 3/5\\nC | 3/11 ~ 3/20 | {after:A+B}' }).all.filter((i) => i.k === 'box' && /^[ABC]$/.test(i.name));
const tree = run({ kind: 'treemap', title: 'a', unit: '억', items: '큰\\n  가 | 500\\n  나 | 300\\n작은\\n  다 | 30\\n  라 | 20\\n끝\\n  마 | 12\\n  바 | 8' }).all.filter((i) => i.k === 'box' && /억$/.test(i.name || '')).map((b) => b.w * b.h / parseFloat(b.name.split(' ')[1]));
const loss = run({ kind: 'drivers', title: 'a', from: '작년 | 2억', to: '올해 | -3.25억', items: '매출 | -4억\\n원가 | -2억\\n환율 | +7,500만' }), page = loss.all.filter((i) => i.k === 'box' && i.h);
console.log(JSON.stringify([
  has(work, '9/13 – 9/29', '+5근무일'), new Set(crit.map((b) => b.fill)).size === 2 && crit.find((b) => b.name === 'A').fill === crit.find((b) => b.name === 'C').fill,
  not({ kind: 'gantt', title: 'a', today: '2027-05-12', tasks: '가 | 3/2 ~ 3/19\\n나 | 5/1 ~ 5/20' }, '지남'),
  Math.max(...tree) / Math.min(...tree) < 1.02, loss.words.some((t) => t === '−3.25억'), page.every((b) => b.y >= 0 && b.y + b.h <= 540),
  said({ kind: 'drivers', title: 'a', from: '1월 | 12억', to: '2월 | 9.8억', items: '가 | -0.3억\\n나 | -1억' }, '0.9억'),
  said({ kind: 'sankey', title: 'a', unit: '억 원', flows: '가 > 나: 60억\\n나 > 다: 60\\n나 > 라: 0' }, "나 > 라: 0"), not({ kind: 'sankey', title: 'a', unit: '억 원', flows: '가 > 나: 60억' }, '억억'),
  has({ kind: 'sankey', title: 'a', flows: '가 > 나: 100\\n나 > 다: 90\\n나 > 가: 10' }, '← 가 10'),
  has({ kind: 'pert', title: 'a', unit: '일', tasks: 'A = 가 | 2주\\nB = 나 | {after:A}' }, '14일', '미정'),
  has({ kind: 'decision', title: '비용', tree: '할까\\n  고친다\\n    잘됨 | 70% | 100\\n    안됨 | 30% | 500\\n  바꾼다 | 300' }, '220', '가장 작은 길'),
  has({ kind: 'swot', title: 'a', items: '강점\\n  가 | 5\\n약점\\n  나 | 5\\n기회\\n  다 | 3\\n위협\\n  라 | 3' }, '점수가 같음'),
  said({ kind: 'risk', title: 'a', items: '가 | 낮음 | 높음\\n나 | 보통 | 보통' }, '낮음 1, 보통 3, 높음 5'), said({ kind: 'forces', title: 'a', items: '경쟁 | 9\\n신규 | 0' }, '9 대신 5로'),
  has({ kind: 'strata', title: 'a', items: '가 | 겉\\n나 | 속' }, '두께는 비율이 아님'), has({ kind: 'funnel', title: 'a', items: '가\\n나' }, '실제 비율이 아닙니다'), has({ kind: 'funnel', title: 'a', items: '가 | 48,200\\n나 | 2,130\\n다 | 700' }, '배로 크게'),
  has({ kind: 'stages', title: 'a', items: '가 | 1개월\\n나 | 2~4개월\\n다 | 상시' }, '상시'), has({ kind: 'timeline', title: 'a', events: '-2333 | 건국\\n기원전 108 | 멸망\\n372 | 전래' }, '기원전 2333', '372'),
  has({ kind: 'safety', title: 'a', do: '내려가기' }, '내려가기'), has({ kind: 'recipe', title: 'a', ingredients: '물 | 1L', steps: '끓이기 | 물 | 5분 | 뚜껑 덮고' }, '뚜껑 덮고'), has({ kind: 'notice', title: 'a', items: '가', except: '이미 받는 분' }, '이미 받는 분'),
  said({ kind: 'guide', title: 'a', items: '가\\n나', papers: '신분증' }, 'papers'), ...['gantt', 'org', 'process'].map((kind) => has({ kind, title: 'a', ending: '여기까지 정한다', tasks: '가 | 3/1 ~ 3/2', people: '대표\\n  팀', steps: '가\\n나' }, '여기까지 정한다')),
]));'''))
        self.assertEqual([i for i, v in enumerate(got) if v not in ([], True)], [], got)

    def test_missing_words_are_reported(self) -> None:
        out = node(f"""const {{ check }} = require({json.dumps(str(SKILL / 'kit' / 'check.js'))});
const S = k.scene({{ title: '시험', draw: (S) => {{ S.expect('인사팀', '총무팀'); S.box('a', 100, 200, 120, 40, {{ text: '인사팀' }}); }} }})[0]; console.log(check(S).join('\\n'));""")
        self.assertIn("총무팀", out)
        self.assertNotIn("인사팀", out)

    def test_a_change_leaves_the_rest_in_place(self) -> None:
        same = node(f"""const a = {SOURCE}, one = k.scene(a), b = {{ ...a, steps: a.steps + '\\n  지급 = 대금 지급', links: a.links + '\\n검수 > 지급' }}, two = k.scene(b, one.places);
console.log(Object.entries(one.places.cells).every(([n, c]) => String(two.places.cells[n]) === String(c)), '지급' in two.places.cells);""")
        self.assertEqual(same.split(), ["true", "true"])

    def test_powerpoint_file(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            node(f"k.draw({json.dumps(t + '/a')}, {SOURCE}, {{ formats: ['pptx', 'drawio', 'svg'], quiet: true }});")
            with zipfile.ZipFile(f"{t}/a.pptx") as z:
                self.assertIsNone(z.testzip())
                for name in z.namelist():
                    if name.endswith((".xml", ".rels")):
                        ET.fromstring(z.read(name))
                tree = ET.fromstring(z.read("ppt/slides/slide1.xml"))
            ids = [e.get("id") for e in tree.iter(f"{P}cNvPr")]
            self.assertEqual(len(ids), len(set(ids)))
            lines = list(tree.iter(f"{P}cxnSp"))
            self.assertEqual(len(lines), 6)
            for line in lines:
                for end in ("stCxn", "endCxn"):
                    self.assertIn(line.find(f".//{A}{end}").get("id"), ids)
            words = "".join(e.text or "" for e in tree.iter(f"{A}t"))
            for word in ("구매 절차", "견적 비교", "500만 원", "아니오", "재무팀"):
                self.assertIn(word, words.replace("\u00a0", " "))
            root = ET.parse(f"{t}/a.drawio").getroot()
            cells = {c.get("id") for c in root.iter("mxCell")}
            edges = [c for c in root.iter("mxCell") if c.get("edge") and c.get("source")]
            self.assertEqual(len(edges), 6)
            self.assertTrue(all(e.get("source") in cells and e.get("target") in cells for e in edges))
            ET.parse(f"{t}/a.svg")

    def test_themes_are_readable_and_take_a_brand_colour(self) -> None:
        bad = node(f"""const {{ THEMES, theme, contrast }} = require({json.dumps(str(SKILL / 'kit' / 'theme.js'))});
for (const n of Object.keys(THEMES)) for (const brand of [undefined, '#E4002B', '#0E8F5A', '#F7C600']) {{ const T = theme(n, {{ brand }}), q = (a, b, what, min) => {{ if (contrast(a, b) < min) console.log(n, brand, what, contrast(a, b).toFixed(2)); }};
  q(T.ink, T.paper, 'ink', 7); q(T.sub, T.paper, 'sub', 4.5); q(T.s.focus.color, T.s.focus.fill, 'focus', 3.9); q(T.s.decision.color || T.ink, T.s.decision.fill, 'decision', 4.5); for (let i = 0; i < 8; i++) {{ const h = T.hue(i); q(h.text, h.soft, 'hue ' + i, 4.5); }} for (const s of Object.values(T.state)) q(s.color, s.fill, 'state', 3.5); }}""")
        self.assertEqual(bad.strip(), "")

    def test_people_chart_sorts_relations_and_puts_the_lead_in_the_middle(self) -> None:
        got = json.loads(node("""const S = k.scene({ kind: 'people', title: '네 사람', people: '가 | 변호사 {focus}\\n나 | 형사\\n다 | 기자\\n라 | 판사', links: '나 > 가: 짝사랑\\n가 -- 다: 전 남편\\n가 <> 라: 라이벌' })[0];
const c = (id) => { const b = S.nodes.get(id); return b.x + b.w / 2; };
console.log(JSON.stringify({ signs: S.links.map((l) => l.sign), dash: S.links.map((l) => !!l.dash), mid: Math.min(...'나다라'.split('').map(c)) <= c('가') && c('가') <= Math.max(...'나다라'.split('').map(c)) }));"""))
        self.assertEqual(got, {"signs": ["heart", "heart-off", "bolt"], "dash": [False, True, False], "mid": True})

    def test_units_stand_on_one_level_and_a_planned_team_is_not_counted(self) -> None:
        got = json.loads(node("""const S = k.scene({ kind: 'org', title: '조직도', people: `
대표 | 박지훈
  지원실
    인사팀 | 3
    회계팀 | 2
  사업본부
    영업팀 | 9
    AI팀 | 3월 신설 | 4 {planned}
  제품본부
    개발팀 | 7
    기획팀 | 5
  고객성공팀 | 8
  데이터팀 | 6` })[0], y = (id) => Math.round(S.nodes.get(id).y), x = (id) => Math.round(S.nodes.get(id).x);
console.log(JSON.stringify({ level: new Set(['지원실', '사업본부', '제품본부', '고객성공팀', '데이터팀'].map(y)).size, column: x('인사팀') === x('회계팀') && y('인사팀') < y('회계팀'), dash: S.nodes.get('AI팀').dash, facts: S.facts.map((f) => f[0]) }));"""))
        self.assertEqual(got, {"level": 1, "column": True, "dash": "dash", "facts": ["40명", "5", "7", "+4명"]})

    def test_a_small_drawing_is_enlarged_and_an_empty_page_is_said(self) -> None:
        out = node(f"""const {{ check }} = require({json.dumps(str(SKILL / 'kit' / 'check.js'))}), f = (fill) => k.scene({{ title: '시험', fill, draw: (S, A) => {{ S.box('a', A.x, A.y, A.w / 2, A.h / 4, {{ text: '가' }}); }} }})[0];
const a = f(false), b = f(); console.log((b.nodes.get('a').w / a.nodes.get('a').w).toFixed(2), (b.nodes.get('a').t.paras[0].size / a.nodes.get('a').t.paras[0].size).toFixed(2), check(b).some((t) => t.includes('만 씁니다')));""")
        self.assertEqual(out.split(), ["1.35", "1.35", "true"])

    def notes(self, source: str) -> str:
        return node(f"""const {{ check }} = require({json.dumps(str(SKILL / 'kit' / 'check.js'))}); const p = k.scene({source}); console.log([...p.flatMap((q) => check(q)), ...p.notes].join('\\n')); console.log(JSON.stringify(p[0].facts));""")

    def test_an_edited_file_is_never_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            run = f"k.draw({json.dumps(t + '/a')}, {{ kind: 'process', title: '셋', steps: '신청\\n심사\\n지급' }}, {{ formats: ['pptx', 'svg', 'drawio'], FRESH }});"
            node(run.replace("FRESH", "") + run.replace("FRESH", ""))
            self.assertEqual(sorted(p.name for p in Path(t).glob("a*")), ["a.drawio", "a.pptx", "a.svg"])
            Path(t, ".a.places.json").unlink(missing_ok=True)
            node(run.replace("FRESH", ""))
            node(run.replace("FRESH", "fresh: true"))
            self.assertEqual(sorted(p.name for p in Path(t).glob("a*")), ["a.drawio", "a.pptx", "a.svg"])
            ET.parse(Path(t, "a.svg"))
            ET.parse(Path(t, "a.drawio"))
            for name in ("a.pptx", "a.drawio"):
                Path(t, name).write_bytes(Path(t, name).read_bytes() + b"mine")
            for fresh in ("", "fresh: true"):
                out = node(run.replace("FRESH", fresh))
                self.assertIn("a-2", out)
                self.assertTrue(Path(t, "a.pptx").read_bytes().endswith(b"mine"))
                self.assertTrue(Path(t, "a.drawio").read_bytes().endswith(b"mine"))
            Path(t, "b.svg").write_text("somebody else's")
            node(f"k.draw({json.dumps(t + '/b')}, {{ kind: 'process', title: '셋', steps: '가\\n나' }}, {{ formats: ['svg'] }});")
            self.assertEqual(Path(t, "b.svg").read_text(), "somebody else's")

    def test_a_passing_line_leaves_the_bar_whole(self) -> None:
        got = json.loads(node("""const p = k.scene({ kind: 'arch', title: '버스', parts: '웹\\n앱\\n버스 {bar}\\n구독 1\\n구독 2\\n구독 3', links: '웹 => 버스\\n앱 => 버스\\n버스 ..> 구독 1, 구독 2, 구독 3\\n웹 > 구독 3: 직접' })[0], bar = p.nodes.get('버스'), l = p.links.find((q) => q.a === '웹' && q.b === '구독 3');
const over = l.pts.some((a, i) => i && a[0] === l.pts[i - 1][0] && a[0] > bar.x && a[0] < bar.x + bar.w && Math.min(a[1], l.pts[i - 1][1]) < bar.y && Math.max(a[1], l.pts[i - 1][1]) > bar.y + bar.h);
console.log(JSON.stringify({ over, under: l.z < bar.z, cuts: p.items.filter((i) => i.k === 'box' && i.name === '지나가는 길').length }));"""))
        self.assertEqual(got["cuts"], 0)
        self.assertEqual(got["over"], got["under"])

    def test_a_hub_with_many_partners_fills_the_page(self) -> None:
        got = json.loads(node("""const n = Array.from({ length: 12 }, (_, i) => `서비스 ${i + 1}`), p = k.scene({ kind: 'arch', title: '허브', parts: 'API 게이트웨이\\n' + n.join('\\n'), links: n.map((s) => `API 게이트웨이 => ${s}`).join('\\n') })[0], hub = p.nodes.get('API 게이트웨이');
console.log(JSON.stringify([p.page.name, n.filter((s) => p.nodes.get(s).y < hub.y).length, p.links.every((l) => l.pts.length === 2)]));"""))
        self.assertEqual(got, ["slide", 6, True])

    def test_erd_lines_end_at_the_key_and_large_ones_get_pages(self) -> None:
        got = json.loads(node("""const p = k.scene({ kind: 'erd', title: '주문', tables: '회원\\n  *회원ID int\\n  이름 text\\n  전화 text\\n주문\\n  *주문ID int\\n  날짜 date\\n  회원ID int > 회원\\n결제\\n  *결제ID int\\n  주문ID int > 주문' })[0];
const ends = p.links.map((l) => { const b = p.nodes.get(l.b), e = l.pts[l.pts.length - 1]; return e[1] <= b.y + b.h * 0.6 || Math.abs(e[1] - b.y - b.h) < 1; });
let t = ''; for (let i = 1; i <= 40; i++) t += `표${i}\\n  *표${i}ID int\\n${i > 1 ? `  부모ID int > 표${Math.ceil((i - 1) / 3)}\\n` : ''}`;
const q = k.scene({ kind: 'erd', title: '표 마흔', tables: t }); console.log(JSON.stringify({ ends, pages: q.length, all: Array.from({ length: 40 }, (_, i) => `표${i + 1}`).every((n) => q.slice(1).some((s) => s.nodes.has(n))) }));"""))
        self.assertTrue(all(got["ends"]))
        self.assertGreater(got["pages"], 3)
        self.assertTrue(got["all"])

    def test_a_line_to_itself_is_a_loop(self) -> None:
        got = json.loads(node("""console.log(JSON.stringify([['process', 'steps'], ['concept', 'nodes'], ['network', 'nodes'], ['state', 'states']].map(([kind, key]) => { const p = k.scene({ kind, title: '고리', [key]: '가\\n나\\n다', links: '가 > 나\\n나 > 다\\n나 > 나' })[0], l = p.links.find((q) => q.a === q.b), x = l.pts.map((q) => q[0]); require('./kit/svg.js').svg(p); return Math.max(...x) - Math.min(...x) > 10; })));""".replace("./kit", str(SKILL / "kit"))))
        self.assertEqual(got, [True] * 4)

    def test_words_drawn_in_another_form_are_not_reported_missing(self) -> None:
        got = json.loads(node("""const { unsaid } = require('KIT/check.js'), p = [{ items: [{ k: 'text', t: { paras: [{ t: '본인확인' }] } }], rewritten: ['3Q'] }];
const t = k.scene({ kind: 'timeline', title: '로마', events: '-57 | 신라 | 세워짐\\n-37 | 고구려 | 세워짐\\n-18 | 백제 | 세워짐' });
console.log(JSON.stringify({ t: t.notes, said: unsaid({ kind: 'process', steps: '1. 본인확인\\n3Q' }, p), lost: unsaid({ kind: 'process', steps: '1. 본인확인\\n2. 서류검토' }, p) }))""".replace("KIT", str(SKILL / "kit"))))
        self.assertEqual([n for n in got["t"] if "그림에 없는" in n], [])
        self.assertEqual(got["said"], [])
        self.assertIn("서류검토", got["lost"][0])

    def test_unknown_icons_go_to_a_near_one_or_a_neutral_one(self) -> None:
        got = json.loads(node("""const { like, NEUTRAL } = require('KIT/shapes.js'); console.log(JSON.stringify([NEUTRAL in require('KIT/icons.json'), ...['device-gamepad', 'foo-bar', 'zzz'].map((n) => like(n) === NEUTRAL), like('camera-plus'), like('database-heart')]))""".replace("KIT", str(SKILL / "kit"))))
        self.assertEqual(got, [True, True, True, True, "camera", "database"])

    def test_staff_lists_lose_nobody(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            Path(t, "a.csv").write_text("본부,팀,성 명,직 책\n영업본부,1팀,김일,팀장\n,1팀,이이,과장\n,뷁팀,삼삼,팀장\n,뷁팀,똠방,대리\n,,감사수,감사\n,,비서진,비서\n,,대표자,대표이사\n", encoding="cp949")
            Path(t, "b.csv").write_text("조직,상위조직,책임자,인원\n가팀,본사,김,8~10\n나팀,가팀,이,3.5\n다팀,라팀,박,3\n라팀,다팀,최,4\n지원팀,가팀,정,2\n지원팀,나팀,오,5\n", encoding="utf-16")
            a = json.loads(node(f"const r = k.people({json.dumps(t + '/a.csv')}), p = k.scene({{ kind: 'org', title: '조직', people: r }})[0]; console.log(JSON.stringify({{ r, notes: r.notes, facts: p.facts }}))"))
            b = json.loads(node(f"const r = k.people({json.dumps(t + '/b.csv')}); console.log(JSON.stringify({{ r, notes: r.notes }}))"))
        self.assertEqual([c["label"] for c in a["r"][0]["children"]], ["감사", "비서", "영업본부"])
        self.assertEqual(a["r"][0]["children"][2]["children"][1]["cells"], ["삼삼 팀장", "2"])
        self.assertIn("명단 7행 중 7명을 그렸습니다.", a["notes"])
        self.assertEqual(a["facts"][0], ["7명", "전체 인원"])
        labels = json.dumps(b["r"], ensure_ascii=False)
        self.assertIn("8~10", labels)
        self.assertIn("3.5", labels)
        self.assertEqual(labels.count("지원팀"), 2)
        self.assertIn("다팀", labels)

    def test_counts_in_words_and_missing_counts(self) -> None:
        base = "{ kind: 'org', title: '조직', people: '대표\\n  영업본부\\n    1팀 | 김일 | %s\\n    2팀 | 4\\n    3팀 | 3\\n    4팀 | 2' }"
        out = self.notes(base % "8~10명")
        self.assertIn('"약 17명"', out)
        out = self.notes(base % "-2")
        self.assertIn("합계를 내지 않았습니다: 1팀", out)
        self.assertTrue(out.strip().endswith("[]"))
        self.notes(base.replace("1팀", "글로벌전략기획및신사업개발추진단장직속전담팀") % "3")

    def test_lines_of_the_source_reach_the_picture_or_are_named(self) -> None:
        got = json.loads(node("""const p = k.scene({ kind: 'process', title: '줄', steps: '#1 공장 가동\\n(주)한빛 (본사)\\n[신설] 품질팀 [가칭]\\n<임시> 승인 <TF>\\n매출 = 가격 x 수량\\n이익 = 매출 빼기 비용\\n// 메모' });
console.log(JSON.stringify({ ids: [...p[0].nodes.values()].map((b) => b.name), notes: p.notes }));"""))
        for word in ("#1 공장 가동", "(주)한빛 (본사)", "[신설] 품질팀 [가칭]", "<임시> 승인 <TF>", "매출 = 가격 x 수량"):
            self.assertIn(word, got["ids"])
        self.assertIn("이익", got["notes"][0])
        self.assertIn("없는 사람", self.notes("{ kind: 'people', title: '둘', people: '가\\n나', links: '가 > 없는 사람: 친구' }"))

    def test_keys_of_a_source(self) -> None:
        got = json.loads(node(f"""const {{ keys, NEED }} = require({json.dumps(str(SKILL / 'kit' / 'keys.js'))}), dir = {json.dumps(str(SKILL / 'samples'))}, t = (s) => {{ try {{ const p = k.scene({{ title: '시험', ...s }}); return p.notes.join(' ') + ' ' + [...p[0].nodes.keys()].join(','); }} catch (e) {{ return 'ERR ' + e.message; }} }};
console.log(JSON.stringify({{ without: Object.keys(k.KINDS).filter((n) => !NEED[n]), clean: require('fs').readdirSync(dir).filter((f) => f.endsWith('.js')).filter((f) => [].concat(require(dir + '/' + f)).some((s) => keys(s).notes.length || keys(s).missing.length)),
  org: t({{ kind: 'org', org: '대표\\n  1팀 | 3\\n  2팀 | 4' }}), typo: t({{ kind: 'process', step: '가\\n나' }}), two: t({{ kind: 'org', teams: '대표\\n  1팀', crew: '가\\n나' }}), none: Object.keys(k.KINDS).filter((n) => !/꼭 필요한 키/.test(t({{ kind: n }}))) }}));"""))
        self.assertEqual(got["without"], [])
        self.assertEqual(got["clean"], [])
        self.assertEqual(got["none"], [])
        self.assertIn("'org' 키를 'people'", got["org"])
        self.assertIn("1팀", got["org"])
        self.assertIn("'step' 키를 'steps'", got["typo"])
        self.assertIn("ERR", got["two"])
        self.assertIn("받는 키: people", got["two"])

    def test_page_fit_and_a_picture_that_is_too_large(self) -> None:
        got = json.loads(node("""const a = k.scene({ kind: 'process', title: '셋', page: 'fit', steps: '가\\n나\\n다' })[0], S = k.scene({ title: '큰', page: 'slide', draw: (S) => { S.box('x', 0, 0, 3000, 200, { text: '가' }); } })[0], b = S.nodes.get('x');
console.log(JSON.stringify({ crop: a.crop[3] < 200, inside: b.x >= 0 && b.x + b.w <= S.w + 0.5 }));"""))
        self.assertEqual(got, {"crop": True, "inside": True})

    def test_goes_on_without_chromium_photo_colour_or_second_top(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run([NODE, "-e", f"const k = require({json.dumps(str(SKILL / 'kit'))}); k.draw({json.dumps(t + '/a')}, {{ kind: 'org', title: '조직', theme: '없는테마', brand: '빨강', logo: '/none.png', people: '제조부문\\n  1팀 | 김일 | 3 {{photo:/none.jpg, color:버건디}}\\n판매부문\\n  2팀 | 4' }}, {{ connectors: 'native' }});"], capture_output=True, text=True, timeout=60, env={**__import__('os').environ, "CHROMIUM": "/nonexistent"})
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            self.assertTrue(Path(t, "a.pptx").exists() and Path(t, "a.svg").exists())
            self.assertIn("PDF·PNG는 만들지 못했습니다", r.stdout)
            self.assertIn("/none.jpg", r.stdout)

    def test_a_long_process_becomes_pages_that_can_be_read(self) -> None:
        got = json.loads(node("""const p = k.scene({ kind: 'process', title: '긴', steps: Array.from({ length: 60 }, (_, i) => `할 일 ${i + 1}`).join('\\n') });
console.log(JSON.stringify({ n: p.length, small: Math.min(...p.map((q) => q.k * q.u * 0.82)) >= 8.9, first: p.map((q) => q.spec.subtitle), notes: p.notes }));"""))
        self.assertGreater(got["n"], 1)
        self.assertTrue(got["small"])
        self.assertEqual(got["notes"], [])

    def test_imports_keep_words_and_name_what_they_could_not_read(self) -> None:
        got = json.loads(node("""const m = k.from('flowchart LR\\n A["R&D & 영업"] -->|매출 > 100| B{점수 >= 80?}\\n B --> C & D'), s = k.from('@startuml\\nactor 고객\\ndatabase DB\\n고객 -> DB : 조회\\nalt 있음\\nDB --> 고객 : 행\\nend\\n@enduml'), a = k.from('@startuml\\nstart\\n:주문한다;\\nif (재고?) then (예)\\n:포장한다;\\nelse (아니오)\\n:발주한다;\\nendif\\nstop\\n@enduml');
console.log(JSON.stringify({ m, s, a }));"""))
        self.assertIn("R&D & 영업", got["m"]["steps"])
        self.assertIn("매출 › 100", got["m"]["links"])
        self.assertEqual(got["s"]["kind"], "sequence")
        self.assertIn("alt 있음", got["s"]["steps"])
        self.assertIn("재고? => 발주한다: 아니오", got["a"]["links"])

    def test_sql_of_four_dialects_loses_no_table_and_no_key(self) -> None:
        fixtures = ROOT / "tests" / "fixtures" / "diagram"
        got = json.loads(node(f"const o = {{}}; for (const f of ['mysql', 'postgres', 'oracle', 'sqlserver']) {{ const s = k.from({json.dumps(str(fixtures))} + '/' + f + '.sql'); o[f] = {{ tables: s.tables, left: s.left || [], sheet: s.sheet, links: k.scene({{ title: f, ...s }}).flatMap((p) => p.links).length }}; }} console.log(JSON.stringify(o));"))
        self.assertEqual(got["mysql"]["tables"], "회원 | 회원 기본\n  *회원ID | BIGINT\n  이메일 | VARCHAR(120) {uk}\n  등급 | ENUM('일반','우수')\n  추천인ID > 회원 | BIGINT\n설정\n  *설정ID | INT\n  key | TEXT\n  period | VARCHAR(7)\n  index | INT\n  check_date | DATE")
        self.assertEqual(got["mysql"]["left"], ["뷰 v_회원"])
        first = got["mysql"]["sheet"][0]["columns"]
        self.assertEqual((first[0]["auto"], first[0]["note"], first[1]["note"], first[2]["default"]), (True, "회원 번호", "로그인, 주소(쉼표, 괄호) 1) 포함", "'일반'"))
        self.assertEqual(got["postgres"]["tables"], "Order Item\n  *order_id > shop.orders | bigint\n  *line_no | integer\n  price | numeric(10,2)\nshop.orders\n  *id | bigint\n  status | varchar(20)\n  made | timestamp tz\n  tags | text[]\n  coupon_id > coupon | bigint {1:1}\ncoupon\n  *id | bigint\n  code | text\naudit.orders\n  *id > shop.orders | bigint {1:1}\n  note | text")
        self.assertEqual(got["oracle"]["tables"], "EMPLOYEES | 사원\n  *EMPLOYEE_ID | NUMBER(6,0)\n  LAST_NAME | VARCHAR2(25)\n  DEPARTMENT_ID > DEPARTMENTS | NUMBER(4,0)\nDEPARTMENTS\n  *DEPARTMENT_ID | NUMBER(4,0)")
        self.assertEqual(got["sqlserver"]["tables"], "고객 정보\n  *고객ID | int\n  이름 | nvarchar(50)\n주문\n  *주문ID | int\n  고객ID > 고객 정보 | int\n  합계 | 계산\n  단가 | money\n  수량 | int")
        self.assertEqual(got["sqlserver"]["sheet"][0]["columns"][1]["note"], "고객 이름")
        self.assertEqual([got[d]["links"] for d in ("mysql", "postgres", "oracle", "sqlserver")], [1, 3, 1, 1])
        self.assertEqual(got["postgres"]["left"] + got["oracle"]["left"] + got["sqlserver"]["left"], [])

    def test_what_is_read_in_has_only_keys_its_kind_knows(self) -> None:
        got = json.loads(node(f"""const fs = require('fs'), dir = {json.dumps(str(ROOT / "tests" / "fixtures" / "diagram"))} + '/', texts = {{ er: 'erDiagram\\n A ||--o{{ B : has', flow: 'flowchart TD\\n A --> B', group: 'flowchart LR\\n subgraph g[G]\\n A --> B\\n end', seq: 'sequenceDiagram\\n A->>B: hi', cls: 'classDiagram\\n A <|-- B', st: 'stateDiagram-v2\\n [*] --> A\\n A: x', pseq: '@startuml\\ntitle T\\nactor A\\nA -> B : hi\\n@enduml', act: '@startuml\\nstart\\n:a;\\nstop\\n@enduml', comp: '@startuml\\ntitle T\\n[A] --> [B]\\n@enduml', tf: 'resource "aws_vpc" "v" {{\\n cidr_block = "10.0.0.0/16"\\n}}\\nresource "aws_sqs_queue" "q" {{\\n}}\\n', compose: '{{"services": {{"web": {{"image": "nginx", "ports": ["80:80"]}}, "db": {{"image": "x"}}}}}}', k8s: '{{"kind": "Service", "metadata": {{"name": "a"}}, "spec": {{"ports": [{{"port": 80}}]}}}}', api: '{{"openapi": "3.0.0", "info": {{"title": "T"}}, "paths": {{"/a": {{"get": {{"summary": "s"}}}}}}}}', npm: '{{"name": "a", "dependencies": {{"b": {{"dependencies": {{"c": {{}}}}}}}}}}' }};
for (const f of fs.readdirSync(dir)) texts[f] = dir + f; const out = {{}}; for (const [n, t] of Object.entries(texts)) {{ const p = k.scene({{ title: 'T', ...k.from(t) }}), bad = [...(p.notes || []), ...p.flatMap((S) => S.advice)].filter((q) => /키는|키가/.test(q)); if (bad.length) out[n] = bad; }} console.log(JSON.stringify(out));"""))
        self.assertEqual(got, {})

    def test_mermaid_and_plantuml_keep_their_meaning(self) -> None:
        got = json.loads(node('''
const er = k.from('erDiagram\\n A ||--o{ B : has\\n A { int id PK }\\n B { int id PK\\n int a_id FK }\\n C ||--|| D : one\\n E }o--o{ F : many\\n "주문 상세" { string no UK "번호" }');
const st = k.from('stateDiagram-v2\\n [*] --> Still\\n Still --> Moving\\n Moving --> Crash: 충돌\\n Crash --> [*]\\n state Moving {\\n [*] --> Slow\\n Slow --> Fast\\n }'), drawn = k.scene({ title: 'a', ...st })[0], field = drawn.nodes.get('Moving'), into = drawn.links.find((l) => l.b === 'Moving').pts.at(-1);
const mm = k.from('sequenceDiagram\\n participant W as 웹 서버\\n rect rgb(0,0,0)\\n W->>D: 저장\\n end\\n par 하나\\n W-xA: 끝\\n and\\n A<<->>W: 둘\\n end\\n Note over W,A: TLS'), pu = k.from('@startuml\\n[-> O : 요청\\nactivate O\\nO -> DB : 조회\\nDB --> O : 행\\n... 5분 뒤 ...\\nreturn 끝\\nO ->] : 응답\\n@enduml'), cl = k.from('@startuml\\ninterface I { +go(): void }\\nclass A extends B implements I, J\\n@enduml');
console.log(JSON.stringify({ er, st: st.states, stl: st.links, border: Math.min(Math.abs(into[0] - field.x), Math.abs(into[0] - field.x - field.w), Math.abs(into[1] - field.y), Math.abs(into[1] - field.y - field.h)), mm: mm.steps, pu: pu.steps, cl }));'''))
        self.assertIn("a_id > A", got["er"]["tables"])
        self.assertIn("주문 상세\n  no | string {uk}", got["er"]["tables"])
        self.assertEqual(got["er"]["relations"], "D > C: 1:1 one\nE <> F: many")
        self.assertIn("다대다", got["er"]["left"][0])
        self.assertIn("Moving\n  Moving 시작 = 시작\n  Slow\n  Fast", got["st"])
        self.assertIn("Moving > Crash: 충돌", got["stl"])
        self.assertLess(got["border"], 1)  # the line ends on the border of the group
        self.assertEqual(got["mm"], "W > D: 저장\npar 하나\nW > A: 끝 (전달 안 됨)\nelse 동시에\nA > W: 둘 (서로)\nend\nnote W: TLS (웹 서버, A)")
        self.assertEqual(got["pu"], "바깥 > O: 요청\nO > DB: 조회\nDB ..> O: 행\nwait 5분 뒤\nO ..> 바깥: 끝\nO > 바깥: 응답")
        self.assertEqual(got["cl"]["links"], "A extends B\nA implements I\nA implements J")

    def test_icons_only_for_exact_names_and_no_name_leaves_the_machine(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            cache, tools = Path(t) / "icons", Path(t) / "bin"
            (cache / "aws").mkdir(parents=True), (cache / "brand").mkdir(), tools.mkdir()
            names = ["appsync", "server", "lambda", "elasticloadbalancingapplicationloadbalancer", "simplestorageservice", "batch"]
            (cache / "aws" / "index.json").write_text(json.dumps({n: n for n in names}))
            (cache / "brand" / "slugs.json").write_text(json.dumps({"c": "c", "node.js": "nodedotjs", "apache kafka": "apachekafka"}))
            (tools / "curl").write_text(f"#!/bin/sh\necho \"$@\" >> {t}/asked\necho 'curl: (28) timed out' >&2\nexit 28\n")
            (tools / "curl").chmod(0o755)
            code = f"const v = require({json.dumps(str(SKILL / 'kit' / 'vendor.js'))}); const f = (s, ...n) => n.map((x) => v.find(s, x, true)).map((x) => x && x.split('/').pop()); console.log(JSON.stringify([f('aws', 'App', 'Server', 'Batch', 'AWS Batch', 'ALB', 'S3', 'Lambda', 'API 서버'), f('brand', 'C#', '고객 원장', '비밀 시스템', 'Kafka', 'Node.js 22'), f('k8s', 'Node.js 서버', 'Secret Manager', 'Pod A')]));"
            r = subprocess.run([NODE, "-e", code], capture_output=True, text=True, env={**os.environ, "DIAGRAM_ICONS": str(cache), "PATH": f"{tools}:{os.environ['PATH']}"}, timeout=60)
            self.assertEqual(json.loads(r.stdout), [[None, None, None, "batch.svg", "elasticloadbalancingapplicationloadbalancer.svg", "simplestorageservice.svg", "lambda.svg", None], [None] * 5, [None] * 3], r.stderr)
            asked = (Path(t) / "asked").read_text().splitlines()
            self.assertEqual(len(asked), 1)  # the first failure ends all tries of this run
            self.assertIn("apachekafka", asked[0])

    def test_advice_asks_about_real_gaps_only(self) -> None:
        got = json.loads(node('''const said = (s) => k.scene(s).flatMap((p) => p.advice).filter((t) => /생각할 점/.test(t)).join(' / ');
console.log(JSON.stringify([
  said({ kind: 'sequence', title: 'a', actors: '배치 = 정산 배치\\nAPI = 주문 API\\nSMS = SMS 게이트웨이', steps: '배치 => API: 조회\\nAPI ..> 배치: 목록\\nalt 저장 실패\\n배치 > SMS: 문자\\nend' }),
  said({ kind: 'arch', title: 'a', parts: '운영계\\n  주문 DB\\n분석계\\n  CDC\\n  DW', links: '주문 DB => CDC => DW' }),
  said({ kind: 'arch', title: 'a', parts: '고객\\n대기열\\n  순번 서버\\n  Redis\\n상담\\n  상담 서버\\n  상담 DB\\n  좌석\\n  알림\\n  통계', links: '고객 => 순번 서버 => 상담 서버 > 상담 DB\\n순번 서버 > Redis\\n상담 서버 > 좌석, 알림, 통계' }),
  said({ kind: 'infra', title: 'a', parts: '사용자\\n방화벽\\n웹 1\\n웹 2\\nDB', links: '사용자 => 방화벽 => 웹 1, 웹 2\\n웹 1, 웹 2 > DB' }),
  said({ kind: 'erd', title: 'a', tables: '주문\\n  *주문ID bigint\\n주문상품\\n  주문ID bigint\\n  수량 int' }),
]));'''))
        self.assertEqual(got[:3], ["", "", ""])
        self.assertIn("하나뿐인 것: 방화벽, DB", got[3])
        self.assertIn("기본키가 없는 표: 주문상품", got[4])
        self.assertIn("주문상품.주문ID > 주문", got[4])

    def test_people_list_becomes_an_org_chart(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            Path(t, "p.csv").write_text("본부,팀,이름,직책\n,,김도현,대표이사\n영업본부,,박상민,본부장\n영업본부,국내팀,정수진,과장\n영업본부,국내팀,최동훈,팀장\n", encoding="cp949")
            top = json.loads(node(f"console.log(JSON.stringify(k.people({json.dumps(t + '/p.csv')})))"))[0]
        self.assertEqual((top["label"], top["cells"]), ("대표이사", ["김도현"]))
        self.assertEqual(top["children"][0]["cells"], ["박상민 본부장", "3"])
        self.assertEqual(top["children"][0]["children"][0]["cells"], ["최동훈 팀장", "2"])


if __name__ == "__main__":
    unittest.main()
