"""Names, amounts, dates and search terms, for Korean, English and mixed text."""
import re
import unicodedata

CJK = r'\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3'
_token = re.compile(rf'[{CJK}]+|[0-9]+(?:[.,][0-9]+)*|[^\W\d_{CJK}]+', re.U)
_firm = re.compile(r'주식회사|유한회사|유한책임회사|사단법인|재단법인|\((?:주|유|사|재)\)|㈜|㈔|(?:,?\s*\b(?:inc|corp|corporation|co|ltd|llc|gmbh|plc|limited|company)\b\.?)+$', re.I)
_title = re.compile(r'\s*(?:부)?(?:대표이사|대표|사장|전무|상무|이사|본부장|실장|센터장|부장|차장|과장|대리|팀장|파트장|주임|사원|매니저|수석|교수|박사|변호사|회계사|기자|님|씨)$')
_family = '김이박최정강조윤장임한오서신권황안송류유홍전고문양손배백허남심노하곽성차주우구민진엄채원방공현함'
_josa = re.compile(r'(?:으로부터|에게서|이라는|으로는|에서는|에게는|이라고|까지는|으로|에서|에게|한테|부터|까지|라는|라고|이랑|처럼|보다|마다|조차|이나|은|는|이|가|을|를|의|에|와|과|도|만|로|랑|나)$')


def nfkc(s):
    return unicodedata.normalize('NFKC', str(s or '')).replace('\u200b', '').strip()


def key(name):
    """Two spellings with the same key are the same name: '㈜한빛 정보' and '한빛정보', '김민수 팀장' and '김민수'."""
    s = nfkc(str(name).replace('㈜', '(주)')).lower()
    s = _firm.sub(' ', s).strip() or s
    cut = _title.sub('', s)
    if cut != s and re.fullmatch(f'[{_family}][가-힣]{{2}}', cut):
        s = cut
    s = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s)
    s = re.sub(r'(?<=\d)[^\w()+#]+(?=\d)', '.', s)                    # 1.1 is not 11, C++ is not C#
    return re.sub(r'[^\w(.+#]+|(?<!\d)\.|\.(?!\d)|(?<!\w)[+#](?![+#\w])', '', s.replace(')', '')) or s


def bigrams(run):
    return [run] if len(run) < 2 else [run[i:i + 2] for i in range(len(run) - 1)]


def grams(text):
    """Text for the search index: Korean, Chinese and Japanese in pairs of letters, other words whole."""
    out = []
    for m in _token.finditer(nfkc(text).lower()):
        t = m.group()
        out += bigrams(t) if re.match(f'[{CJK}]', t) else [t.replace(',', '')]
    return ' '.join(out)


STOP = set('무엇 무슨 어떤 어느 언제 어디 누가 누구 누구인가 왜 어떻게 얼마 몇 모든 모두 전부 전체 있는 있나 있어 없는 없나 하는 한 된 되는 대한 대해 관련 관련된 관한 그리고 또는 및 알려줘 알려 보여줘 찾아줘 해줘 the a an of in on to for and or is are was were be by with from at as that this what which who whom when where why how did do does has have had it its'.split())


def words(question):
    out = []
    for m in _token.finditer(nfkc(question).lower()):
        t = m.group()
        if t in STOP:
            continue
        if re.match('[가-힣]', t) and len(t) > 2:
            cut = _josa.sub('', t)
            t = cut if len(cut) >= 2 else t
        if t not in STOP and t not in out:
            out.append(t)
    return out


def match(question):
    """FTS5 query: every word as a phrase of its pairs, any of them may hit."""
    parts = []
    for w in words(question):
        g = bigrams(w) if re.match(f'[{CJK}]', w) else [w.replace(',', '')]
        parts.append('"' + ' '.join(x.replace('"', '') for x in g) + '"')
        if len(g) > 2:
            parts += ['"%s"' % x for x in g]
    return ' OR '.join(dict.fromkeys(parts))


_unit = {'십': 10, '백': 100, '천': 1000}
_big = {'만': 10 ** 4, '억': 10 ** 8, '조': 10 ** 12}
_digit = dict(zip('일이삼사오육칠팔구영공', [1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 0]))
_scale = {'k': 1e3, 'thousand': 1e3, 'm': 1e6, 'mn': 1e6, 'million': 1e6, 'b': 1e9, 'bn': 1e9, 'billion': 1e9, 'trillion': 1e12}


