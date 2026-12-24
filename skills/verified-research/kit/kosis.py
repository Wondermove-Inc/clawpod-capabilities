#!/usr/bin/env python3
"""Numbers of a KOSIS table (국가통계포털) without a key. The table's page itself holds no numbers, only a script.

    python3 kosis.py 온라인쇼핑                        표 찾기: 기관번호, 표번호, 이름, 수록 기간
    python3 kosis.py 101 DT_1B040A3                    표의 기본 화면(최근 시점, 기본 항목)
    python3 kosis.py 101 DT_1B040A3 Y,2025,2024,2020   시점을 골라서(Y 연, Q 분기 202603, M 월 202611)

It asks the same addresses as the site's own screen, so it may stop working when the site changes; then use the browser.
Link to give as the source: https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1B040A3
"""
import html, json, re, subprocess, sys, tempfile, urllib.parse
from pathlib import Path

SITE = "https://kosis.kr"
JAR = str(Path(tempfile.gettempdir()) / "kosis.cookies")


def get(*args):
    return subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "-m", "60", "-b", JAR, "-c", JAR, *args], capture_output=True).stdout.decode("utf-8", "replace")


def find(words):
    r = json.loads(get(f"{SITE}/search/searchStatDBAjax.do", "--data", urllib.parse.urlencode({"query": words, "sort": "RANK", "startCount": 0, "resultCount": 15, "collection": "statDB"})))
    rows = next((v for v in r.values() if isinstance(v, list) and v and "TBL_ID" in v[0]), []) if isinstance(r, dict) else r
    for x in rows:
        clean = lambda k: re.sub(r"<!?[^>]*>|!HS|!HE", "", str(x.get(k) or ""))
        print(clean("ORG_ID"), clean("TBL_ID"), clean("TBL_NM"), clean("STRT_PRD_DE") + "~" + clean("END_PRD_DE"), sep=" | ")
    if not rows:
        print("찾은 표가 없음: 낱말을 줄여 볼 것")


def table(org, tbl, periods=""):
    page_url = f"{SITE}/statHtml/statHtmlContent.do?orgId={org}&tblId={tbl}"
    page = get(page_url)
    form = re.search(r'(?is)<form[^>]*id="ParamInfo".*?</form>', page)
    if not form:
        sys.exit("표를 열지 못함: 기관번호와 표번호를 확인할 것")
    fields = {}
    for tag in re.findall(r"(?is)<input[^>]*>", form[0]):
        attr = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        if "name" in attr and (attr.get("type") not in ("radio", "checkbox") or "checked" in tag):
            fields[attr["name"]] = html.unescape(attr.get("value", ""))
    a = page.find("function fn_initSearch")
    init = re.sub(r"(?s)/\*.*?\*/", "", page[a:page.find("function fn_search(", a)])
    when = ""
    for block in init.split("var inFlag=0;")[1:]:
        if p := re.findall(r'strPrd\+="([^"@]+)"\+","', block):
            when += p[0] + "," + "".join(x + "," for x in p if x != p[0]) + "@"
    if periods:
        when = periods.rstrip(",") + ",@"
    items = list(dict.fromkeys(re.findall(r'targetId ="ITM_ID";\s*obj.targetValue = "([^"]+)"', init)))
    classes = re.findall(r'defaultTempClass.push\("([^"]+)"\)', page)
    levels = re.findall(r'var tempClassId = "([^"]+)";\s*var ov_cnt ="(\d+)"', init)
    order = lambda name: ",".join(dict.fromkeys(re.findall(rf'default{name}List.push\("([^"]+)"\)', page)))
    ask = [{"targetId": "PRD", "targetValue": "", "prdValue": when}] + [{"targetId": "ITM_ID", "targetValue": x, "prdValue": ""} for x in items]
    for cid, n in levels:
        ask += [{"targetId": f"OV_L{n}_ID", "targetValue": x.split("#", 1)[1], "prdValue": ""} for x in classes if x.split("^")[0] == cid]
    axes = (order("Row") + "," + order("Col")).split(",")
    times = sum(b.count(",") - 1 for b in when.split("@") if b)
    cells = times * len(items) * max(1, len(classes))
    fields.update(fieldList=json.dumps(ask), rowAxis=order("Row"), colAxis=order("Col"), viewKind="1", startNum="1", endNum=str(cells), reqCellCnt=str(cells), itemMultiply=str(cells // max(times, 1)),
                  orderStr=",".join("TIME" if x.startswith("TIME") else "CHAR_ITM_ID" if x == "ITEM" else f"OV_L{dict(levels).get(x, '1')}_ID" for x in axes), selectAllFlag="N", view="table", diviSearchYn="N",
                  dimCo=(re.search(r'g_dimCo = "(\d+)"', page) or [0, ""])[1], classAllArr=json.dumps([{"objVarId": c, "ovlSn": n} for c, n in levels]))
    answer = json.loads(get(f"{SITE}/statHtml/html.do", "-e", page_url, "-H", "X-Requested-With: XMLHttpRequest", "--data", urllib.parse.urlencode(fields)) or "{}").get("result")
    if not answer:
        sys.exit("숫자가 오지 않음: 시점 형식을 확인하거나 브라우저로 열 것")
    print(f"# {SITE}/statHtml/statHtml.do?orgId={org}&tblId={tbl}")
    for tr in re.findall(r"(?is)<tr.*?</tr>", answer[0]):
        print(" | ".join(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in re.findall(r"(?is)<t[hd].*?</t[hd]>", tr)))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    find(" ".join(sys.argv[1:])) if not re.fullmatch(r"\d{3}", sys.argv[1]) else table(*sys.argv[1:4])
