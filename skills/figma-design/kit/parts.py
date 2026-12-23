"""Interface parts: phone and web components with their states, and charts drawn from data. Each method returns a layer to nest."""
import calendar as _cal

from core import N, _flat, width

PAD = {'L': (17, 24), 'M': (11, 18), 'S': (7, 13)}
TALL = {'L': 54, 'M': 44, 'S': 34}


def plain(v):
    """12345.0 -> 12,345 and 0.5 -> 0.5."""
    return f'{int(v):,}' if float(v).is_integer() else f'{v:,}'


class Parts:
    # ---------------------------------------------------------------- device
    def statusbar(self, tone='ink'):
        """The system bar: 9:41, signal, Wi-Fi and battery drawn as shapes. tone: 'ink', or '#FFFFFF' over a photo."""
        t = tone
        bars = [self.rect(3, h, t, 1, name='막대') for h in (4, 6, 9, 12)]
        signal = self.row(bars, gap=2, align='max', name='신호', h=12)
        if self.platform == 'android':
            tree = self.row(self.text('9:41', 'label', t), self.spacer(), signal, self._battery(t), gap=8, pad=(0, 20), h=40, name='Status bar')
        else:
            wifi = self.free(17, 12, self.path('M1 4.2A11 11 0 0 1 16 4.2M3.6 7A7.4 7.4 0 0 1 13.4 7M6.2 9.7A3.6 3.6 0 0 1 10.8 9.7', stroke=t, weight=1.9, name='전파'), name='Wi-Fi')
            tree = self.row(self.text('9:41', 'strong', t, size=16, align='center', w=54), self.spacer(), signal, wifi, self._battery(t), gap=6, pad=[12, 26, 0, 28], h=50, name='Status bar')
        return self._instance('Status bar', None, tree)

    def _battery(self, t):
        return self.free(27, 13, self.path('M4 .5H20A3.5 3.5 0 0 1 23.5 4V9A3.5 3.5 0 0 1 20 12.5H4A3.5 3.5 0 0 1 .5 9V4A3.5 3.5 0 0 1 4 .5Z', stroke=t, weight=1, name='틀', opacity=.45), self.rect(20, 9, t, 2, name='잔량').at(2, 2),
                         self.path('M25 4.6A2 2 0 0 1 25 8.4Z', fill=t, name='단자'), name='배터리')

    def homebar(self, tone='ink'):
        w = 108 if self.platform == 'android' else 136
        return self._instance('Home indicator', None, self.col(self.rect(w, 5, tone, 3, name='막대'), align='center', justify='max', pad=[0, 0, 8, 0], h=24 if self.platform == 'android' else 30, name='Home indicator'))

    def appbar(self, title='', left='chevron-left', right=(), big=False, to='back', tone='ink'):
        """Top bar. big=True: a large left-aligned title (top level screens). right: icon names, or (icon, link) pairs."""
        def hit(i):
            name, link = i if isinstance(i, tuple) else (i, None)
            return self.row(self.icon(name, 24, tone), w=44, h=44, justify='center', name=name, to=link)
        right = [hit(i) for i in ([right] if isinstance(right, str) else right)]
        if big:
            tree = self.row(self.text(title, 'h1', tone, lines=1, w='fill', name='제목'), self.row(right, gap=0, name='동작') if right else None, pad=[6, 12, 6, 20], gap=8, name='App bar')
        else:
            tree = self.row(hit((left, to)) if left else self.spacer(44), self.text(title, 'h3', tone, align='center', lines=1, w='fill', name='제목'), right or self.spacer(44), pad=(4, 8), gap=0, name='App bar')
        return self._instance('App bar', None, tree)

    def tabs(self, items):
        """Define the bottom tab bar once: [(label, icon, screen name), ...]. Then k.screen(..., tab='홈')."""
        self._tabs = items
        for label, *_ in items:
            self.tabbar(label)

    def tabbar(self, active):
        pill = self.radius['btn'] == 999
        cells = []
        for label, icon, *to in self._tabs:
            on = label == active
            c = 'ink' if on else 'ink3'
            glyph = self.row(self.icon(icon, 23, ('onBrand' if pill else 'brandText') if on else c, solid=False), w=56, h=30, justify='center', radius='full', fill='brand' if on and pill else 'none', name='아이콘')
            cells.append(self.col(glyph, self.text(label, 'caption', ('ink' if pill else 'brandText') if on else c, align='center', weight='bold' if on else 'medium', lines=1, name=label), gap=3, align='center', w='fill', name=f'{label} 탭', to=to[0] if to else None))
        bar = self.col(self.row(cells, gap=0, pad=[10, 8, 0, 8], name='탭'), self.homebar(), fill='surface', line='top', name='Tab bar')
        return self._instance('Tab bar', {'Active': active}, bar)

    def dock(self, *kids):
        """The area pinned to the bottom of a screen: main button, price, consent text."""
        return self.col(self.col(*kids, pad=[14, 20, 4, 20], gap=10, name='동작'), self.homebar(), fill='surface', line='top', name='하단 고정')

    # ---------------------------------------------------------------- actions and choices
    def _button(self, label, kind, state, size, icon, trailing, full=False):
        fill, ink = {'primary': ('brand', 'onBrand'), 'secondary': ('brandSoft', 'onBrandSoft'), 'outline': ('surface', 'ink'), 'ghost': ('none', 'brandText'), 'danger': ('bad', 'onBad'), 'inverse': ('inverse', 'onInverse'), 'light': ('#FFFFFF', '#15171B')}[kind]
        if state == 'Disabled':
            fill, ink = 'sunken' if kind not in ('ghost', 'outline') else 'none', 'ink3'
        role = {'L': 'strong', 'M': 'strong', 'S': 'label'}[size]
        g = 20 if size != 'S' else 16
        full = full and not icon and not trailing and state != 'Loading'       # the label may then end in an ellipsis; with an icon it stays beside it
        tree = self.row(self.icon('refresh-cw' if state == 'Loading' else icon, g, ink) if icon or state == 'Loading' else None, self.text(label, role, ink, lines=1, name='Label', size=16 if size == 'L' and not self.scale else None, **({'w': 'fill', 'align': 'center'} if full else {})),
                        self.icon(trailing, g, ink) if trailing else None, gap=8, pad=(0, 10 if full else PAD[size][1]), w=240 if full else None, h=TALL[size] - (6 if self.scale == 1 and size != 'S' else 0), justify='center', fill=fill, radius='btn', name='Button')
        if kind == 'outline' or (state == 'Disabled' and kind == 'outline'):
            tree.p.update(stroke=self._c('lineStrong' if state != 'Disabled' else 'line'), strokeWeight=1, strokeAlign='inside')
        if self.shape == 'hard' and kind != 'ghost':
            tree.p.update(stroke=self._c('ink'), strokeWeight=2, strokeAlign='inside')
            if state == 'Default' and kind == 'primary' and size == 'L':
                tree.p['effectStyle'] = 'Elevation/hard'
        if state == 'Pressed':
            tree.p['opacity'] = .82
        if state == 'Focus':
            tree.p.update(stroke=self._c('accent'), strokeWeight=3, strokeAlign='outside')
        return self._instance('Button', {'Kind': kind.title(), 'State': state, 'Size': size, 'Icon': 'Leading' if icon else 'Trailing' if trailing else 'None', 'Width': 'Fill' if full else 'Hug'}, tree, wide=False)

    def button(self, label, kind='primary', size='L', icon=None, trailing=None, state='Default', to=None, w=None):
        """kind: primary secondary outline ghost danger inverse light (light: white, for photos and dark grounds). size: L M S. state: Default Pressed Focus Disabled Loading. icon / trailing: icon names. w='fill' for full width."""
        if 'Button' not in self.comps:
            for a in ('primary', 'secondary', 'outline', 'ghost', 'danger'):
                for s in ('Default', 'Pressed', 'Focus', 'Disabled', 'Loading'):
                    self._button('버튼', a, s, 'L', None, None)
        label = '' if label is None else str(label)
        if w is None and not self.scale and width(label, 16) > self.device_size[0] - 40 - 2 * PAD[size][1] - (28 if icon or trailing else 0):
            w, icon, trailing = 'fill', None, None      # longer than the screen: full width, cut with an ellipsis
        n = self._button(label, kind, state, size, icon, trailing, w == 'fill' or isinstance(w, (int, float)))
        n.link, n.w = to, w
        return n

    def iconbutton(self, icon, fill='surface', color='ink', size=44, to=None, shadow=None, solid=False):
        n = self._instance('Icon button', None, self.row(self.icon(icon, round(size * .5), color, solid), w=size, h=size, justify='center', fill=fill, radius='full' if self.radius['btn'] == 999 else 'btn', shadow=shadow, name='Icon button'), wide=False)
        n.link = to
        return n

    def chip(self, label, on=False, icon=None, to=None):
        long = not self.scale and width(label, 13) > self.device_size[0] - 80
        tree = self.row(self.icon(icon, 16, 'onInverse' if on else 'ink') if icon else None, self.text(label, 'label', 'onInverse' if on else 'ink', name='Label', lines=1, w=self.device_size[0] - 80 if long else None), gap=6, pad=(0, 15), h=38, fill='inverse' if on else 'surface', stroke='inverse' if on else 'lineStrong', radius='full' if self.radius['btn'] == 999 else 'btn', name='Chip')
        n = self._instance('Chip', {'Selected': 'On' if on else 'Off'}, tree, wide=False)
        n.link = to
        return n

    def chips(self, labels, active=0):
        return self.row([self.chip(x, i == active) for i, x in enumerate(labels)], gap=8, clip=False, name='칩', w='fill')

    def segmented(self, labels, active=0):
        cells = [self.row(self.text(x, 'label', 'ink' if i == active else 'ink2', weight='bold' if i == active else 'medium', name=f'항목 {i + 1}'), justify='center', h=36, w='fill', fill='surface' if i == active else 'none', radius='sm', shadow=1 if i == active else None) for i, x in enumerate(labels)]
        return self._instance('Segmented control', None, self.row(cells, gap=2, pad=3, fill='sunken', radius='md', clip=False, name='Segmented control'))

    def badge(self, text, tone='brand', solid=False, icon=None):
        """tone: brand accent good warn bad neutral."""
        cap = tone.title()
        fill, ink = ('sunken', 'ink2') if tone == 'neutral' else (tone, 'on' + cap) if solid else (tone + 'Soft', 'on' + cap + 'Soft')
        return self._instance('Badge', None, self.row(self.icon(icon, 13, ink) if icon else None, self.text(text, 'caption', ink, weight='bold', name='Label', lines=1, w=220 if width(text, 12) > 240 and not self.scale else None), gap=4, pad=(3, 9), fill=fill, radius='full' if self.radius['btn'] == 999 else 'sm', name='Badge'), wide=False)

    def toggle(self, on=True):
        knob = self.oval(26, fill='#FFFFFF', name='손잡이')
        tree = self.row(knob, w=50, h=30, pad=2, justify='max' if on else 'min', fill='brandText' if on else 'lineStrong', radius='full', name='Toggle')
        return self._instance('Toggle', {'On': 'True' if on else 'False'}, tree, wide=False)

    def check(self, label, on=True, round=False, sub=None):
        """A checkbox (or radio with round=True) with its label, 44 px tall."""
        r = 'full' if round else 'sm'
        box = self.row((self.oval(10, fill='onBrand') if round else self.icon('check', 16, 'onBrand')) if on else None, w=24, h=24, justify='center', fill='brand' if on else 'surface', stroke='brand' if on else 'lineStrong', radius=r, name='상자')
        tree = self.row(box, self.col(self.text(label, 'body', name='Label'), self.text(sub, 'caption', 'ink2', name='설명') if sub else None, gap=2), gap=12, pad=(9, 0), align='center', name='Check')
        return self._instance('Radio' if round else 'Checkbox', {'Checked': 'True' if on else 'False'}, tree)

    def stepper(self, value=1):
        cell = lambda i: self.row(self.icon(i, 18, 'ink'), w=44, h=44, justify='center', name=i)
        return self._instance('Stepper', None, self.row(cell('minus'), self.text(str(value), 'strong', align='center', w=28, name='수량'), cell('plus'), gap=0, stroke='lineStrong', radius='btn', fill='surface', name='Stepper'), wide=False)

    # ---------------------------------------------------------------- forms
    def _input(self, label, value, placeholder, help, state, icon, suffix):
        edge = {'Focus': 'brandText', 'Error': 'bad', 'Disabled': 'line'}.get(state, 'lineStrong')
        box = self.row(self.icon(icon, 20, 'ink2') if icon else None, self.text(value or placeholder or ' ', 'body', ('ink' if value else 'ink3') if state != 'Disabled' else 'ink3', lines=1, w='fill', name='값', size=16),
                       self.text(suffix, 'label', 'ink2', name='단위') if suffix else None, self.icon('circle-x', 18, 'badText') if state == 'Error' else None, gap=10, pad=(0, 16), h=52 if self.scale != 1 else 46, fill='surface' if state != 'Disabled' else 'sunken', stroke=edge, radius='md', name='칸', strokeWeight=2 if state in ('Focus', 'Error') else 1)
        return self._instance('Input', {'State': state}, self.col(self.text(label, 'label', name='라벨', lines=1) if label else None, box, self.text(help, 'caption', 'badText' if state == 'Error' else 'ink2', name='도움말') if help else None, gap=7, name='Input'))

    def input(self, label=None, value=None, placeholder=None, help=None, state=None, icon=None, suffix=None):
        """state: Default Filled Focus Error Disabled (Filled is chosen when there is a value)."""
        if 'Input' not in self.comps:
            for s, v, m in (('Default', None, '도움말'), ('Filled', '입력한 값', '도움말'), ('Focus', '입력 중', '도움말'), ('Error', '잘못된 값', '무엇을 고칠지 적습니다'), ('Disabled', '바꿀 수 없음', '도움말')):
                self._input('라벨', v, '예시', m, s, None, None)
        return self._input(label, value, placeholder, help, state or ('Filled' if value else 'Default'), icon, suffix)

    def select(self, label=None, value=None, options=(), open=False, placeholder='고르세요', help=None):
        """A dropdown. open=True shows the options under it, the chosen one ticked."""
        box = self.row(self.text(value or placeholder, 'body', 'ink' if value else 'ink3', lines=1, w='fill', name='값', size=16), self.icon('chevron-up' if open else 'chevron-down', 20, 'ink2'), gap=10, pad=(0, 16), h=52 if self.scale != 1 else 46, fill='surface', stroke='brandText' if open else 'lineStrong', strokeWeight=2 if open else 1, radius='md', name='칸')
        menu = self.col([self.row(self.text(o, 'body', 'ink', lines=1, w='fill', name='항목', weight='bold' if o == value else None), self.icon('check', 18, 'brandText') if o == value else None, gap=8, h=44, pad=(0, 14), fill='brandSoft' if o == value else 'none', radius='sm', name=f'{o} 항목') for o in options], gap=2, pad=6, fill='surface', stroke='line', radius='md', shadow=2, name='목록') if open and options else None
        return self._instance('Select', {'State': 'Open' if open else 'Closed'}, self.col(self.text(label, 'label', name='라벨', lines=1) if label else None, box, menu, self.text(help, 'caption', 'ink2', name='도움말') if help and not open else None, gap=7, clip=False, name='Select'))

    def bulkbar(self, count, actions, unit='개'):
        """Shown over a table when rows are ticked: how many, and what can be done. actions: 'label' or ('label', 'icon')."""
        acts = [(a, None) if isinstance(a, str) else a for a in actions]
        return self._instance('Bulk bar', None, self.row(self.text(f'{count}{unit} 고름', 'strong', 'onInverse', name='고른 수', size=14 if self.scale == 1 else None), self.spacer(), [self.row(self.icon(i, 17, 'onInverse') if i else None, self.text(a, 'label', 'onInverse', weight='bold', name=f'동작 {n}'), gap=6, pad=(0, 12), h=36, name=a) for n, (a, i) in enumerate(acts, 1)], self.icon('x', 18, 'onInverse'), gap=6, pad=(0, 16), h=52, fill='inverse', radius='md', name='Bulk bar'))

    def search(self, placeholder='검색', value=None, to=None):
        n = self._instance('Search', None, self.row(self.icon('search', 20, 'ink2'), self.text(value or placeholder, 'body', 'ink' if value else 'ink3', lines=1, w='fill', name='검색어'), gap=10, pad=(0, 16), h=50, fill='sunken', radius='md' if self.radius['btn'] != 999 else 'full', name='Search'))
        n.link = to
        return n

    # ---------------------------------------------------------------- content
    def heading(self, title, action=None, to=None, role='h2'):
        """A section title with an optional text link on the right."""
        return self.row(self.text(title, role, w='fill'), self.row(self.text(action, 'label', 'ink2', name='더 보기'), self.icon('chevron-right', 16, 'ink2'), gap=2, to=to, name='더 보기') if action else None, gap=12, name=f'{title} 제목줄')

    def listrow(self, title, sub=None, meta=None, icon=None, photo=None, badge=None, trailing='chevron', to=None, tone='brand', size=48, line=True):
        """One row of a list. Left: icon or photo or neither. Right: meta text, badge (text, tone), and trailing 'chevron' | 'on' | 'off' | None."""
        left = self.photo(photo, w=size, h=size, radius='sm', pad=0) if photo else self.row(self.icon(icon, 21, 'on' + tone.title() + 'Soft'), w=44, h=44, justify='center', fill=tone + 'Soft', radius='sm', name='아이콘') if icon else None
        end = self.icon('chevron-right', 18, 'ink3') if trailing == 'chevron' else self.toggle(trailing == 'on') if trailing in ('on', 'off') else None
        tree = self.row(left, self.col(self.text(title, 'strong', name='제목', lines=1), self.text(sub, 'label', 'ink2', name='보조', lines=1) if sub else None, gap=2, w='fill', name='글'),
                        self.text(meta, 'label', 'ink', weight='bold', name='값', lines=1) if meta else None, self.badge(*badge) if badge else None, end, gap=14, pad=(12, 0), line='bottom' if line else None, name='List row')
        n = self._instance('List row', None, tree)
        n.link = to
        return n

    def person(self, name, sub=None, size=44, face=None, photo=None):
        return self.row(self.avatar(name, size, face, photo), self.col(self.text(name, 'strong', lines=1, name='이름'), self.text(sub, 'label', 'ink2', name='소개', lines=1) if sub else None, gap=1), gap=12, name=f'{name} 소개')

    def avatar(self, name, size=44, face=None, photo=None):
        """photo path, or face=<number> for a drawn portrait, or the initials."""
        if photo:
            return self.photo(photo, w=size, h=size, radius='full', pad=0, name=name)
        if face is not None:
            return self.face(face, size, name)
        return self._instance('Avatar', None, self.row(self.text(name[-2:] if len(name) <= 4 else name[:1], 'label', 'onBrandSoft', weight='bold', name='머리글자', size=max(11, round(size * .32))), w=size, h=size, justify='center', fill='brandSoft', radius='full', name='Avatar'), wide=False)

    def rating(self, score, count=None):
        return self.row(self.icon('star', 15, 'accentText', solid=True), self.text(f'{score}', 'label', weight='bold', name='별점'), self.text(f'({count:,})' if isinstance(count, int) else count, 'label', 'ink2', name='후기 수') if count is not None else None, gap=4, name='별점')

    def keyvals(self, rows, total=None, gap=12):
        """Label and value pairs, value on the right; total=(label, value) under a line. Rows whose value is None are left out."""
        line = lambda a, b: self.row(self.text(a, 'body', 'ink2', name='항목'), self.text(b, 'body', align='right', w='fill', name='값', weight='medium'), gap=16, align='min', name=a)
        return self.col([line(a, str(b)) for a, b in rows if b is not None], [self.divider(), self.row(self.text(total[0], 'strong', w='fill', name='합계'), self.text(total[1], 'h2', name='합계 값'), gap=16)] if total and total[1] is not None else None, gap=gap, name='내역')

    def notice(self, text, tone='brand', title=None, icon=None):
        ink = 'on' + tone.title() + 'Soft'
        icon = icon or {'good': 'circle-check', 'bad': 'circle-x', 'warn': 'info'}.get(tone, 'info')
        return self._instance('Notice', {'Tone': tone.title()}, self.row(self.icon(icon, 20, ink), self.col(self.text(title, 'strong', ink, name='제목') if title else None, self.text(text, 'label', ink, name='내용'), gap=2, w='fill'), gap=10, pad=14, align='min', fill=tone + 'Soft', radius='md', name='Notice'))

    def card(self, *kids, pad=20, gap=12, fill='surface', to=None, **o):
        """A surface in the theme's own way of separating things (line, shadow, flat colour or hard outline)."""
        n = self.col(*kids, pad=pad, gap=gap, fill=fill, radius='lg', to=to, **o)
        if self.shape == 'line':
            n.p.update(stroke=self._c('line'), strokeWeight=1, strokeAlign='inside')
        elif self.shape == 'shadow':
            n.p['effectStyle'] = 'Elevation/1 card'
        elif self.shape == 'hard':
            n.p.update(stroke=self._c('ink'), strokeWeight=2, strokeAlign='inside')
        elif fill == 'surface':
            n.p.update(stroke=self._c('line'), strokeWeight=1, strokeAlign='inside')
        return n

    def progress(self, value, w=313, h=8, tone='brand'):
        """value from 0 to 1 over w pixels."""
        v = max(0, min(1, value or 0))
        return self.row(self.rect(max(h, round(v * w)), h, tone, 'full', name='채움') if v else None, w=w, h=h, fill='sunken', radius='full', name=f'진행 {v:.0%}')

    def steps(self, labels, current=0):
        """A step indicator; current counts from 0."""
        cells = []
        for i, x in enumerate(labels):
            done, on = i < current, i == current
            cells.append(self.col(self.rect(h=4, fill='brand' if done or on else 'line', radius='full', name='막대'), self.text(x, 'caption', 'ink' if on else 'ink3', weight='bold' if on else 'regular', name=x, lines=1), gap=6, w='fill'))
        return self.row(cells, gap=6, name='단계')

    def empty(self, art, title, body, action=None, to=None, kind='primary'):
        """An empty, error or finished state: one picture, one sentence, one way on."""
        return self.col(art, self.col(self.text(title, 'h2', align='center'), self.text(body, 'body', 'ink2', align='center'), gap=6), self.button(action, kind, to=to) if action else None, gap=20, align='center', pad=(24, 8), name='상태 안내')

    def skeleton(self, rows=3):
        bar = lambda w, h: self.rect(w, h, 'sunken', 'sm', name='자리')
        return self.col([self.row(bar(64, 64), self.col(bar(200, 16), bar(130, 12), gap=10), gap=14) for _ in range(rows)], gap=20, name='불러오는 중')

    def sheet(self, title, *kids, action=None):
        """A bottom sheet for k.screen(sheet=...)."""
        top = [self.radius['lg'] or 0] * 2 + [0, 0]
        return self._frame('vertical', [self.row(self.rect(40, 5, 'line', 'full', name='손잡이'), justify='center', pad=(10, 0)), self.col(self.text(title, 'h2') if title else None, *kids, action, pad=[8, 20, 12, 20], gap=18, name='시트 내용'), self.homebar()], fill='surface', cornerRadius=top, clip=True, name='바텀 시트')

    def dialog(self, title, body, *buttons, w=313):
        return self.col(self.text(title, 'h3'), self.text(body, 'body', 'ink2'), self.row([b.set(w='fill') for b in buttons], gap=8) if buttons else None, w=w, pad=24, gap=12, fill='surface', radius='lg', shadow=2, name='대화 상자')

    def toast(self, text, icon='circle-check'):
        return self._instance('Toast', None, self.row(self.icon(icon, 20, 'onInverse'), self.text(text, 'label', 'onInverse', name='내용', w='fill'), gap=10, pad=(14, 16), fill='inverse', radius='md', shadow=2, name='Toast'))

    def bubble(self, text, me=False, time=None):
        """A chat message."""
        r = self.radius['lg'] or 4
        box = self._frame('vertical', [self.text(text, 'body', 'onBrand' if me else 'ink', name='말', **{'w': 236} if len(text) > 17 else {})], pad=(11, 15), fill='brand' if me else 'surface', cornerRadius=[r, r, 4, r] if me else [4, r, r, r], w='hug', stroke=None if me else 'line', name='말풍선')
        t = self.text(time, 'caption', 'ink3', name='시각') if time else None
        return self.row([t, box] if me else [box, t], gap=8, align='max', justify='max' if me else 'min', w='fill', name='내 말' if me else '받은 말')

    def timeline(self, rows, w_time=52):
        """[(time, title, sub, 'done' | 'now' | 'next'), ...] with a connecting line."""
        out = []
        for i, (time, title, sub, state) in enumerate(rows):
            c = {'done': 'ink3', 'now': 'brand', 'next': 'line'}[state]
            dot = self.oval(14, fill=c if state != 'next' else 'surface', stroke=self._c('lineStrong' if state == 'next' else c), strokeWeight=2, strokeAlign='inside', name='점')
            rail = self.col(dot, self.rect(2, 'fill', 'line', name='줄기') if i < len(rows) - 1 else None, w=14, h='fill', align='center', gap=4, pad=[5, 0, 0, 0], name='축')
            out.append(self.row(self.text(time, 'label', 'ink' if state == 'now' else 'ink2', weight='bold' if state == 'now' else 'medium', w=w_time, name='시각'), rail, self.col(self.text(title, 'strong', 'ink' if state != 'done' else 'ink2'), self.text(sub, 'label', 'ink2') if sub else None, gap=2, pad=[0, 0, 18, 0], w='fill'), gap=12, align='min', name=f'{time} {title}'))
        return self.col(out, gap=0, name='시간표')

    # ---------------------------------------------------------------- dates
    def calendar(self, year, month, selected=(), off=(), marks=None, today=None):
        """A month, weeks starting on Sunday. selected: one day, or (first, last) for a range. off: days that can not be chosen. marks: {day: short text}."""
        sel = (selected,) if isinstance(selected, int) else tuple(selected)
        marks, weeks = marks or {}, _cal.Calendar(6).monthdayscalendar(year, month)

        def cell(d):
            if not d:
                return self.col(w='fill', h=48, name='빈칸')
            end, between = d in sel, len(sel) == 2 and sel[0] < d < sel[1]
            ink = 'onBrand' if end else 'ink3' if d in off else 'ink'
            num = self.text(str(d), 'strong' if end or d == today else 'body', ink, align='center', name='날', textDecoration='strikethrough' if d in off else None)
            return self.col(num, self.text(marks[d], 'caption', ink if end else 'ink2', align='center', name='표시', size=11, lines=1) if d in marks else None, w='fill', h=48, gap=0, align='center', justify='center', fill='brand' if end else 'brandSoft' if between else 'none', radius='sm' if end else 0, stroke='lineStrong' if d == today and not end else None, name=f'{month}월 {d}일')
        head = self.row([self.text(x, 'caption', 'badText' if x == '일' else 'ink2', align='center', w='fill', name=x) for x in '일월화수목금토'], gap=2, name='요일')
        return self.col(self.row(self.text(f'{year}년 {month}월', 'h3', w='fill'), self.icon('chevron-left', 22, 'ink2'), self.icon('chevron-right', 22, 'ink'), gap=16), head, [self.row([cell(d) for d in w], gap=2, name=f'{i + 1}주') for i, w in enumerate(weeks)], gap=6, name='달력')

    def dates(self, days, active=0, off=()):
        """A strip of days: [('화', 12), ...]."""
        cells = []
        for i, (wd, d) in enumerate(days):
            on, no = i == active, i in off
            cells.append(self.col(self.text(wd, 'caption', 'onInverse' if on else 'ink3' if no else 'ink2', align='center', name='요일'), self.text(str(d), 'h3', 'onInverse' if on else 'ink3' if no else 'ink', align='center', name='날'), gap=2, pad=(10, 0), align='center', w='fill', fill='inverse' if on else 'none', radius='md', name=f'{d}일 {wd}'))
        return self.row(cells, gap=4, name='날짜')

    def slots(self, items, active=None, cols=3):
        """Time slots: '11:30' or ('11:30', '마감') / ('11:30', '2개 남음'). '마감' is drawn as not available."""
        out = []
        for x in items:
            t, note = x if isinstance(x, tuple) else (x, None)
            on, no = t == active, note == '마감'
            fill, ink = ('brand', 'onBrand') if on else ('sunken', 'ink3') if no else ('surface', 'ink')
            tree = self.col(self.text(t, 'strong', ink, align='center', name='시각', lines=1), self.text(note, 'caption', ink if on else 'ink3' if no else 'accentText', align='center', name='메모', lines=1) if note else None, gap=0, h=56, justify='center', align='center', fill=fill, stroke='brand' if on else 'line' if no else 'lineStrong', radius='sm', name='Time slot')
            out.append(self._instance('Time slot', {'State': 'Selected' if on else 'Full' if no else 'Open'}, tree))
        return self.grid(cols, out, gap=8, name='시간')

    # ---------------------------------------------------------------- web
    def sidebar(self, brand, items, active, user=None, w=232, tone='inverse', h='fill'):
        """items: [(label, icon, link?, count?) | 'Group title']. The active row is filled."""
        ink = 'onInverse' if tone == 'inverse' else 'ink'
        rows = []
        for it in items:
            if isinstance(it, str):
                rows.append(self.text(it, 'caption', ink, opacity=.72, name=it).set(w='fill'))
                continue
            label, icon, to, count = (list(it) + [None, None])[:4]
            on = label == active
            c = 'onBrand' if on else ink
            rows.append(self.row(self.icon(icon, 19, c), self.text(label, 'label', c, w='fill', lines=1, weight='bold' if on else 'medium', name=label, size=14), self.text(str(count), 'caption', c, weight='bold', name='건수') if count is not None else None, gap=11, h=40, pad=(0, 12), fill='brand' if on else 'none', radius='sm', to=to, name=f'{label} 메뉴'))
        return self.col(brand, self.col(rows, gap=4, name='메뉴'), self.spacer(), user, w=w, h=h, pad=(24, 14), gap=28, fill=tone, name='사이드바').set(w=w)

    def kpi(self, label, value, unit='', delta=None, good=None, note=None, spark=None, w=None):
        """One figure. delta: '+4.2%'; good: True / False / None decides its colour; spark: a list of numbers."""
        tone = 'ink2' if good is None else 'goodText' if good else 'badText'
        value = '–' if value is None else plain(value) if isinstance(value, (int, float)) else str(value)
        delta = f'{delta:+g}' if isinstance(delta, (int, float)) else delta
        if len(value) > 9:      # a long figure gets smaller, takes the whole width and leaves out the little chart
            figure = self.text(value + (f' {unit}' if unit else ''), 'num', name='값', lines=1, size=max(16, round((27, 34, 96)[self.scale] * 9 / (len(value) + len(unit) * 1.2))))
        else:
            figure = self.row(self.row(self.text(value, 'num', name='값'), self.text(unit, 'label', 'ink2', name='단위') if unit else None, gap=4, align='baseline'), self.spacer() if spark else None, self.spark(spark, 92, 34) if spark else None, gap=8, align='center')
        d = self.row(self.icon('trending-down' if str(delta).startswith(('-', '△', '−')) else 'trending-up', 15, tone) if delta and str(delta).strip('0.%+-') else None, self.text(delta, 'label', tone, weight='bold', name='변화') if delta else None, self.text(note, 'caption', 'ink2', name='비교', lines=1, w='fill') if note else None, gap=5, name='변화') if delta or note else None
        return self.card(self.text(label, 'label', 'ink2', lines=1), figure, d, gap=6, pad=18, w=w or 'fill', name=label)

    def table(self, cols, rows, selected=(), density=44, head=True, name='표', header_fill='sunken', focus=None, checks=False):
        """cols: [(title, width | 'fill', 'l' | 'r' | 'c')]. Cells: text, number (thousands separated, right aligned columns line up), None (–) or a layer such as k.badge(...). selected: the row (or rows) to tint; focus: the column to set in bold brand colour. checks=True puts a tick box before each row, ticked for the selected ones. Rows are instances of one component."""
        al = {'l': 'left', 'r': 'right', 'c': 'center'}
        cols = [list(c) + ['', 'fill', 'l'][len(c):] if isinstance(c, (tuple, list)) else [c, 'fill', 'l'] for c in cols]

        def cell(v, c, i, role='label', color='ink', weight=None, blank='–'):
            _, w, a = c
            if isinstance(v, N):
                return self.row(v, w=w, justify={'l': 'min', 'r': 'max', 'c': 'center'}[a], name=c[0] or f'열 {i + 1}')
            s = blank if v is None or v == '' else plain(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)
            px = (14 if self.scale == 1 else (13, 0, 30)[self.scale]) if role == 'label' else None
            fit = isinstance(v, (int, float)) and isinstance(w, (int, float)) and px and width(s, px) > w and max(10, int(px * w / width(s, px)))       # a number is never cut: it gets smaller
            t = self.text(s, role, color, align=al[a], w=w, lines=1, name=c[0] or f'열 {i + 1}', weight=weight, size=fit or (14 if role == 'label' and self.scale == 1 else None))
            if a == 'r':
                t.p['features'] = {'tnum': True}
            return t
        def tick(on, some=False):
            mark = self.icon('minus' if some else 'check', 13, 'onBrand')
            mark.tree.p['visible'] = bool(on)
            return self.row(mark, w=18, h=18, justify='center', fill='brand' if on else 'surface', stroke='brand' if on else 'lineStrong', radius=4, name='고르기')
        chosen = {selected} if isinstance(selected, int) else set(selected)
        top = self._instance('Table header', None, self.row(tick(chosen, len(chosen) < len(rows)) if checks else None, [cell(c[0], c, i, 'caption', 'ink2', 'bold', ' ') for i, c in enumerate(cols)], gap=16, pad=(0, 16), h=38 if self.scale < 2 else 56, fill=header_fill, name='Table header'))
        body = []
        for r_i, r in enumerate(rows):
            on = r_i in chosen
            body.append(self._instance('Table row', None, self.row(tick(on) if checks else None, [cell(v, cols[i], i, color='brandText' if i == focus else 'ink', weight='bold' if i == focus else 'medium' if i == 0 else 'regular') for i, v in enumerate(r)], gap=16, pad=(0, 16), h=density, fill='brandSoft' if on else 'surface', line='bottom', name='Table row')))
        return self.col(top if head else None, body, gap=0, name=name)

    def pager(self, now, last):
        cell = lambda x, on=False: self.row(self.text(str(x), 'label', 'onInverse' if on else 'ink'), w=34, h=34, justify='center', fill='inverse' if on else 'none', radius='sm', name=f'{x}쪽')
        nums = [n for n in range(1, last + 1) if n in (1, last) or abs(n - now) <= 1]
        out = []
        for a, b in zip([0] + nums, nums):
            out += [self.text('…', 'label', 'ink2')] if b - a > 1 else []
            out.append(cell(b, b == now))
        return self.row(self.icon('chevron-left', 18, 'ink2'), out, self.icon('chevron-right', 18, 'ink'), gap=6, name='쪽 이동')

    # ---------------------------------------------------------------- charts (size in px, drawn to scale from the numbers)
    def _scale(self, values, base=0):
        vals = [v for v in values if v is not None] or [0]
        lo, hi = min(vals + ([base] if base is not None else [])), max(vals + ([base] if base is not None else []))
        return lo, hi if hi > lo else lo + 1

    def bars(self, cats, values, w=353, h=180, highlight=None, fmt=None, fs=12, target=None, color='art1', strong='brand', series=None, legend=True, gap=.36):
        """Columns with the number on each. highlight: index or list of the columns that carry the message; the rest stay quiet. None is a gap marked –, negatives go below the line.
        target=(value, 'label') draws a reference line. series=[(name, values, colour)] draws groups instead."""
        fmt, hot = fmt or plain, {highlight} if isinstance(highlight, int) else set(highlight or ())
        groups = series or [(None, values, None)]
        allv = [v for _, vs, _ in groups for v in vs] + ([target[0]] if target else [])
        lo, hi = self._scale(allv)
        top, foot = fs * 1.9, fs * 2.1
        low = fs * 1.9 if lo < 0 else 0
        y = lambda v: top + (hi - v) / (hi - lo) * (h - top - foot - low)
        right = (width(target[1], fs) * 1.1 + 18) if target and len(target) > 1 else 0
        step = (w - right) / max(1, len(cats))
        kids, inner = [], step * (1 - gap)

        def tw(s, size, c, x, yy, ww, al='center', weight=None, n='값'):
            need = width(s, round(size)) * 1.04 + 4        # never cut a figure: the box is as wide as its text, still centred on the bar
            if al == 'center' and need > ww:
                x, ww = x - (need - ww) / 2, need
            return self.text(s, 'label', c, size=round(size), align=al, w=round(ww), weight=weight, name=n, height=130).at(round(max(0, min(x, w - ww)), 1), round(yy, 1))
        shown = [v for _, vs, _ in groups for v in vs if v is not None]
        tight = width(max((fmt(v) for v in shown), key=len, default=''), fs) > (step if len(groups) == 1 else inner / len(groups)) + 6     # too many bars for a number on each
        marks = (hot or ({max(range(len(values)), key=lambda i: values[i] if values[i] is not None else lo)} if values and shown else set())) if tight and len(groups) == 1 else None
        widest = max((width(c, fs) for c in cats), default=0)
        every = max(1, -(-round(widest + fs * .6) // max(1, round(step))))
        for i, c in enumerate(cats):
            for j, (name, vs, col) in enumerate(groups):
                v = vs[i] if i < len(vs) else None
                bw = inner / len(groups) - (2 if len(groups) > 1 else 0)
                x = i * step + (step - inner) / 2 + j * inner / len(groups)
                on = not hot or i in hot
                if v is None:
                    if not tight:
                        kids.append(tw('–', fs, 'ink3', x - 10, y(0) - fs * 1.6, bw + 20))
                    continue
                a, b = sorted((y(v), y(0)))
                kids.append(self.rect(round(bw, 1), max(1, round(b - a, 1)), col or (strong if i in hot or (not hot and not series) else color), 0 if self.radius['sm'] == 0 else min(4, bw / 5), name=f'{c} {name or ""} {fmt(v)}'.replace('  ', ' ')).at(round(x, 1), round(a, 1)))
                if marks is not None and i not in marks:
                    continue
                if len(groups) == 1 or not tight:
                    big = fs * (1.35 if i in hot else 1)
                    if target and v >= 0 and abs(a - big * .9 - y(target[0])) < big * .8 and b - a > big * 2:       # the number would sit on the target line: write it inside the bar
                        kids.append(tw(fmt(v), big, self._on(strong if i in hot else color), x - 8, a + big * .3, bw + 16, weight='bold'))
                        continue
                    kids.append(tw(fmt(v), big, 'ink' if on else 'ink2', i * step if len(groups) == 1 else x - 8, a - big * 1.55 if v >= 0 else b + 3, step if len(groups) == 1 else bw + 16, weight='bold' if on else 'medium'))
            if i % every == 0 and not any(abs(i - j) < every for j in hot - {i}) or i in hot:
                kids.append(tw(c, fs, 'ink' if i in hot else 'ink2', i * step + 1, h - foot + fs * .5, step - 2, weight='bold' if i in hot else 'regular', n='항목'))
        kids.insert(0, self.rect(round(w - right), max(1, round(fs / 12)), 'lineStrong', name='기준선').at(0, round(y(0), 1)))
        if target:
            kids.append(self.path(f'M0 {y(target[0]):.1f}H{w - right}', stroke='accent', weight=max(1.5, fs / 9), name='목표선', dashes=[fs * .5, fs * .4]))
            if right:
                kids.append(tw(target[1], fs, 'accentText', w - right + 8, y(target[0]) - fs * .7, right, 'left', 'bold', '목표'))
        chart = self.free(w, h, kids, name='막대 차트', clip=False)
        if series and legend:
            return self.col(self.legend([(n, c) for n, _, c in groups], fs), chart, gap=round(fs), w='hug', name='막대 차트')
        return chart

    def legend(self, items, fs=12):
        return self.row([self.row(self.rect(round(fs * .85), round(fs * .85), c, 2, name='색'), self.text(n, 'label', 'ink2', size=round(fs)), gap=round(fs * .5)) for n, c in items], gap=round(fs * 1.4), name='범례')

    def lines(self, cats, series, w=353, h=180, fmt=None, fs=12, band=None, area=True, zero=False, dots=(), ticks=None):
        """series: [(name, values, colour, strong?)]; name and last value are written at the line's end, no legend needed. None breaks the line. band=(low, high, 'label') shades the normal range. dots=[(series index, point index, 'note')] marks the moment that matters."""
        fmt = fmt or plain
        allv = [v for s in series for v in s[1]] + (list(band[:2]) if band else [])
        lo, hi = self._scale(allv, 0 if zero else None)
        room = (hi - lo) * .08
        lo, hi = lo - (0 if zero and lo == 0 else room), hi + room
        right = max(len(s[0] or '') * fs * .98 for s in series) + fs * 1.6
        right = max(right, max(len(fmt(next((v for v in reversed(s[1]) if v is not None), 0))) for s in series) * fs * .85 + fs * 1.6)
        left = max(len(fmt(round(v, 1) if isinstance(v, float) else v)) for v in (ticks or [0])) * fs * .7 + 8 if ticks else 0
        top, foot = fs * (2.4 if dots else 1), fs * 2.2
        pw, n = w - right - left, max(1, len(cats) - 1)
        X, Y = (lambda i: left + pw * i / n), (lambda v: top + (hi - v) / (hi - lo) * (h - top - foot))
        kids = []
        lab = lambda s, size, c, x, y, ww, al='left', weight=None, nm='글': self.text(s, 'label', c, size=round(size), w=round(ww), align=al, weight=weight, name=nm, height=130, lines=1).at(round(x, 1), round(y, 1))
        if band:
            a, b = sorted((Y(band[0]), Y(band[1])))
            kids.append(self.rect(round(pw), round(b - a), 'goodSoft', name='정상 범위').at(round(left), round(a, 1)))
            if len(band) > 2:
                kids.append(lab(band[2], fs, 'onGoodSoft', left + 8, a + 4, pw * .6))
        for t in ticks or ():
            kids += [self.rect(round(pw), 1, 'line', name='눈금').at(round(left), round(Y(t), 1)), lab(fmt(t), fs, 'ink3', 0, Y(t) - fs * .7, left - 8, 'right')]
        kids.append(self.rect(round(pw), 1, 'lineStrong', name='축').at(round(left), round(h - foot, 1)))
        ends = []
        for s in series:
            name, vs, col, strong = (list(s) + [True])[:4]
            runs, run = [], []
            for i, v in enumerate(vs):
                if v is None:
                    runs, run = runs + [run], []
                else:
                    run.append((X(i), Y(v)))
            runs = [r for r in runs + [run] if r]
            d = ''.join('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in r) for r in runs if len(r) > 1)
            if area and strong and len(runs) == 1 and len(runs[0]) > 1:
                r, base = runs[0], h - foot
                f = self.path(d + f'L{r[-1][0]:.1f} {base:.1f}L{r[0][0]:.1f} {base:.1f}Z', name=f'{name} 면', fill=None)
                f.p['fill'] = self._c(col)
                f.p['opacity'] = .10
                kids.append(f)
            if d:
                kids.append(self.path(d, stroke=col, weight=max(2, fs / 5) if strong else max(1.5, fs / 9), name=f'{name} 선'))
            kids += [self.oval(round(fs * .5), fill=col, name='점').at(round(r[0][0] - fs * .25, 1), round(r[0][1] - fs * .25, 1)) for r in runs[:-1] if len(r) == 1]
            if runs:
                ends.append([runs[-1][-1][1], runs[-1][-1][0], name, next(v for v in reversed(vs) if v is not None), col, strong])
        ends.sort()
        need = fs * 3.1
        for i, e in enumerate(ends):        # keep end labels apart
            e.append(e[0] - fs * 1.3 if i == 0 else max(e[0] - fs * 1.3, ends[i - 1][-1] + need))
        over = ends[-1][-1] + need - h if ends else 0
        for y0, x0, name, v, col, strong, y in ends:
            y -= max(0, over)
            kids.append(self.oval(round(fs * .7), fill=col, name='끝점').at(round(x0 - fs * .35, 1), round(y0 - fs * .35, 1)))
            if left + pw * .3 < x0 < left + pw - fs:      # a line that stops early (a day still running): its label goes up and to the left, clear of the others
                ww = max(len(name or '') * fs, len(fmt(v)) * fs * .8) + 8
                kids += [lab(f'{name} {fmt(v)}'.strip(), fs * 1.15, 'ink' if strong else 'ink2', x0 - ww * 2 - fs * .6, y0 - fs * 1.9, ww * 2, 'right', 'bold')]
                continue
            kids += [lab(fmt(v), fs * 1.15, 'ink' if strong else 'ink2', x0 + fs * .8, y, right - fs * .8, weight='bold'), lab(name, fs * .95, 'ink' if strong else 'ink2', x0 + fs * .8, y + fs * 1.55, right - fs * .8)]
        every = max(1, -(-len(cats) // max(1, int(pw / (max([len(c) for c in cats] or [1]) * fs * .75 + 14)))))
        for i, c in enumerate(cats):
            if i % every == 0:
                room = min(pw / n * every - 4, len(c) * fs * 1.05 + 10)
                kids.append(lab(c, fs, 'ink2', X(i) - room / 2, h - foot + fs * .5, room, 'center', nm='항목'))
        for s, i, note in dots:
            v = series[s][1][i]
            r, ww = fs * .55, len(note) * fs * 1.0 + 12
            x, al, y = min(max(X(i) - ww / 2, left), w - ww), 'center', max(0, Y(v) - fs * 2.3)
            near = [u for u in series[s][1][max(0, i - 1):i + 2] if u is not None]
            if len(near) > 1 and v == min(near) and max(near) > v:      # a low point: under the line, or beside it when the axis is close
                x, al, y = (x, al, Y(v) + fs * .8) if Y(v) + fs * 2.4 < h - foot else (X(i) + fs * 1.4, 'left', Y(v) - fs * .3)
            kids += [self.oval(round(r * 2), fill='surface', stroke=self._c('accent'), strokeWeight=max(2, fs / 5), strokeAlign='inside', name='표시').at(round(X(i) - r, 1), round(Y(v) - r, 1)), lab(note, fs * 1.05, 'accentText', x, y, ww, al, 'bold', '설명')]
        return self.free(w, h, kids, name='선 차트', clip=False)

    def hbars(self, rows, w=353, fs=13, highlight=None, fmt=None, bar=None, color='art1', strong='brand', label_w=None, gap=None):
        """Ranked horizontal bars: [(label, value)]. The label sits left, the value at the bar's end."""
        fmt, hot = fmt or plain, {highlight} if isinstance(highlight, int) else set(highlight or ())
        vals = [v for _, v in rows if v is not None] or [1]
        lo, hi = min(0, *vals), max(0, *vals) or 1
        lw = label_w or min(w * .4, max(len(a) for a, _ in rows) * fs * .98 + 10)
        bh = bar or round(fs * 1.7)
        vw = max(len(fmt(v)) for v in vals) * fs * .85 + 14
        room = w - lw - vw - (vw if lo < 0 else 0)
        zero = lw + (vw if lo < 0 else 0) + room * (-lo) / (hi - lo)
        out = []
        for i, (a, v) in enumerate(rows):
            on = i in hot
            kids = [self.text(a, 'label', 'ink' if on or not hot else 'ink2', size=fs, w=round(lw - 8), lines=1, weight='bold' if on else 'medium', height=130, name='항목').at(0, round((bh - fs * 1.3) / 2, 1))]
            if v is None:
                kids.append(self.text('–', 'label', 'ink3', size=fs, height=130).at(round(zero + 8), round((bh - fs * 1.3) / 2, 1)))
            else:
                L = max(1, round(abs(v) / (hi - lo) * room, 1))
                x = zero if v >= 0 else zero - L
                kids += [self.rect(L, bh, strong if on or not hot else color, 0 if self.radius['sm'] == 0 else 3, name=f'{a} {fmt(v)}').at(round(x, 1), 0),
                         self.text(fmt(v), 'label', 'ink' if on or not hot else 'ink2', size=round(fs * (1.15 if on else 1)), weight='bold', height=130, w=round(vw), align='left' if v >= 0 else 'right', name='값').at(round(x + L + 8 if v >= 0 else x - vw - 8, 1), round((bh - fs * 1.3) / 2, 1))]
            out.append(self.free(w, bh, kids, name=a, clip=False))
        return self.col(out, gap=gap if gap is not None else round(fs * .8), w='hug', clip=False, name='가로 막대')

    def stacked(self, data, names, colors, w=353, fs=13, bar=None, label_w=None, fmt=None):
        """100% bars: [(label, [values])]. Shares are written inside when they fit."""
        bh, lw = bar or round(fs * 2.6), label_w or max(len(a) for a, _ in data) * fs + 10
        out = [self.legend(list(zip(names, colors)), fs)]
        for a, vs in data:
            if any((v or 0) < 0 for v in vs):
                self.warnings.append(f'stacked: {a} holds a negative number, which can not be a share; it is left out. Use bars or waterfall for it')
            vs = [max(0, v or 0) for v in vs]
            total, x, kids = sum(vs) or 1, lw, [self.text(a, 'label', size=fs, w=round(lw - 8), height=130, weight='bold', lines=1, name='항목').at(0, round((bh - fs * 1.3) / 2))]
            for v, c, n in zip(vs, colors, names):
                L = (v or 0) / total * (w - lw)
                if L <= 0:
                    continue
                kids.append(self.rect(round(L, 1), bh, c, 0, name=f'{n} {v}').at(round(x, 1), 0))
                s = fmt(v) if fmt else f'{v / total:.0%}' if v == total or v / total < .995 else f'{v / total:.1%}'
                if L > len(s) * fs * .8:
                    ink = self._on(c)
                    kids.append(self.text(s, 'label', ink, size=fs, w=round(L), align='center', weight='bold', height=130, name='값').at(round(x, 1), round((bh - fs * 1.3) / 2)))
                x += L
            out.append(self.free(w, bh, kids, name=a))
        return self.col(out, gap=round(fs * .9), w='hug', name='누적 막대')

    def _on(self, c):
        """Text that reads on a colour token in the current mode."""
        from core import contrast
        t = self.dark if self.mode == 'dark' else self.light
        ground = t.get(c, c)[:7]
        a, b = t['ink'], t['onInverse']
        best = max((a, b, '#FFFFFF', '#111111'), key=lambda x: contrast(x, ground))
        return 'ink' if best == a else 'onInverse' if best == b else best

    def waterfall(self, rows, w=720, h=320, fs=14, fmt=None, up='good', down='bad', total='ink'):
        """[(label, change)], change None = running total so far. The first value starts the bridge."""
        fmt = fmt or (lambda v: f'{v:+,}')
        run, spans = 0, []
        for i, (a, v) in enumerate(rows):
            if v is None:
                spans.append((a, 0, run, total, f'{run:,}'))
            else:
                spans.append((a, run, run + v, total if i == 0 else up if v >= 0 else down, f'{v:,}' if i == 0 else fmt(v)))
                run = round(run + v, 6)
        lo, hi = self._scale([x for s in spans for x in s[1:3]])
        top, foot, step = fs * 1.9, fs * 2.1, w / len(rows)
        Y = lambda v: top + (hi - v) / (hi - lo) * (h - top - foot)
        kids = [self.rect(w, 1, 'lineStrong', name='기준선').at(0, round(Y(0), 1))]
        for i, (a, s, e, c, t) in enumerate(spans):
            y0, y1 = sorted((Y(s), Y(e)))
            kids += [self.rect(round(step * .62, 1), max(1, round(y1 - y0, 1)), c, name=f'{a} {t}').at(round(i * step + step * .19, 1), round(y0, 1)),
                     self.text(t, 'label', size=round(fs * 1.1), weight='bold', align='center', w=round(step), height=130, name='값').at(round(i * step, 1), round(y0 - fs * 1.6, 1)),
                     self.text(a, 'label', 'ink2', size=fs, align='center', w=round(step), height=130, lines=1, name='항목').at(round(i * step, 1), round(h - foot + fs * .5, 1))]
            if i < len(spans) - 1:
                kids.append(self.rect(round(step * .38, 1), 1, 'lineStrong', name='이음선').at(round((i + .81) * step, 1), round(Y(e), 1)))
        return self.free(w, h, kids, name='폭포 차트', clip=False)

    def donut(self, value, size=120, label=None, thick=.22, color='brand', fs=None):
        """One share as a ring, the number in the middle. .72 and 72 both mean 72%; 1.2 is 120%: a full ring with the real number."""
        share = value or 0
        share = share / 100 if share > 2 else share
        v = max(0, min(1, share))
        ring = lambda sweep, c, n: self.oval(size, fill=c, name=n, arcStart=-90, arcSweep=sweep, arcInner=1 - thick * 2)
        label = label or f'{share:.0%}'
        fs = fs or round(min(size * .22, size * (1 - thick * 2) * .86 / max(1, width(label, 1))))
        return self.free(size, size, ring(359.99, 'sunken', '바탕 고리'), ring(max(.1, v * 359.99), color, label) if v else None,
                         self.text(label, 'num', size=fs, align='center', w=size, height=120).at(0, round(size / 2 - fs * .62)), name='고리 차트')

    def spark(self, values, w=92, h=34, color='brandText'):
        pts = [(i, v) for i, v in enumerate(values) if v is not None]
        if not pts:
            return self.free(w, h, name='추세')
        lo, hi = self._scale([v for _, v in pts], None)
        n = max(1, len(values) - 1)
        xy = [(2 + (w - 8) * i / n, 4 + (hi - v) / (hi - lo) * (h - 8)) for i, v in pts]
        return self.free(w, h, self.path('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in xy), stroke=color, weight=2, name='추세선') if len(xy) > 1 else None, self.oval(6, fill=color, name='현재').at(round(xy[-1][0] - 3, 1), round(xy[-1][1] - 3, 1)), name='추세', clip=False)
