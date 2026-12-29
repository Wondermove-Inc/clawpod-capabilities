"""Business mail kit: HTML that holds in Gmail, Naver Mail, Outlook and on phones, its plain-text twin, and send.json for the resend-email harness.

    from mailkit import Mail
    m = Mail("clean", sender="다온스토어", brand="#0f766e", subject="[다온스토어] 주문이 확인되었습니다 (D-10482)", preheader="12월 31일(목) 도착 예정")
    m.title("주문이 확인되었습니다", label="주문 번호 D-10482")
    m.text("{{이름|고객}}님, 주문해 주셔서 고맙습니다.")
    m.footer("다온스토어 고객센터 02-000-0000", why="주문하신 분께 보내는 안내 메일입니다.")
    m.save("/workspace/out/order", from_="다온스토어 <order@example.com>", to="kim@example.com")

Texts take **bold**, [label](https://address), line breaks and {{field|default}} (bulk.send fills it). Blocks appear in the order they are called.
Looks: plain (a letter somebody wrote), clean (service notices), formal (quotes, invoices, official letters), warm (schools, clinics, thanks), alert (incidents, security), bold (events, invitations).
"""
import datetime, html, json, pathlib, re, sys, urllib.parse, uuid, zoneinfo

FONT = "Pretendard,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR',Helvetica,Arial,sans-serif"
INK, SOFT, LINE = "#1d2129", "#5b6472", "#e3e6ea"
LOOKS = {  #        page      card border  corner  side  title  body  brand when none is given
    "plain":  dict(page="#ffffff", edge="", r=0, pad=4, h=21, b=16, brand="#1f5fbf"),
    "clean":  dict(page="#f3f4f6", edge="#e7e9ed", r=14, pad=40, h=26, b=16, brand="#1f5fbf"),
    "formal": dict(page="#ffffff", edge="", r=0, pad=8, h=25, b=15, brand="#1f3a5f"),
    "warm":   dict(page="#f8f3ea", edge="", r=20, pad=40, h=26, b=16, brand="#b4571e"),
    "alert":  dict(page="#f3f4f6", edge="#e1e4e8", r=8, pad=36, h=24, b=16, brand="#33415c"),
    "bold":   dict(page="#eceef2", edge="", r=16, pad=40, h=38, b=16, brand="#3b2fb5"),
}
TONES = {"info": "#1f5fbf", "good": "#18794e", "warn": "#b45309", "bad": "#c4281c", "calm": "#5b6472"}
WORDS = {"ko": dict(total="합계", unsub="수신 거부 (Unsubscribe)", ad="(광고)", cal="구글 캘린더에 추가", ics="첨부한 invite.ics를 열면 캘린더에 들어갑니다.", when="일시", where="장소", days="월화수목금토일"),
         "en": dict(total="Total", unsub="Unsubscribe", ad="", cal="Add to Google Calendar", ics="Open the attached invite.ics to add it to your calendar.", when="When", where="Where", days=("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
LINK = re.compile(r"\[([^\]\n]+)\]\(((?:\{\{.*?\}\}|[^()\s])+)\)")
FIELD = re.compile(r"\{\{\s*([^{}|]+?)\s*(?:\|[^{}]*)?\}\}")
KEEP = re.compile(r"\d{2,4}-\d{3,4}-\d{4}|\d{1,2}월 \d{1,2}일(?:\([월화수목금토일]\))?|\d[\d,]*원")      # never broken over two lines
NUMBER = re.compile(r"^[-+−△]?\s?[₩$€£¥]?\s?\d[\d,.]*\s?(원|만원|억원|%|%p|개|건|명|부|회|시간|일|점|배|식|대|장|권|세트|박스|kg|g|km|m²|USD|KRW|EUR)?$")


def _rgb(c):
    c = c.lstrip("#"); c = c if len(c) == 6 else "".join(x * 2 for x in c)
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, t): return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def contrast(a, b):
    a, b = sorted(sum(k * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), (x / 255 for x in _rgb(c)))) for c in (a, b))
    return (b + .05) / (a + .05)


def readable(color, ground, ratio=4.6):
    """The same colour, darkened (or lightened on a dark ground) until text in it can be read."""
    goal = "#000000" if contrast("#000000", ground) > contrast("#ffffff", ground) else "#ffffff"
    return next((c for c in (mix(color, goal, t / 20) for t in range(21)) if contrast(c, ground) >= ratio), goal)


def _pairs(rows): return list(rows.items()) if isinstance(rows, dict) else [tuple(r) for r in rows]


def _file(path):
    """A file named from where the script runs, or beside the script; anything else stays as written."""
    if re.match(r"(?i)[a-z][a-z0-9+.-]+:", str(path)): return str(path)
    return next((str(p.absolute()) for p in (pathlib.Path(path), pathlib.Path(sys.argv[0]).parent / path) if p.is_file()), str(path))


def _plain(s):
    def link(m):
        to = re.sub(r"^(mailto|tel):", "", m[2]); same = m[1] in (to, m[2]) or m[2].startswith("tel:") and re.sub(r"\D", "", m[1]) == re.sub(r"\D", "", to)
        return m[1] if same else f"{m[1]} ({to})"
    s = LINK.sub(link, "" if s is None else str(s))
    return s.replace("**", "")


