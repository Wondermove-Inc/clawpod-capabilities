#!/usr/bin/env python3
"""중복 찾기의 앞 단계: 닮은 행끼리 짝지은 표를 만든다. 짝이 정말 같은지는 classify.py가 묻는다.

  pairs.py 거래처.xlsx 이름 주소 -o 짝.csv            이름과 주소가 닮은 짝
  pairs.py 문의.xlsx 내용 --near 5 -o 짝.csv          행마다 가장 닮은 5개까지
  pairs.py 우리.xlsx 이름 주소 --with 저쪽.xlsx -o 짝.csv   두 표 사이의 짝 (열 이름이 같아야 한다)

결과 열: 왼쪽 행, 오른쪽 행, 왼쪽 <열>…, 오른쪽 <열>…, 닮은 정도. 모든 짝을 묻지 않고 후보만 물어 비용을 줄인다.
"""
import argparse
import collections
import csv
import math
import re
import sys
import unicodedata

sys.dont_write_bytecode = True
from classify import as_text, load


def grams(text):
    """띄어쓰기, 기호, 회사 표시를 뺀 두 글자 조각."""
    t = unicodedata.normalize("NFKC", text.replace("㈜", "(주)")).lower()
    t = re.sub(r"주식회사|유한회사|\((?:주|유|사|재)\)|\b(?:co|ltd|inc|corp|llc)\b\.?", " ", t)
    t = re.sub(r"[\W_]+", "", t)
    return {t[i:i + 2] for i in range(len(t) - 1)} or ({t} if t else set())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data")
    p.add_argument("columns", nargs="+", help="견줄 열. 어느 한 열이라도 겹치는 글자가 있으면 후보로 보고, 닮은 정도는 모든 열의 평균이다")
    p.add_argument("--with", dest="other", help="다른 표와 견주기")
    p.add_argument("--near", type=int, default=4, help="행마다 가장 닮은 몇 개까지 (기본 4)")
    p.add_argument("--least", type=float, default=0.3, help="이보다 덜 닮은 짝은 뺀다 (기본 0.3)")
    p.add_argument("-o", "--out", default="짝.csv")
    a = p.parse_args()

    def rows(path):
        t = load(path, a.columns)
        if missing := [c for c in a.columns if c not in t.columns]:
            sys.exit(f"{path}에 열이 없습니다: {', '.join(missing)}. 있는 열: {', '.join(t.columns)}")
        return [(no, [as_text(r[c]) if r.get(c) is not None else "" for c in a.columns]) for no, r in t.rows if r]

    left = rows(a.data)
    right = rows(a.other) if a.other else left
    bags = [[grams(v) for v in vs] for _, vs in right]
    index = collections.defaultdict(list)
    for j, bag in enumerate(bags):
        for k, gs in enumerate(bag):
            for g in gs:
                index[(k, g)].append(j)
    many = max(50, len(right) // 5)                       # "서울", "주식"처럼 어디에나 있는 조각은 후보를 고르는 데 쓰지 않는다
    rare = lambda k, g: math.log(1 + len(right) / len(index[(k, g)])) if (k, g) in index else math.log(1 + len(right))
    out, seen, alike = [], set(), collections.defaultdict(list)
    for j, bag in enumerate(bags):                        # 똑같은 행이 많으면 조각이 흔해져 빠지므로 먼저 묶어 둔다
        alike[tuple(frozenset(gs) for gs in bag)].append(j)
    for i, (no, vs) in enumerate(left):
        mine = [grams(v) for v in vs]
        near = collections.Counter()
        for k, gs in enumerate(mine):
            for g in gs:
                hit = index.get((k, g), ())
                if len(hit) <= many:
                    near.update(hit)
        if not near:                                      # 흔한 조각뿐인 행: 그 가운데 가장 드문 것으로라도 찾는다
            for k, g in sorted(((k, g) for k, gs in enumerate(mine) for g in gs if (k, g) in index), key=lambda x: len(index[x]))[:3]:
                near.update(index[(k, g)][:2000])
        same_rows = alike.get(tuple(frozenset(gs) for gs in mine), ()) if any(mine) else ()
        for j in same_rows[:1] if a.other or not same_rows or same_rows[0] != i else ():
            near[j] += 10 ** 6
        found = []
        for j, _ in near.most_common(200):
            if not a.other and i == j:
                continue
            same = []
            for k, gs in enumerate(mine):
                both, either = gs & bags[j][k], gs | bags[j][k]
                if gs and bags[j][k]:                     # 짧은 쪽이 긴 쪽에 들어 있어도 닮은 것이다
                    short = min(gs, bags[j][k], key=len)
                    w = lambda s: sum(rare(k, g) for g in s)
                    same.append(max(w(both) / w(either), 0.9 * w(both) / w(short)))
            if same:
                found.append((sum(same) / len(same), j))
        for score, j in sorted(found, reverse=True)[:a.near]:
            pair = (i, j) if a.other else tuple(sorted((i, j)))
            if score >= a.least and pair not in seen:
                seen.add(pair)
                x, y = left[pair[0]], right[pair[1]]
                out.append([x[0], y[0], *x[1], *y[1], round(score, 2)])
    out.sort(key=lambda r: -r[-1])
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["왼쪽 행", "오른쪽 행", *(f"왼쪽 {c}" for c in a.columns), *(f"오른쪽 {c}" for c in a.columns), "닮은 정도"])
        w.writerows(out)
    whole = len(left) * len(right) if a.other else len(left) * (len(left) - 1) // 2
    print(f"{a.out}: 후보 {len(out):,}짝 (가능한 {whole:,}짝 가운데). 이제 samples/duplicate의 정의로 classify.py run")


if __name__ == "__main__":
    main()
