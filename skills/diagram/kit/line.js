// The drawn line: rounded corners, a hair of space before the box, bridges over crossing lines, slim heads.
const K = 0.5522847498;
const len = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
const to = (a, b, d) => { const L = len(a, b) || 1; return [a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L]; };
/** Length and half width of a head. */
const headSize = (lw) => { const l = Math.max(5, 2 * lw + 2.6); return [l, l * 0.38]; };

/** points -> [['M',x,y],['L',…],['C',…]] with corners of radius r. hops: [{ i: segment, d: distance from its start }],
 *  open: the line is interrupted there; otherwise it goes over the other in a small arc. */
function rounded(pts, r, hops = [], hr = 3.4, open = false) {
  const out = [['M', ...pts[0]]];
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1], L = len(a, b); if (L < 1e-6) continue;
    for (const h of hops.filter((q) => q.i === i).sort((p, q) => p.d - q.d)) { // a small bridge, always bulging up
      const p = to(a, b, h.d - hr), q = to(a, b, h.d + hr), m = to(a, b, h.d), s = -1, k = hr * K; if (open) { out.push(['L', ...p], ['M', ...q]); continue; }
      out.push(['L', ...p], ['C', p[0], p[1] + s * k, m[0] - (q[0] > p[0] ? k : -k), m[1] + s * hr, m[0], m[1] + s * hr], ['C', m[0] + (q[0] > p[0] ? k : -k), m[1] + s * hr, q[0], q[1] + s * k, q[0], q[1]]);
    }
    const c = pts[i + 2]; if (!c) { out.push(['L', ...b]); break; }
    const q = Math.min(r, L / 2, len(b, c) / 2); if (q < 0.3) { out.push(['L', ...b]); continue; }
    const p = to(b, a, q), n = to(b, c, q), k = 1 - K; out.push(['L', ...p], ['C', p[0] + (b[0] - p[0]) * K, p[1] + (b[1] - p[1]) * K, n[0] + (b[0] - n[0]) * K, n[1] + (b[1] - n[1]) * K, ...n]); void k;
  }
  return out;
}
/** Points without the piece the head and the gap take away. */
function trim(pts, atStart, atEnd) { const p = pts.map((q) => [...q]), n = p.length; if (atEnd) p[n - 1] = to(p[n - 1], p[n - 2], Math.min(atEnd, len(p[n - 1], p[n - 2]) * 0.9)); if (atStart) p[0] = to(p[0], p[1], Math.min(atStart, len(p[0], p[1]) * 0.9)); return p; }

const MARK = /^(one|many|zero-one|zero-many|one-many|inherit|aggregate|compose)$/;
const gapAt = (type, gap) => (!type || type === 'none' || MARK.test(type) ? 0 : type === 'dot' ? 0 : gap);
/** Crossings of right-angled links. The thinner line gives way, between equals the upright one, a dashed line needs no gap; with arcs always the level one. */
function bridges(links, arcs) {
  const hv = []; for (const l of links) for (let i = 0; l.pts && i + 1 < l.pts.length; i++) hv.push({ l, i, a: l.pts[i], b: l.pts[i + 1] });
  const H = hv.filter((s) => Math.abs(s.a[1] - s.b[1]) < 0.05), V = hv.filter((s) => Math.abs(s.a[0] - s.b[0]) < 0.05), out = new Map(); let n = 0;
  for (const h of H) for (const v of V) {
    if (h.l === v.l) continue; const x = v.a[0], y = h.a[1]; if (x <= Math.min(h.a[0], h.b[0]) + 0.5 || x >= Math.max(h.a[0], h.b[0]) - 0.5 || y <= Math.min(v.a[1], v.b[1]) + 0.5 || y >= Math.max(v.a[1], v.b[1]) - 0.5) continue;
    if (mate(h.l, v.l)) continue; n++; const s = arcs || (h.l.lw < v.l.lw - 0.01 ? !h.l.dash : v.l.dash) ? h : v; if (!arcs && s.l.dash) continue; if (!out.has(s.l)) out.set(s.l, []); const list = out.get(s.l), d = s === h ? Math.abs(x - h.a[0]) : Math.abs(y - v.a[1]); if (!list.some((q) => q.i === s.i && Math.abs(q.d - d) < 7)) list.push({ i: s.i, d });
  }
  return { hops: out, n };
}
const mate = (a, b) => a.bus != null && a.bus === b.bus;

