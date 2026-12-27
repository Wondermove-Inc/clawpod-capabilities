// One-page posters: a headline figure and sections, each a large number, a row of figures, bars, people, or any other kind of this kit.
const { outline, flat } = require('../read.js');
const tx = require('../text.js');
const { kinds, tall, snug, glue, wide, amount, inset, pages, tell } = require('../parts.js');
const words = (n) => String(n.label).replace(/\n/g, ' '), only = (a) => a.filter(Boolean);

/** hero: { big, text, icon }. sections: rows of sections [[{ title, w: 2, h: 1.4, … }, …], …]; what a section shows:
 *  { numbers: "수 | 설명 {icon}" } · { bars: "이름 | 값 {focus}", unit } · { people: 7, of: 10, text, icon } · { big, text, icon } · { list: "글 | 설명 {icon}" } · { kind: 'cycle', … } (any kind with its own source) · { draw(S, area, T) } */
function poster(S, spec) {
  if (spec.page === 'fit') return pages(S, poster, [{ page: 'a4' }]);
  const T = S.T, u = S.u, acc = T.hue('accent'), gray = T.hue('gray'), rows = spec.sections.map((r) => [].concat(r)), hero = spec.hero; let A = S.area, y = A.y;
  if (hero) { const h = u * 8.2, dark = T.dark ? T.s.focus : { fill: T.deep, color: '#FFFFFF' }, on = T.print ? T.ink : dark.color, bw = Math.min(A.w * 0.5, tx.width(hero.big, u * 5.4, true)); S.expect(hero.big, String(hero.text || '').split('\n')); S.box(null, A.x, y, A.w, h, { fill: T.print ? T.paper : dark.fill, line: T.print ? T.ink : null, r: T.R * u / 12, z: 'area', name: '머리' }); S.text(A.x + u * 2, y + h / 2 - u * 3.55, [{ t: hero.big, size: u * 5.4, bold: true, lh: u * 7.1, color: on }], { name: hero.big }); const p = [{ t: glue(hero.text), size: u * 1.5, color: on, lh: u * 2.2 }], w = A.w - bw - u * (hero.icon ? 12 : 6.4), W = snug(p, w, u); S.text(A.x + bw + u * 4.2, y + (h - tall(p, w, u)) / 2, p, { w: W, name: '머리 글' }); if (hero.icon) S.icon(hero.icon, A.x + A.w - u * 6.2, y + h / 2 - u * 2.1, u * 4.2, on, { lw: u * 0.26 }); y += h + u * 2; }
  const room = A.y + A.h - y, gy = u * 1.9, gx = u * 2.2, hs = rows.map((r) => Math.max(...r.map((c) => c.h || 1))), sum = hs.reduce((a, b) => a + b, 0), unitH = (room - gy * (rows.length - 1)) / sum; let no = 0;
  rows.forEach((r, i) => {
    const H = hs[i] * unitH, W = r.reduce((a, c) => a + (c.w || 1), 0), w1 = (A.w - gx * (r.length - 1)) / W; let x = A.x;
    r.forEach((c) => {
      const w = w1 * (c.w || 1), head = c.title ? u * 2.7 : u * 0.4; no++; S.line([[x, y], [x + w, y]], { line: T.ink, lw: 1.3 * u / 12, z: 'area', name: '괘선' }); if (c.title) { S.expect(c.title); S.text(x, y + u * 0.6, [{ runs: only([spec.numbered !== false && { t: `${no}  `, size: u * 1.2, thin: true, color: acc.text }, { t: c.title, size: u * 1.2, bold: true }]), size: u * 1.2, lh: u * 1.6 }], { name: c.title }); }
      const B = { x, y: y + head + u * 0.4, w, h: H - head - u * 0.4 }; section(S, c, B, u, { acc, gray }); x += w + gx;
    }); y += H + gy;
  });
}
/** The largest factor at which make(v) says it fits. */
const grow = (hi, lo, ok) => { let v = hi; while (v > lo && !ok(v)) v -= 0.05; return v; };
function section(S, c, B, u, { acc, gray }) {
  const T = S.T;
  if (c.kind || c.draw) { const { title, w, h, scale, ...rest } = c; inset(S, rest, B.x, B.y, B.w, B.h, u * (scale || 0.95)); return; }
  if (c.numbers) { // figures side by side, or one below the other on a narrow field
    const l = flat(outline(c.numbers)); S.expect(l.map((n) => [words(n), n.cells])); const N = l.length, side = B.w > B.h * 1.25, cw = side ? B.w / N : B.w, ch = side ? B.h : B.h / N, k = grow(1.7, 0.7, (v) => wide(l.map(words), u * 2.7 * v, true) < cw - u * (l.some((n) => n.icon) && !side ? 5 : 2) && Math.max(...l.map((n) => tall([{ t: glue(n.cells.join(' ')), size: u * 1.02 * Math.min(v, 1.15) }], cw - u * 1.4, u))) + u * 3.7 * v + (side && l.some((n) => n.icon) ? u * 2.9 : 0) <= ch), t = u * Math.min(k, 1.15);
    l.forEach((n, i) => { const x = B.x + (side ? i * cw : 0), y = B.y + (side ? 0 : i * ch), ic = n.icon ? (side ? u * 2.9 : 0) : 0; S.group(n.cells[0] || words(n), () => { if (n.icon) S.icon(n.icon, side ? x : x + cw - u * 3, y + (side ? 0 : u * 0.4), u * 2.2, n.focus ? acc.text : T.sub); S.text(x, y + ic - u * 0.2, [{ t: words(n), size: u * 2.7 * k, thin: !n.focus, bold: !!n.focus, lh: u * 3.5 * k, color: n.focus ? acc.text : T.ink }], { name: words(n) }); const p = [{ t: glue(n.cells.join(' ')), size: t * 1.02, color: T.sub, lh: t * 1.45 }]; S.text(x, y + ic + u * 3.3 * k, p, { w: snug(p, cw - u * 1.4, u), name: '설명' }); }); }); return;
  }
  if (c.bars) { // ranking, lengths true to scale from zero
    const l = flat(outline(c.bars)), unit = l.some((n) => /[^\d,.\s−-]/.test(n.cells[0] || '')) ? '' : c.unit || ''; l.forEach((n) => { n.v = amount(n.cells[0]); if (!(n.v >= 0)) { tell(`'${words(n)}'의 값(${n.cells[0] || '없음'})은 막대로 그릴 수 없어 글자만 적었습니다.`); n.v = 0; } }); S.expect(l.map(words)); const top = Math.max(...l.map((n) => n.v)) || 1, row = Math.min(B.h / l.length, u * 3), t = Math.min(u * 1.1, row * 0.5), lab = Math.min(B.w * 0.45, wide(l.map(words), t, true) + u * 1.2), val = wide(l.map((n) => `${n.cells[0]}${unit}`), t, true) + u * 0.9, bw = B.w - lab - val;
    l.forEach((n, i) => { const y = B.y + i * row, h = Math.min(row * 0.56, u * 1.5), cy = y + row / 2, on = n.focus; S.group(words(n), () => { S.text(B.x, cy - t * 0.66, [{ t: words(n), size: t, bold: !!on, color: on ? acc.text : T.ink }], { name: words(n) }); S.box(null, B.x + lab, cy - h / 2, Math.max(1, bw * n.v / top), h, { shape: 'rect', fill: on ? acc.base : T.print ? gray.mid : T.mix(gray.base, T.paper, 0.55), line: null, name: `${words(n)} ${n.cells[0]}${unit}` }); S.text(B.x + lab + bw * n.v / top + u * 0.5, cy - t * 0.66, [{ t: `${n.cells[0]}${unit}`, size: t, bold: true, color: on ? acc.text : T.ink }], { name: '값' }); }); }); return;
  }
  if (c.people != null) { // so many out of ten, as figures of people or things
    const of = c.of || 10, n = +c.people, per = of > 10 ? Math.ceil(of / 2) : of <= 5 ? of : B.w > B.h * 1.6 ? of : Math.ceil(of / 2), rows = Math.ceil(of / per); S.expect(c.text); const p = [{ runs: [{ t: `${of}${c.count || '명'} 중 ${n}${c.count || '명'}`, size: u * 1.9, bold: true, color: acc.text }], size: u * 1.9, lh: u * 2.6 }, { t: glue(c.text || ''), size: u * 1.05, color: T.sub, lh: u * 1.5 }], th = u * 2.6 + tall([p[1]], B.w, u) + u * 0.9, s = Math.min(B.w / per, (B.h - th) / rows, u * 5.2), ic = c.icon || 'user';
    for (let i = 0; i < of; i++) { const x = B.x + (i % per) * s, y = B.y + Math.floor(i / per) * s, on = i < n; S.icon(ic, x + s * 0.06, y + s * 0.06, s * 0.88, on ? acc.base : T.mix(gray.base, T.paper, 0.6), { lw: s * 0.88 / 24 * (on ? 2.3 : 1.5) }); } S.text(B.x, B.y + rows * s + u * 0.9, p, { w: B.w, name: '몇 중 몇' }); return;
  }
  if (c.list) { const l = flat(outline(c.list)); S.expect(l.map((n) => [words(n), n.cells])); const body = (n, v) => only([{ t: glue(words(n)), size: u * 1.05 * v, bold: true, color: n.focus ? acc.text : T.ink }, n.cells[0] && { t: glue(n.cells.join(' ')), size: u * 0.94 * v, color: T.sub }]), cols = B.w > B.h * 1.9 && l.length > 2 ? 2 : 1, cw = B.w / cols, ic = l.some((n) => n.icon) ? u * 3 : 0, per = Math.ceil(l.length / cols), k = grow(1.3, 0.7, (v) => Array.from({ length: cols }, (_, i) => l.slice(i * per, i * per + per).reduce((a, n) => a + Math.max(u * 2.2, tall(body(n, v), cw - ic - u, u)) + u * 0.6, 0)).every((h) => h <= B.h)), ih = B.h / per; l.forEach((n, i) => { const x = B.x + Math.floor(i / per) * cw, y = B.y + (i % per) * Math.min(ih, u * 5), p = body(n, k), h = tall(p, cw - ic - u, u); S.group(words(n), () => { if (n.icon) S.icon(n.icon, x, y + u * 0.15, u * 2, n.focus ? acc.text : T.s.tile.color); S.text(x + ic, y + Math.max(0, (u * 2.3 - h) / 2), p, { w: cw - ic - u, name: words(n) }); }); }); return; }
  if (c.big) { S.expect(c.big, c.text); const k = grow(3, 0.8, (v) => tx.width(c.big, u * 2.7 * v, true) < B.w && u * 3.6 * v + tall([{ t: glue(c.text || ''), size: u * 1.1 }], B.w, u) + u <= B.h); S.text(B.x, B.y, [{ t: c.big, size: u * 2.7 * k, bold: true, lh: u * 3.4 * k, color: acc.text }], { name: c.big }); const p = [{ t: glue(c.text || ''), size: u * 1.1, color: T.sub, lh: u * 1.6 }]; S.text(B.x, B.y + u * 3.5 * k, p, { w: snug(p, B.w, u), name: '설명' }); if (c.icon) S.icon(c.icon, B.x + B.w - u * 3.4, B.y + u * 0.3, u * 3, gray.mid); }
}
module.exports = kinds({ poster });
