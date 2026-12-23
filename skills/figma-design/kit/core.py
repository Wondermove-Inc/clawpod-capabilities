#!/usr/bin/env python3
"""The engine behind figkit: themes, layers, automatic components, prototype links and the script writer."""
import concurrent.futures as cf
import functools
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICONS = HERE.parent / 'examples' / 'icons'
SANS, SERIF = 'Noto Sans CJK KR', 'Noto Serif CJK KR'      # Figma calls these Noto Sans KR and Noto Serif KR; the .fig copy is renamed
# Google Fonts (all OFL, all in Figma's own font list). Fetched once into ~/.local/share/fonts; Noto stands in when offline.
GOOGLE = {'Jua': ['jua/Jua-Regular'], 'Black Han Sans': ['blackhansans/BlackHanSans-Regular'], 'Do Hyeon': ['dohyeon/DoHyeon-Regular'],
          'Song Myung': ['songmyung/SongMyung-Regular'], 'Gowun Batang': ['gowunbatang/GowunBatang-Bold', 'gowunbatang/GowunBatang-Regular'],
          'Gothic A1': ['gothica1/GothicA1-Black', 'gothica1/GothicA1-Bold'], 'Hahmlet': ['hahmlet/Hahmlet[wght]'], 'Gaegu': ['gaegu/Gaegu-Bold'],
          'IBM Plex Sans KR': [f'ibmplexsanskr/IBMPlexSansKR-{w}' for w in ('Regular', 'Medium', 'SemiBold', 'Bold')],
          'Bagel Fat One': ['bagelfatone/BagelFatOne-Regular'], 'Nanum Myeongjo': ['nanummyeongjo/NanumMyeongjo-ExtraBold']}

# ---------------------------------------------------------------- themes
# light / dark: canvas, surface, sunken, ink, brand, accent. Everything else is derived, and text colours are pushed to 4.5:1.
# art: sky, sun, main, deep, light, spark (illustrations). shape: line | shadow | flat | hard.
THEMES = {
    'butter': dict(light='FFFDF6 FFFFFF FFF1C2 2B1A10 FFCF33 D9480F', dark='1D130C 2A1D14 38281B FFF6E3 FFCF33 FF8A4C', art='FFE48A FF8A4C FFCF33 7A4522 FFF7E0 D9480F',
                   display=('Jua', 'Regular', SANS, 'Black'), radius=(10, 16, 24, 999), shape='flat'),
    'pop': dict(light='FFFFFF FFFFFF EEF0FF 11121A 2B3BFF FF4B3E', dark='11121A 1B1D2A 262A3D FFFFFF 7C88FF FF6F61', art='C9CFFF FF4B3E 2B3BFF 11121A FFFFFF FFD02E',
                display=('Black Han Sans', 'Regular', SANS, 'Black'), radius=(0, 0, 0, 0), shape='hard'),
    'gallery': dict(light='F3F4F2 FFFFFF E6E8E4 141614 141614 C8371F', dark='121412 1C1F1C 272B27 F3F4F2 F3F4F2 FF7A5E', art='D5DBD8 C8371F 7E8F8C 2B3A3A F3F4F2 B9A88C',
                    display=(SERIF, 'Bold', SERIF, 'Bold'), radius=(0, 2, 2, 2), shape='line'),
    'forest': dict(light='F4F8F1 FFFFFF E1EBDB 10271D 1E6B45 E8743B', dark='0C1A13 14271D 1D3528 F0F7EC 8FD6A4 FFA36F', art='D6E8CF FFC46B 4E9A6B 14452F F7FBF4 E8743B',
                   display=('Gowun Batang', 'Bold', SERIF, 'Bold'), radius=(12, 20, 28, 999), shape='flat'),
    'steel': dict(light='F4F6F7 FFFFFF E9EDEF 0F1B22 0B5F73 E8590C', dark='0D151A 152027 1F2C34 EDF3F5 5CC4DA FF9152', art='D5E3E7 FFB07C 0B5F73 0A2B36 F7FAFB E8590C',
                  display=('IBM Plex Sans KR', 'Bold', SANS, 'Bold'), body='IBM Plex Sans KR', radius=(4, 6, 8, 6), shape='line'),
    'night': dict(light='F6F7F2 FFFFFF E9EBE2 101114 101114 5B4BFF', dark='0B0C0F 16181D 22252C F5F6F0 CCFF3D 9C8CFF', art='22252C CCFF3D 5B4BFF 0B0C0F F5F6F0 FF6A55', mode='dark',
                  display=('Gothic A1', 'Black', SANS, 'Black'), radius=(8, 14, 22, 999), shape='flat'),
    'civic': dict(light='FFFFFF FFFFFF EEF2F8 16191F 1450A8 C2410C', dark='10141B 1A202A 252D3A F4F7FB 8DB8FF FFA36F', art='D8E5F8 FFC857 1450A8 0B2C61 FFFFFF E2574C',
                  display=(SANS, 'Bold', SANS, 'Bold'), radius=(6, 8, 12, 8), shape='line', scale=1.07),
    'plum': dict(light='FFF9FA FFFFFF FBE6EA 33101F 7B1E45 E4572E', dark='1E0C14 2C131E 3D1C2A FFEFF3 FF9DBB FF8A6B', art='FBD3DC F08A5D 7B1E45 3D0E23 FFF3F5 E4572E',
                 display=('Song Myung', 'Regular', SERIF, 'Bold'), radius=(12, 18, 28, 999), shape='shadow'),
    'wire': dict(light='FFFFFF FFFFFF F0F1F3 23272E 23272E 1F5FE0', dark='1B1E24 23272E 2E333C F0F1F3 F0F1F3 7FA7FF', art='E6E8EB C9CDD3 AEB4BC 5B626D FFFFFF 1F5FE0',
                 display=(SANS, 'Bold', SANS, 'Bold'), radius=(4, 6, 8, 6), shape='line', note='Gaegu'),
}
# role: (size on phones, on web pages, on 1920 x 1080 slides, line height %, weight, tracking %)
SCALE = {'display': (34, 64, 120, 122, 'display', -2), 'h1': (27, 40, 68, 130, 'display', -1.5), 'h2': (20, 26, 46, 138, 'bold', -1.5), 'h3': (17, 19, 40, 145, 'bold', -1),
         'body': (15, 16, 34, 155, 'regular', -1), 'strong': (15, 16, 34, 150, 'bold', -1), 'label': (13, 14, 30, 145, 'medium', -0.5), 'caption': (12, 13, 25, 150, 'regular', 0),
         'num': (27, 34, 96, 118, 'display', -1.5), 'note': (21, 24, 42, 120, 'note', 0)}
VAR = {'canvas': 'bg/canvas', 'surface': 'bg/surface', 'sunken': 'bg/sunken', 'inverse': 'bg/inverse', 'ink': 'text/primary', 'ink2': 'text/secondary', 'ink3': 'text/tertiary',
       'onInverse': 'text/on-inverse', 'line': 'border/subtle', 'lineStrong': 'border/control', **{f'art{i}': f'art/{n}' for i, n in enumerate(('sky', 'sun', 'main', 'deep', 'light', 'spark'), 1)}}
for _n in ('brand', 'accent', 'good', 'warn', 'bad'):
    VAR.update({_n: f'{_n}/fill', 'on' + _n.title(): f'{_n}/on-fill', _n + 'Text': f'{_n}/text', _n + 'Soft': f'{_n}/soft', 'on' + _n.title() + 'Soft': f'{_n}/on-soft'})


def hexcolor(c):
    """'#fff', 'C8102E', '#C8102E' or (200, 16, 46) -> '#C8102E'."""
    if isinstance(c, (tuple, list)):
        return _hex(c[:3])
    c = str(c).strip().lstrip('#')
    c = ''.join(x * 2 for x in c) if len(c) in (3, 4) else c
    return '#' + c[:6].upper()


def palette(p):
    """Six colours as 'FFFFFF 000000 ...' or a list of any spelling."""
    return [hexcolor(x) for x in (p.split() if isinstance(p, str) else p)]


def _rgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _hex(c):
    return '#' + ''.join(f'{round(max(0, min(255, v))):02X}' for v in c)


def mix(a, b, t):
    """a with t (0 to 1) of b."""
    return _hex([x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))])


