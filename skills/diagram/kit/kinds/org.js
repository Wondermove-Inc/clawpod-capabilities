// Organisation: org chart (panels, with an overview and parts when it is large), contact tree, matrix, RACI, stakeholders.
const { outline, flat, headcount } = require('../read.js');
const tx = require('../text.js');
const { clean } = require('../route.js');

const COUNT = { test: (c) => !!headcount(c) };
const cnt = (n) => { const c = n.cells.find((q) => headcount(q)); return c == null ? null : headcount(c); };
/** The number of a team: the first in its cell; null when there is none or it makes no sense (-2). */
const num = (n) => cnt(n)?.v ?? null;
const who = (n) => n.cells.filter((c) => c && !COUNT.test(c)).join('  ');
const planned = (n) => n.planned || n.신설, sum = (n) => (planned(n) ? 0 : num(n) ?? n.children.reduce((a, c) => a + sum(c), 0));
/** Is every team below counted (or the unit itself)? Only then a sum is shown. vague: at least one number is 'about'. */
const whole = (n) => planned(n) || num(n) != null || (n.children.length > 0 && n.children.every(whole)), vague = (n) => (cnt(n) ? !cnt(n).pure : n.children.some(vague));
/** What stands at the right of a box: '12명', '8~10명' in the words of the source, or the sum of its teams. */
const shown = (n, unit) => { const c = cnt(n); if (c) return c.pure ? c.v.toLocaleString() + unit : /[명인석]/.test(c.text) || c.v == null ? c.text : c.text + unit; return n.children.length && whole(n) && sum(n) ? `${vague(n) ? '약 ' : ''}${sum(n).toLocaleString()}${unit}` : ''; };
const teams = (n) => flat(n.children).filter((q) => !q.children.length), real = (n) => teams(n).filter((q) => !planned(q));
/** Rows of a panel: teams, and headings for a level in between. */
const rows = (n, d = 0) => n.children.flatMap((c) => (c.children.length ? [{ n: c, head: true, d }, ...rows(c, d + 1)] : [{ n: c, d }]));

/** people: outline "이름 | 책임자 | 인원 {staff, wide, bars, planned, photo:파일, focus}"; the first entry is the top, {staff} stands beside it (auditors and advisers with a dashed line) or beside the trunk below,
 *  {wide} puts a unit across the whole width at the bottom, {bars} shows its numbers as bars. stats: false hides the totals, stats: [['17곳', '지부']] sets others.
 *  {planned} is a team to come: dashed and not counted. unit: '명'. words: ['본부', '팀'] for the figures. pages: 1 keeps everything on one page. */