def _number(text):
    """(number, start, end) of the first number in a text that nfkc() and lower() have passed."""
    s = re.sub(r'(제\s*\d+\s*)조', r'\1 ', text)                       # 제12조 is an article, not twelve trillion
    m = re.search(r'(-?\d[\d,]*(?:\.\d+)?)\s*(mn|bn|thousand|million|billion|trillion)\b', s) or \
        re.search(r'(?<=[$€£¥₩])\s*(-?\d[\d,]*(?:\.\d+)?)\s*([kmb])\b', s) or re.search(r'(-?\d[\d,]*(?:\.\d+)?)\s*([kmb])(?=\s*(?:usd|eur|krw|원|달러|유로))', s)
    if m:
        return float(m.group(1).replace(',', '')) * _scale[m.group(2)], m.start(), m.end()
    for m in re.finditer(r'(?:[-△▲]\s*)?(?:\d[\d,]*(?:\.\d+)*|[일이삼사오육칠팔구십백천만억조])(?:[영공]|\s*(?:\d[\d,]*(?:\.\d+)*|[일이삼사오육칠팔구십백천만억조]))*', s):
        run = m.group()
        lead = re.match(r'[만천조억](?=\s*\d)', run)                    # 만 60세
        run = run[1:] if lead else run
        if re.match(r'\d[\d,.]*[kmb]\b', s[m.start():]):
            return None
        if not re.search(r'\d', run) and not (len(run) > 1 and re.search('[십백천만억조]', run) and re.match(r'\s*(?:원|달러|유로|엔|명|개|대|건|곳|장|권|톤|%|퍼센트|개월|년|일|시간|번|회|정)', s[m.end():])):
            continue                                                  # 이천 is a town, 이천 명 is a number
        run = re.sub(r'[,\s]', '', run)
        if re.search(r'\d\.\d+\.\d|\d\s+\d', m.group()):             # 1.2.3
            return None
        neg, run = run[0] in '-△▲', run.lstrip('-△▲')
        total = part = 0.0
        cur = None
        for t in re.findall(r'\d+(?:\.\d+)?|.', run):
            if t[0].isdigit():
                cur = float(t)
            elif t in _digit:
                cur = (cur or 0) * 10 + _digit[t]
            elif t in _unit:
                part += (1 if cur is None else cur) * _unit[t]
                cur = None
            elif t in _big:
                total += ((part + (cur or 0)) or 1) * _big[t]
                part, cur = 0.0, None
        total += part + (cur or 0)
        return (-total if neg else total), m.start(), m.end()
    return None


def number(text):
    """'3억 5천만 원' -> 350000000, '금 삼억오천만원' -> 350000000, '$3.2 million' -> 3200000, '12.5%' -> 12.5; None when there is none."""
    n = _number(nfkc(text).lower())
    return n and n[0]


def same(value):
    """What two spellings of one value share: '3억 5천만 원' and '350,000,000원'. A value with a second number in it stays as it is written."""
    v = nfkc(re.sub(r'\s*\([^)]*\)\s*$', '', value) or value).lower()    # '(부가세 별도)'
    n = None if date(v) else _number(v)
    rest = v[:n[1]] + v[n[2]:] if n else ''
    if not n or re.search(r'\d', rest):
        return re.sub(r'\s+', '', v)
    return f"{n[0]!r} {re.sub(r'[^가-힣a-z%$€£¥]', '', rest)}"


_date = re.compile(r'(?<!\d)((?:19|20)\d\d)\s*(?:[-./년]\s*(1[0-2]|0?[1-9])(?!\d|\s*(?:분기|q))\s*(?:[-./월]\s*(3[01]|[12]\d|0?[1-9])(?!\d))?)?')


_month = {m: i for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}
_mon = r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?'


def _full(text):
    """Other ways to write a date, in the one way `_date` reads."""
    s = re.sub(r"['’‘](\d\d)(?=\s*[-./년]\s*\d)", r'20\1', nfkc(text))      # '25. 3. 2.
    s = re.sub(r'(?<!\d)((?:19|20)\d\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)', r'\1-\2-\3', s)
    s = re.sub(rf'(?i)\b{_mon}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+((?:19|20)\d\d)', lambda m: f'{m[3]}-{_month[m[1].lower()]}-{m[2]}', s)
    s = re.sub(rf'(?i)\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{_mon},?\s+((?:19|20)\d\d)', lambda m: f'{m[3]}-{_month[m[2].lower()]}-{m[1]}', s)
    return re.sub(rf'(?i)\b{_mon},?\s+((?:19|20)\d\d)', lambda m: f'{m[2]}-{_month[m[1].lower()]}', s)


def date(text):
    text = _full(text)
    m = _date.search(text)
    if not m:
        return ''
    y, mo, d = m.groups()
    q = re.match(r'\s*년?\s*([1-4])\s*(?:분기|q)|\s*q([1-4])', text[m.end():].lower())
    if not mo and q:
        mo = str(int(q.group(1) or q.group(2)) * 3 - 2)
    return y + (f'-{int(mo):02}' if mo else '') + (f'-{int(d):02}' if d else '')


def period(text):
    """'2025.3.2~2025.9' -> ('2025-03-02', '2025-09'); '2025년 3월부터' keeps an open end."""
    s = _full(text)
    if not s or s == '-':
        return '', ''
    if '까지' in s and '~' not in s and not re.search('부터|이후', s):
        s = '~' + s
    a, sep, b = re.sub(r'\s*(?:부터|이후)\s*~?', '~', s).partition('~')
    if not sep and ' - ' in s:
        a, sep, b = s.partition(' - ')
    start, end = date(a), date(b)
    if b and not end and start:                       # "2025-03-02~05" repeats what is left out
        tail = re.findall(r'\d+', b)
        keep = start.split('-')
        if tail and len(tail) < len(keep):
            end = '-'.join(keep[:len(keep) - len(tail)] + [f'{int(t):02}' for t in tail])
    return start, end


def squash(s):
    return re.sub(r'[\W_]+', '', nfkc(s).lower())


def sentences(text):
    parts = re.split(r'(?<=[^\d\s][.!?。])\s+|(?<=다\.)|\n+', text)
    return [p.strip() for p in parts if p and p.strip()]


def weight(text):
    """About how many model tokens: one per Korean letter, a third of one for the rest."""
    c = len(re.findall(f'[{CJK}]', text))
    return int(c + (len(text) - c) * 0.35)