def contrast(a, b):
    def lum(h):
        r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (c / 255 for c in _rgb(h))]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable(c, grounds, want=4.6):
    """c, moved toward black or white until it reads on every ground."""
    end = max(('#000000', '#FFFFFF'), key=lambda e: min(contrast(e, g) for g in grounds))
    for i in range(41):
        d = mix(c, end, i / 40)
        if min(contrast(d, g) for g in grounds) >= want:
            return d
    return end


def tokens(seed, art):
    canvas, surface, sunken, ink, brand, accent = palette(seed)
    grounds = [canvas, surface, sunken]
    dark = contrast(canvas, '#FFFFFF') > 4.5
    t = dict(canvas=canvas, surface=surface, sunken=sunken, inverse=mix(ink, canvas, .02) if not dark else '#F2F3F0', ink=ink, ink2=readable(mix(ink, canvas, .30), grounds + [mix(surface, brand, .13 if not dark else .20)], 5.5),
             ink3=readable(mix(ink, canvas, .48), grounds), line=mix(surface, ink, .11), lineStrong=readable(mix(ink, surface, .6), grounds, 3.1))
    t['onInverse'] = readable(canvas, [t['inverse']])
    for n, c in dict(brand=brand, accent=accent, good='#1E7A4C' if not dark else '#6FD39B', warn='#B45309' if not dark else '#FFC266', bad='#C4262E' if not dark else '#FF8D87').items():
        soft = mix(surface, c, .13 if not dark else .20)
        cap = n.title()
        t.update({n: c, 'on' + cap: max(('#FFFFFF', ink if not dark else canvas), key=lambda e: contrast(e, c)), n + 'Text': readable(c, grounds), n + 'Soft': soft, 'on' + cap + 'Soft': readable(c, [soft])})
        t['on' + cap] = readable(t['on' + cap], [c], 4.5)
    t.update({f'art{i}': c for i, c in enumerate(palette(art), 1)})
    return t


def width(s, size):
    """Roughly how wide a line of text is, in px; a little generous."""
    return size * sum(.94 if x > '\u1100' else .3 if x in ' .,:;|!\'·()' else .72 if x in 'MWmw%@' else .66 if x.isupper() else .58 for x in str(s))


def rows(s, size, w):
    """Roughly how many lines the text takes in w px, wrapping by word."""
    n = 0
    for part in str(s).split('\n'):
        used, n = 0, n + 1
        for word in part.split(' '):
            ww = width(word, size)
            if used and used + ww > w:
                used, n = 0, n + 1
            used += ww + size * .3
    return n


# ---------------------------------------------------------------- layers
class N:
    """One layer. Methods return self, so calls chain: k.text('제목').set(opacity=.6)."""

    def __init__(self, type, name=None, kids=(), w=None, h=None, link=None, img=None, **props):
        self.type, self.name, self.w, self.h, self.link, self.img = type, name, w, h, link, img
        self.kids = [c for c in _flat(kids) if c is not None and c is not False and c != '']
        self.p = {a: b for a, b in props.items() if b is not None}
        self.text = self.path = self.comp = self.tree = self.ref = None
        self.role = self.scrim = self.adjust = self.baked = None
        self.scaled = False      # inside something that is enlarged after it is built: its sizes no longer match the variables

    def set(self, w=None, h=None, name=None, to=None, **props):
        self.w, self.h, self.name, self.link = w or self.w, h or self.h, name or self.name, to or self.link
        props = {a: {'$var': VAR[v]} if a in ('fill', 'stroke') and isinstance(v, str) and v in VAR else v for a, v in props.items()}
        self.p.update(props)
        if self.tree:       # an instance: override its root without touching the main component's layers
            root = N(self.tree.type, self.tree.name, self.tree.kids, self.tree.w, self.tree.h, img=self.tree.img, **{**self.tree.p, **props})
            root.role, root.scrim, root.adjust, root.baked = self.tree.role, self.tree.scrim, self.tree.adjust, True
            self.tree = root
        return self

    def at(self, x, y):
        """Lift the layer out of auto layout, to x, y inside its parent."""
        self.p.update(absolute=True, x=x, y=y)
        return self


def _flat(items):
    for c in items:
        if isinstance(c, (list, tuple)):
            yield from _flat(c)
        else:
            yield c


OVER = ('fill', 'stroke', 'opacity', 'visible', 'effectStyle')     # what an instance may override besides text, picture and link


def _bake(n, parent_dir=None, parent_hugs=False, center=False):
    """Turn w / h into FigCraft sizing, knowing the parent's direction. Same rules everywhere: in a column things fill the width, in a row columns share it."""
    if n.baked:
        return n
    n.baked = True
    for a in ('fill', 'stroke'):
        if isinstance(n.p.get(a), str) and n.p[a] in VAR:
            n.p[a] = {'$var': VAR[n.p[a]]}
    w, h, kind = n.w, n.h, n.type
    if n.role == 'spring' and parent_dir == 'vertical':
        h = 'fill'
    auto = n.p.get('layout')
    if parent_dir:
        if w is None:
            fills = kind in ('frame', 'rectangle') if parent_dir == 'vertical' else (auto == 'vertical')
            if kind == 'text':
                fills = parent_dir == 'vertical' or len(n.text) > 36       # a sentence in a row takes the room that is left
            if kind == 'instance':
                fills = n.comp['wide']
            if center and auto == 'horizontal':
                fills = False
            w = 'fill' if fills and not parent_hugs else ('hug' if auto or kind in ('text', 'instance') else None)
        if parent_hugs and w == 'fill':
            w = 'hug' if auto or kind == 'text' else None
    if n.p.get('absolute') and w == 'fill':
        w = None
    if h is None and auto:
        h = 'hug'
    if kind == 'text':
        n.p['textAutoResize'] = 'widthAndHeight' if w in (None, 'hug') else 'height'
        if n.p.get('maxLines') and w in (None, 'hug'):
            n.p.pop('maxLines')
        if w == 'fill':
            n.p['sizingH'] = 'fill'
        elif w not in (None, 'hug'):
            n.p['width'] = w
    elif kind == 'instance':
        for axis, v in (('H', w), ('V', h)):
            if v == 'fill':
                n.p['sizing' + axis] = 'fill'
            elif v not in (None, 'hug'):
                n.p['width' if axis == 'H' else 'height'] = v
    else:
        for axis, v in (('H', w), ('V', h)):
            if v in ('fill', 'hug'):
                n.p['sizing' + axis] = v
            elif v is not None:
                n.p['width' if axis == 'H' else 'height'] = v
                if auto or parent_dir:
                    n.p['sizing' + axis] = 'fixed'
    if auto == 'horizontal' and w == 'fill' and 'wrap' not in n.p and sum(k.type == 'instance' and k.comp['name'] in ('Button', 'Chip', 'Badge') for k in n.kids) > 1 and not any(k.w == 'fill' or k.role == 'spring' for k in n.kids):
        n.p.update(wrap=True, crossGap=n.p.get('gap', 8))       # what does not fit goes to the next line
    hugs = w == 'hug' if auto else False
    for c in n.kids:
        _bake(c, auto, hugs, n.p.get('crossAlign') == 'center')
    return n


SIZING = ('sizingH', 'sizingV', 'width', 'height', 'x', 'y', 'absolute')


def _sig(n, root=True):
    """Everything an instance can not override: two trees with the same signature are the same component."""
    p = {a: b for a, b in n.p.items() if a not in OVER and not (root and a in SIZING)}
    kids = ['*'] if n.type == 'instance' else [_sig(c, False) for c in n.kids]
    return json.dumps([n.type, p, n.path, n.role, bool(n.img), n.scrim, kids], sort_keys=True, ensure_ascii=False)


def _tree(n):
    return n.tree if n.type == 'instance' else n


def _firstwords(n):
    if n.text:
        return n.text
    for c in _tree(n).kids:
        t = _firstwords(c)
        if t:
            return t
    return ''