function org(S, spec) {
  const T = S.T, tree = outline(spec.people), unit = spec.unit ?? '명', [W1, W2] = spec.words || ['본부', '팀'];
  if (!tree.length) throw new Error('people가 비어 있습니다.'); for (const t of spec.part ? [] : spec.people.notes || []) S.say(t);
  if (tree.length > 1) { tree.splice(0, tree.length, { id: '@top', label: spec.top || '전체', cells: [], children: tree.slice() }); if (!spec.part) S.say(`맨 위가 ${tree[0].children.length}곳이라 '${tree[0].label}' 칸 아래에 나란히 놓았습니다. 이름은 top: '…'으로 정합니다.`); }
  const top = tree[0], all = flat(tree), staff = top.children.filter((n) => n.staff), units = top.children.filter((n) => !n.staff && !n.wide), broad = top.children.filter((n) => n.wide && !n.staff), ends = units.flatMap((n) => (n.children.length ? real(n) : [n])), coming = all.filter((n) => planned(n) && num(n)), total = !broad.length && !units.some((n) => n.bars) && ends.length && ends.every((n) => num(n) != null) && /본부|부문|사업부|팀|실|과|센터|파트|그룹/.test(ends.map((n) => n.label).join()) ? sum(top) + (top.plus || 0) : 0; // plus: people of a list who belong to no unit
  const figures = [total && [`${vague(top) ? '약 ' : ''}${total.toLocaleString()}${unit}`, '전체 인원'], total && [String(units.length), units.every((n) => n.label.includes(W1)) ? W1 : '직속 조직'], total && units.some((n) => n.children.length) && [String(units.reduce((a, n) => a + (n.children.length ? real(n).length : n.label.endsWith(W2) && !planned(n) ? 1 : 0), 0)), W2], total && coming.length && [`+${coming.reduce((a, n) => a + num(n), 0)}${unit}`, '신설 예정']].filter(Boolean);
  const words = (list) => list.map((n) => [n.label, ...n.cells.filter((c) => !COUNT.test(c))]);
  if (!spec.part) {
    S.stats(figures); S.expect(words(all)); const some = ends.filter((n) => num(n) != null), none = ends.filter((n) => num(n) == null); if (some.length > none.length && none.length) S.say(`인원이 없거나 읽을 수 없는 곳이 있어 합계를 내지 않았습니다: ${none.map((n) => `${n.label}${cnt(n) ? ` '${cnt(n).text}'` : ''}`).slice(0, 8).join(', ')}`);
    for (const n of all) if (n.children.length && num(n) != null && n.children.every((c) => whole(c))) { const k = n.children.reduce((a, c) => a + sum(c), 0); if (k && k !== num(n)) S.say(`'${n.label}'에 적힌 ${num(n)}${unit}과 아래 합계 ${k}${unit}이 다릅니다.`); }
  }
  const head = { top, staff, broad, W2 }, best = plan(S, spec, units, head), good = S.floor / 0.86 / S.u;
  if (spec.part || spec.pages === 1 || best && best.f >= good) { draw(S, spec, best || plan(S, spec, units, head, 0.2), units, { top, staff, broad, unit, W2 }); if (!best || best.f < good) S.say("한 장에 담느라 글씨가 작습니다. page: 'a3-wide'로 바꾸거나 pages: 1을 빼면 개요와 본부별 쪽으로 나눕니다."); return undefined; }
  // too much for one page: an overview of the units, then the units with their teams, as many to a page as stay readable
  const cards = units.map((n) => ({ ...n, children: [], cells: [who(n), cnt(n)?.text || (whole(n) && sum(n) ? `${vague(n) ? '약 ' : ''}${sum(n)}` : ''), n.children.length ? `${real(n).length}개 ${W2}` : ''].filter(Boolean) })), parts = [];
  const P = (more) => { const s = new S.constructor({ ...S.spec, ...more, part: true }, T); s.keep = S.keep; return s; };
  for (const n of units) { const l = parts[parts.length - 1], tryIt = l && plan(P({ subtitle: ' ' }), spec, [...l, n], false); if (tryIt && tryIt.f >= Math.max(good, 0.86)) l.push(n); else parts.push([n]); }
  const p0 = P({ part: true }); p0.stats(figures); p0.expect(words([top, ...staff, ...units])); draw(p0, spec, plan(p0, spec, cards, head, 0.5), cards, { top, staff, broad, unit, W2 });
  return [p0, ...parts.map((l) => { const p = P({ subtitle: l.map((n) => n.label).join(', ') }); p.expect(words(flat(l))); draw(p, spec, plan(p, spec, l, false, 0.5), l, { unit, W2 }); return p; })];
}
/** The largest type at which the units fit: panels side by side in one to four rows, their teams in one to four columns. */
function plan(S, spec, units, withTop, least = 0.5) {
  const A = S.area, one = units.length || 1, lists = units.map((n) => rows(n)), leaves = units.flatMap((n) => (n.children.length ? teams(n) : []));
  const two = leaves.some((n) => who(n) || planned(n)), pic = units.some((n) => flat([n]).some((q) => q.photo)), flatUnits = !units.some((n) => n.children.length), topW = withTop && withTop.top && ((u) => topRow(withTop, u).W); let cut = false; // no size at which every word stands whole: long words are cut
  // units of one head stand on one level and their teams in one column, as long as that can be read; else what allows the largest type
  const best = (bands, cols) => { for (let f = one <= 4 ? 1.6 : withTop ? 1.2 : 1.35; f >= least - 1e-6; f -= 0.03) { const r = at(f, bands, cols); if (r) return r; } return null; }, k = flatUnits ? [1] : [1, 2, 3, 4]; let top = null;
  for (const bands of [1, 2, 3, 4]) for (const cols of k) { const r = best(bands, cols); if (r && bands === 1 && A.w > A.h && r.f >= 0.84) return r; if (r && (!top || r.f > top.f + 0.02)) top = r; }
  if (!top && !cut) { cut = true; least = 0.12; for (const bands of [1, 2, 3, 4, 6, 8]) for (const cols of k) { const r = best(bands, cols); if (r && (!top || r.f > top.f + 0.02)) top = r; } }
  return top;
  function at(f, bands, cols) {
    const u = S.u * f, per = Math.ceil(one / bands); if (Math.ceil(one / per) !== bands || (bands > 1 && one <= 5 && A.w > A.h && f > 1)) return null;
    if (topW && topW(u) > A.w) return null;
    const gx = u * 1.3, wMax = u * (cols === 1 ? 21 : 13.5 * cols), w = Math.min((A.w - gx * (per - 1)) / per, wMax), pad = S.T.rule ? 0 : u * 0.75, cw = (w - pad * 2 - (cols - 1) * u * (S.T.rule ? 1 : 0.5)) / cols; if (cw < u * 7) return null;
    // long names take a second line, never a cut inside a word
    const lines2 = (t, room, size) => { const l = tx.wrap(t, room, size, true); if (cut) return room < u * 2 ? 9 : Math.min(l.length, 9); return room < u * 3 || t.split(' ').some((q) => tx.width(q, size, true) > room) || l.length > 2 ? 9 : l.length; }, roomT = (n) => cw - u * 1.3 - (cnt(n) ? tx.width(shown(n, '명'), u * 1.05) + u * 0.8 : 0) - (n.photo ? u * 2.9 : 0), roomH = (n) => w - 2 * (S.T.rule ? 0 : u * 0.75) - (shown(n, '명') ? big(n, u) + u * 0.9 : u * 0.3) - (n.photo ? u * 3.4 : 0);
    const lt = Math.max(1, ...leaves.map((n) => lines2(n.label, roomT(n), u))), lhd = Math.max(...units.map((n) => lines2(n.label, roomH(n), u * 1.25))); const subs = units.map((n) => subOf(n, withTop.W2 || spec.words?.[1] || '팀', roomH(n), u)), lsub = Math.max(1, ...subs.map((l) => l.length)); if (Math.max(lt, lhd) > (cut ? 5 : 2) || lsub > (cut ? 5 : 2)) return null;
    const ch = u * ((pic ? 3.6 : two ? 3.1 : 2.3) + (lt - 1) * 1.32), hh = u * ((flatUnits ? 4.6 : units.some((n) => who(n) || teams(n).length > 1) ? 4.1 : 3.2) + (lhd - 1) * 1.65 + (lsub - 1) * 1.15), topH = withTop ? u * 3.6 : 0, below = withTop ? Math.ceil(Math.max(0, withTop.staff.length - 2) / 2) * u * 3.9 : 0, drop = withTop ? u * 3.4 + below : 0, wideH = withTop ? broadH(withTop.broad, A, u) : 0, gap = S.T.rows ? 0 : u * 0.45, band = u * (withTop ? 3 : 1.6), lines = (l) => Math.ceil(l.length / cols), hOf = (l) => (l.length ? hh + lines(l) * (ch + gap) + pad - gap : hh), H = []; for (let b = 0; b < bands; b++) H.push(Math.max(...lists.slice(b * per, b * per + per).map(hOf)));
    const h = topH + drop + H.reduce((a, b) => a + b, 0) + band * (bands - 1) + (wideH ? wideH + band * withTop.broad.length : 0); if (h > A.h || (withTop && withTop.broad.some((q) => wideCols(q, A, u) < Math.min(2, q.children.length)))) return null;
    const room = A.h - h, most = H.map((_, b) => Math.max(1, ...lists.slice(b * per, b * per + per).map(lines))).reduce((a, b) => a + b, 0), stretch = Math.min(u * 1.8, room * 0.75 / most), more = room - stretch * most;
    return { roomH, lhd, below, wideH, free: more, f, u, bands, cols, per, gx, w, pad, cw, ch: ch + stretch, hh, topH, drop: drop + (withTop ? Math.min(u * 2.4, more * 0.3) : 0), gap, band: band + Math.min(u * 2.4, more * 0.3 / Math.max(1, bands - 1 + (withTop ? withTop.broad.length : 0))), H: H.map((_, b) => Math.max(...lists.slice(b * per, b * per + per).map((l) => hOf(l) + lines(l) * stretch))), lists, slack: Math.max(0, more * (withTop ? 0 : 0.25)) };
  }
}
const wideCols = (n, A, u) => { const k = n.children.length, w = Math.max(u * 8, ...n.children.map((c) => Math.max(tx.width(c.label, u, true), tx.width(who(c), u * 0.86)) + u * 1.8)); return Math.min(k, Math.max(1, Math.floor((A.w - u * 1.5 + u * 0.7) / (w + u * 0.7)))); };
const wideCell = (n, u) => u * (2.4 + (n.children.some(who) ? 1.15 : 0) + (n.children.some((c) => cnt(c)) ? 2.1 : 0) + (n.bars ? 1 : 0));
const broadH = (list, A, u) => list.reduce((a, n) => { const r = Math.ceil(n.children.length / Math.max(1, wideCols(n, A, u))); return a + u * 3 + r * wideCell(n, u) + (r - 1) * u * 0.7 + u * 0.75; }, 0);
/** The lines below the name of a unit: who leads it, how many teams. */
const subOf = (n, W2, room, u) => { const list = [who(n), real(n).length > 1 && `${real(n).length}개 ${W2}`].filter(Boolean), one = list.join('  '); return !list.length ? [] : tx.width(one, u * 0.86) <= room ? [one] : list.flatMap((t) => tx.wrap(t, room, u * 0.86)); };
/** Width of the large number of a unit; words such as '8~10명' stand smaller. */
const big = (n, u) => { const t = shown(n, '명'), m = (cnt(n) ? cnt(n).pure : !vague(n)) && /^([\d,.]+)(\D.*)$/.exec(t); return m ? tx.width(m[1], u * 2.1) + tx.width(m[2], u * 1.05) : tx.width(t, u * 1.3); };
/** Widths of the upper row: the head and the boxes beside it. */
const topRow = ({ top, staff = [] }, u) => { const tw = Math.max(u * 13, tx.width(top.label, u * 1.25, true) + u * 4 + (top.photo ? u * 3 : 0)), sw = staff.length ? Math.max(u * 10, ...staff.map((n) => Math.max(tx.width(n.label, u, true), tx.width(who(n), u * 0.86)) + u * 2 + (cnt(n) ? tx.width(shown(n, '명'), u * 1.05) + u * 0.8 : 0))) : 0, k = staff.length ? 1 : 0; return { tw, sw, W: tw + 2 * (k ? u * 3 + k * sw + (k - 1) * u : 0) }; };
function draw(S, spec, fit, units, { top, staff = [], broad = [], unit, W2 }) {
  const T = S.T; S.k = Math.min(1.3, fit.f); const A = S.area, one = units.length, { u, w, pad, cw, ch, hh, topH, drop, gap, per, gx } = fit, cx = A.x + A.w / 2, inner = T.rule ? 0 : u * 0.75;
  const count = (n, right, y, h, size, color) => { const t = shown(n, unit); if (!t) return; if (planned(n)) { S.text(right, y + h / 2 - size * 0.6, [{ t: `+${t}`, size: size * 0.9, color: T.hue('accent').text, align: 'right' }], { align: 'right', name: `${n.label} 예정 인원` }); return; } const m = (cnt(n) ? cnt(n).pure : !vague(n)) && /^([\d,.]+)(\D.*)$/.exec(t), large = size > u * 1.5; if (!m) size = large ? u * 1.3 : size; S.text(right, y + h / 2 - size * 0.66, [{ runs: m ? [{ t: m[1], size, thin: large }, { t: m[2], size: Math.max(size * 0.5, u * 0.78), color: color || T.sub }] : [{ t, size }], size, color: color || T.ink, align: 'right' }], { align: 'right', name: `${n.label} 인원` }); };
  const face3 = (n, x, y, s) => { if (n.photo && !S.image(n.photo, x, y, s, s, { round: true, name: `${who(n) || n.label} 사진` })) S.box(null, x, y, s, s, { ...S.look('end'), shape: 'circle', pad: 0, text: [{ t: [...(who(n) || n.label).replace(/\s/g, '')][0], size: s * 0.42, bold: true, nowrap: true }], name: '사진 자리' }); };
  if (topH) {
    const { tw, sw } = topRow({ top, staff }, u), hot = S.look('focus');
    S.group(top.label, () => { S.box(top.id, cx - tw / 2, A.y, tw, topH, { ...hot, ...(top.photo ? { align: 'left', pad: [u * 3.7, 0, u * 0.6, 0] } : {}), text: [{ t: top.label, size: u * 1.25, bold: true, color: hot.color }, who(top) && { t: who(top), size: u * 0.92, color: hot.color, gap: u * 0.1 }], name: top.label }); face3(top, cx - tw / 2 + u * 0.6, A.y + (topH - u * 2.5) / 2, u * 2.5); });
    const sh = u * 3;
    // two beside the head, the others in pairs beside the trunk below it
    staff.forEach((n, i) => { const r = Math.floor(i / 2), side = i % 2 || (r && i === staff.length - 1) ? 1 : -1, side2 = /감사|고문|자문|명예/.test(n.label) && !n.line, y = r ? A.y + topH + u * 1.3 + (r - 1) * u * 3.9 : A.y + (topH - sh) / 2, off = r ? u * 2.6 : tw / 2 + u * 3, x = side < 0 ? cx - off - sw : cx + off; S.group(n.label, () => { S.box(n.id, x, y, sw, sh, { ...S.look('end'), ...(side2 ? { fill: T.paper, line: T.mix(T.sub, T.paper, 0.45), dash: 'dash' } : {}), align: 'left', pad: [u * 0.9, 0, u * 0.7, 0], text: [{ t: n.label, size: u, bold: true, color: T.ink }, who(n) && { t: who(n), size: u * 0.86, color: T.sub }], name: n.label }); count(n, x + sw - u * 0.8, y, sh, u * 1.05); }); S.link(top.id, n.id, { ...S.way(side2 ? 'back' : r ? 'main' : 'side'), head: 'none', ...(r ? { points: [[cx, A.y + topH], [cx, y + sh / 2], [side < 0 ? x + sw : x, y + sh / 2]], ...(side2 ? {} : { bus: 'top' }) } : { from: side < 0 ? 'left' : 'right', to: side < 0 ? 'right' : 'left' }) }); });
  }
  const m0 = Math.min(per, one), gaps = Array.from({ length: m0 - 1 }, (_, i) => cx - (m0 * w + (m0 - 1) * gx) / 2 + (i + 1) * (w + gx) - gx / 2); let y = A.y + topH + drop + fit.slack;
  for (let b = 0; b < fit.bands; b++) {
    const mine = units.slice(b * per, b * per + per), W = mine.length * w + (mine.length - 1) * gx, x0 = cx - W / 2;
    mine.forEach((n, i) => {
      const x = x0 + i * (w + gx), list = fit.lists[b * per + i], lines = Math.ceil(list.length / fit.cols), h = list.length ? hh + lines * (ch + gap) + pad - gap : hh, flush = T.rows, hue = n.color != null ? T.hue(n.color) : null;
      S.group(n.label, () => {
        S.box(n.id, x, y, w, h, { ...S.look(list.length ? 'panel' : 'card'), ...(hue ? { fill: hue.softer } : {}), panel: true, name: `${n.label} 영역` });
        if (T.rule) S.path(`M${x} ${y}H${x + w}`, { line: T.ink, lw: 1.3, name: '괘선' });
        const px = n.photo ? u * 3.4 : 0, ln = tx.wrap(n.label, fit.roomH(n), u * 1.25, true).length, mid = list.length ? u * 0.75 : (hh - u * (1.1 + 1.65 * ln)) / 2; face3(n, x + inner + u * 0.1, y + (hh - u * 2.8) / 2, u * 2.8);
        S.text(x + inner + (T.rule ? 0 : u * 0.15) + px, y + mid, [{ t: n.label, size: u * 1.25, bold: true, color: hue ? hue.text : T.ink }, ...subOf(n, W2, fit.roomH(n), u).map((t) => ({ t, size: u * 0.86, color: T.sub, nowrap: true }))], { w: Math.max(fit.roomH(n), tx.width([who(n), 'x'].join(''), 1)), name: n.label });
        count(n, x + w - inner - (T.rule ? 0 : u * 0.1), y + (list.length ? u * 0.55 : (hh - u * 2.4) / 2), u * 2.4, u * 2.1);
        list.forEach((r, k) => {
          const iw = cw, across = !list.some((q) => q.head), c = across ? k % fit.cols : Math.floor(k / lines), line = across ? Math.floor(k / fit.cols) : k - c * lines, rx = x + pad + c * (iw + u * (T.rule ? 1 : 0.5)), ry = y + hh + line * (ch + gap), m = r.n, ind = r.d * u * 0.8, ph = m.photo ? u * 2.9 : 0;
          S.group(m.label, () => {
            const face = r.head ? { fill: null, line: null } : m.focus ? S.look('focus') : flush ? { fill: null, line: null } : S.look('card'), bare = flush && !m.focus;
            if (flush) S.path(`M${rx + ind} ${ry}H${rx + iw}`, { line: T.line, lw: 0.75, name: '괘선' });
            S.box(m.id, rx + ind, ry, iw - ind, ch, { ...face, ...(planned(m) ? { fill: T.paper, line: T.mix(T.accent, T.paper, 0.25), dash: 'dash' } : {}), align: 'left', pad: [(bare ? 0 : u * 0.75) + ph, 0, cnt(m) ? tx.width(shown(m, unit), u * 1.05) + u * 0.8 : r.head ? u * 2.5 : u * 0.4, 0], text: [{ t: m.label, size: u, bold: true, color: face.color || (hue && r.head ? hue.text : T.ink) }, (who(m) || planned(m)) && { t: who(m) || '신설 예정', size: u * 0.86, color: planned(m) ? T.hue('accent').text : face.color || T.sub, gap: u * 0.08 }], name: m.label });
            face3(m, rx + ind + (bare ? 0 : u * 0.65), ry + (ch - u * 2.4) / 2, u * 2.4); count(m, rx + iw - (bare ? 0 : u * 0.75), ry, ch, u * 1.05, face.color);
          });
        });
      });
      if (!topH) return;
      // one trunk from the top; panels of a further row are reached through the gap nearest to the middle
      const px = x + w / 2, y0 = A.y + topH + fit.below + (drop - fit.below) / 2, yb = y - fit.band / 2, gutter = gaps.reduce((m, v) => (Math.abs(v - cx) < Math.abs(m - cx) ? v : m), gaps[0] ?? cx), way = b ? [[cx, A.y + topH], [cx, y0], [gutter, y0], [gutter, yb], [px, yb], [px, y]] : [[cx, A.y + topH], [cx, y0], [px, y0], [px, y]];
      S.link(top.id, n.id, { ...S.way('main'), head: 'none', points: clean(way), bus: 'top' });
    });
    y += fit.H[b] + fit.band;
  }
  broad.forEach((n) => { // across the whole width: one box per member, its number large, a bar when wanted
    const k = wideCols(n, A, u), r = Math.ceil(n.children.length / k), ch = wideCell(n, u), h = u * 3 + r * ch + (r - 1) * u * 0.7 + u * 0.75, w1 = (A.w - u * 1.5 - (k - 1) * u * 0.7) / k, most = Math.max(...n.children.map((c) => num(c) || 0)), all = n.children.every((c) => num(c) != null);
    S.group(n.label, () => { S.box(n.id, A.x, y, A.w, h, { ...S.look('panel'), panel: true, name: `${n.label} 영역` }); if (T.rule) S.path(`M${A.x} ${y}H${A.x + A.w}`, { line: T.ink, lw: 1.3, name: '괘선' });
      S.text(A.x + u * 0.95, y + u * 0.75, [{ runs: [{ t: n.label, bold: true, size: u * 1.25 }, who(n) && { t: `  ${who(n)}`, size: u * 0.9, color: T.sub }].filter(Boolean), size: u * 1.25 }], { name: n.label }); if (all) S.text(A.x + A.w - u * 0.95, y + u * 0.8, [{ t: `모두 ${vague(n) ? '약 ' : ''}${sum(n).toLocaleString()}${unit}`, size: u, color: T.sub, align: 'right' }], { align: 'right', name: '합계' });
      n.children.forEach((c, i) => { const x = A.x + u * 0.75 + (i % k) * (w1 + u * 0.7), yy = y + u * 3 + Math.floor(i / k) * (ch + u * 0.7), v = num(c); S.group(c.label, () => { S.box(c.id, x, yy, w1, ch, { ...S.look('card'), align: 'left', valign: 'top', pad: [u * 0.8, u * 0.6, u * 0.6, 0], text: [{ t: c.label, size: u, bold: true }, who(c) && { t: who(c), size: u * 0.86, color: T.sub }, cnt(c) && (cnt(c).pure ? { runs: [{ t: v.toLocaleString(), size: u * 1.65, thin: true }, { t: unit, size: u * 0.86, color: T.sub }], size: u * 1.65, color: T.ink } : { t: shown(c, unit), size: u * 1.3 })], name: c.label }); if (n.bars && v != null) { const bw = w1 - u * 1.6; S.box(null, x + u * 0.8, yy + ch - u * 0.95, bw, u * 0.38, { fill: T.s.end.fill, line: null, r: u * 0.19, name: '막대 바탕' }); S.box(null, x + u * 0.8, yy + ch - u * 0.95, Math.max(u * 0.38, bw * v / most), u * 0.38, { fill: T.print ? T.ink : T.accent, line: null, r: u * 0.19, name: `${c.label} 막대` }); } }); });
    });
    const y0 = A.y + topH + fit.below + (drop - fit.below) / 2, gutter = gaps.reduce((m, v) => (Math.abs(v - cx) < Math.abs(m - cx) ? v : m), gaps[0] ?? A.x + A.w + 1); if (topH) S.link(top.id, n.id, { ...S.way('main'), head: 'none', points: clean([[cx, A.y + topH], [cx, y0], [gutter, y0], [gutter, y]]), bus: 'top' });
    y += h + fit.band;
  });
}

