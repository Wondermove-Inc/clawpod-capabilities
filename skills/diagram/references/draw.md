# 직접 그리기, 그리고 종류에 덧붙이기

표에 있는 종류로 뼈대가 되면 그 종류를 쓰고 `extra`로 덧붙인다. 아예 다른 그림이면 `draw`로 그린다. 둘 다 PowerPoint에서 고칠 수 있는 도형이 된다.

```js
draw('out/분리수거', { title: '분리수거, 이것만 지키면 됩니다', subtitle: '매주 화요일과 금요일 저녁 6시부터 10시까지', theme: 'warm', draw: (S, A, T) => {
  const u = S.u, w = (A.w - 3 * u) / 4, h = A.h - u * 6.5;
  [['종이', 'news', '테이프와 스프링을 뗍니다', '코팅지는 일반 쓰레기'], ['플라스틱', 'bottle', '비우고 헹궈 눌러 담습니다', '라벨은 떼서 비닐로'], ['캔', 'cylinder', '속을 비우고 헹굽니다', '부탄가스는 구멍을 뚫어'], ['유리', 'glass-full', '뚜껑을 따로 냅니다', '깨진 유리는 신문지에 싸서']].forEach(([name, icon, how, not], i) => S.group(name, () => {
    const x = A.x + i * (w + u);
    S.box(name, x, A.y, w, h, { ...S.look('panel'), panel: true });
    S.box(null, x + u * 1.4, A.y + u * 1.5, u * 6, u * 6, { ...S.look('card'), r: u * 1.6, line: null });
    S.icon(icon, x + u * 2.6, A.y + u * 2.7, u * 3.6, T.hue(i).text);
    S.text(x + u * 1.4, A.y + u * 9, [{ t: name, size: u * 2, bold: true }, { t: how, size: u * 1.25, gap: u * 0.6 }, { t: not, size: u * 1.05, color: T.sub, gap: u * 0.8 }], { w: w - u * 2.6 });
  }));
  S.box('문의', A.x, A.y + h + u * 1.5, A.w, u * 5, { ...S.look('focus'), text: [{ t: '헷갈리면 관리사무소 02-000-0000', size: u * 1.6, bold: true, color: T.s.focus.color }] });
} });
```

**자리와 크기.** `A` = `{x, y, w, h}`는 제목 아래 빈 곳(포인트), `S.u`는 보통 글씨 크기. 모든 크기를 `u`의 배수로 적는다: 본문 `u`, 작은 글 `u*.86`, 묶음 제목 `u*1.25`, 큰 숫자 `u*2`~`u*3`. 두 방향으로 자리가 남으면 그림 전체가 저절로 커진다(`fill: false`면 그대로). 글의 폭은 `require('…/kit/text.js').width(글, 크기, 굵게)`, 줄 나눔은 `S.text`의 `w`가 한다. `S.text(…)`는 `{h, w}`를 돌려주므로 다음 것을 그 아래에 놓는다.

**부르는 말.**
- `S.box(id, x, y, w, h, {…S.look('card'), shape, fill, line, dash, text, size, bold, align, valign, pad, name})`: 모양 `rect round pill circle diamond cylinder hex para chevron pentagon triangle trapezoid doc note cloud`. 다른 것을 담는 바탕에는 `panel: true`. 선을 이을 상자에만 이름(id)을 주고 나머지는 `null`.
- `S.look('card' | 'panel' | 'end' | 'decision' | 'focus' | 'tile')`은 테마의 면, `S.state('done' | 'running' | 'late' | 'planned' | 'hold')`는 진행 상태.
- `S.text(x, y, 글, {w, size, bold, color, align, valign, h})`. 글은 문자열이나 문단 배열 `[{t, size, bold, thin, color, gap}]`; 한 줄 안에서 바꾸려면 `{runs: [{t: '20', size: 30, thin: true}, {t: '만 원'}]}`.
- `S.icon(이름, x, y, 크기, 색)`, `S.image(파일, x, y, w, h, {round: true})`, `S.path('M…', {fill, line, lw, dash, head: 'arrow'})`, `S.line([[x, y], …])`, `S.table(x, y, [열 너비], [[칸]])`(진짜 표).
- `S.group(이름, () => {…})`: 함께 움직일 것. 상자·아이콘·글은 늘 묶는다.
- `S.legend([{label, color | fill | line: true, dash, shape}])`와 `S.stats([['20만 원', '매달']])`는 `A`를 읽기 **전에** 부르거나 소스에 `legend`, `stats`로 적는다.
- `S.expect('꼭 있어야 할 말', …)`: 그림에 없으면 `참고:`로 알려 준다. 사용자가 준 항목을 그대로 넣는다.

**선.** `S.link('a', 'b', {…S.way('main' | 'side' | 'back'), label, …})`: 상자와 글을 피해 저절로 길을 찾는다.
- `from`, `to`: `'left' 'right' 'top' 'bottom'` 가운데 나가고 들어갈 변. `head`, `tail`: `arrow open none dot diamond`, 양쪽이면 `both: true`.
- `bus: '열쇠'`: 열쇠가 같은 선은 한 줄기로 모인다. `points: [[x, y], …]`: 길을 직접 정한다. `shape`: `'curve'`, `'straight'`.
- `near: 'start' | 'end'`: 글을 어느 쪽에 둘지, `sign: 'heart'`: 글 앞의 작은 아이콘.
- 전체 흐름이 한 방향이면 `S.routing = { flow: 'right' }`(또는 `'down'`), 상자 둘레를 넓히려면 `{ clear: 16 }`.

**종류에 덧붙이기.** 어떤 종류든 `extra: (S, A, T) => { … }`를 주면 다 그린 뒤에 부른다. `S.nodes.get('검사')`는 그 상자의 `{x, y, w, h}`다. `note`로 자리를 비워 두면 글이 겹치지 않는다.

```js
extra: (S, A, T) => { const b = S.nodes.get('검사'); S.text(b.x, b.y + b.h + 4, [{ t: '공복 8시간', size: S.u * 0.9, bold: true, color: T.accent }], { w: b.w }); }
```

**상자와 선만 있는 그림**은 직접 놓지 말고 `process`(칸 없이 단계만), `arch`(구역), `people`, `network` 가운데 하나로 쓴다: 배치와 선을 저절로 고른다.