class Core:
    def __init__(self, theme='butter', name='', mode=None, brand=None, accent=None, platform='ios', theme_changes=None):
        """theme: a name from THEMES or a dict like one (colours in any spelling). mode: 'light' | 'dark'. brand / accent: the user's own colours as hex.
        platform: 'ios' 393x852 | 'android' 412x915 | 'web' 1440 wide with a larger type scale (Deck uses its own)."""
        self.theme_name = theme if isinstance(theme, str) else 'custom'
        t = dict(THEMES[theme] if isinstance(theme, str) else {**THEMES['civic'], **theme}, **(theme_changes or {}))
        for key in ('light', 'dark', 'art'):
            t[key] = palette(t[key])
        for i, c in ((4, brand), (5, accent)):
            if c:
                c = hexcolor(c)
                t['light'][i] = t['art'][{4: 2, 5: 5}[i]] = c
                t['dark'][i] = c if contrast(c, t['dark'][0]) >= 3 else mix(c, '#FFFFFF', .45)
        self.t, self.name, self.mode, self.platform = t, name, mode or t.get('mode', 'light'), platform
        self.light, self.dark = tokens(t['light'], t['art']), tokens(t['dark'], t['art'])
        self.shape, self.radius = t['shape'], dict(zip(('sm', 'md', 'lg', 'btn'), t['radius']), full=999)
        self.warnings = []
        alias = {'Noto Sans KR': SANS, 'Noto Serif KR': SERIF}
        fam, style, back, back_style = [alias.get(x, x) for x in (*t['display'], SANS, 'Bold')][:4]
        plain_name = lambda f: f.replace(' CJK', '')
        self.fonts = {'display': (fam, style) if self._font(fam, plain_name(back)) else (back, back_style)}
        body = alias.get(t.get('body', SANS), t.get('body', SANS))
        body = body if self._font(body) else SANS
        for w, s in (('regular', 'Regular'), ('medium', 'Medium'), ('bold', 'SemiBold' if body.startswith('IBM') else 'Bold')):
            self.fonts[w] = (body, s)
        note = t.get('note')
        self.fonts['note'] = (note, 'Bold') if note and self._font(note) else (body, 'Medium')
        self.comps, self.order, self.styles, self.pages = {}, [], {}, []
        self.page_now = None
        self._tabs = None
        self.scale = {'web': 1, 'slides': 2}.get(platform, 0)
        self.device_size = (412, 915) if platform == 'android' else (393, 852)

    # -------- fonts and pictures
    def _font(self, family, instead='Noto Sans KR'):
        if family in (SANS, SERIF):
            return True
        self._tried = getattr(self, '_tried', {})
        if family in self._tried:
            return self._tried[family]
        have = subprocess.run(['fc-list', family, 'file'], capture_output=True, text=True).stdout.strip() if shutil.which('fc-list') else ''
        if not have and family in GOOGLE:
            folder = Path.home() / '.local/share/fonts/figkit'
            try:
                folder.mkdir(parents=True, exist_ok=True)
                for f in GOOGLE[family]:
                    with urllib.request.urlopen('https://raw.githubusercontent.com/google/fonts/main/ofl/' + urllib.parse.quote(f) + '.ttf', timeout=15) as r:
                        data = r.read()
                    (folder / (f.split('/')[1] + '.ttf')).write_bytes(data)
                subprocess.run(['fc-cache', '-f', str(folder)], capture_output=True)
                have = 'yes'
            except OSError:
                pass
        if not have:
            self.warnings.append(f'the font {family} is not installed ' + ('and could not be fetched' if family in GOOGLE else 'and not in the kit\'s list of Google Fonts') + f': {instead} is used instead')
        self._tried[family] = bool(have)
        return bool(have)

    def _picture(self, path, w=None, h=None, focus=None):
        """An absolute path the app can place: rotated as the camera meant, not larger than needed, cropped around `focus` when asked."""
        src = Path(path).expanduser()
        if not src.is_file():
            self.warnings.append(f'picture not found, a tint is drawn instead: {path}')
            return None
        info = subprocess.run(['identify', '-format', '%w %h %[orientation] %m\n', str(src)], capture_output=True, text=True).stdout.split() if shutil.which('identify') else []
        if len(info) < 4:
            return str(src.resolve())
        big, turned, odd = max(int(info[0]), int(info[1])) > 2400, info[2] not in ('Undefined', 'TopLeft'), info[3] not in ('JPEG', 'PNG')
        crop = focus and isinstance(w, (int, float)) and isinstance(h, (int, float))
        if not (big or turned or odd or crop):
            return str(src.resolve())
        args = ['convert', str(src) + '[0]', '-auto-orient', '-resize', '2400x2400>']
        if crop:
            iw, ih = (int(info[1]), int(info[0])) if info[2] in ('RightTop', 'LeftBottom') else (int(info[0]), int(info[1]))
            s = min(1, 2400 / max(iw, ih))
            iw, ih, r = iw * s, ih * s, w / h
            cw, ch = (iw, iw / r) if iw / ih < r else (ih * r, ih)
            x, y = (iw - cw) * focus[0], (ih - ch) * focus[1]
            args += ['-crop', f'{cw:.0f}x{ch:.0f}+{x:.0f}+{y:.0f}', '+repage']
        out = Path(tempfile.gettempdir()) / f'figkit-{abs(hash((str(src), src.stat().st_mtime, str(focus), str(w), str(h))))}{".png" if info[3] == "PNG" else ".jpg"}'
        done = subprocess.run(args + ['-quality', '88', str(out)], capture_output=True)
        return str(out) if done.returncode == 0 else str(src.resolve())

    # -------- primitives
    def _c(self, c):
        """A colour: a token name ('brand', 'ink2', ...), '#RRGGBB(AA)', 'none', or a paint dict."""
        if c in VAR:
            return {'$var': VAR[c]}
        return c

    def _frame(self, layout, kids, gap=0, pad=0, fill='none', stroke=None, radius=None, align=None, justify=None, shadow=None, clip=None, to=None, w=None, h=None, name=None, wrap=None, line=None, **p):
        if isinstance(pad, tuple) and len(pad) == 2:
            pad = [pad[0], pad[1], pad[0], pad[1]]
        n = N('frame', name, kids, w, h, to, layout=layout, gap=gap, padding=list(pad) if isinstance(pad, tuple) else pad, fill=self._c(fill), crossAlign=align, mainAlign=justify, **p)
        if wrap is not None:
            n.p.update(wrap=True, crossGap=wrap)
        if stroke:
            n.p.update(stroke=self._c(stroke), strokeWeight=n.p.get('strokeWeight', 1), strokeAlign='inside')
        if line:        # hairlines on some sides: line='bottom' or 'top left'
            n.p.update(stroke=self._c('line'), strokeAlign='inside', strokeSides=[int(s in line) for s in ('top', 'right', 'bottom', 'left')])
        if radius is not None:
            n.p['cornerRadius'] = self.radius.get(radius, radius) if isinstance(radius, str) else radius
        if shadow:
            n.p['effectStyle'] = {1: 'Elevation/1 card', 2: 'Elevation/2 floating'}.get(shadow, shadow)
        n.p['clip'] = bool(radius) if clip is None else clip
        return n

    def col(self, *kids, **o):
        """Things under one another. gap, pad (n | (v, h) | (t, r, b, l)), fill, stroke, line, radius ('sm' 'md' 'lg' 'btn' 'full' | n), align (min center max), justify, shadow (1 | 2), w, h (n | 'fill' | 'hug'), to."""
        return self._frame('vertical', kids, **o)

    def row(self, *kids, align='center', **o):
        """Things side by side. Same options; justify='spaceBetween' pushes the ends apart, wrap=8 lets them wrap with that line gap."""
        return self._frame('horizontal', kids, align=align, **o)

    def grid(self, cols, *kids, gap=12, **o):
        """Equal columns: rows of `cols`, filled up with empty cells."""
        kids = [c for c in _flat(kids) if c is not None]
        for c in kids:
            c.w = 'fill'
        rows = [kids[i:i + cols] for i in range(0, len(kids), cols)]
        return self.col([self.row(r, [self.spacer() for _ in range(cols - len(r))], gap=gap, align='min', name='줄') for r in rows], gap=gap, **{'name': '그리드', **o})

    def free(self, w, h, *kids, fill='none', name=None, **o):
        """A canvas without auto layout: place children with .at(x, y)."""
        n = self._frame(None, kids, fill=fill, w=w, h=h, name=name, **o)
        for key in ('layout', 'gap', 'padding'):
            n.p.pop(key, None)
        for c in n.kids:
            c.p.pop('absolute', None)
        return n

    def spacer(self, size=None):
        """Empty space: fills what is left, or a fixed size."""
        n = N('frame', '여백', w=size or 'fill', h=size or 1, fill='none')
        n.role = None if size else 'spring'
        return n

    def rect(self, w='fill', h=1, fill='line', radius=0, name='면', **p):
        return N('rectangle', name, w=w, h=h, fill=self._c(fill), cornerRadius=self.radius.get(radius, radius), **p)

    def divider(self, inset=0):
        return self.rect(h=1, name='구분선') if not inset else self.col(self.rect(name='구분선'), pad=(0, inset), name='구분선')

    def oval(self, w, h=None, fill='brand', name='원', **p):
        return N('ellipse', name, w=w, h=h or w, fill=self._c(fill), **p)

    def path(self, d, fill='none', stroke=None, weight=2, name='선', **p):
        """An SVG path (absolute coordinates inside its parent) as an editable vector."""
        n = N('vector', name, fill=self._c(fill), **p)
        if stroke:
            n.p.update(stroke=self._c(stroke), strokeWeight=weight, strokeCap=p.get('strokeCap', 'round'), strokeJoin='round')
        n.path = d
        return n

    def text(self, s, role='body', color='ink', align=None, size=None, weight=None, lines=None, name=None, w=None, to=None, balance=False, height=None, track=None, **p):
        """role: display h1 h2 h3 body strong label caption num note. size / weight ('regular' 'medium' 'bold' 'display') / height (line height %) / track (%) change it and make a new text style.
        lines=1 cuts with an ellipsis. Korean wraps by word."""
        base = SCALE[role]
        px = size or round(base[self.scale] * (self.t.get('scale', 1) if role not in ('display', 'num') else 1))
        key = (role, px, weight or base[4], height or (base[3] if px < 48 else min(base[3], 124)), base[5] if track is None else track)
        n = N('text', name or {'body': '본문', 'strong': '강조', 'label': '라벨', 'caption': '설명', 'num': '숫자', 'note': '메모'}.get(role, '제목'), w=w, link=to, fill=self._c(color), textAlign=align, wordBreak='keepAll',
              wrapStyle='balance' if balance or role in ('display', 'h1') else 'pretty', maxLines=lines, **p)
        n.text, n.role = '' if s is None else str(s), key
        n.p['textStyle'] = self._style(key)
        if role == 'num':
            n.p['features'] = {'tnum': True}
        return n

    def _style(self, key):
        role, px, weight, height, track = key
        label = {'display': 'Display', 'h1': 'Heading/1', 'h2': 'Heading/2', 'h3': 'Heading/3', 'body': 'Body', 'strong': 'Body strong', 'label': 'Label', 'caption': 'Caption', 'num': 'Number', 'note': 'Note'}[role]
        if key not in self.styles:
            name = f'{label} {px}' + ('' if weight == SCALE[role][4] else f' {weight}')
            while name in self.styles.values():
                name += "'"
            self.styles[key] = name
        return self.styles[key]

    def icon(self, name, size=20, color='ink', solid=False, to=None):
        """A Lucide icon (examples/icons/*.svg) as an instance of icon/<name>. solid=True also fills it."""
        file = ICONS / f'{name}.svg'
        if not file.is_file():
            self.warnings.append(f'no icon {name!r}: see examples/icons/')
            file, name = ICONS / 'circle-question-mark.svg', 'circle-question-mark'
        key = f'icon/{name}' + ('-solid' if solid else '')

        def draw(c):
            glyph = self.path(_svg_path(file), stroke=c, weight=1.8, name='glyph', fill=c if solid else 'none', constraints={'horizontal': 'scale', 'vertical': 'scale'})
            return N('frame', key, [glyph], 24, 24, fill='none', clip=False)
        if key not in self.comps:
            self._instance(key, None, draw('ink'), wide=False)      # the main component is neutral; instances are recoloured
        n = self._instance(key, None, draw(color), wide=False)
        n.w = n.h = size
        n.link = to
        return n

    def photo(self, path, *kids, w='fill', h=200, radius=0, scrim=None, focus=None, adjust=None, justify='max', align='min', pad=20, gap=6, tint='sunken', alt=None, name='사진', **o):
        """A picture that fills its frame; children lie on top of it. scrim: 'bottom' | 'top' | 'full' darkens it under white text. focus=(x, y) from 0 to 1 keeps that part when cropping (needs numeric w and h).
        adjust: 'warm' 'cool' 'muted' 'vivid' 'blackAndWhite' 'fade'. path=None draws the tint only."""
        n = self.col(*kids, w=w, h=h, radius=radius, justify=justify, align=align, pad=pad, gap=gap, fill=tint, clip=True, name=name, **o)
        n.img = self._picture(path, w, h, focus) if path else None
        n.scrim, n.adjust = scrim if n.img else None, adjust
        if scrim and not n.img:
            n.p['fill'] = self._c('inverse')        # white text was meant to lie on the picture
        return n

    # -------- components
    def component(self, name, variants=(), wide=True):
        """Decorator: a function that returns layers becomes a component. The first call draws the main component, later calls place instances whose texts, colours, icons and pictures are overrides.
        Calls whose layout differs get their own variant. variants: argument names shown as variant properties. wide: fills the room it is given (False: as wide as its content)."""
        def wrap(fn):
            @functools.wraps(fn)
            def call(*a, to=None, w=None, h=None, **kw):
                tree = fn(*a, **kw)
                names = {v: str(kw.get(v, fn.__kwdefaults__.get(v) if fn.__kwdefaults__ else '')) for v in variants}
                n = self._instance(name, names or None, tree, wide)
                n.link, n.w, n.h = to, w or n.w, h or n.h
                return n
            return call
        return wrap

    def _instance(self, name, variant, tree, wide=True):
        w, h = tree.w, tree.h
        tree.w = tree.w if isinstance(tree.w, (int, float)) else ((self.device_size[0] - 40, 1160, 1680)[self.scale] if wide and tree.w != 'hug' else 'hug')
        tree.h = tree.h if tree.h != 'fill' else None
        own = {a: tree.p.pop(a) for a in ('absolute', 'x', 'y') if a in tree.p}
        _bake(tree)
        vkey = tuple((variant or {}).items())
        group = self.comps.setdefault(name, {})
        sig = _sig(tree)
        comp = group.get((vkey, sig))
        if not comp:
            comp = dict(name=name, variant=dict(variant) if variant else None, tree=tree, wide=wide, ref=None, twin=sum(1 for v, _ in group if v == vkey))
            group[(vkey, sig)] = comp
            self.order.append(comp)
        n = N('instance', name, w=w if w != 'hug' else None, h=h if isinstance(h, str) and h != 'hug' else None, **own)
        n.comp, n.tree = comp, tree
        return n

    # -------- pages
    def page(self, name, bg='#E9EAEC'):
        """Start a page. Everything placed after this goes on it, left to right."""
        self.page_now = dict(name=name, bg=bg, rows=[dict(title=None, note=None, items=[])])
        self.pages.append(self.page_now)

    def section(self, title, note=None, gap=80):
        """A new row on the page, with a heading above it."""
        if not self.page_now:
            self.page('화면')
        self.page_now['rows'].append(dict(title=title, note=note, items=[], gap=gap))

    def place(self, node, name=None, mode=None, fit=None):
        """Put a finished frame on the page. mode='dark' | 'light' overrides the kit's mode for this frame."""
        if not self.page_now:
            self.page('화면')
        node.name = name or node.name
        node.mode, node.fit = mode or self.mode, fit
        _bake(node)
        self.page_now['rows'][-1]['items'].append(node)
        return node

    def frame(self, name, w, h, *kids, fill='canvas', layout='vertical', mode=None, **o):
        """Any artboard: a web page (h='hug'), a poster, a banner. layout=None gives a free canvas for .at(x, y)."""
        n = self.free(w, h, *kids, fill=fill, name=name, clip=True, **o) if layout is None else self._frame(layout, kids, w=w, h=h, fill=fill, name=name, clip=True, **o)
        return self.place(n, name, mode)

    def screen(self, name, *kids, mode=None, **o):
        """A phone screen on the page. bleed: a full-width layer (photo, colour field) that runs under the status bar; header: k.appbar(...); footer: k.dock(...) with the main button; tab: the active label of k.tabs(...);
        sheet: k.sheet(...) over a dimmed screen; pad, gap, top, fill, status (status bar colour). Content longer than the device makes the frame longer."""
        return self.place(self.phone_screen(name, *kids, **o), name, mode)

    def phone_screen(self, name, *kids, header=None, footer=None, tab=None, fill='canvas', pad=20, gap=20, top=8, status='ink', sheet=None, bleed=None, fixed=False):
        """The screen as a layer, for a mockup. fixed=True keeps it at device height."""
        W, H = self.device_size
        body = self.col(*kids, pad=(top, pad, 28, pad), gap=gap, name='내용', h='fill' if fixed else None)
        foot = footer if footer is not None else (self.tabbar(tab) if tab else None)
        n = self.col(*([bleed] if bleed else [self.statusbar(status)]), header, body, foot, self.homebar() if not (foot is not None and foot.name in ('Tab bar', '하단 고정')) else None, w=W, h=H if fixed else 'hug', fill=fill, name=name, clip=True)
        if bleed:
            n.kids.append(self.statusbar(status).at(0, 0).set(w=W))
        if sheet:
            n.dim = self.rect(W, H, '#0B0C0F99', name='어둡게').at(0, 0)
            n.kids += [n.dim, sheet.set(w=W).at(0, 0 if not fixed else round(H * .45))]
            n.sheet = sheet
        if not fixed:
            n.p['minHeight'] = H
            n.body, n.device_h = body, H
        return n

    def handoff(self, notes, ready=True):
        """For developers: {screen name: 'note' or ['note', ...]}. The notes become Dev Mode annotations on the frames, which are marked ready for dev; a page 개발 전달 repeats them,
        because a .fig can not hold annotations; the tokens are written as name-tokens.css."""
        self._handoff = {a: [b] if isinstance(b, str) else list(b) for a, b in notes.items()}
        self._ready = ready

    _handoff, _ready = {}, True

    # -------- writing the file
    def _emit(self, n, parent, out, kind=None, pos=None):
        """Append the steps that create n (and everything under it) and give every layer a reference."""
        tag = f'n{len(out)}'

        def params(c, top):
            p = dict(type=kind if top and kind else c.type, name=(c.name or self._auto(c)))
            props = dict(c.p)
            if c.text is not None:
                p['text'] = c.text
            if c.path:
                p['path'] = c.path
            if top and pos:
                p['x'], p['y'] = pos
            elif 'x' in props:
                p['x'], p['y'] = props.pop('x'), props.pop('y')
            for a in ('width', 'height'):
                if a in props:
                    p[a] = props.pop(a)
            p['props'] = {a: b for a, b in props.items() if not (a == 'layout' and b is None)}
            return p

        def whole(c):
            return c.type != 'instance' and all(whole(x) for x in c.kids)

        def tree(c, top, path):
            c.ref = {'$ref': tag, 'field': '/'.join(path) + '/id'} if path else {'$ref': tag}
            d = params(c, top)
            if c.kids:
                d['children'] = [tree(x, False, path + ['children', str(i)]) for i, x in enumerate(c.kids)]
            return d

        if n.type == 'instance':
            self._emit_instance(n, parent, out, tag)
            return
        if whole(n):
            d = tree(n, True, [])
        else:
            n.ref = {'$ref': tag}
            d = params(n, True)
        if parent:
            d['parent'] = parent
        out.append(dict(command='node.create', **{'as': tag}, params=d))
        for c in ([] if whole(n) else n.kids):
            self._emit(c, n.ref, out)
        if whole(n):
            for c in _walk(n):
                self._finish(c, out)
        else:
            self._finish(n, out)

    def _finish(self, n, out):
        if getattr(n, 'zoom', 1) != 1:
            out.append(dict(command='transform.scale', params=dict(ids=[n.ref], factor=n.zoom)))
        if n.img:
            out.append(dict(command='image.place', params=dict(path=n.img, target=n.ref, mode='fill')))
            if n.adjust:
                out.append(dict(command='image.adjust', params=dict(ids=[n.ref], preset=n.adjust)))
        if n.scrim:
            a, b, ends = {'bottom': (.35, 1, ['#00000000', '#000000D0']), 'top': (0, .55, ['#000000B0', '#00000000']), 'full': (0, 1, ['#00000070', '#000000A0'])}[n.scrim]
            out.append(dict(command='fill.add', params=dict(ids=[n.ref], paint=dict(type='linearGradient', stops=ends, **{'from': [.5, a], 'to': [.5, b]}))))
        for stop, colour in enumerate(getattr(n, 'level', ()) or ()):
            if colour in VAR:
                self._bind.setdefault((f'fills/0/stops/{stop}/color', VAR[colour]), []).append(n.ref)
        r = n.p.get('cornerRadius')
        for token, v in self.radius.items():
            if n.type == 'frame' and r and r == v and r != 999 and not n.scaled:
                self._bind.setdefault(('cornerRadius', f'radius/{token}'), []).append(n.ref)
                break
        g = n.p.get('gap')
        if n.type == 'frame' and g in SPACE and not n.scaled:
            self._bind.setdefault(('gap', f'space/{g}'), []).append(n.ref)
        if n.link:
            self._links.append((n.ref, n.link, n))

    def _emit_instance(self, n, parent, out, tag):
        comp = n.comp
        n.ref = {'$ref': tag}
        out.append(dict(command='instance.create', **{'as': tag}, params=dict(component=comp['ref'], **({'parent': parent} if parent else {}))))
        props = {'name': NAMES.get(n.name, (0, n.name))[1], **{a: b for a, b in n.p.items()}}
        for a in OVER:
            if n.tree.p.get(a) != comp['tree'].p.get(a) and n.tree.p.get(a) is not None:
                props[a] = n.tree.p[a]
        out.append(dict(command='node.set', params=dict(ids=[n.ref], props=props)))
        if n.link:
            self._links.append((n.ref, n.link, n))
        swaps, edits = [], []
        self._diff(comp['tree'], n.tree, [], swaps, edits, False)
        if comp['tree'].img != n.tree.img and n.tree.img:
            out.append(dict(command='image.replace', params=dict(ids=[n.ref], path=n.tree.img)))
        if not swaps and not edits:
            return
        texts = {comp['props'][path]: v for path, a, v, deep in edits if a == 'text' and path in comp['props']}
        if texts:
            out.append(dict(command='instance.setProperties', params=dict(ids=[n.ref], properties=texts)))
        edits = [e for e in edits if not (e[1] == 'text' and e[0] in comp['props'])]
        got = None

        def ref(path):
            return {'$ref': got, 'field': path + '/id'}

        def get():
            nonlocal got
            got = f'g{len(out)}'
            out.append(dict(command='node.get', **{'as': got}, params=dict(id=n.ref, depth=24, fields=['id'])))
        if swaps or edits:
            get()
        for path, main in swaps:
            out.append(dict(command='instance.swap', params=dict(ids=[ref(path)], component=main['ref'])))
            get()
        merged = {}
        for path, a, v, _ in edits:
            if a == 'img':
                out.append(dict(command='image.replace', params=dict(ids=[ref(path)], path=v)))
            elif a == 'link':
                self._links.append((ref(path), v, n))
            else:
                merged.setdefault(path, {})['characters' if a == 'text' else a] = v
        for path, p in merged.items():
            out.append(dict(command='node.set', params=dict(ids=[ref(path)], props=p)))

    def _diff(self, base, want, path, swaps, edits, deep):
        for i, (b, w) in enumerate(zip(base.kids, want.kids)):
            here = path + ['children', str(i)]
            key = '/'.join(here)
            inner = deep
            if w.type == 'instance':
                if w.comp is not b.comp:
                    swaps.append((key, w.comp))
                    b = N('instance')
                    b.comp, b.tree = w.comp, w.comp['tree']
                    b.p = dict(w.p)
                b_tree, w_tree, inner = b.tree, w.tree, True
            else:
                b_tree, w_tree = b, w
            for a in OVER:
                if b_tree.p.get(a) != w_tree.p.get(a) and w_tree.p.get(a) is not None:
                    edits.append((key, a, w_tree.p[a], inner))
            if b_tree.text != w_tree.text:
                edits.append((key, 'text', w_tree.text, inner))
            if w_tree.img and b_tree.img != w_tree.img:
                edits.append((key, 'img', w_tree.img, inner))
            if w.link and w.link != b.link:
                edits.append((key, 'link', w.link, inner))
            self._diff(b_tree, w_tree, here, swaps, edits, inner)

    def _auto(self, n):
        if n.type == 'frame':
            words = _firstwords(n).replace('\n', ' ').strip()[:14]
            return f'{words} 묶음' if words else ('줄' if n.p.get('layout') == 'horizontal' else '묶음')
        return {'rectangle': '면', 'ellipse': '원', 'vector': '선'}.get(n.type, n.type)

    def _steps(self, size):
        """The whole script. size: measured {key: (w, h)} from the pass before, or {} on the first pass."""
        out, self._bind, self._links = [], {}, []

        def add(command, tag=None, **params):
            out.append(dict(command=command, **({'as': tag} if tag else {}), params=params))
        add('variable.createCollection', name='Theme', modes=['Light', 'Dark'])
        for a, v in VAR.items():
            add('variable.create', collection='Theme', name=v, type='color', values={'Light': self.light[a], 'Dark': self.dark[a]})
        add('variable.createCollection', name='Shape', modes=['Value'])
        for a, v in self.radius.items():
            add('variable.create', collection='Shape', name=f'radius/{a}', type='number', value=v)
        for v in SPACE:
            add('variable.create', collection='Shape', name=f'space/{v}', type='number', value=v)
        deep = _rgb(self.light['ink'])
        rgba = lambda a: _hex(deep) + f'{a:02X}'
        for name, fx in (('Elevation/1 card', [(0, 1, 2, 12), (0, 6, 18, 14)]), ('Elevation/2 floating', [(0, 2, 6, 18), (0, 18, 44, 36)]), ('Elevation/hard', None)):
            fx = [dict(type='dropShadow', color=rgba(a), offset=[x, y], radius=r) for x, y, r, a in fx] if fx else [dict(type='dropShadow', color=_hex(deep), offset=[4, 4], radius=0)]
            add('style.create', type='effect', name=name, value=fx)
        used = {c.p['textStyle'] for root in [c['tree'] for c in self.order] + [n for p in self.pages for r in p['rows'] for n in r['items']] for c in _walk(root) if c.text is not None}
        for key, name in sorted(self.styles.items(), key=lambda s: (-s[0][1], s[1])):
            if name in used or name in self._extra_styles:
                role, px, weight, height, track = key
                fam, style = self.fonts[weight]
                add('style.create', type='text', name=name, value=dict(fontFamily=fam, fontStyle=style, fontSize=px, lineHeight=f'{height}%', letterSpacing=f'{track}%'))
        add('page.rename', name='컴포넌트')
        if self.mode == 'dark':
            add('page.setBackground', color=self.dark['canvas'])
        self._emit_components(out, add, size)
        for i, p in enumerate(self.pages):
            tag = f'page{i}'
            add('page.add', tag, name=p['name'])
            add('page.select', id={'$ref': tag})
            add('page.setBackground', color=p['bg'])
            y = 0
            for row in p['rows']:
                if not row['items']:
                    continue
                if row['title']:
                    add('node.create', type='text', name=row['title'], x=0, y=y, text=row['title'], props=dict(fontFamily=self.fonts['bold'][0], fontStyle=self.fonts['bold'][1], fontSize=34, fill='#1B1D22'))
                    y += 60
                    if row['note']:
                        add('node.create', type='text', name='설명', x=0, y=y, text=row['note'], props=dict(fontFamily=self.fonts['regular'][0], fontStyle='Regular', fontSize=18, fill='#5B616B'))
                        y += 36
                    y += 20
                x, tall = 0, 0
                for n in row['items']:
                    w, h = size.get(id(n), (400, 900))
                    if hasattr(n, 'body') and size:      # short screens fill the device, long ones grow
                        fits = h <= n.device_h
                        n.p.update({'sizingV': 'fixed' if fits else 'hug'}, **({'height': n.device_h} if fits else {}))
                        n.body.p['sizingV'] = 'fill' if fits else 'hug'
                        h = max(h, n.device_h)
                        if getattr(n, 'sheet', None):
                            n.dim.p['height'] = h
                            n.sheet.p['y'] = h - size.get(id(n.sheet), (0, 400))[1]
                    self._emit(n, None, out, pos=(x, y))
                    if n.mode == 'dark':
                        add('variable.setMode', ids=[n.ref], collection='Theme', mode='Dark')
                    if not size:
                        out.append(dict(command='node.get', params=dict(id=n.ref, fields=['width', 'height'], depth=0), key=id(n)))
                        if getattr(n, 'sheet', None):
                            out.append(dict(command='node.get', params=dict(id=n.sheet.ref, fields=['width', 'height'], depth=0), key=id(n.sheet)))
                    x += w + row.get('gap', 80)
                    tall = max(tall, h)
                y += tall + 140
        self._flush(add)
        frames = {n.name: n for p in self.pages for r in p['rows'] for n in r['items']}
        first = {}
        for ref, to, n in self._links:
            opts = dict(to) if isinstance(to, dict) else dict(to=to)
            dest = opts.pop('to')
            if dest == 'back':
                action = dict(type='back')
            elif dest == 'close':
                action = dict(type='closeOverlay')
            elif str(dest).startswith('http'):
                action = dict(type='openUrl', url=dest)
            elif dest in frames:
                action = dict(type='openOverlay' if opts.pop('overlay', False) else 'navigate', dest=frames[dest].ref)
                first.setdefault(dest, 1)
            else:
                if not size:
                    self.warnings.append(f'link to {dest!r} left out: no frame has that name')
                continue
            trans = opts.get('transition', dict(type='push', direction='left') if action['type'] == 'navigate' else None)
            add('proto.interaction.add', id=ref, trigger=opts.get('trigger', dict(type='onClick')), action=action, **({'transition': trans, 'durationMs': 280, 'easing': 'easeOut'} if trans else {}))
        if self._links and self.pages:
            start = next((n for p in self.pages for r in p['rows'] for n in r['items'] if hasattr(n, 'body')), None)
            if start:
                add('proto.flow.add', start=start.ref, name=self.name or '흐름')
                add('proto.settings', device='iPhone 16' if self.platform == 'ios' else 'Android Compact') if self.platform == 'ios' else None
        for name, notes in self._handoff.items():
            if name not in frames:
                if not size:
                    self.warnings.append(f'handoff note for {name!r} left out: no frame has that name')
                continue
            for note in notes:
                add('annotation.add', id=frames[name].ref, label=note)
            if self._ready:
                add('node.set', ids=[frames[name].ref], props=dict(devStatus='readyForDev'))
        if self._handoff:
            out.append(dict(command='variable.export', params=dict(format='css'), key='css'))
        add('page.move', id={'$ref': 'page0'}, index=0)
        for i in range(1, len(self.pages)):
            add('page.move', id={'$ref': f'page{i}'}, index=i)
        if not self.order:
            add('page.select', index=len(self.pages))
            add('page.delete')
        add('page.select', index=0)
        return out

    def _title(self, name):
        """The component's name in the file: grouped with a slash, in one language."""
        if name.startswith('icon/'):
            return '아이콘/' + name[5:]
        return '/'.join(NAMES.get(name, ('제품', name)))

    def _flush(self, add):
        for (field, var), ids in self._bind.items():
            add('variable.bind', ids=ids, field=field, variable=var)
        self._bind = {}

    def _emit_components(self, out, add, size):
        """Main components first, grouped and laid out so the page reads as a component sheet."""
        groups = {}
        for c in self.order:
            c['ref'], c['props'] = None, {}
            groups.setdefault('icon' if c['name'].startswith('icon/') else c['name'], []).append(c)
        group_of = lambda name: '아이콘' if name == 'icon' else NAMES.get(name, ('이 제품',))[0]
        # created in registration order (inner before outer), placed by the sizes measured in the first pass
        spots, titles, left, limit = {}, [], 80, 1560
        y = 80
        for title in GROUPS:
            names = [n for n in groups if group_of(n) == title]
            if not names:
                continue
            titles.append((title, left, y, 28))
            x, y, tall = left, y + 72, 0
            for name in names:
                comps = groups[name]
                if name == 'icon':
                    for i, c in enumerate(comps):
                        spots[id(c)] = (left + (i % 24) * 60, y + (i // 24) * 60)
                    tall = (len(comps) - 1) // 24 * 60 + 40
                    continue
                sizes = [size.get(id(c), (200, 60)) for c in comps]
                cw, ch = max(s[0] for s in sizes) + 28, max(s[1] for s in sizes) + 24
                keys = [tuple((c['variant'] or {}).values()) for c in comps]
                lines, across = list(dict.fromkeys(k[:1] for k in keys)), list(dict.fromkeys(k[1:] for k in keys))
                if len(across) > 1 and len(set(keys)) == len(keys):        # a matrix: first property down, the others across
                    cells = [(across.index(k[1:]), lines.index(k[:1])) for k in keys]
                else:
                    per = max(1, int(limit // cw))
                    cells = [(i % per, i // per) for i in range(len(comps))]
                inset = 20 if comps[0]['variant'] and len(comps) > 1 else 0        # a set draws its frame 20 px outside its variants
                wide, high = (max(c for c, _ in cells) + 1) * cw - 28 + inset * 2, (max(r for _, r in cells) + 1) * ch - 24 + inset * 2
                if x > left and x + wide > left + limit:
                    x, y, tall = left, y + tall + 48, 0
                titles.append((NAMES.get(name, (0, name))[1], x, y, 17))
                for c, (i, j) in zip(comps, cells):
                    spots[id(c)] = (x + inset + i * cw, y + 38 + inset + j * ch)
                tall = max(tall, 38 + high)
                x += max(wide, 120) + 56
            y += tall + 96
        add('node.create', 'sheet', type='rectangle', name='바탕', x=0, y=0, width=limit + 160, height=round(y), props=dict(fill='#F5F6F7' if self.mode == 'light' else self.dark['canvas'], locked=True))
        for text, x, top, px in titles:
            add('node.create', type='text', name=f'{text} 제목', x=x, y=top, text=text, props=dict(fontFamily=self.fonts['bold'][0], fontStyle=self.fonts['bold'][1], fontSize=px, fill='#1B1D22' if self.mode == 'light' else '#F2F3F0'))
        for c in self.order:
            tree = c['tree']
            keep, title = tree.name, self._title(c['name'])
            if c['variant'] and len(groups[c['name']]) > 1:
                tree.name = ', '.join(f'{WORDS.get(a, a)}={WORDS.get(b, b)}' for a, b in c['variant'].items()) + (f', 구성={c["twin"] + 1}' if any(o['twin'] for o in groups[c['name']]) else '')
            else:
                tree.name = title + (f' {c["twin"] + 1}' if c['twin'] else '')
            self._emit(tree, None, out, kind='component', pos=spots[id(c)])
            c['ref'] = tree.ref
            tree.name = keep
            self._flush(add)        # before the first instance: binding a main later drops picture overrides of its instances
            if self.mode == 'dark':
                add('variable.setMode', ids=[tree.ref], collection='Theme', mode='Dark')
            if not size:
                out.append(dict(command='node.get', params=dict(id=tree.ref, fields=['width', 'height'], depth=0), key=id(c)))
        for name, comps in groups.items():
            if name == 'icon':
                continue
            group = comps if comps[0]['variant'] and len(comps) > 1 else None
            if group:
                add('component.combineVariants', f'set{len(out)}', ids=[c['ref'] for c in group])
                add('node.set', ids=[{'$ref': f'set{len(out) - 1}'}], props=dict(name=self._title(name)))
            for part in [group] if group else [[c] for c in comps]:
                made = {}
                for c in part:
                    seen = set()
                    for path, t in _own_texts(c['tree']):
                        label = t.name
                        if label in seen:
                            label = next(f'{t.name} {i}' for i in range(2, 99) if f'{t.name} {i}' not in seen)
                        seen.add(label)
                        if label in made:
                            add('component.bindProperty', layer=t.ref, property=label, field='characters')
                        else:
                            add('component.addProperty', id=t.ref, name=label, type='text')
                            made[label] = 1
                        c['props'][path] = label

    _extra_styles = ()

    def save(self, path, fig=True, png=True, scale=2, foundations=True):
        """Write path (.figcraft) and next to it the .jsonl script, a .fig copy for Figma, one PNG per frame and an overview per page. Prints advice; never stops on it."""
        path = Path(path).with_suffix('.figcraft')
        path.parent.mkdir(parents=True, exist_ok=True)
        for old in list(path.with_suffix('').glob('*.png')) + list(path.parent.glob(f'{path.stem}-[0-9]*.png')):
            old.unlink()        # pictures of frames that may have been renamed since
        if self._handoff and not any(p['name'] == '개발 전달' for p in self.pages):
            self._handoff_page()
        if foundations and not any(p['name'] == '기초' for p in self.pages):
            self._foundations()
        steps = self._steps({})
        first = self._run(steps, path)
        size = {s['key']: (r['width'], r['height']) for s, r in zip(steps, first) if 'key' in s and r and 'width' in r}
        steps = self._steps(size)
        for s, r in zip(steps, self._run(steps, path)):
            if s.get('key') == 'css' and r:
                Path(f"{path.with_suffix('')}-tokens.css").write_text(r if isinstance(r, str) else r.get('css') or r.get('text') or json.dumps(r), encoding='utf-8')
        self._keep_words(path)
        out = path.with_suffix('')
        jobs = []
        if fig:
            jobs.append([sys.executable, str(HERE.parent / 'examples' / 'check_fig_export.py'), str(path), str(path.with_suffix('.fig')), '--no-pages'])
        jobs.append([sys.executable, str(HERE.parent / 'examples' / 'check_layout.py'), str(path)])
        if png:
            for i, p in enumerate([p['name'] for p in self.pages] + (['컴포넌트'] if self.order else [])):
                jobs.append(['figcraft-cli', 'render', str(path), '-o', f'{out}-{i + 1}-{_slug(p)}.png', '--page', p, '--scale', '1'])
                if p not in ('컴포넌트', '기초', '개발 전달'):
                    jobs.append(['figcraft-cli', 'export', str(path), '-o', f'{out}/', '--page', p, '--scale', str(scale)])
        with cf.ThreadPoolExecutor(6) as pool:
            for r in pool.map(lambda j: subprocess.run(j, capture_output=True, text=True), jobs):
                note = '' if r.args[0] == 'figcraft-cli' and r.returncode == 0 else (r.stdout + r.stderr).strip()
                if note:
                    rows = note.splitlines()
                    print('\n'.join(rows[:14] + ([f'  ... and {len(rows) - 14} more'] if len(rows) > 14 else [])))
        for w in dict.fromkeys(self.warnings):
            print('note:', w)
        print(f'{path} written ({len(steps)} steps); look at {out}/ and {out}-*.png')
        return path

    def _keep_words(self, path):
        """The app keeps Korean words whole but still splits '38건입니다' after the number. Where such a text wraps, write its line breaks into it."""
        spec = importlib.util.spec_from_file_location('check_fig_export', HERE.parent / 'examples' / 'check_fig_export.py')
        fig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fig)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                fixed = Path(tmp) / 'fixed.figcraft'
                steps = fig.break_lines(str(path), str(fixed), Path(tmp), only='[0-9A-Za-z%)][가-힣]')
                if steps:
                    shutil.copyfile(fixed, path)
                    with path.with_suffix('.jsonl').open('a', encoding='utf-8') as script:
                        script.write(''.join(json.dumps(s, ensure_ascii=False) + '\n' for s in steps))
        except (RuntimeError, OSError, ValueError, KeyError) as error:
            self.warnings.append(f'line breaks after numbers not checked: {error}')

    def _run(self, steps, path):
        script = path.with_suffix('.jsonl')
        script.write_text('\n'.join(json.dumps({a: b for a, b in s.items() if a != 'key'}, ensure_ascii=False) for s in steps) + '\n', encoding='utf-8')
        run = subprocess.run(['figcraft-cli', 'run', str(script), '--out', str(path)], capture_output=True, text=True)
        res = [json.loads(x) for x in run.stdout.splitlines() if x.startswith('{')]
        bad = next((r for r in res if not r.get('ok')), None)
        if bad or run.returncode:
            step = steps[bad['step']] if bad else {}
            raise SystemExit(f'figcraft-cli refused step {bad and bad["step"]}: {bad and (bad.get("error") or bad)}\n  {json.dumps(step, ensure_ascii=False, default=str)[:900]}\n{run.stderr[:600] if not bad else ""}')
        return [r.get('result') for r in res]

    def _handoff_page(self):
        self.page('개발 전달', '#FFFFFF')
        keep, self.mode, self.scale = (self.mode, self.scale), 'light', 1
        line = lambda i, t: self.row(self.text(str(i), 'label', '#5B616B', w=20), self.text(t, 'body', '#1B1D22', w='fill'), gap=8, align='min')
        self.frame('개발 전달', 900, 'hug', self.text('개발 전달', 'h2', '#1B1D22'), self.text('색, 모서리, 간격은 변수 이름으로 받아 가세요. 상태별 모양은 컴포넌트 페이지에 있습니다.', 'body', '#5B616B'),
                   [self.col(self.text(name, 'strong', '#1B1D22', name='화면'), [line(i, t) for i, t in enumerate(notes, 1)], gap=8, pad=[18, 0, 0, 0], stroke='#D8DBE0', strokeSides=[1, 0, 0, 0], name=name) for name, notes in self._handoff.items()], pad=40, gap=20, fill='#FFFFFF', mode='light')
        self.mode, self.scale = keep

    def _foundations(self):
        """A page that documents the theme: colours with contrast, type styles, shape and spacing."""
        self.page('기초', '#FFFFFF')
        keep, self.mode, self.scale = (self.mode, self.scale), 'light', min(self.scale, 1)
        cap = lambda s, c='#5B616B', r='caption': self.text(s, r, c)
        groups = [('바탕', ['canvas', 'surface', 'sunken', 'inverse']), ('글자', ['ink', 'ink2', 'ink3']), ('선', ['line', 'lineStrong']), ('브랜드', ['brand', 'brandText', 'brandSoft']),
                  ('강조', ['accent', 'accentText', 'accentSoft']), ('상태', ['good', 'warn', 'bad', 'goodSoft', 'warnSoft', 'badSoft']), ('그림', ['art1', 'art2', 'art3', 'art4', 'art5', 'art6'])]

        def swatch(a):
            both = [self.col(w=56, h=56, fill=t[a], radius=8, stroke='#0000001A', name=m) for m, t in (('Light', self.light), ('Dark', self.dark))]
            ground = 'surface' if a not in ('inverse',) else 'onInverse'
            info = f'대비 {contrast(self.light[a], self.light[ground]):.1f} · {contrast(self.dark[a], self.dark[ground]):.1f}' if a.startswith('ink') or a.endswith('Text') else f'{self.light[a]} · {self.dark[a]}'
            return self.col(self.row(both, gap=4), cap(VAR[a], '#1B1D22', 'label'), cap(info), gap=4, w=170)
        self.frame('색', 1240, 'hug', self.text('색', 'h2', '#1B1D22'), cap('왼쪽 Light, 오른쪽 Dark. 화면의 모든 색은 이 변수에 연결돼 있습니다.'),
                   [self.row(self.col(self.text(g, 'strong', '#1B1D22'), w=80), self.row([swatch(a) for a in names], gap=16, align='min', wrap=16, w='fill'), gap=16, align='min') for g, names in groups], pad=40, gap=24, fill='#FFFFFF', mode='light')
        rows = []
        for key, name in sorted(self.styles.items(), key=lambda s: -s[0][1]):
            role, px, weight, height, _ = key
            if px <= 72:
                t = self.text('다람쥐 헌 쳇바퀴 12,300원', role, '#1B1D22', size=px, weight=weight, lines=1, height=height, track=key[4])
                rows.append(self.row(self.col(self.text(name, 'label', '#1B1D22', lines=1), cap(f'{self.fonts[weight][0].replace(" CJK", "")} {self.fonts[weight][1]} · {px}/{height}%'), w=260), t.set(w='fill'), gap=24))
        self._extra_styles = tuple(self.styles.values())
        self.frame('글자', 1000, 'hug', self.text('글자', 'h2', '#1B1D22'), rows, pad=40, gap=16, fill='#FFFFFF', mode='light')
        self.frame('모양과 간격', 760, 'hug', self.text('모양과 간격', 'h2', '#1B1D22'),
                   self.row([self.col(self.col(w=80, h=80, fill='brandSoft', radius=a, stroke='brand', name=a), cap(f'radius/{a} {v}'), gap=6, w='hug') for a, v in self.radius.items()], gap=20, align='min'),
                   [self.row(cap(f'space/{v}').set(w=80), self.rect(v * 3, 12, 'brand'), gap=12) for v in SPACE], pad=40, gap=16, fill='#FFFFFF', mode='light')
        self.mode, self.scale = keep


# The kit's own components: group on the component page, name in the file. Everything else belongs to the product.
NAMES = {'Status bar': ('기기와 이동', '상태 바'), 'Home indicator': ('기기와 이동', '홈 표시줄'), 'App bar': ('기기와 이동', '앱 바'), 'Tab bar': ('기기와 이동', '탭 바'), 'Slide footer': ('기기와 이동', '슬라이드 바닥글'),
         'Button': ('조작', '버튼'), 'Icon button': ('조작', '아이콘 버튼'), 'Chip': ('조작', '칩'), 'Segmented control': ('조작', '세그먼트'), 'Toggle': ('조작', '토글'), 'Checkbox': ('조작', '체크박스'), 'Radio': ('조작', '라디오'),
         'Stepper': ('조작', '수량 조절'), 'Input': ('조작', '입력 칸'), 'Select': ('조작', '선택 칸'), 'Search': ('조작', '검색 칸'), 'Time slot': ('조작', '시간 칸'), 'Bulk bar': ('조작', '묶음 작업 바'),
         'Badge': ('내용', '배지'), 'List row': ('내용', '목록 행'), 'Avatar': ('내용', '프로필'), 'Notice': ('내용', '알림 상자'), 'Toast': ('내용', '토스트'), 'Table header': ('내용', '표 머리글'), 'Table row': ('내용', '표 행')}
WORDS = {'Kind': '종류', 'State': '상태', 'Size': '크기', 'Icon': '아이콘', 'Width': '너비', 'Active': '선택', 'Selected': '선택', 'Checked': '선택', 'On': '켜짐', 'Off': '꺼짐', 'Tone': '톤', 'Primary': '기본', 'Secondary': '보조', 'Outline': '테두리', 'Ghost': '글자만',
         'Danger': '위험', 'Inverse': '반전', 'Light': '흰색', 'Default': '기본', 'Pressed': '누름', 'Focus': '초점', 'Disabled': '사용 안 함', 'Loading': '처리 중', 'Filled': '입력됨', 'Error': '오류', 'Full': '마감', 'Open': '열림', 'Closed': '닫힘', 'None': '없음',
         'Leading': '앞', 'Trailing': '뒤', 'Hug': '내용만큼', 'Fill': '채움', 'True': '켜짐', 'False': '꺼짐', 'Brand': '브랜드', 'Accent': '강조', 'Good': '좋음', 'Warn': '주의', 'Bad': '나쁨'}
GROUPS = ('기기와 이동', '조작', '내용', '이 제품', '아이콘')
SPACE = (4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96)


def _walk(n):
    yield n
    for c in n.kids:
        yield from _walk(c)


def _own_texts(tree, path=()):
    for i, c in enumerate(tree.kids):
        here = path + ('children', str(i))
        if c.text is not None:
            yield '/'.join(here), c
        elif c.type != 'instance':
            yield from _own_texts(c, here)


def _slug(s):
    return re.sub(r'[^\w가-힣-]+', '-', s).strip('-') or 'page'


_NUM = r'[-+]?(?:\d*\.\d+|\d+)(?:e[-+]?\d+)?'


@functools.lru_cache(None)
def _svg_path(file):
    """All shapes of an SVG file as one path string."""
    out = []
    for e in ET.parse(file).getroot().iter():
        tag, g = e.tag.split('}')[-1], lambda a, d=0: float(e.get(a, d))
        if tag == 'path':
            d = e.get('d').strip()
            m = re.match(rf'm\s*({_NUM})[\s,]*({_NUM})\s*,?\s*(.*)$', d, re.S)
            if m:
                d = f'M{m[1]} {m[2]}' + ('l' if re.match(r'[-+.\d]', m[3]) else '') + m[3]
            out.append(d)
        elif tag in ('circle', 'ellipse'):
            cx, cy, rx, ry = g('cx'), g('cy'), g('r') or g('rx'), g('r') or g('ry')
            out.append(f'M{cx - rx} {cy}A{rx} {ry} 0 1 0 {cx + rx} {cy}A{rx} {ry} 0 1 0 {cx - rx} {cy}Z')
        elif tag == 'rect':
            out.append(round_rect(g('x'), g('y'), g('width'), g('height'), g('rx') or g('ry')))
        elif tag == 'line':
            out.append(f'M{g("x1")} {g("y1")}L{g("x2")} {g("y2")}')
        elif tag in ('polyline', 'polygon'):
            p = re.findall(_NUM, e.get('points'))
            out.append('M' + 'L'.join(f'{a} {b}' for a, b in zip(p[::2], p[1::2])) + ('Z' if tag == 'polygon' else ''))
    return ''.join(out)


def round_rect(x, y, w, h, r=0):
    r = min(r, w / 2, h / 2)
    if not r:
        return f'M{x} {y}H{x + w}V{y + h}H{x}Z'
    return f'M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z'