/** Two bosses: functions across the top, projects down the side, people where they meet.
 *  across: outline "부서 | 책임자"; down: outline "프로젝트 | 책임자"; people: "이름 | 부서 | 프로젝트 | 역할 {lead}" */
function matrixorg(S, spec) {
  const T = S.T, X = outline(spec.across), Y = outline(spec.down), P = outline(spec.people), find = (l, k, t) => { const i = l.findIndex((n) => n.label === k || n.id === k); if (i < 0) throw new Error(`${t} '${k}'이(가) 없습니다: ${l.map((n) => n.label).join(', ')}`); return i; };
  S.stats([[String(P.length), '인원'], [String(X.length), '부서'], [String(Y.length), '프로젝트']]); S.expect([...X, ...Y, ...P].map((n) => [n.label, ...n.cells])); if (P.some((n) => n.lead)) S.legend([{ label: '프로젝트 책임', shape: 'round', fill: T.s.decision.fill, edge: T.s.decision.line }]);
  const cell = Y.map(() => X.map(() => [])); for (const p of P) cell[find(Y, p.cells[1], '프로젝트')][find(X, p.cells[0], '부서')].push(p);
  const A = S.area; let f = 1.2, u, hw, w, hs, H; const hd = () => u * 3.6;
  for (; ; f -= 0.04) { u = S.u * f; hw = Math.max(u * 9, ...Y.map((n) => Math.max(tx.width(n.label, u, true), ...n.cells.map((c) => tx.width(c, u * 0.86))) + u * 1.6)); w = (A.w - hw - X.length * u * 0.8) / X.length; hs = cell.map((r) => Math.max(1, ...r.map((c) => c.length)) * u * 3.75 + u * 1.2); H = hd() + hs.reduce((a, b) => a + b, 0) + u * 0.8 * Y.length; if ((H <= A.h && w >= Math.max(...P.map((p) => tx.width(p.label, u * 0.95, true) + tx.width(p.cells[2] || '', u * 0.82) * 0 + u * 2.4), u * 8)) || f < 0.55) break; }
  S.k = f; const add = Math.min(u * 1.6, (A.h - H) / Y.length); let y = A.y;
  X.forEach((n, i) => { const x = A.x + hw + u * 0.8 + i * (w + u * 0.8); S.group(n.label, () => { S.box(null, x, y, w, A.h - Math.max(0, A.h - H - add * Y.length), { ...S.look('panel'), z: 'ground', name: `${n.label} 열` }); S.text(x + w / 2, y + u * 0.75, [{ t: n.label, size: u, bold: true, align: 'center' }, ...n.cells.map((c) => ({ t: c, size: u * 0.86, color: T.sub, align: 'center' }))], { align: 'center', name: n.label }); }); });
  y += hd(); Y.forEach((n, j) => { const h = hs[j] + add; S.path(`M${A.x} ${y}H${A.x + A.w}`, { line: T.line, lw: 0.9, z: 'area', name: '괘선' }); S.text(A.x, y + h / 2 - u * (n.cells.length ? 1.25 : 0.66), [{ t: n.label, size: u, bold: true }, ...n.cells.map((c) => ({ t: c, size: u * 0.86, color: T.sub }))], { w: hw - u * 0.6, name: n.label });
    cell[j].forEach((list, i) => { const x = A.x + hw + u * 0.8 + i * (w + u * 0.8), k = list.length, ch = u * 3.3, y0 = y + (h - k * ch - (k - 1) * u * 0.45) / 2; list.forEach((p, q) => { const face = S.look(p.lead ? 'decision' : 'card'); S.box(null, x + u * 0.6, y0 + q * (ch + u * 0.45), w - u * 1.2, ch, { ...face, align: 'left', pad: [u * 0.7, 0, u * 0.4, 0], text: [{ t: p.label, size: u * 0.95, bold: true, color: face.color || T.ink }, p.cells[2] && { t: p.cells[2], size: u * 0.86, color: T.sub }], name: p.label }); }); }); y += h + u * 0.8; });
}

