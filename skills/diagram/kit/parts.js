// Small tools the kinds share: fitting, dates, spreading labels, arcs, trees, a diagram inside a diagram.
const tx = require('./text.js');
const { lab } = require('./theme.js');
const V = require('./values.js');
const r2 = (v) => Math.round(v * 100) / 100;

/** The largest type at which make(u, f) returns something; at the smallest size it is asked with force = true. */
function fit(S, make, o = {}) {
  for (let f = o.max || 1.25; f >= (o.min || 0.6); f -= 0.04) { const r = make(S.u * f, f); if (r) { S.k = f; return r; } }
  if (o.say !== '') S.say(o.say || '이 종이에는 읽기 좋은 크기로 다 들어가지 않습니다. 더 큰 종이(page: \'a3-wide\')나 두 쪽으로 나누는 방법이 있습니다.'); return make(S.u * (o.min || 0.6), o.min || 0.6, true);
}
/** Height of paragraphs in a width. */
const tall = (ps, w, size) => tx.layout(tx.paras([].concat(ps).filter(Boolean), { size }), w).h;
/** The narrowest width that needs no more height: lines break into even halves and no word is left over. */
function snug(ps, w, size) {
  ps = tx.paras([].concat(ps).filter(Boolean), { size }); const at = (v) => tx.layout(ps, v), h = at(w).h, cut = (v) => JSON.stringify(at(v).paras.map((p) => p.lines)); let lo = Math.min(w, Math.max(w * 0.45, ...ps.flatMap((p) => String(p.t ?? '').split(' ').map((q) => tx.width(q, p.size, p.bold))))), hi = w;
  for (let i = 0; i < 9; i++) { const m = (lo + hi) / 2, l = at(m); if (l.h <= h + 0.01 && l.w <= m + 0.02) hi = m; else lo = m; }
  // some air, so that the same lines come out in PowerPoint; where the next word is too near, the full width is safer
  hi = Math.min(w, hi + 0.3); const same = cut(hi), want = Math.min(w, at(hi).w * 1.07 + 1.5); let out = want; while (out > hi && cut(out) !== same) out -= (want - hi) / 12 + 0.01; out = Math.max(out, hi); return out < at(hi).w * 1.03 && w - at(w).w > out - at(hi).w ? w : out;
}
/** '1,000억 원' stays on one line. */
const glue = (t) => (t == null ? t : String(t).replace(/(\d[\d,.]*[조억만천%]?) (?=(?:원|명|개|건|대|일|년|월|시간|시|분|회|위|주|곳|배|호|층|톤|종|km|kg|MW|kW)(?![가-힣A-Za-z]{2}))/g, '$1\u00a0').replace(/(\d[^\s]*) (?=(?:이하|이상|미만|초과|이내)(?![가-힣]))/g, '$1\u00a0').replace(/([조억만천]) (?=원)/g, '$1\u00a0').replace(/(\d\S*) → (?=\S*\d)/g, '$1\u00a0→\u00a0'));
/** 34 + '억 원' -> '34억 원', 412 + 'MWh' -> '412 MWh'; rounded to one decimal, thousands with a comma. */
const withUnit = (v, unit = '') => `${V.plain(v, 2)}${/^[A-Za-z]/.test(unit) ? '\u00a0' : ''}${String(unit).replace(/ /g, '\u00a0')}`;
/** Widest of some texts. */
const wide = (list, size, bold) => Math.max(0, ...list.filter(Boolean).map((t) => tx.width(t, size, bold)));
/** Quiet fill of a hue; on paper that prints in black and white it gets an outline. */
const soft = (T, c, k = 'soft') => { const h = T.hue(c); return { fill: h[k], line: T.print ? h.mid : null, lw: T.lw, color: h.text }; };
const strong = (T, c) => { const h = T.hue(c); return { fill: h.base, line: null, color: h.on }; };

