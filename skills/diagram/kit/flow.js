// Boxes and arrows with lanes or groups, arranged by the kit: processes, flowcharts, architecture, states, classes, dependencies.
const { Scene } = require('./scene.js');
const { grid, grids } = require('./place.js');
const { measure } = require('./line.js');
const tx = require('./text.js');

/** o: { nodes: [{ id, size(f) -> [w, h], draw(S, x, y, w, h, f), lane, group, col, row }], edges: [{ a, b, …link options }],
 *       lanes: [{ id, label, … }], groups: [{ id, parent, label, … }], flow: 'right' | 'down',
 *       head(f) -> width of the lane names, lane(S, lane, x, y, w, h, f), group(S, group, x, y, w, h, f), pad(f): room inside a group [side, top],
 *       fmax, fmin, gap(f): smallest distance [along, across], same: every box of a column equally wide,
 *       shift(g, f): with tops, Map id -> how much lower than its row a box stands }
 *  Draws the best of several arrangements into S. */
function flowchart(S, o) {
  const down = o.flow === 'down', lanes = o.lanes || null, area = S.area, W = down ? area.h : area.w, H = down ? area.w : area.h, laneOf = new Map((lanes || []).map((l, i) => [l.id, i]));
  const at = (n) => (lanes ? laneOf.get(n.lane) : 0), groups = o.groups || [], depth = (g) => { let d = 0; for (let p = g; p; p = groups.find((q) => q.id === p.parent)) d++; return d; }, deep = Math.max(0, ...groups.map(depth));
  const dims = (f, mode) => { const u = S.u * f, m = new Map(); let w = 0, h = 0; for (const n of o.nodes) { const s = n.size(f, mode), t = down ? [s[1], s[0]] : s; m.set(n.id, t); w = Math.max(w, t[0]); h = Math.max(h, t[1]); } const g = o.gap ? o.gap(f) : [u * 2.1, u * 1.2]; return { f, mode, u, m, w, h, g0: g[0], r0: g[1], head: lanes ? (o.head ? o.head(f) : u * 6) : 0, lp: u * (o.lanePad ?? 0.95), gp: o.pad ? o.pad(f) : [u * 0.9, u * 2.1] }; };
  const cap = (d) => Math.max(1, Math.floor((W - d.head + d.g0) / (d.w + d.g0)));
  const rowsFit = (d) => (lanes ? Math.max(lanes.length, Math.floor((H - lanes.length * 2 * d.lp + lanes.length * d.r0) / (d.h + d.r0))) : Math.max(1, Math.floor((H + d.r0) / (d.h + d.r0 + deep * d.u * 0.8))));
  const big = o.edges.length > 45; // every try costs lines times lines: a large drawing gets fewer
  const pn = o.nodes.map((n) => ({ id: n.id, lane: at(n), group: n.group, col: n.col, row: n.row, one: n.one })), pe = o.edges.filter((e) => e.a !== e.b), keep = S.keep && S.keep.cells;
  let best = null; const starts = []; let good = 0; const sizes = o.sizes || [...(o.fmax ? [] : o.nodes.length <= 10 ? [1.9, 1.65, 1.42, 1.26] : o.nodes.length <= 20 ? [1.42, 1.26] : []), o.fmax || 1.12, 1, 0.88, 0.78, 0.69, 0.61, 0.54].filter((f) => f >= (o.fmin || 0.5));
  for (const f of sizes) {
    for (const mode of o.modes || [0]) {
    const d = dims(f, mode); if (f !== sizes[sizes.length - 1] && o.nodes.length * (d.w + d.g0) * (d.h + d.r0) > (W - d.head) * H * 0.92) continue; // can't fit at this size
    const tries = grids(pn, pe, { lanes: lanes && lanes.length, cols: cap(d), rows: rowsFit(d), sub: lanes ? (o.sub || 3) : o.sub || Math.max(3, Math.min(9, rowsFit(d) + 1)), groups, full: o.full, areas: o.areas, P: d.w + d.g0 * 1.4, Q: d.h + d.r0 * 1.3, flow: o.order !== false, keep: keep && Object.keys(keep).length ? keep : null }, big ? 3 : keep ? 2 : o.tries || (o.nodes.length > 30 ? 4 : 8)).slice(0, big ? 1 : o.best || (o.nodes.length > 30 ? 3 : o.nodes.length > 18 ? 5 : 9));
    for (const g of tries) { const r = fitted(g, f, false, mode); if (r) starts.push(r); if (r && (!best || r.score < best.score)) best = r; }
    }
    if (starts.length > (big ? 0 : 2) || (best && (!groups.length ? best.score < 1200 : true))) { if (++good > (o.nodes.length > 26 || groups.length ? 0 : 1)) break; } // one size smaller may have the better lines
  }
  if (!best) { const d = dims(sizes[sizes.length - 1]), g = grids(pn, pe, { lanes: lanes && lanes.length, cols: cap(d), rows: rowsFit(d), groups }, 1)[0]; best = fitted(g, sizes[sizes.length - 1], true); S.say(`이 종이에 다 넣으면 빽빽합니다. ${/^a[123]/.test(S.page.name) ? '여러 장으로 나누기를' : '더 큰 종이(a3-wide)나 나누기를'} 권합니다.`); }
  if (!groups.length && !keep && o.search !== false && o.edges.length < 90) for (const r of starts.sort((a, b) => a.score - b.score).slice(0, typeof o.search === 'number' ? 1 : 3)) { const q = improve(r); if (q.score < best.score) best = q; }
  // room that is left goes into larger type and boxes, as long as the lines stay as good
  if (o.grow !== false && !keep) for (const mode of o.modes || [best.mode]) for (const q of [1.5, 1.24, 1.1]) { const r = best.f * q < 2.1 ? fitted(best.g, best.f * q, false, mode) : null; if (r && r.f > best.f * 1.02 && r.m.score < best.m.score + 160) { best = r; break; } }
  for (let v = 1; v < (big ? 2 : 6); v++) { const r = build(best.g, dims(best.f, best.mode), best.geo, v); if (r.score < best.score) best = r; } // the same arrangement, lines laid in another order
  S.k = best.f; S.items = best.S.items; S.nodes = best.S.nodes; S.links = best.S.links; S._n = best.S._n; S.advice.push(...best.S.advice); S.places = { cells: Object.fromEntries(o.nodes.map((n) => [n.id, [best.g.c[n.id], best.g.r[n.id]]])) }; S.score = best.m; S.judged = best.score; return best;

  function tidy(c, r, L) { const cs = [...new Set(o.nodes.map((n) => c[n.id]))].sort((a, b) => a - b), g = { c: {}, r: {}, cols: cs.length, rows: [], cost: 0 }; for (let l = 0; l < L; l++) { const m = o.nodes.filter((n) => at(n) === l), rs = [...new Set(m.map((n) => r[n.id]))].sort((a, b) => a - b); g.rows.push(Math.max(1, rs.length)); m.forEach((n) => { g.r[n.id] = rs.indexOf(r[n.id]); }); } o.nodes.forEach((n) => { g.c[n.id] = cs.indexOf(c[n.id]); }); return g; }
  /** Real lines judge the arrangement: the ends of the most winding ways try the cells around them, until nothing gets better. */
  function improve(start) {
    let top = start, left = big ? 16 : typeof o.search === 'number' ? o.search : 130; const seen = new Set(), key = (g) => o.nodes.map((n) => `${g.c[n.id]},${g.r[n.id]}`).join(' '), lim = o.sub || (lanes ? 3 : 99), pinned = new Set(o.nodes.filter((n) => n.col != null || n.row != null).map((n) => n.id)); seen.add(key(top.g));
    const pain = (l) => { const z = l.pts[l.pts.length - 1], q = l.pts.reduce((s, p, i) => (i ? s + Math.abs(p[0] - l.pts[i - 1][0]) + Math.abs(p[1] - l.pts[i - 1][1]) : 0), 0) - Math.abs(z[0] - l.pts[0][0]) - Math.abs(z[1] - l.pts[0][1]); return Math.max(0, l.pts.length - 3) * 60 + q + (l.squeezed ? 60 : 0) + (l.broken ? 40 : 0); };
    for (let round = 0; round < 40 && left > 0; round++) {
      const bad = top.S.links.filter((l) => l.pts && l.a !== l.b).map((l) => [pain(l), l]).filter(([p]) => p > 50).sort((a, b) => b[0] - a[0]).slice(0, 7), ends = [...new Set(bad.flatMap(([, l]) => [l.a, l.b]))].filter((i) => !pinned.has(i)); let next = null; if (!bad.length) break; const d = dims(top.f, top.mode), rough = (g) => grid(pn.map((n) => ({ ...n, col: g.c[n.id], row: g.r[n.id] })), pe, { lanes: lanes && lanes.length, cols: cap(d), rows: rowsFit(d), sub: lanes ? o.sub || 3 : Math.max(3, ...g.rows) + 1, P: d.w + d.g0 * 1.4, Q: d.h + d.r0 * 1.3, flow: o.order !== false, steps: 0 }).cost, cands = [];
      const tries = []; for (const { id } of o.nodes) if (!pinned.has(id)) for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [0.5, 0], [-0.5, 0], [2, 0], [-2, 0], [1, 1], [1, -1], [-1, 1], [-1, -1], [0, 2], [0, -2], [0, 0.5], [0, -0.5], [3, 0], [-3, 0]]) tries.push([id, dc, dr]);
      for (const [id, dc, dr] of tries) {
        const n = o.nodes.find((q) => q.id === id), c = { ...top.g.c }, r = { ...top.g.r }, tc = c[id] + dc, tr = r[id] + dr; if (tc < -0.6 || tr < -0.6) continue;
        const other = o.nodes.find((q) => q.id !== id && at(q) === at(n) && c[q.id] === tc && r[q.id] === tr); if (other) { if (pinned.has(other.id)) continue; c[other.id] = c[id]; r[other.id] = r[id]; } c[id] = tc; r[id] = tr;
        const g = tidy(c, r, top.g.rows.length), k = key(g); if (!seen.has(k) && g.rows.every((q) => q <= lim)) cands.push({ g, k, bad: ends.includes(id) });
      }
      // the rough estimate says which ones are worth real lines
      for (const q of cands) q.est = rough(q.g) - (q.bad ? 60 : 0); cands.sort((a, b) => a.est - b.est);
      for (const { g, k } of cands.slice(0, 20)) { if (left <= 0) break; if (seen.has(k)) continue; seen.add(k); left--; const res = fitted(g, top.f, false, top.mode); if (res && res.score < top.score - 8 && (!next || res.score < next.score)) { next = res; if (res.score < top.score - 40) break; } }
      if (!next) break; top = next;
    }
    return top;
  }
  /** The arrangement in points: twice, because the first round of lines says how wide the channels must be. */
  function fitted(g, f0, force, mode) {
    let f = f0, need = null, res = null;
    for (let k = 0; k < (big ? 2 : 4); k++) {
      const geo = place(g, dims(f, mode), need); if (!geo && !force) { f *= 0.96; if (f < f0 * 0.82) return res; k--; continue; } if (!geo) return build(g, dims(f, mode), place(g, dims(f, mode), need, true));
      const r = build(g, dims(f, mode), geo), n = demand(r.S, geo, dims(f, mode)); if (!res || r.score < res.score) res = r;
      if (!n.more) break; need = n;
    }
    return res;
  }
  function place(g, d, need, force) {
    const nc = g.cols, cw = Array(nc).fill(0), nr = g.rows.reduce((a, b) => a + b, 0), start = []; g.rows.reduce((a, b, i) => { start[i] = a; return a + b; }, 0);
    const row = (n) => start[at(n)] + g.r[n.id], rh = Array(nr).fill(0); const low = o.shift ? o.shift(g, d.f) : null; for (const n of o.nodes) { const w = d.m.get(n.id)[0], h = d.m.get(n.id)[1] + ((low && low.get(n.id)) || 0); cw[g.c[n.id]] = Math.max(cw[g.c[n.id]], w); rh[row(n)] = Math.max(rh[row(n)], h); }
    if (lanes) { const min = Math.max(...rh) || d.h; for (let i = 0; i < nr; i++) if (!rh[i]) rh[i] = min * 0.8; }
    if (o.even !== false) { const m = Math.max(...cw); if (cw.every((w) => w > m * 0.72)) cw.fill(m); const q = Math.max(...rh); if (!o.loose && rh.every((h) => h > q * 0.72)) rh.fill(q); }
    // borders of groups between columns and rows need room of their own
    const box = groups.map((q) => { const m = o.nodes.filter((n) => { for (let p = n.group; p != null; p = (groups.find((z) => z.id === p) || {}).parent) if (p === q.id) return true; return false; }); return m.length ? { q, c0: Math.min(...m.map((n) => g.c[n.id])), c1: Math.max(...m.map((n) => g.c[n.id])), r0: Math.min(...m.map((n) => row(n))), r1: Math.max(...m.map((n) => row(n))), d: 0 } : null; }).filter(Boolean);
    for (const b of box) b.inner = 1 + Math.max(0, ...box.filter((c) => { for (let p = c.q.parent; p != null; p = (groups.find((z) => z.id === p) || {}).parent) if (p === b.q.id) return true; return false; }).map((c) => { let k = 0; for (let p = c.q; p && p.id !== b.q.id; p = groups.find((z) => z.id === p.parent)) k++; return k; }));
    const [ps, pt] = down ? [d.gp[1], d.gp[0]] : d.gp, pre = (i) => Math.max(0, ...box.filter((b) => b.c0 === i).map((b) => b.inner)), post = (i) => Math.max(0, ...box.filter((b) => b.c1 === i).map((b) => b.inner)), top = (i) => Math.max(0, ...box.filter((b) => b.r0 === i).map((b) => b.inner)), bot = (i) => Math.max(0, ...box.filter((b) => b.r1 === i).map((b) => b.inner)), pe2 = down ? d.gp[0] : ps, ph = down ? d.gp[0] : d.gp[0];
    // room for borders of groups; the rest of each gap is shared out evenly, but never less than its lines and labels need
    const padC = [], padR = [], lane0 = new Set(start); for (let i = 0; i <= nc; i++) padC.push((i < nc ? pre(i) * ps : 0) + (i ? post(i - 1) * pe2 : 0)); for (let i = 0; i <= nr; i++) padR.push(lanes ? 0 : (i < nr ? top(i) * pt : 0) + (i ? bot(i - 1) * ph : 0));
    const level = (min, room, most) => { let lo = Math.min(...min, 0), hi = most; const sum = (l) => min.reduce((q, m) => q + Math.max(m, l), 0); if (sum(hi) <= room) return min.map((m) => Math.max(m, hi)); for (let k = 0; k < 30; k++) { const m = (lo + hi) / 2; if (sum(m) <= room) lo = m; else hi = m; } return min.map((m) => Math.max(m, lo)); };
    const side = lanes ? d.head + d.u * 2.1 : 0, wantC = [], wantR = []; for (let i = 1; i < nc; i++) wantC.push(Math.max(d.g0, need ? (need.c[i] || 0) - padC[i] : 0)); for (let i = 1; i < nr; i++) wantR.push(Math.max(lanes && lane0.has(i) ? 2 * d.lp : d.r0, need ? (need.r[i] || 0) - padR[i] : 0));
    // a pill on the straight way between neighbours
    for (const e of o.edges) if (e.label) { const t = String(e.label).split('\n'), sz = Math.min(Math.max(d.u * 0.86, S.u * 0.8), d.u * 0.95), pw = Math.max(...t.map((q) => tx.width(q, sz, true))) + sz * 1.3, ph2 = sz * 1.65 * t.length, A = o.nodes.find((n) => n.id === e.a), B = o.nodes.find((n) => n.id === e.b), ca = g.c[e.a], cb = g.c[e.b], ra = row(A), rb = row(B), long = down ? ph2 : pw, high = down ? pw : ph2; if (ra === rb && Math.abs(ca - cb) === 1) wantC[Math.max(ca, cb) - 1] = Math.max(wantC[Math.max(ca, cb) - 1], long + d.u * 2.3 - (d.w - d.m.get(e.a)[0] + d.w - d.m.get(e.b)[0]) / 2); if (ca === cb && Math.abs(ra - rb) === 1) wantR[Math.max(ra, rb) - 1] = Math.max(wantR[Math.max(ra, rb) - 1], high + d.u * 2 - (rh[ra] - d.m.get(e.a)[1] + rh[rb] - d.m.get(e.b)[1]) / 2); }
    const add = (l) => l.reduce((q, v) => q + v, 0), baseC = add(cw) + add(padC) + side, baseR = add(rh) + add(padR) + (lanes ? 2 * d.lp + (o.edges.some((e) => e.dash) ? d.u * 1.1 : 0) : 0); // a way back may run below the last row, inside its lane
     if (!force && (baseC + add(wantC) > W + 0.5 || baseR + add(wantR) > H + 0.5)) return null;
    const gc = level(wantC, W - baseC, d.g0 * (lanes ? 4.2 : 2.7)), gr = level(wantR, H - baseR, lanes ? 1e9 : d.r0 * 2.9), freeC = W - baseC - add(gc), freeR = H - baseR - add(gr);
    const x = [], y = [], laneY = []; let p = lanes ? d.head + d.u * 0.8 + Math.min(freeC, d.u * 2) / 2 : padC[0] + freeC / 2; for (let i = 0; i < nc; i++) { if (i) p += gc[i - 1] + padC[i]; x.push(p); p += cw[i]; }
    let q = lanes ? d.lp : padR[0] + (o.top ? 0 : freeR / 2); for (let i = 0; i < nr; i++) { if (i) q += gr[i - 1] + padR[i]; y.push(q); q += rh[i]; }
    if (lanes) for (let l = 0; l < g.rows.length; l++) { const i = start[l], e = i + g.rows[l] - 1; laneY.push([i ? (y[i] + y[i - 1] + rh[i - 1]) / 2 : 0, e < nr - 1 ? (y[e + 1] + y[e] + rh[e]) / 2 : H - Math.max(0, freeR)]); }
    return { low, x, y, cw, rh, row, laneY, box, ps, pt, pe2, ph };
  }
  /** Reading order: ways forward go forward, and the main way stays in its row. */
  function order(g) {
    if (o.order === false) return 0; let z = 0; const byId = new Map(o.nodes.map((n) => [n.id, n]));
    for (const e of o.edges) { const back = g.c[e.a] - g.c[e.b]; if (back > 0 && !e.dash) z += (e.w > 1 ? 700 : 160) + 60 * back; if (lanes && at(byId.get(e.a)) === at(byId.get(e.b)) && g.r[e.a] !== g.r[e.b]) z += e.w > 1 ? 170 : 25; }
    return z;
  }
  function build(g, d, geo, variant) {
    const P = new Scene(S.spec, S.T); P.k = d.f; P.facts = S.facts; P.legends = S.legends; const X = (a, b, w, h) => (down ? [area.x + b, area.y + a, h, w] : [area.x + a, area.y + b, w, h]);
    if (lanes) lanes.forEach((l, i) => o.lane(P, l, ...X(0, geo.laneY[i][0], W, geo.laneY[i][1] - geo.laneY[i][0]), d.f, d.head, i));
    const lay = [...geo.box].sort((a, b) => b.inner - a.inner), kin = (a, b) => { for (let p = b.q.parent; p != null; p = (groups.find((z) => z.id === p) || {}).parent) if (p === a.q.id) return true; return false; };
    for (const b of lay) Object.assign(b, { x0: geo.x[b.c0] - b.inner * geo.ps, x1: geo.x[b.c1] + geo.cw[b.c1] + b.inner * geo.pe2, y0: geo.y[b.r0] - b.inner * geo.pt, y1: geo.y[b.r1] + geo.rh[b.r1] + b.inner * geo.ph });
    // zones beside each other get one upper and one lower edge, where nothing is in the way
    for (const b of lay) { const up = lay.find((c) => c.q.id === b.q.parent), mates = lay.filter((c) => c.q.parent === b.q.parent), t = up ? up.y0 + (b.inner === up.inner ? 0 : geo.pt) : Math.min(...mates.map((c) => c.y0)), e = up ? up.y1 - geo.ph : Math.max(...mates.map((c) => c.y1)); for (const [y0, y1] of [[t, e], [b.y0, e], [t, b.y1]]) { if (y0 > b.y0 + 0.1 || y1 < b.y1 - 0.1 || (!o.groupsLevel && b.y1 - b.y0 < (y1 - y0) * 0.7)) continue; const m = d.u * 0.8, clash = lay.some((c) => c !== b && !kin(c, b) && !kin(b, c) && c.x0 < b.x1 && b.x0 < c.x1 && c.y0 < y1 + m && y0 - m < c.y1) || o.nodes.some((n) => { let inn = false; for (let p = n.group; p != null; p = (groups.find((z) => z.id === p) || {}).parent) if (p === b.q.id) inn = true; if (inn) return false; const c = g.c[n.id], r = geo.row(n); return geo.x[c] < b.x1 && geo.x[c] + geo.cw[c] > b.x0 && geo.y[r] < y1 && geo.y[r] + geo.rh[r] > y0; }); if (!clash) { b.y0 = y0; b.y1 = y1; break; } } }
    for (const b of lay) o.group(P, b.q, ...X(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0), d.f, b.inner);
    for (const n of o.nodes) { const [w, h] = d.m.get(n.id), c = g.c[n.id], r = geo.row(n), x = geo.x[c] + (geo.cw[c] - w) / 2, y = geo.y[r] + (o.tops ? (geo.low && geo.low.get(n.id)) || 0 : (geo.rh[r] - h) / 2); n.draw(P, ...X(x, y, w, h), d.f); }
    for (const e of o.edges) P.link(e.a, e.b, { ...e, lw: e.lw * Math.sqrt(Math.min(1, d.f)), ...(e.ports ? { portsA: e.ports(P) } : {}), ...(e.portsTo ? { portsB: e.portsTo(P) } : {}) }); P.route({ flow: o.order === false ? null : down ? 'down' : 'right', scale: d.f, passes: 3, variant, ...(o.inside ? { area: o.inside } : lanes ? { area: [area.x + 2, area.y + 2, area.w - 4, area.h - 4] } : {}), clear: o.clear ? o.clear * d.u : undefined, evenPorts: o.evenPorts, ...(o.sep ? { sep: o.sep * d.u } : {}) });
    // zones must not lie on each other
    const m = measure(P), lost = P.links.filter((l) => l.lost).length, clash = lay.reduce((q, b, i) => q + lay.slice(i + 1).filter((c) => !kin(b, c) && !kin(c, b) && b.x0 < c.x1 - 1 && c.x0 < b.x1 - 1 && b.y0 < c.y1 - 1 && c.y0 < b.y1 - 1).length, 0); return { S: P, g, f: d.f, mode: d.mode, m, score: (o.full ? Math.max(0, g.cols * g.rows.reduce((a, b) => a + b, 0) - o.nodes.length) * o.full : 0) + m.score + (groups.length ? 0 : m.crossings * 80) + order(g) + clash * 1500 + lost * 900 + P.advice.length * 260 - d.f * 1200 + Math.max(0, 0.9 - d.f) * 16000, geo };
  }
  /** Tracks counted per channel -> width every gap needs. */
  function demand(P, geo, d) {
    const c = [], r = []; let more = false; const clear = o.clear ? o.clear * d.u : Math.max(9, d.u), sep = o.sep ? o.sep * d.u : Math.max(6, d.u * 0.66), ax = down ? 1 : 0, off = down ? [area.y, area.x] : [area.x, area.y], cnt = (list) => { const s = [...new Set(list.map((v) => Math.round(v)))].sort((a, b) => a - b); return s.filter((v, i) => !i || v - s[i - 1] > 1).length; }, hC = geo.x.map(() => []), hR = geo.y.map(() => []), labC = geo.x.map(() => 0), labR = geo.y.map(() => 0);
    for (const l of P.links) if (l.pts) { for (let i = 0; i + 1 < l.pts.length; i++) { const a = l.pts[i], b = l.pts[i + 1]; if (l.bus != null && P.links.some((m) => m !== l && m.bus === l.bus && m.n < l.n)) continue; if (Math.abs(a[ax] - b[ax]) < 0.05) { const v = a[ax] - off[0], k = geo.x.findIndex((x, j) => j && v < x && v > geo.x[j - 1] + geo.cw[j - 1]); if (k > 0) hC[k].push(v); } else { const v = a[1 - ax] - off[1], k = geo.y.findIndex((y, j) => j && v < y && v > geo.y[j - 1] + geo.rh[j - 1]); if (k > 0) hR[k].push(v); } }
      // a pill on a straight piece between two columns or rows
      if (l.label && l.pts.length === 2 && l.labelItem && Math.abs(l.pts[0][ax] - l.pts[1][ax]) < 0.05) { const v = (l.pts[0][1 - ax] + l.pts[1][1 - ax]) / 2 - off[1], k = geo.y.findIndex((y, j) => j && v < y && v > geo.y[j - 1] + geo.rh[j - 1]); if (k > 0) labR[k] = Math.max(labR[k], (down ? l.labelItem.w : l.labelItem.h) + d.u * 1.8); }
      if (l.label && l.pts.length === 2 && l.labelItem) { const v = (l.pts[0][ax] + l.pts[1][ax]) / 2 - off[0], k = geo.x.findIndex((x, j) => j && v < x && v > geo.x[j - 1] + geo.cw[j - 1]); if (k > 0 && Math.abs(l.pts[0][1 - ax] - l.pts[1][1 - ax]) < 0.05) labC[k] = Math.max(labC[k], (down ? l.labelItem.h : l.labelItem.w) + d.u * 2.4); } }
    geo.x.forEach((x, k) => { if (!k) return; const n = cnt(hC[k]), want = Math.max(labC[k] ? labC[k] + n * clear : 0, n ? 2.3 * clear + (n - 1) * sep * 1.25 : 0), have = geo.x[k] - geo.x[k - 1] - geo.cw[k - 1]; c[k] = want; if (want > have + 0.5) more = true; });
    geo.y.forEach((y, k) => { if (!k) return; const n = cnt(hR[k]), edge = lanes && geo.laneY.some((q) => Math.abs(q[0] - (y + geo.y[k - 1] + geo.rh[k - 1]) / 2) < 1), want = Math.max(labR[k], n ? (edge ? 2 * clear + 2 * sep : 2 * clear) + (n - 1) * sep : 0), have = geo.y[k] - geo.y[k - 1] - geo.rh[k - 1]; r[k] = want; if (want > have + 0.5) more = true; }); return { c, r, more };
  }
}
module.exports = { flowchart };