/** tasks: "업무 | R | A | C | I" with roles written out, or a grid: roles: '팀장, 담당, …' and tasks: "업무 | A | R | C | I" with one letter (or 'A/R') per role. */
function raci(S, spec) {
  const T = S.T, roles = (Array.isArray(spec.roles) ? spec.roles : String(spec.roles).split(',')).map((r) => r.trim()), tree = outline(spec.tasks), list = tree.flatMap((g) => (g.children.length ? [{ group: g }, ...g.children.map((n) => ({ n }))] : [{ n: g }])), L = { R: '실행', A: '책임', C: '협의', I: '통보' };
  S.expect(roles, list.map((r) => (r.group || r.n).label)); S.legend(['A', 'R', 'C', 'I'].map((k) => ({ label: `${k} ${L[k]}`, shape: 'round', fill: chip(k).fill, edge: chip(k).edge })));
  function chip(k) { const d = T.s.decision; return k === 'A' ? { fill: T.s.focus.fill, color: T.s.focus.color, line: null } : k === 'R' ? { fill: d.fill, color: d.color || T.ink, line: d.line } : k === 'C' ? { fill: T.mix(T.s.end.fill, T.paper, 0.45), color: T.ink, line: T.s.end.line } : { fill: T.paper, color: T.sub, line: T.mix(T.line, T.sub, 0.35), edge: T.mix(T.line, T.sub, 0.35) }; }
  const A = S.area; let f = 1.2, u, tw, cw, rh; for (; ; f -= 0.03) { u = S.u * f; tw = Math.max(u * 10, ...list.filter((r) => r.n).map((r) => Math.min(tx.width(r.n.label, u) + u, A.w * 0.42))); cw = (A.w - tw) / roles.length; rh = u * 2.35; if ((u * 3 + list.length * rh <= A.h && cw >= u * 3.4 && roles.every((r) => tx.wrap(r, cw - u * 0.6, u * 0.92, true).length <= 2)) || f < 0.6) break; } S.k = f;
  cw = Math.min(cw, u * 11); tw = Math.min(A.w - cw * roles.length, Math.max(tw, A.w * 0.3)); const W = tw + cw * roles.length, x0 = A.x; rh = Math.min((A.h - u * 3) / list.length, u * 3.2);
  let y = A.y; S.text(x0, y + u * 0.85, [{ t: spec.head || '업무', size: u * 0.92, bold: true, color: T.sub }], { name: '업무' }); roles.forEach((r, i) => S.text(x0 + tw + cw * i, y + u * 0.25, [{ t: r, size: u * 0.92, bold: true, align: 'center' }], { w: cw, h: u * 2.4, valign: 'middle', align: 'center', name: r })); y += u * 2.85; S.path(`M${x0} ${y}H${x0 + W}`, { line: T.ink, lw: 1.1, z: 'area', name: '머리 선' });
  list.forEach((r) => { if (r.group) { S.text(x0, y + rh / 2 - u * 0.5, [{ t: r.group.label, size: u * 0.86, bold: true, color: T.hue('accent').text }], { name: r.group.label }); y += rh; S.path(`M${x0} ${y}H${x0 + W}`, { line: T.line, lw: 0.75, z: 'area', name: '괘선' }); return; }
    const l = r.n; S.text(x0 + (tree.some((g) => g.children.length) ? u * 0.9 : 0), y, [{ t: l.label, size: u, lh: u * 1.2 }], { w: tw - u * 1.2, h: rh, valign: 'middle', name: l.label });
    const old = l.cells.length === roles.length || !l.cells.some((c) => roles.some((q) => c.split(/\s*,\s*/).includes(q))), at = roles.map((q, i) => (old ? String(l.cells[i] || '').toUpperCase().split(/[\s/,]+/) : ['R', 'A', 'C', 'I'].filter((_, k) => String(l.cells[k] || '').split(/\s*,\s*/).includes(q))).filter((k) => L[k]));
    if (!at.some((k) => k.includes('A'))) S.say(`'${l.label}'에 책임(A)이 없습니다.`); if (at.filter((k) => k.includes('A')).length > 1) S.say(`'${l.label}'에 책임(A)이 둘 이상입니다.`);
    at.forEach((ks, i) => { const s = Math.min(rh * 0.72, u * 1.95), n = ks.length, gx = u * 0.25; ks.forEach((k, j) => { const c = chip(k), x = x0 + tw + cw * (i + 0.5) - (n * s + (n - 1) * gx) / 2 + j * (s + gx); S.box(null, x, y + (rh - s) / 2, s, s, { ...c, r: T.rule ? 0 : s * 0.3, pad: 0, text: [{ t: k, size: u * 0.92, bold: k === 'A' || k === 'R', color: c.color, nowrap: true }], name: `${l.label} ${roles[i]} ${k}` }); }); });
    y += rh; S.path(`M${x0} ${y}H${x0 + W}`, { line: T.line, lw: 0.75, z: 'area', name: '괘선' }); });
}