class Mail:
    def __init__(self, look="clean", *, sender="", subject="", preheader="", brand="", logo="", meta=(), status="", tone="info", lang="ko", ad=False):
        """sender: the name in the header. logo: picture file beside the mail or https address. meta: [(name, value)] at the top right of `formal`.
        status + tone (info, good, warn, bad, calm): the band of `alert`. ad=True: marks Korean advertising mail with (광고)."""
        self.look, self.k, self.lang, self.w = look, LOOKS[look], lang, WORDS.get(lang, WORDS["en"])
        brand = brand or self.k["brand"]
        if look == "alert": brand = TONES.get(tone, tone)
        self.fill = brand; self.on = "#ffffff" if contrast("#ffffff", brand) >= 3.4 else INK
        self.accent = readable(brand, "#ffffff"); light = "#fff8ec" if look == "warm" and _rgb(brand)[0] > _rgb(brand)[2] + 40 else "#ffffff"; self.tint = mix(brand, light, .92); self.on_tint = readable(brand, self.tint)
        self.page = mix(brand, light, .95) if look == "warm" else self.k["page"]; self.band = mix(brand, light, .87)
        self.sender, self.logo, self.meta, self.status, self.ad = sender, logo and _file(logo), _pairs(meta), status, ad
        self.subject = f"{self.w['ad']} {subject}".strip() if ad and not subject.startswith("(광고)") else subject
        self.preheader = preheader; self.rows, self.out, self.foot, self.foot_text = [], [], "", []
        self.head = None; self.files, self.attachments, self.headers = {}, [], {}

    # ---- pieces ------------------------------------------------------------------------------------------------
    def _t(self, s, color=""):
        """Marked-up text -> HTML."""
        color = color or self.accent; out, end = "", 0; s = "" if s is None else str(s)
        esc = lambda x: KEEP.sub(r'<span style="white-space:nowrap">\g<0></span>', html.escape(x, quote=False)).replace("  ", "&nbsp; ").replace("\n", "<br>")
        for m in LINK.finditer(s):
            out += esc(s[end:m.start()]) + f'<a href="{html.escape(m[2])}" style="color:{color};text-decoration:underline;text-underline-offset:3px">{esc(m[1])}</a>'; end = m.end()
        return re.sub(r"\*\*(.+?)\*\*", r'<b style="font-weight:700">\1</b>', out + esc(s[end:]), flags=re.S)

    def _p(self, s, size=0, color=INK, weight=400, lh=1.7, extra=""):
        return f'<div style="font-size:{size or self.k["b"]}px;line-height:{lh};color:{color};font-weight:{weight};{extra}">{s}</div>'

    def _table(self, inner, style="", width="100%"):
        return f'<table role="presentation" width="{width}" cellpadding="0" cellspacing="0" border="0" style="border-collapse:separate;border-spacing:0;{style}">{inner}</table>'

    def _put(self, inner, text="", gap=24):
        self.rows.append(f'<tr><td class="p" style="padding:0 {self.k["pad"]}px {gap}px">{inner}</td></tr>')
        if text: self.out.append(text.strip("\n"))
        return self

    def _button(self, label, url, ghost=False):
        fill, ink, edge = ("#ffffff", self.accent, mix(self.accent, "#ffffff", .55)) if ghost else (self.fill, self.on, self.fill)
        r = {"formal": 3, "warm": 24, "bold": 10}.get(self.look, 8)
        return self._table(f'<tr><td align="center" bgcolor="{fill}" style="background:{fill};border:1px solid {edge};border-radius:{r}px;mso-padding-alt:13px 24px"><a href="{html.escape(url)}" style="display:inline-block;padding:13px 24px;font-size:16px;line-height:1.3;font-weight:700;color:{ink};text-decoration:none">{html.escape(label)}</a></td></tr>', width="auto")

    # ---- blocks ------------------------------------------------------------------------------------------------
    def title(self, text, label="", sub=""):
        """The result in one line. label: small line above it. sub: one sentence below."""
        self.head = (text, label, sub); self.out.append("\n".join(x for x in (_plain(label), _plain(text).replace("\n", " "), _plain(sub)) if x)); return self

    def text(self, *paragraphs):
        for x in paragraphs: self._put(self._p(self._t(x)), _plain(x), 18 if self.look != "plain" else 16)
        return self

    def heading(self, text):
        size = self.k["b"] + (1 if self.look in ("plain", "formal") else 2)
        return self._put(self._p(self._t(text), size, weight=700, lh=1.4, extra="padding-top:8px;"), _plain(text), 12)

    def bullets(self, *items):
        rows = "".join(f'<tr><td valign="top" width="18" style="font-size:{self.k["b"]}px;line-height:1.65;color:{self.accent};padding-bottom:6px">•</td><td style="font-size:{self.k["b"]}px;line-height:1.65;color:{INK};padding-bottom:6px">{self._t(x)}</td></tr>' for x in items)
        return self._put(self._table(rows), "\n".join("- " + _plain(x).replace("\n", " ") for x in items), 18)

    def steps(self, *items):
        """What to do, in order: "text" or ("title", "detail")."""
        rows, text = "", []
        for n, x in enumerate(items, 1):
            a, b = x if isinstance(x, (tuple, list)) else ("", x)
            body = (self._p(self._t(a), weight=700, lh=1.5) if a else "") + self._p(self._t(b), 15 if a else 0, SOFT if a else INK, lh=1.6)
            num = f'<div style="width:26px;height:26px;border-radius:13px;background:{self.tint};color:{self.on_tint};font-size:14px;line-height:26px;font-weight:700;text-align:center">{n}</div>'
            rows += f'<tr><td valign="top" width="40" style="padding:0 0 16px">{num}</td><td valign="top" style="padding:0 0 16px">{body}</td></tr>'
            text.append(f"{n}. " + _plain(f"{a}: {b}" if a else b).replace("\n", " "))
        return self._put(self._table(rows), "\n".join(text), 10)

    def facts(self, rows, title=""):
        """Name and value pairs; the one people look for first goes first. dict or [(name, value)]."""
        rows = _pairs(rows); formal, boxed = self.look == "formal", self.look in ("warm", "bold", "alert"); out = ""
        for i, (k, v) in enumerate(rows):
            if formal: a = f"padding:10px 14px;background:#f4f6f8;border-bottom:1px solid #d5dae0;{'border-top:1px solid #9aa4b0;' if not i else ''}"; b = f"padding:10px 14px;border-bottom:1px solid #d5dae0;{'border-top:1px solid #9aa4b0;' if not i else ''}"
            else:
                line = f"border-top:1px solid {mix(self.fill, '#ffffff', .8) if boxed else LINE};" if i else ""
                a = f"padding:11px 12px 11px 0;{line}"; b = f"padding:11px 0;{line}"
            out += f'<tr><td class="k" valign="top" width="27%" style="{a}font-size:14px;line-height:1.6;color:{SOFT}">{self._t(k)}</td><td valign="top" style="{b}font-size:15px;line-height:1.6;color:{INK};font-weight:{700 if not i and not formal and len(_plain(v)) < 27 else 400}">{self._t(v)}</td></tr>'
        inner = self._table(out)
        if boxed: inner = self._table(f'<tr><td class="b" style="background:{self.tint};border-radius:12px;padding:10px 22px">{inner}</td></tr>')
        elif not formal: inner = self._table(f'<tr><td style="border-top:2px solid {INK if self.look == "clean" else LINE};border-bottom:1px solid {LINE}">{inner}</td></tr>')
        if title: self.heading(title)
        return self._put(inner, "\n".join(f"{_plain(k)}: {_plain(v)}".replace("\n", ", ") for k, v in rows))

    def table(self, head, rows, total=None, title="", note=""):
        """A small table (up to 5 columns read well on a phone); columns of numbers align right. total: one amount, or the last rows as [(name, amount)] with the grand total last."""
        n = len(head); rows = [(["" if x is None else str(x) for x in r] + [""] * n)[:n] for r in rows]
        total = [] if total is None else [(self.w["total"], total)] if not isinstance(total, (list, tuple)) else list(total)
        total = [[str(k), *[""] * (n - 2), str(v)] for k, v in total] if total and isinstance(total[0], (list, tuple)) else [list(map(str, total))] if total else []
        right = [bool(rows) and all(NUMBER.match(r[i].replace("*", "").strip()) or not r[i].strip() or r[i].strip() == "-" for r in rows) for i in range(n)]
        cell = lambda x, i, style, tag="td": f'<{tag} align="{"right" if right[i] else "left"}" valign="top" style="padding:10px {0 if i == n - 1 and self.look != "formal" else 10}px 10px {0 if not i and self.look != "formal" else 10}px;font-size:14px;line-height:1.55;{style}{"white-space:nowrap;" if right[i] else ""}">{self._t(x)}</{tag}>'
        ground = f"background:{self.tint};" if self.look == "formal" else ""
        out = "<tr>" + "".join(cell(x, i, f"color:{SOFT};font-weight:700;font-size:13px;border-bottom:1px solid {'#9aa4b0' if self.look == 'formal' else INK};{ground}", "th") for i, x in enumerate(head)) + "</tr>"
        out += "".join("<tr>" + "".join(cell(x, i, f"color:{INK};border-bottom:1px solid {LINE};") for i, x in enumerate(r)) + "</tr>" for r in rows)
        for t, r in enumerate(total, 1):
            css = f"color:{INK};font-weight:700;font-size:15px;{ground}" if t == len(total) else f"color:{SOFT};"
            out += "<tr>" + "".join(cell(x, i, css + (f"border-top:1px solid {INK};" if t == 1 else "")) for i, x in enumerate(r)) + "</tr>"
        if title: self.heading(title)
        if note: out += f'<tr><td colspan="{n}" style="padding:10px 0 0;font-size:13px;line-height:1.6;color:{SOFT}">{self._t(note)}</td></tr>'
        line = lambda r, gap="-": " / ".join(x for x in (_plain(x).replace("\n", " ").strip() or gap for x in r) if x)
        return self._put(self._table(out).replace(' role="presentation"', "", 1), "\n".join([line(head, ""), *map(line, rows), *(line(r, "") for r in total), *([_plain(note)] if note else [])]))

    def items(self, rows, totals=(), title=""):
        """Ordered goods: [(name, detail, price)] or [(name, detail, price, picture)]; totals: [(name, amount)], the last one is what was paid."""
        out, text = "", []
        for name, detail, price, *pic in rows:
            shot = f'<td width="76" valign="top" style="padding:14px 0;border-bottom:1px solid {LINE}"><img src="{html.escape(_file(pic[0]))}" width="64" height="64" alt="" style="display:block;border-radius:8px;object-fit:cover"></td>' if pic and pic[0] else ""
            out += f'<tr>{shot}<td valign="top" style="padding:14px 12px 14px 0;border-bottom:1px solid {LINE}">{self._p(self._t(name), 15, weight=700, lh=1.5)}{self._p(self._t(detail), 14, SOFT, lh=1.5) if detail else ""}</td><td align="right" valign="top" style="padding:14px 0;border-bottom:1px solid {LINE};font-size:15px;line-height:1.5;color:{INK};white-space:nowrap">{self._t(price)}</td></tr>'
            text.append(_plain(" / ".join(str(x) for x in (name, detail, price) if x)))
        table = self._table(f'{out}'); sums = ""
        for i, (k, v) in enumerate(_pairs(totals)):
            last = i == len(_pairs(totals)) - 1; css = f"font-size:{18 if last else 14}px;line-height:1.5;color:{INK if last else SOFT};font-weight:{700 if last else 400};padding:{'12px' if last or not i else '4px'} 0 0"
            sums += f'<tr><td style="{css}">{self._t(k)}</td><td align="right" style="{css};white-space:nowrap">{self._t(v)}</td></tr>'; text.append(f"{_plain(k)}: {_plain(v)}")
        if title: self.heading(title)
        return self._put(table + (self._table(sums) if sums else ""), "\n".join(text), 28)

    def amount(self, value, label="", note=""):
        """One figure the mail is about."""
        box = (self._p(self._t(label), 14, self.on_tint, 700, 1.5) if label else "") + f'<div class="n" style="font-size:32px;line-height:1.3;font-weight:800;letter-spacing:-.02em;color:{INK};padding:2px 0">{self._t(value)}</div>' + (self._p(self._t(note), 14, SOFT, lh=1.6) if note else "")
        return self._put(self._table(f'<tr><td class="b" style="background:{self.tint};border-radius:{4 if self.look == "formal" else 12}px;padding:20px 24px">{box}</td></tr>'), "\n".join(x for x in (f"{_plain(label)}: {_plain(value)}" if label else _plain(value), _plain(note)) if x))

    def figures(self, *items):
        """Two to four numbers side by side: (value, label) or (value, label, change)."""
        w = 100 // len(items); cells = "".join(f'<td class="f" valign="top" width="{w}%" style="padding:0 {14 if i < len(items) - 1 else 0}px 0 {14 if i else 0}px;{f"border-left:1px solid {LINE}" if i else ""}"><div class="g" style="font-size:25px;line-height:1.3;font-weight:800;letter-spacing:-.02em;color:{INK}">{self._t(x[0])}</div>{self._p(self._t(x[1]), 13, SOFT, lh=1.5)}{self._p(self._t(x[2]), 13, self.accent, 700, 1.5) if len(x) > 2 and x[2] else ""}</td>' for i, x in enumerate(items))
        return self._put(self._table(f"<tr>{cells}</tr>"), "\n".join(f"{_plain(x[1])}: {_plain(x[0])}" + (f" ({_plain(x[2])})" if len(x) > 2 and x[2] else "") for x in items), 28)

    def code(self, value, note=""):
        """A one-time number or a coupon."""
        box = f'<div class="c" style="font-size:36px;line-height:1.3;font-weight:800;letter-spacing:.18em;color:{INK};padding-left:.18em">{self._t(value)}</div>' + (self._p(self._t(note), 14, SOFT, lh=1.6, extra="padding-top:4px;") if note else "")
        return self._put(self._table(f'<tr><td align="center" style="background:{self.tint};border-radius:12px;padding:24px 16px">{box}</td></tr>'), "\n".join(x for x in (_plain(value), _plain(note)) if x))

    def button(self, label, url, second=None):
        """The one thing to do; second=(label, url) for the lesser choice."""
        cells = f'<td class="s" style="padding:0 10px 8px 0">{self._button(label, url)}</td>' + (f'<td class="s" style="padding:0 0 8px">{self._button(*second, ghost=True)}</td>' if second else "")
        inner = self._table(f"<tr>{cells}</tr>", width="auto")
        if self.look == "warm": inner = f'<div align="center" style="text-align:center">{inner.replace("<table ", "<table align=center ", 1)}</div>'
        return self._put(inner, "\n".join(f"{a}: {b}" for a, b in ((label, url), *([second] if second else []))), 20)

    def choices(self, *items, low="", high=""):
        """Answer with one tap: [(label, url)], for example 0 to 10 or 참석/불참. low, high: what the ends mean."""
        cells = "".join(f'<td width="{100 // len(items)}%" style="padding:0 {2 if len(items) > 5 else 4}px"><a href="{html.escape(u)}" style="display:block;padding:{11 if len(items) > 5 else 13}px 0;border:1px solid {mix(self.accent, "#ffffff", .6)};border-radius:8px;background:#ffffff;text-align:center;font-size:15px;line-height:1.3;font-weight:700;color:{self.accent};text-decoration:none">{html.escape(str(l))}</a></td>' for l, u in items)
        ends = self._table(f'<tr><td style="padding:8px 4px 0;font-size:13px;line-height:1.5;color:{SOFT}">{self._t(low)}</td><td align="right" style="padding:8px 4px 0;font-size:13px;line-height:1.5;color:{SOFT}">{self._t(high)}</td></tr>') if low or high else ""
        return self._put(self._table(f"<tr>{cells}</tr>") + ends, "\n".join(f"{l}: {u}" for l, u in items) + (f"\n({_plain(low)} - {_plain(high)})" if low or high else ""))

    def note(self, text, tone="info", title=""):
        """What must not be missed. tone: info, good, warn, bad, calm."""
        c = TONES.get(tone, tone); ground = mix(c, "#ffffff", .93)
        return self._put(self._table(f'<tr><td class="b" style="background:{ground};border-left:4px solid {c};border-radius:{0 if self.look == "formal" else 6}px;padding:14px 18px">{self._p(self._t(title), 15, readable(c, ground), 700, 1.5) if title else ""}{self._p(self._t(text), 15, INK, lh=1.65)}</td></tr>'), "\n".join(x for x in (_plain(title), _plain(text)) if x))

    def quote(self, text, who=""):
        """Words of somebody else: the letter being answered, a customer, a teacher."""
        return self._put(self._table(f'<tr><td style="border-left:3px solid {mix(self.fill, "#ffffff", .5)};padding:2px 0 2px 18px">{self._p(self._t(text), lh=1.7, color="#3a4250")}{self._p(self._t(who), 14, SOFT, lh=1.6, extra="padding-top:6px;") if who else ""}</td></tr>'), f"“{_plain(text)}”" + (f"\n{_plain(who)}" if who else ""))

    def progress(self, steps, at):
        """Where it is now: progress(["주문 확인", "포장", "배송 중", "도착"], at=3)."""
        at = min(max(int(at), 1), len(steps)); w = 100 // len(steps); cells = "".join(f'<td width="{w}%" valign="top" style="padding:0 {0 if i == len(steps) else 4}px 0 0"><div style="height:5px;font-size:0;line-height:5px;border-radius:3px;background:{self.fill if i <= at else "#d9dde3"}">&nbsp;</div>{self._p(html.escape(s), 13, INK if i == at else SOFT, 700 if i == at else 400, 1.5, "padding-top:8px;")}</td>' for i, s in enumerate(steps, 1))
        now = {"ko": "현재 단계"}.get(self.lang, "Now")
        return self._put(self._table(f"<tr>{cells}</tr>"), f"{now}: {steps[at - 1]} ({at}/{len(steps)})")

    def timeline(self, rows, title=""):
        """[(time, what happened)], in the order given."""
        rows = _pairs(rows); wide = min(150, 22 + max(sum(14 if ch > "ᄀ" else 8 for ch in _plain(a)) for a, _ in rows))
        out = "".join(f'<tr><td valign="top" width="{wide}" style="padding:0 14px 16px 0;font-size:14px;line-height:1.6;color:{SOFT}">{self._t(a)}</td><td valign="top" style="border-left:2px solid {mix(self.fill, "#ffffff", .65)};padding:0 0 16px 18px;font-size:15px;line-height:1.6;color:{INK}">{self._t(b)}</td></tr>' for a, b in rows)
        if title: self.heading(title)
        return self._put(self._table(out), "\n".join(f"{_plain(a)}  {_plain(b)}".replace("\n", " ") for a, b in rows), 14)

    def event(self, name, start, end=None, place="", address="", url="", tz="Asia/Seoul", detail=""):
        """Date tile, time and place, a Google Calendar link and invite.ics for the others. start, end: "2027-01-21 14:00"; date only = all day."""
        zone = zoneinfo.ZoneInfo(tz); day = len(str(start).strip()) <= 10
        a = datetime.datetime.fromisoformat(str(start)); b = datetime.datetime.fromisoformat(str(end)) if end else a + datetime.timedelta(days=0 if day else 0, hours=0 if day else 1)
        a, b = (x.astimezone(zone) if x.tzinfo else x.replace(tzinfo=zone) for x in (a, b))
        ko = self.lang == "ko"; wd = lambda x: self.w["days"][x.weekday()]
        date = lambda x: f"{x.year}년 {x.month}월 {x.day}일({wd(x)})" if ko else f"{wd(x)}, {x.day} {MONTHS[x.month - 1]} {x.year}"
        zname = {"Asia/Seoul": "KST"}.get(tz) or a.tzname()
        when = date(a) + (f" ~ {date(b)}" if day and b.date() > a.date() else "") if day else f"{date(a)} {a:%H:%M}{'~' if ko else '–'}" + (f"{b:%H:%M}" if b.date() == a.date() else f" {date(b).removeprefix(f'{a.year}년 ')} {b:%H:%M}") + ("" if ko and tz == "Asia/Seoul" else f" {zname}" + (f" ({a.astimezone(datetime.timezone.utc):%H:%M} UTC)" if a.utcoffset() else ""))
        last = b + datetime.timedelta(days=1) if day else b
        stamp = lambda x: f"{x:%Y%m%d}" if day else f"{x.astimezone(datetime.timezone.utc):%Y%m%dT%H%M%SZ}"
        where = ", ".join(x for x in (place, address) if x)
        gcal = "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode({"action": "TEMPLATE", "text": name, "dates": f"{stamp(a)}/{stamp(last)}", "location": where, "details": detail or url, "ctz": tz})
        ics = lambda s: re.sub(r"([\\;,])", r"\\\1", str(s)).replace("\n", "\\n")
        v = f"VALUE=DATE:{stamp(a)}" if day else stamp(a); v2 = f"VALUE=DATE:{stamp(last)}" if day else stamp(last); sep = ";" if day else ":"
        # DTSTAMP is fixed: a file that changes with every run would make the same mail a new mailing to everybody
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ClawPod//resend-email//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT", f"UID:{uuid.uuid5(uuid.NAMESPACE_URL, name + stamp(a) + self.sender)}", f"DTSTAMP:{a.astimezone(datetime.timezone.utc):%Y%m%dT%H%M%SZ}", f"DTSTART{sep}{v}", f"DTEND{sep}{v2}", f"SUMMARY:{ics(name)}", *([f"LOCATION:{ics(where)}"] if where else []), *([f"DESCRIPTION:{ics(detail or url)}"] if detail or url else []), "END:VEVENT", "END:VCALENDAR"]
        def fold(line):                      # RFC 5545: at most 75 bytes a line
            out, now = [], ""
            for ch in line:
                if len((now + ch).encode()) > 73: out.append(now); now = " "
                now += ch
            return "\r\n".join([*out, now])
        self.files["invite.ics"] = "\r\n".join(map(fold, lines)) + "\r\n"; self.attachments.append({"path": "invite.ics", "contentType": "text/calendar; charset=utf-8"})
        tile = self._table(f'<tr><td align="center" bgcolor="{self.fill}" style="background:{self.fill};color:{self.on};border-radius:10px 10px 0 0;font-size:13px;line-height:26px;font-weight:700">{f"{a.month}월" if ko else MONTHS[a.month - 1]}</td></tr><tr><td align="center" style="background:#ffffff;border:1px solid {mix(self.fill, "#ffffff", .7)};border-top:0;border-radius:0 0 10px 10px;padding:4px 0 8px"><div style="font-size:30px;line-height:1.2;font-weight:800;color:{INK}">{a.day}</div><div style="font-size:13px;line-height:1.3;color:{SOFT}">{wd(a) + ("요일" if ko else "")}</div></td></tr>', width="78")
        body = self._p(self._t(name), 17, weight=700, lh=1.45) + self._p(html.escape(when), 15, lh=1.6, extra="padding-top:4px;") + (self._p(self._t(f"{place}" + (f"\n{address}" if address else "")), 15, SOFT, lh=1.6) if where else "") + f'<div style="padding-top:6px;font-size:14px;line-height:1.6"><a href="{html.escape(gcal)}" style="color:{self.on_tint};text-decoration:underline;text-underline-offset:3px">{self.w["cal"]}</a></div>'
        return self._put(self._table(f'<tr><td class="b" style="background:{self.tint};border-radius:14px;padding:22px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td width="98" valign="top">{tile}</td><td valign="top">{body}</td></tr></table></td></tr>'),
                         f"{_plain(name)}\n{self.w['when']}: {when}" + (f"\n{self.w['where']}: {_plain(where)}" if where else "") + f"\n{self.w['ics']}")

    def picture(self, path, alt="", url="", caption=""):
        """A picture file beside the mail (attached inline when sent) or an https address."""
        img = f'<img src="{html.escape(_file(path))}" width="{600 - 2 * self.k["pad"]}" alt="{html.escape(alt)}" style="display:block;width:100%;height:auto;border:0;border-radius:{0 if self.look == "formal" else 10}px">'
        if url: img = f'<a href="{html.escape(url)}">{img}</a>'
        return self._put(img + (self._p(self._t(caption), 13, SOFT, lh=1.6, extra="padding-top:8px;") if caption else ""), "\n".join(x for x in (f"[{alt}]" if alt else "", _plain(caption), url) if x))

    def person(self, name, role="", *lines):
        """Who signs: person("서지안", "영업팀 매니저", "02-000-0000", "seo@example.com")."""
        body = self._p(f'<b style="font-weight:700">{self._t(name)}</b>' + (f' <span style="color:{SOFT}">{self._t(role)}</span>' if role else ""), 15, lh=1.6) + self._p("<br>".join(self._t(x) for x in lines), 14, SOFT, lh=1.6)
        return self._put(self._table(f'<tr><td style="border-top:1px solid {LINE};padding-top:16px">{body}</td></tr>') if self.look in ("plain", "formal") else body, "\n".join([", ".join(x for x in (_plain(name), _plain(role)) if x), *map(_plain, lines)]))

    def signed(self, date, name, role=""):
        """Closing of an official letter: date, then organisation or office in the middle."""
        return self._put(f'<div style="text-align:center;padding:12px 0 4px">{self._p(self._t(date), 15, SOFT)}<div style="font-size:21px;line-height:1.5;font-weight:700;letter-spacing:.02em;color:{INK};padding-top:6px">{self._t(name)}</div>{self._p(self._t(role), 14, SOFT) if role else ""}</div>', "\n".join(x for x in (_plain(date), _plain(name), _plain(role)) if x))

    def line(self): return self._put(f'<div style="height:1px;line-height:1px;font-size:0;background:{LINE}">&nbsp;</div>')

    def footer(self, *lines, why="", unsubscribe=""):
        """Who sent it and how to reach them; why: the reason this reader got it; unsubscribe: https or mailto address, also set as the button Gmail shows."""
        rows = [self._t(x, SOFT) for x in (*lines, why) if x]; self.foot_text = [_plain(x) for x in (*lines, why) if x]
        if unsubscribe:
            rows.append(f'<a href="{html.escape(unsubscribe)}" style="color:{SOFT};text-decoration:underline">{self.w["unsub"]}</a>'); self.foot_text.append(f"{self.w['unsub']}: {unsubscribe.removeprefix('mailto:')}")
            self.headers["List-Unsubscribe"] = f"<{unsubscribe}>"
        self.foot = "<br>".join(rows); return self

    def attach(self, path, name=""):
        self.attachments.append({"path": str(path), **({"filename": name} if name else {})}); return self

    # ---- the whole ---------------------------------------------------------------------------------------------
    def _mark(self, color, size=16, center=False):
        if self.logo: return f'<img src="{html.escape(self.logo)}" height="28" alt="{html.escape(self.sender)}" style="display:{"inline-block" if center else "block"};height:28px;width:auto;border:0">'
        return f'<span style="font-size:{size}px;line-height:1.4;font-weight:800;letter-spacing:-.01em;color:{color}">{html.escape(self.sender)}</span>' if self.sender else ""

    def html(self):
        k, pad, (title, label, sub) = self.k, self.k["pad"], self.head or ("", "", "")
        big = lambda color, size=0, extra="": f'<h1 class="h" style="margin:0;font-size:{size or k["h"]}px;line-height:1.35;font-weight:800;letter-spacing:-.02em;color:{color};{extra}">{self._t(title, color)}</h1>' if title else ""
        lab = lambda color, extra="": f'<div style="font-size:14px;line-height:1.5;font-weight:700;color:{color};padding-bottom:6px;{extra}">{self._t(label, color)}</div>' if label else ""
        subt = lambda color, extra="": f'<div style="font-size:16px;line-height:1.65;color:{color};padding-top:10px;{extra}">{self._t(sub, color)}</div>' if sub else ""
        mark = self.sender or self.logo; gap = lambda h: f'<tr><td style="height:{h}px;line-height:{h}px;font-size:0">&nbsp;</td></tr>'
        over = self._mark(self.on_tint, 15, True) + '<div style="height:14px;line-height:14px;font-size:0">&nbsp;</div>' if mark else ""
        row = lambda inner, css: f'<tr><td class="p" style="{css}">{inner}</td></tr>' if inner else ""
        corner = f"border-radius:{k['r']}px {k['r']}px 0 0"
        if self.look == "plain": top = row(self._mark(self.accent), f"padding:0 {pad}px 20px") + row(lab(SOFT) + big(INK) + subt(SOFT), f"padding:0 {pad}px 18px")
        elif self.look == "clean": top = row(self._mark(self.accent, 17), f"padding:32px {pad}px 26px") + (row(lab(self.accent) + big(INK) + subt(SOFT), f"padding:{0 if mark else 34}px {pad}px 24px") or ("" if mark else gap(32)))
        elif self.look == "formal":
            meta = "".join(f'<div style="font-size:13px;line-height:1.7;color:{SOFT}">{self._t(a)}&nbsp; <span style="color:{INK}">{self._t(b)}</span></div>' for a, b in self.meta)
            top = row(self._table(f'<tr><td valign="bottom" style="padding-bottom:14px">{self._mark(INK, 18)}</td><td align="right" valign="bottom" style="padding-bottom:12px">{meta}</td></tr>', f"border-bottom:3px solid {self.fill}"), f"padding:8px {pad}px 28px") + row(lab(self.accent) + big(INK) + subt(SOFT), f"padding:0 {pad}px 22px")
        elif self.look == "warm": top = row(f'<div style="text-align:center">{over}{lab(self.on_tint)}{big(INK)}{subt(SOFT)}</div>', f"padding:34px {pad}px 32px;background:{self.band};{corner}") + '<tr><td style="height:30px;line-height:30px;font-size:0">&nbsp;</td></tr>'
        elif self.look == "alert": top = row(self._table(f'<tr><td style="font-size:15px;line-height:1.5;font-weight:700;color:{self.on}">{self._t(self.status or label, self.on)}</td><td align="right" style="font-size:14px;line-height:1.5;color:{self.on}">{html.escape(self.sender)}</td></tr>'), f"padding:14px {pad}px;background:{self.fill};{corner}") + row((lab(self.accent) if self.status else "") + big(INK) + subt(SOFT), f"padding:28px {pad}px 22px")
        else: top = row((self._mark(self.on, 16) + '<div class="q" style="height:44px;line-height:44px;font-size:0">&nbsp;</div>' if mark else "") + lab(self.on, "opacity:.92;") + big(self.on, 0, "line-height:1.25;") + subt(self.on, "padding-top:14px;"), f"padding:32px {pad}px 40px;background:{self.fill};{corner}") + '<tr><td style="height:34px;line-height:34px;font-size:0">&nbsp;</td></tr>'
        inside = self.look in ("plain", "formal"); foot = f'<div style="font-size:13px;line-height:1.7;color:{SOFT}">{self.foot}</div>' if self.foot else ""
        if foot and inside: foot_in, foot_out = f'<tr><td class="p" style="padding:8px {pad}px 8px"><div style="border-top:1px solid {LINE};padding-top:14px">{foot}</div></td></tr>', ""
        else: foot_in, foot_out = f'<tr><td style="height:16px;line-height:16px;font-size:0">&nbsp;</td></tr>', f'<tr><td class="p" align="{"center" if self.look == "warm" else "left"}" style="padding:20px {pad}px 8px">{foot}</td></tr>' if foot else ""
        edge = f"border:1px solid {k['edge']};" if k["edge"] else ""
        hidden = f'<div style="display:none;max-height:0;max-width:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:{self.page};mso-hide:all">{html.escape(self.preheader)}{"&#8199;&#847; " * 60}</div>' if self.preheader else ""
        left = ' align="left"' if self.look == "plain" else ' align="center"'
        return f'''<!doctype html>
<html lang="{self.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><meta name="format-detection" content="telephone=no,date=no,address=no,email=no">
<title>{html.escape(FIELD.sub("", self.subject))}</title>
<style>@media (max-width:600px){{.p{{padding-left:{22 if pad > 10 else 4}px!important;padding-right:{22 if pad > 10 else 4}px!important}}.b{{padding-left:16px!important;padding-right:16px!important}}.h{{font-size:{min(k["h"], 29 if self.look == "bold" else 23)}px!important}}.n{{font-size:27px!important}}.g{{font-size:20px!important}}.c{{font-size:30px!important}}.q{{height:20px!important;line-height:20px!important}}.o{{padding:{"12px 8px" if pad > 10 else "16px 12px"}!important}}.k{{width:29%!important}}}}</style></head>
<body style="margin:0;padding:0;background:{self.page};-webkit-text-size-adjust:100%">{hidden}
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{self.page}" style="background:{self.page}"><tr><td class="o"{left} style="padding:{"24px 20px" if inside else "32px 12px"}">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]--><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;font-family:{FONT};word-break:keep-all;overflow-wrap:anywhere"><tr><td>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="border-collapse:separate;background:#ffffff;{edge}border-radius:{k["r"]}px">
{top}
{chr(10).join(self.rows)}
{foot_in}</table></td></tr>{foot_out}</table><!--[if mso]></td></tr></table><![endif]--></td></tr></table></body></html>
'''

    def plain(self):
        """The text part: the same content in plain sentences."""
        head = [x for x in (self.status, " / ".join(f"{_plain(a)} {_plain(b)}" for a, b in self.meta)) if x]
        return "\n\n".join([*head, *self.out, *(["\n".join(self.foot_text)] if self.foot_text else [])]) + "\n"

    def save(self, folder="", **fields):
        """Write mail.html, mail.txt and send.json. fields go to the harness as they are: from_, to, recipientsFile, replyTo, cc, scheduledAt, idempotencyKey …"""
        folder = pathlib.Path(folder or (sys.argv[1] if len(sys.argv) > 1 else "out")).absolute(); folder.mkdir(parents=True, exist_ok=True)
        (folder / "mail.html").write_text(self.html(), encoding="utf-8"); (folder / "mail.txt").write_text(self.plain(), encoding="utf-8")
        for name, body in self.files.items(): (folder / name).write_bytes(body.encode())
        send = {{"from_": "from"}.get(k, k): v if isinstance(v, (str, bool, int, float)) else json.dumps(v, ensure_ascii=False) for k, v in fields.items() if v not in (None, "")}
        send = {"from": "", **send, "subject": self.subject, "htmlFile": str(folder / "mail.html"), "textFile": str(folder / "mail.txt")}
        # a file of the kit lies in the folder; one named by the author is meant from where the script runs
        if self.attachments: send["attachments"] = json.dumps([{**x, "path": x["path"] if x["path"].startswith("http") else str(folder / x["path"] if x["path"] in self.files else pathlib.Path(_file(x["path"])).absolute())} for x in self.attachments], ensure_ascii=False)
        if self.headers: send["headers"] = json.dumps({**self.headers, **json.loads(send.get("headers", "{}"))}, ensure_ascii=False)
        (folder / "send.json").write_text(json.dumps(send, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        names = sorted({m[1] for m in FIELD.finditer(self.subject + self.html() + json.dumps(self.headers, ensure_ascii=False))})
        note = {"warning": "longer than 100 KB: Gmail cuts the end off, footer included; shorten the table or link to the full list"} if (folder / "mail.html").stat().st_size > 100_000 else {}
        print(json.dumps({"folder": str(folder), "subject": self.subject, "fields": names, "command": "bulk.send" if names or "recipientsFile" in send else "send", **note}, ensure_ascii=False))
        return folder