/** Colours of 'running' and 'late', apart from each other and from the brand: running takes the accent unless that is a warning colour itself. */
function status(T) {
  if (T.print) return { now: '#6E6E6E', late: '#000000' };
  const far = (a, b) => { const p = lab(a), q = lab(b); return Math.hypot(p[1] - q[1], p[2] - q[2]); }, acc = T.hue('accent').base, red = '#C8425F', warm = ['#C8425F', '#D9822B', '#E0572B'].some((c) => far(acc, c) < 0.085);
  const lift = (c) => (T.dark ? T.mix(c, '#FFFFFF', 0.35) : c), late = lift([red, '#A98300', '#7B4BB0'].find((c) => far(acc, c) >= 0.115)); return { now: warm ? lift('#3D6FB0') : 'accent', late };
}
/** The colour of danger where no brand colour stands beside it: red, or the theme's accent when that is a red itself. */
const danger = (T) => { const a = T.hue('accent').base, p = lab(a), q = lab('#C8425F'); return T.print ? '#000000' : Math.hypot(p[1] - q[1], p[2] - q[2]) < 0.115 ? a : T.dark ? T.mix('#C8425F', '#FFFFFF', 0.35) : '#C8425F'; };
/** Type below nine tenths of the normal size is a miniature: the kind takes another arrangement or more pages. */
const tiny = (S, u) => { const t = u < S.u * 0.895 && !S.spec.part && S.spec.pages !== 1; if (t) S.advice = S.advice.filter((a) => !a.startsWith('이 종이에는 읽기')); return t; };
/** The same kind on several pages: one spec for each. */
let seen = new Set(); const watch = (spec) => new Proxy(spec, { get: (o, k) => { seen.add(k); return o[k]; } }); // which options a kind has read
const pages = (S, kind, specs) => specs.map((m, i) => { const q = require('./index.js').page(S, { part: true, ...m, ...(i ? { ending: undefined, conclusion: undefined } : {}) }); keepFoot(q); const r = kind(q, watch(q.spec), q.T); return r instanceof S.constructor ? r : q; });
const chunks = (list, n) => { const k = Math.ceil(list.length / n), out = []; for (let i = 0; i < k; i++) out.push(list.slice(Math.round(i * list.length / k), Math.round((i + 1) * list.length / k))); return out; };

/** Positions moved apart so that neighbours of sizes hs keep a gap, staying near where they want to be, inside [lo, hi]. Input sorted by position. */
function apart(at, hs, gap, lo, hi) {
  const y = at.map((v, i) => Math.max(lo + hs[i] / 2, v));
  for (let k = 0; k < 60; k++) {
    for (let i = 1; i < y.length; i++) { const need = (hs[i] + hs[i - 1]) / 2 + gap, d = need - (y[i] - y[i - 1]); if (d > 0.01) { y[i - 1] -= d / 2; y[i] += d / 2; } }
    if (y.length) { y[0] = Math.max(y[0], lo + hs[0] / 2); y[y.length - 1] = Math.min(y[y.length - 1], hi - hs[y.length - 1] / 2); }
  }
  for (let i = 1; i < y.length; i++) y[i] = Math.max(y[i], y[i - 1] + (hs[i] + hs[i - 1]) / 2 + gap);
  return y;
}

// ── curves ──
const polar = (cx, cy, r, a) => [cx + r * Math.sin(a), cy - r * Math.cos(a)]; // angle from the top, clockwise
/** Arc along a circle from angle a to b (clockwise when b > a), as path text; m: 'M' starts it, 'L' joins it. */
function arc(cx, cy, r, a, b, m = 'M') { const n = Math.max(1, Math.ceil(Math.abs(b - a) / (Math.PI / 2))), d = (b - a) / n; let s = `${m}${polar(cx, cy, r, a).map(r2).join(' ')}`; for (let i = 0; i < n; i++) s += `A${r2(r)} ${r2(r)} 0 0 ${d > 0 ? 1 : 0} ${polar(cx, cy, r, a + (i + 1) * d).map(r2).join(' ')}`; return s; }
/** Sector of a ring. */
const ring = (cx, cy, r0, r1, a, b) => `${arc(cx, cy, r1, a, b)}${arc(cx, cy, r0, b, a, 'L')}Z`;
/** A band between two edges (x0: y0a..y0b, x1: y1a..y1b) that flows like water. */
const ribbon = (x0, a0, b0, x1, a1, b1, k = 0.5) => { const m = x0 + (x1 - x0) * k, n = x1 - (x1 - x0) * k; return `M${r2(x0)} ${r2(a0)}C${r2(m)} ${r2(a0)} ${r2(n)} ${r2(a1)} ${r2(x1)} ${r2(a1)}L${r2(x1)} ${r2(b1)}C${r2(n)} ${r2(b1)} ${r2(m)} ${r2(b0)} ${r2(x0)} ${r2(b0)}Z`; };
/** Closed soft curve through points. */
function blob(p, t = 0.5) { const n = p.length; let s = `M${p[0].map(r2).join(' ')}`; for (let i = 0; i < n; i++) { const a = p[(i + n - 1) % n], b = p[i], c = p[(i + 1) % n], d = p[(i + 2) % n], k = t / 3 * 1; s += `C${r2(b[0] + (c[0] - a[0]) * k)} ${r2(b[1] + (c[1] - a[1]) * k)} ${r2(c[0] - (d[0] - b[0]) * k)} ${r2(c[1] - (d[1] - b[1]) * k)} ${r2(c[0])} ${r2(c[1])}`; } return s + 'Z'; }
/** Open soft curve through points. */
function smooth(p, t = 1, m = 'M') { let s = `${m}${p[0].map(r2).join(' ')}`; for (let i = 0; i + 1 < p.length; i++) { const a = p[i - 1] || p[i], b = p[i], c = p[i + 1], d = p[i + 2] || c, k = t / 6; s += `C${r2(b[0] + (c[0] - a[0]) * k)} ${r2(b[1] + (c[1] - a[1]) * k)} ${r2(c[0] - (d[0] - b[0]) * k)} ${r2(c[1] - (d[1] - b[1]) * k)} ${r2(c[0])} ${r2(c[1])}`; } return s; }