/** Emergency contacts: outline "이름 | 직책 | 전화" from the first caller down; order of calling is order of writing. */
function contacts(S, spec) {
  const { flowchart } = require('../flow.js'), T = S.T, tree = outline(spec.people), all = flat(tree); S.expect(all.map((n) => [n.label, ...n.cells])); const depth = new Map(); const walk = (n, d) => { depth.set(n, d); n.children.forEach((c) => walk(c, d + 1)); }; tree.forEach((n) => walk(n, 0));
  const size = (f) => { const u = S.u * f; return [Math.max(u * 11, ...all.map((n) => Math.max(tx.width(n.label, u * 1.05, true) + (n.cells.length > 1 ? tx.width(n.cells[0], u * 0.86) + u * 0.6 : 0), ...n.cells.slice(1).map((c) => tx.width(c, u, true) + u * 1.6)) + u * 1.6)), u * (all.some((n) => n.cells.length > 1) ? 3.5 : 2.4)]; }; let row = 0; const place = (n) => { if (!n.children.length) { n.row = row++; return n.row; } const r = n.children.map(place); n.row = Math.round((r[0] + r[r.length - 1]) / 2); return n.row; }; tree.forEach(place);
  flowchart(S, { nodes: all.map((n) => ({ id: n.id, col: depth.get(n), row: n.row, size, draw: (P, x, y, w, h, f) => { const u = P.u * f, face = P.look(depth.get(n) === 0 || n.focus ? 'focus' : 'card'), tel = n.cells.slice(1).join('  '); P.group(n.label, () => { P.box(n.id, x, y, w, h, { ...face, align: 'left', pad: [u * 0.8, 0, u * 0.6, 0], text: [{ runs: [{ t: n.label, bold: true, size: u * 1.05, color: face.color || T.ink }, n.cells[0] && { t: `  ${n.cells[0]}`, size: u * 0.86, color: face.color || T.sub }].filter(Boolean), size: u * 1.05 }, tel && { t: tel, size: u, bold: true, color: face.color || T.hue('accent').text, gap: u * 0.1 }], name: n.label }); }); } })), edges: all.flatMap((n) => n.children.map((c) => ({ a: n.id, b: c.id, ...S.way('main'), from: 'right', to: 'left', bus: `f${n.id}` }))), sub: Math.max(3, row), order: true, gap: (f) => [S.u * f * 3.4, S.u * f * 0.9], fmax: 1.3, even: true });
}

