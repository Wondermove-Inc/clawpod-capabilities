// Fills the page: a drawing that leaves room on both sides is enlarged as a whole, words and lines with it. What is left over is said.
const { parse, move, str, bounds } = require('./shapes.js');
const { finish } = require('./line.js');

const extent = (it) => (it.k === 'path' ? bounds(parse(it.d)) : it.k === 'icon' ? [it.x, it.y, it.x + it.size, it.y + it.size] : it.k === 'link' ? (it.pts || it.points ? bounds((it.pts || it.points).map((p) => ['L', ...p])) : null) : it.k === 'text' && it.t ? [it.x + Math.max(0, it.w - it.t.w) * (it.align === 'right' ? 1 : it.align === 'center' ? 0.5 : 0), it.y, it.x + it.w - Math.max(0, it.w - it.t.w) * (it.align === 'left' ? 1 : it.align === 'center' ? 0.5 : 0), it.y + it.h] : [it.x, it.y, it.x + it.w, it.y + it.h]);
const box = (S) => S.items.map(extent).filter(Boolean).reduce((a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])], [1e9, 1e9, -1e9, -1e9]);
const words = (l, k) => { if (!l) return; l.h *= k; l.w *= k; for (const p of l.paras) { p.size *= k; p.lh *= k; p.gap = (p.gap || 0) * k; if (p.runs) p.runs = p.runs.map((r) => ({ ...r, ...(r.size ? { size: r.size * k } : {}) })); if (p.cells) p.cells = p.cells.map((c) => ({ ...c, x: c.x * k, ...(c.size ? { size: c.size * k } : {}) })); } };

function scale(S, k, fx, fy) {
  const X = (v) => v * k + fx, Y = (v) => v * k + fy, P = (list) => list && list.map(([x, y]) => [X(x), Y(y)]), done = new Set();
  for (const it of S.items) {
    if (it.k === 'link') { it.pts = P(it.pts); it.points = P(it.points); for (const q of ['portsA', 'portsB']) if (it[q]) it[q] = it[q].map((p) => ({ ...p, x: X(p.x), y: Y(p.y) })); if (it.labelAt) it.labelAt = { ...it.labelAt, x: X(it.labelAt.x), y: Y(it.labelAt.y), at: it.labelAt.at * k }; it.lw *= Math.sqrt(k); continue; }
    if (it.lw) it.lw *= Math.sqrt(k); if (it.k === 'path') { it.d = str(move(parse(it.d), fx, fy, k)); continue; }
    it.x = X(it.x); it.y = Y(it.y); if (it.k === 'icon') { it.size *= k; continue; } it.w *= k; it.h *= k; for (const q of ['r', 'cut', 'tw', 'th', 'px', 'py']) if (it[q] != null) it[q] *= k; if (typeof it.round === 'number') it.round *= k; if (it.pad) it.pad = it.pad.map((v) => v * k); if (it.inn) it.inn = it.inn.map((v) => v * k);
    if (it.k === 'table') { it.cols = it.cols.map((v) => v * k); it.hs = it.hs.map((v) => v * k); for (const c of it.rows.flat()) words(c.l, k); } else if (it.t && !done.has(it.t)) { done.add(it.t); words(it.t, k); }
  }
  S.k = (S.k || 1) * k; if (S.links.some((l) => l.cmds)) finish(S);
}
/** Boxes, words and lines that reach over the edge of the paper: the whole drawing is made smaller until everything lies inside. */
function hold(S, A) {
  const it = S.items.filter((i) => i.z >= 2 && i.k !== 'icon' && !i.rot), b = it.map(extent).filter(Boolean).reduce((a, q) => [Math.min(a[0], q[0]), Math.min(a[1], q[1]), Math.max(a[2], q[2]), Math.max(a[3], q[3])], [1e9, 1e9, -1e9, -1e9]); if (!it.length || (b[0] >= -0.5 && b[1] >= -0.5 && b[2] <= S.w + 0.5 && b[3] <= S.h + 0.5)) return;
  const all = box(S), w = all[2] - all[0], h = all[3] - all[1], k = Math.min(1, A.w / w, A.h / h); scale(S, k, A.x + (A.w - w * k) / 2 - all[0] * k, A.y + (A.h - h * k) / 2 - all[1] * k);
}
/** Called for every page before its frame is drawn. spec.fill: false leaves the drawing as it is. */
function fill(S) {
  if (!S.items.length || S.spec.fill === false || S.spec.page === 'fit' || S.spec.crop) return; const A = S.area; hold(S, A); let b = box(S); const inside = b[0] >= A.x - S.u && b[1] >= A.y - S.u && b[2] <= A.x + A.w + S.u && b[3] <= A.y + A.h + S.u; if (!inside) return;
  const w = b[2] - b[0], h = b[3] - b[1], k = Math.min(1.35, A.w / w, A.h / h, 2.2 / (S.k || 1));
  if (k > 1.05) { const mid = (lo, len, at, size) => (Math.abs(at + size / 2 - lo - len / 2) < len * 0.04 ? lo + (len - size * k) / 2 : at - lo < len * 0.04 ? lo : lo + (len - size * k) / 2); scale(S, k, mid(A.x, A.w, b[0], w) - b[0] * k, mid(A.y, A.h, b[1], h) - b[1] * k); b = box(S); }
  S.used = [(b[2] - b[0]) / A.w, (b[3] - b[1]) / A.h];
}
module.exports = { fill, hold, scale, box };