/** Free space of a page taken over by fn(area) -> area (a band at the foot, a cover at the top). */
function narrow(S, fn) { const old = Object.getOwnPropertyDescriptor(S, 'area') || Object.getOwnPropertyDescriptor(S.constructor.prototype, 'area'); Object.defineProperty(S, 'area', { configurable: true, get: () => fn(old.get.call(S)) }); }

// ── the band at the foot ── ending: '한 문장', or a decision with what to check: '조건부 출점 | 문 열기 전 확인 3가지\n입주 일정 | 시기별 입주율\n손익분기 | …' (first line large, then up to five points). conclusion: is the same.
const bandOf = (spec) => spec.ending ?? spec.conclusion;
function footOf(S) {
  const lines = (Array.isArray(bandOf(S.spec)) ? bandOf(S.spec) : String(bandOf(S.spec) || '').split('\n')).map((l) => String(l).trim()).filter(Boolean).map((l) => l.split(/\s*\|\s*/)); if (!lines.length) return null;
  const A = S.w > S.h, u = S.u, W = S.w - 2 * S.m, pad = u * 1.5, [head, ...pts] = lines, N = pts.length, big = (w) => [{ t: glue(head[0]), size: u * 1.45, bold: true, lh: u * 1.95 }, head[1] && { t: glue(head.slice(1).join(' ')), size: u * 0.95, lh: u * 1.35 }].filter(Boolean), need = wide([head[0]], u * 1.45, true) * 1.06, lw = N ? (A ? Math.min(W * 0.3, Math.max(need, Math.min(u * 13, wide([head[1]], u * 0.95) * 1.06))) : W - 2 * pad) : W - 2 * pad, cols = N ? (A ? Math.min(N, 4) : N > 3 ? 2 : N) : 0, side = A && N, gx = u * 1.8, area = side ? W - 2 * pad - lw - u * 2.4 : W - 2 * pad, cw = cols ? (area - gx * (cols - 1)) / cols : 0, pt = (p) => [{ t: glue(p[0]), size: u * 1.02, bold: true, lh: u * 1.42 }, p[1] && { t: glue(p.slice(1).join(' ')), size: u * 0.92, lh: u * 1.3 }].filter(Boolean), hs = pts.map((p) => tall(pt(p), cw - u * 1.9, u)), rows = []; for (let i = 0; i < N; i += cols) rows.push(Math.max(...hs.slice(i, i + cols))); const ph = rows.reduce((a, b) => a + b + u * 0.7, -u * 0.7), hh = tall(big(), lw, u);
  return { lines, u, W, pad, head, pts, big, lw, cols, side, gx, cw, pt, hs, rows, ph, hh, h: (side ? Math.max(hh, ph) : hh + (N ? u * 0.9 + ph : 0)) + u * 2 };
}
/** Keeps the foot of the page free for the band; kinds() draws it when the picture stands. */
function keepFoot(S) { if (S.band || !bandOf(S.spec)) return; const F = (S.band = footOf(S)); if (F) { const old = S._foot; S._foot = function () { const f = old.call(this); return { ...f, h: f.h + F.h + F.u * 1.3 }; }; } }
function drawFoot(S) {
  const F = S.band; if (!F || F.done) return; F.done = true; if (!F.pts.length && !F.head[1]) { const T = S.T, u = S.u; S.box(null, S.m, S.h - (S.low || 0) - S.m * 0.75 - F.h, F.W, F.h, { ...S.look('decision'), align: 'left', pad: [F.pad, 0, F.pad, 0], z: 'top', text: F.big().map((p) => ({ ...p, size: u * 1.2, lh: u * 1.62, color: T.s.decision.color || T.ink })), name: '맺음' }); return; } const T = S.T, { u, W, pad, pts, cols, side, gx, cw } = F, x = S.m, y = S.h - (S.low || 0) - S.m * 0.75 - F.h, on = T.print ? T.ink : T.dark ? T.ink : '#FFFFFF', dim = T.print ? T.ink : T.dark ? T.sub : T.mix('#FFFFFF', T.deep, 0.2), key = T.print ? T.ink : T.dark ? T.hue('accent').base : T.mix(T.hue('accent').base, '#FFFFFF', 0.55); S.expect(F.lines);
  S.box('결론', x, y, W, F.h, { ...S.look('panel'), fill: T.print ? T.paper : T.dark ? T.s.end.fill : T.deep, line: T.print ? T.ink : null, lw: 1.4, z: 'area', name: '결론 띠' }); const tint = (ps, c) => ps.map((p, i) => ({ ...p, color: i ? dim : c }));
  S.text(x + pad, side ? y + (F.h - F.hh) / 2 : y + u, tint(F.big(), on), { w: F.lw, name: F.head[0] }); if (!pts.length) return; const px = side ? x + pad + F.lw + u * 2.4 : x + pad; let py = side ? y + (F.h - F.ph) / 2 : y + u + F.hh + u * 0.9; if (side) S.line([[px - u * 1.2, y + u], [px - u * 1.2, y + F.h - u]], { line: dim, lw: 0.7, z: 'node', name: '가름선' });
  pts.forEach((p, i) => { const c = i % cols, xx = px + c * (cw + gx); if (i && !c) py += F.rows[i / cols - 1] + u * 0.7; S.group(p[0], () => { S.text(xx, py, [{ t: String(i + 1), size: u * 1.02, bold: true, lh: u * 1.42, color: key }], { name: '번호' }); S.text(xx + u * 1.5, py, tint(F.pt(p), on), { w: cw - u * 1.5, name: p[0] }); }); });
}
/** What every kind of a file gets: extras written in the middle of a line ("이름 {milestone} | 1/31") are moved to its end; whatever was assumed, and options that this kind never looked at, are told. */
const GENERAL = new Set('id kind title subtitle note source logo brand theme page font colors stats legend legendAt margin ending conclusion crop formats px draw extra connectors part pages year today numbers'.split(' ')), EXTRAS = new Set('icon photo focus color done now idea delay after milestone max tag block need here by take is on level liquid boil thermo stopper show no stick heap yes choice side w h scale id'.split(' '));
let deep = 0;
const kinds = (list) => Object.fromEntries(Object.entries(list).map(([name, fn]) => [name, (S, spec, T) => {
  const tidy = Object.fromEntries(Object.entries(spec).map(([k, v]) => [k, k !== 'heads' && typeof v === 'string' && /\{[^{}\n]*\}[ \t]*\|/.test(v) ? v.split('\n').map((l) => { const m = []; const r = l.replace(/\s*\{([^{}]*)\}/g, (_, t) => { m.push(t); return ''; }); return m.length && /\{[^{}]*\}\s*\|/.test(l) ? `${r} {${m.join(', ')}}` : l; }).join('\n') : v])); if (Object.keys(tidy).some((k) => tidy[k] !== spec[k])) S.spec = tidy; // only a changed source becomes a new one
  if (!deep) { V.told.length = 0; seen = new Set(); } keepFoot(S); let made; deep++; try { made = fn(S, watch(S.spec), T || S.T); } finally { deep--; }
  const all = [].concat(made instanceof S.constructor || (Array.isArray(made) && made[0] instanceof S.constructor) ? made : S); for (const t of V.told.splice(0)) if (!all[0].advice.includes(t)) all[0].say(t); if (S.spec.part) return made;
  const idle = Object.keys(spec).filter((k) => !seen.has(k) && !GENERAL.has(k) && spec[k] != null && spec[k] !== false), odd = [...new Set(Object.entries(spec).filter(([k, v]) => typeof v === 'string' && k !== 'title').flatMap(([, v]) => [...v.matchAll(/\{([^{}]*)\}/g)].flatMap((m) => m[1].split(/[,;]\s*|\s+(?=[\w가-힣]+:)/).map((t) => t.split(':')[0].trim()))).filter((t) => t && !EXTRAS.has(t) && !/^of$/.test(t)))];
  if (idle.length) all[0].say(`이 그림(${name})이 쓰지 않는 항목: ${idle.join(', ')}. 다른 종류의 항목이거나 이름이 틀렸습니다.`); if (odd.length) all[0].say(`모르는 표시라 쓰지 않았습니다: ${odd.map((t) => `{${t}}`).join(' ')}`); return made;
}]));