/** Fills l.cmds (the drawn way, ready for every output) for all links of a page. */
function finish(S) {
  const R = S.T.bend ?? 9, gap = S.T.gap ?? 2, arcs = S.T.bridge === 'arc', k = Math.max(0.8, S.u / 12), { hops } = bridges(S.links.filter((l) => l.shape === 'ortho'), arcs);
  for (const l of S.links) if (l.pts) {
    const g0 = gapAt(l.tail, gap), g1 = gapAt(l.head, gap);
    if (l.shape === 'curve' && l.pts.length === 4) { const [a, b, c, d] = l.pts, e = to(d, c, g1), s = to(a, b, g0); l.cmds = [['M', ...s], ['C', ...b, ...c, ...e]]; continue; }
    const p = trim(l.pts, g0, g1), h = (hops.get(l) || []).map((q) => (q.i === 0 ? { ...q, d: q.d - g0 } : q)).filter((q) => { const L = len(p[q.i], p[q.i + 1]); return q.d > 4 && q.d < L - 4; });
    l.cmds = rounded(p, R * (S.u / 12) * Math.min(1, (S.k || 1) * 1.1), h, (arcs ? 3.4 : 3.2) * k, !arcs); l.broken = !arcs && h.length > 0; l.hopsAt = h.map((q) => { const a = l.pts[q.i], b = l.pts[q.i + 1], c = to(p[q.i], b, q.d); void a; return { ...q, at: c }; });
  }
}
/** What makes lines good or bad, in numbers. Lower is better. */
function measure(S) {
  const L = S.links.filter((l) => l.pts), box = S.items.filter((i) => i.k === 'box' && i.z >= 3 && !i.title && !i.ofLink), res = { links: L.length, crossings: bridges(L).n, bends: 0, winding: 0, overlap: 0, tight: 0, gap: 1e9, length: 0, detour: 0, border: 0, foreign: 0, squeezed: L.filter((l) => l.squeezed).length, struck: 0, hooks: 0 };
  const short = ((S.T?.bend ?? 9) * S.u / 12 * Math.min(1, (S.k || 1) * 1.1)) + 5; for (const l of L) if (l.shape === 'ortho' && l.pts.length > 2) for (const [a, b] of [[l.pts[0], l.pts[1]], [l.pts[l.pts.length - 1], l.pts[l.pts.length - 2]]]) if (len(a, b) < short - 0.5) res.hooks++;
  const rules = S.items.filter((i) => i.z === 1 && (i.k === 'box' || i.border)).flatMap((i) => (i.k === 'box' ? [[1, i.y, i.x, i.x + i.w], [1, i.y + i.h, i.x, i.x + i.w], [0, i.x, i.y, i.y + i.h], [0, i.x + i.w, i.y, i.y + i.h]] : []));
  const segs = []; for (const l of L) { const z = l.pts[l.pts.length - 1], w = l.w || 1; let q = 0; for (let i = 0; i + 1 < l.pts.length; i++) q += len(l.pts[i], l.pts[i + 1]); res.detour += (q - Math.abs(z[0] - l.pts[0][0]) - Math.abs(z[1] - l.pts[0][1])) * w * w + (w > 1 ? 30 * (l.pts.length - 2) : 0); res.bends += Math.max(0, l.pts.length - 2); if (l.shape === 'ortho') res.winding += Math.max(0, l.pts.length - 4); for (let i = 0; i + 1 < l.pts.length; i++) { const [a, b] = [l.pts[i], l.pts[i + 1]]; res.length += len(a, b); segs.push({ l, i, last: i === 0 || i + 2 === l.pts.length, a, b, v: Math.abs(a[0] - b[0]) < 0.05 ? 1 : Math.abs(a[1] - b[1]) < 0.05 ? 0 : -1 }); } }
  for (let i = 0; i < segs.length; i++) for (let j = i + 1; j < segs.length; j++) { const p = segs[i], q = segs[j]; if (p.v < 0 || p.v !== q.v || p.l === q.l || mate(p.l, q.l)) continue; const w = p.v, d = Math.abs(p.a[1 - w] - q.a[1 - w]), t = Math.min(Math.max(p.a[w], p.b[w]), Math.max(q.a[w], q.b[w])) - Math.max(Math.min(p.a[w], p.b[w]), Math.min(q.a[w], q.b[w])); if (t < 1) continue; if (d < 1) res.overlap += t; else if (d < S.u * 0.55) res.tight += t; }
  const zones = S.items.filter((i) => i.k === 'box' && i.z === 1 && !i.lane && i.w > S.u * 3 && i.h > S.u * 3), holds = (z, b) => b && b.x + b.w / 2 > z.x - 1 && b.x + b.w / 2 < z.x + z.w + 1 && b.y + b.h / 2 > z.y - 1 && b.y + b.h / 2 < z.y + z.h + 1;
  for (const s of segs) if (s.v >= 0) for (const z of zones) { if (holds(z, S.nodes.get(s.l.a)) || holds(z, S.nodes.get(s.l.b))) continue; const x0 = Math.max(Math.min(s.a[0], s.b[0]), z.x), x1 = Math.min(Math.max(s.a[0], s.b[0]), z.x + z.w), y0 = Math.max(Math.min(s.a[1], s.b[1]), z.y), y1 = Math.min(Math.max(s.a[1], s.b[1]), z.y + z.h); if (x1 >= x0 && y1 >= y0) res.foreign += x1 - x0 + y1 - y0; }
  for (const l of L) if (l.labelItem) { const r = l.labelItem; for (const s of segs) if (s.l !== l && Math.min(s.a[0], s.b[0]) < r.x + r.w && Math.max(s.a[0], s.b[0]) > r.x && Math.min(s.a[1], s.b[1]) < r.y + r.h && Math.max(s.a[1], s.b[1]) > r.y && s.v >= 0) res.struck++; }
  for (const s of segs) if (s.v >= 0) for (const [h, at, p, q] of rules) if (h !== s.v && Math.abs(s.a[h] - at) < S.u * 0.4) res.border += Math.max(0, Math.min(q, Math.max(s.a[1 - h], s.b[1 - h])) - Math.max(p, Math.min(s.a[1 - h], s.b[1 - h])));
  for (const s of segs) if (s.v >= 0) for (const b of box) { if (b.id === s.l.a || b.id === s.l.b) continue; const x0 = Math.min(s.a[0], s.b[0]), x1 = Math.max(s.a[0], s.b[0]), y0 = Math.min(s.a[1], s.b[1]), y1 = Math.max(s.a[1], s.b[1]), dx = Math.max(b.x - x1, x0 - b.x - b.w, 0), dy = Math.max(b.y - y1, y0 - b.y - b.h, 0); res.gap = Math.min(res.gap, Math.hypot(dx, dy)); }
  res.length = Math.round(res.length); res.detour = Math.round(res.detour); res.overlap = Math.round(res.overlap); res.border = Math.round(res.border); res.foreign = Math.round(res.foreign); res.tight = Math.round(res.tight); res.gap = Math.round(res.gap * 10) / 10;
  res.score = Math.round(res.crossings * 70 + res.bends * 22 + res.winding * 75 + res.overlap * 6 + res.tight * 1.5 + res.length * 0.35 + res.detour * 1.2 + res.border * 0.8 + res.foreign * 0.6 + res.squeezed * 130 + res.struck * 260 + res.hooks * 110 + (res.gap < S.u * 0.5 ? (S.u * 0.5 - res.gap) * 25 : 0)); return res;
}
module.exports = { rounded, trim, finish, measure, headSize, mate, len, to, MARK };