/** Influence and interest: people: "이름 | 영향력 1-5 | 관심 1-5 | 하는 일 {지지, 중립, 반대}". */
function stakeholders(S, spec) {
  const T = S.T, list = outline(spec.people), mood = (n) => (n.지지 ? 'pro' : n.반대 ? 'con' : 'mid'), tone = { pro: T.state.running, mid: { fill: T.hue('gray').mid, line: null }, con: T.state.late }; S.expect(list.map((n) => n.label)); if (list.some((n) => n.지지 || n.반대)) S.legend([['pro', '지지'], ['mid', '중립'], ['con', '반대']].filter(([k]) => list.some((n) => mood(n) === k)).map(([k, label]) => ({ label, shape: 'circle', fill: tone[k].fill })));
  const A = S.area, u = S.u, ax = u * 2.4, w = Math.min(A.w - 2 * ax, (A.h - ax) * 2.3), h = A.h - ax, x0 = A.x + (A.w - w) / 2, y0 = A.y, q = spec.zones || ['만족 유지', '긴밀히 관리', '지켜보기', '꾸준히 알림'];
  q.forEach((t, i) => { const c = i % 2, r = i > 1 ? 1 : 0, g = u * 0.3, bx = x0 + c * w / 2 + (c ? g : 0), by = y0 + r * h / 2 + (r ? g : 0); S.box(null, bx, by, w / 2 - g, h / 2 - g, { ...S.look('panel'), ...(i === 1 ? { fill: T.s.decision.fill, line: T.s.decision.line } : {}), z: 'area', name: `${t} 칸` }); if (T.rule) S.path(`M${bx} ${by}H${bx + w / 2 - g}`, { line: T.ink, lw: 1, z: 'area', name: '괘선' }); S.text(bx + u * (T.rule ? 0 : 1), by + u * 0.8, [{ t, size: u * 1.05, bold: true, color: i === 1 ? T.s.decision.color || T.ink : T.ink }], { name: t }); });
  S.text(x0 + w / 2, y0 + h + u * 0.7, [{ t: `${spec.x || '관심'} →`, size: u * 1.1, bold: true }], { align: 'center', name: '가로축' }); S.text(x0 - u * 1.4 - u * 5, y0 + h / 2 - u * 0.75, [{ t: `${spec.y || '영향력'} →`, size: u * 1.1, bold: true, align: 'center' }], { w: u * 10, rot: -90, align: 'center', name: '세로축' });
  // names beside their dots, moved apart so that none covers another
  const P = list.map((n) => { const iy = +n.cells[0] || 3, ix = +n.cells[1] || 3, r = u * 0.42, lw = tx.width(n.label, u * 1.15, true) + 2, ds = n.cells[2] || ''; return { n, x: x0 + w * (0.05 + (ix - 1) / 4 * 0.78), y: y0 + u * 3 + (h - u * 5) * (1 - (iy - 1) / 4), r, w: Math.max(lw, tx.width(ds, u * 0.88) + 2) + r * 2 + u * 0.5, h: u * (ds ? 2.8 : 1.55), ds }; });
  for (let k = 0; k < 400; k++) { let moved = false; for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) { const a = P[i], b = P[j], ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) + u * 0.5, oy = (a.h + b.h) / 2 + u * 0.35 - Math.abs(a.y - b.y); if (ox > 0 && oy > 0) { moved = true; const d = oy / 2 + 0.05, up = a.y <= b.y ? a : b, dn = up === a ? b : a; up.y -= d; dn.y += d; } } for (const p of P) { p.y = Math.max(y0 + u * 2.6 + p.h / 2, Math.min(y0 + h - u * 0.6 - p.h / 2, p.y)); const left = (+p.n.cells[1] || 3) <= 3, up = (+p.n.cells[0] || 3) > 3; p.x = left ? Math.min(p.x, x0 + w / 2 - p.w - u * 0.9) : Math.max(Math.min(p.x, x0 + w - p.w - u * 0.7), x0 + w / 2 + u * 1.3); p.y = up ? Math.min(p.y, y0 + h / 2 - u - p.h / 2) : Math.max(p.y, y0 + h / 2 + u * 2.8 + p.h / 2); } if (!moved && k) break; }
  for (const p of P) S.group(p.n.label, () => { S.box(null, p.x, p.y - p.r, p.r * 2, p.r * 2, { shape: 'circle', fill: tone[mood(p.n)].fill, line: tone[mood(p.n)].line || null, name: `${p.n.label} 점` }); S.text(p.x + p.r * 2 + u * 0.45, p.y - p.h / 2 + u * 0.05, [{ t: p.n.label, size: u * 1.15, bold: true }, p.ds && { t: p.ds, size: u * 0.88, color: T.sub }], { name: p.n.label }); });
}
module.exports = { org, matrixorg, raci, contacts, stakeholders };