/** Another kind drawn inside a frame of this page: inset(S, { kind: 'cycle', … }, x, y, w, h, u). Its boxes stay connected in PowerPoint. */
function inset(S, spec, x, y, w, h, u) {
  const { KINDS } = require('./index.js'), sub = new S.constructor({ ...S.spec, title: undefined, subtitle: undefined, note: undefined, source: undefined, stats: undefined, legend: undefined, logo: undefined, draw: undefined, ending: undefined, conclusion: undefined, ...spec }, S.T), pre = `${spec.id || spec.kind || 'x'}${S._n}·`;
  sub.keep = {}; sub.u = u || S.u; sub.m = 0; Object.defineProperty(sub, 'area', { get: () => { const f = sub._foot().h; return { x, y, w, h: h - f }; } });
  if (spec.draw) spec.draw(sub, sub.area, S.T); else KINDS[spec.kind](sub, sub.spec, S.T);
  if (sub.links.some((l) => !l.pts)) sub.route({ area: [x, y, w, h], ...(sub.routing || {}) });
  let fy = y + h - sub._foot().h + sub.u * 0.6; for (const row of sub._foot().rows) { for (const l of row) legendItem(sub, l, x + l.x, fy); fy += sub.u * 1.55; }
  const ids = new Map(); for (const [id, b] of sub.nodes) { ids.set(id, pre + id); b.id = pre + id; S.nodes.set(pre + id, b); }
  for (const l of sub.links) { l.a = ids.get(l.a); l.b = ids.get(l.b); if (l.bus != null) l.bus = pre + l.bus; S.links.push(l); }
  for (const it of [...sub.items].sort((a, b) => a.z - b.z || a.n - b.n)) { it.n = S._n++; if (it.g) it.g = it.g + pre; S.items.push(it); }
  for (const k of sub.expected.keys()) S.expected.set(k, 1); S.advice.push(...sub.advice); return sub;
}
function legendItem(S, l, x, y) {
  const T = S.T, u = S.u, h = T.hue(l.color ?? 'gray'), size = u * 0.82, cy = y + u * 0.75;
  if (l.line || l.dash) S.path(`M${x} ${cy}H${x + u * 1.6}`, { line: l.stroke || (l.color == null ? T.sub : h.base), lw: l.lw || T.lw * 1.3, dash: l.dash, z: 'top', name: '범례' }); else S.box(null, x, cy - u * 0.42, u * 0.95, u * 0.84, { shape: l.shape || 'rect', fill: l.fill || h.base, line: l.edge || null, z: 'top', name: '범례' });
  S.text(x + u * 2, cy - size * 0.66, l.label, { size, color: T.sub, name: '범례' });
}
/** Colours of real things: as they are, at dusk in dark themes, grey in print. */
function nature(T) { const grey = (c) => { const v = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), g = Math.round(v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11).toString(16).padStart(2, '0'); return `#${g}${g}${g}`; }; return (c) => (T.dark ? T.mix(c, '#0D1738', 0.62) : T.print ? T.mix(grey(c), '#FFFFFF', 0.35) : c); }
module.exports = { ...V, drawFoot, nature, kinds, keepFoot, narrow, fit, tall, snug, glue, withUnit, wide, soft, strong, status, danger, tiny, pages, chunks, apart, polar, arc, ring, ribbon, blob, smooth, inset, r2 };
