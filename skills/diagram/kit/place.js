// Arranging: puts boxes on a grid of columns and rows so that the lines get short, straight and free of crossings.
// Lanes hold their boxes in a band of rows, groups keep theirs in one rectangle. Simulated annealing, same result every time.
const rnd = (seed) => { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

/** nodes [{ id, lane, group, col, row, big }], edges [{ a, b, w, back, label }], o { lanes: n, sub: rows per lane, cols: columns that fit, rows: rows that fit,
 *  P, Q: column and row pitch, groups: [{ id, parent }], flow: true (left to right), keep: { id: [c, r] }, seed, steps }
 *  -> { c, r (row in its lane), cost } */
function grid(nodes, edges, o = {}) {
  const N = nodes.length, L = Math.max(1, o.lanes || 1), K = o.sub || (o.lanes ? 3 : Math.max(4, o.rows || 0)), P = o.P || 80, Q = o.Q || 56, R = L * K, C = Math.max(o.maxCols || 0, N + 4, 8);
  const at = new Map(nodes.map((n, i) => [n.id, i])), E = edges.map((e) => ({ a: at.get(e.a), b: at.get(e.b), w: e.w || 1, back: e.back, label: e.label ? 1 : 0 })).filter((e) => e.a !== e.b), M = E.length, rand = rnd(o.seed || 7), flow = o.flow !== false;
  const lane = nodes.map((n) => (o.lanes ? n.lane || 0 : 0)), out = nodes.map(() => []); E.forEach((e, i) => { out[e.a].push(i); });
  const outs = nodes.map((_, i) => E.filter((e) => e.a === i).length);
  // groups: every group with all its members, inner groups included
  const groups = (o.groups || []).map((g) => ({ ...g, m: nodes.map((n, i) => { let p = n.group; while (p != null) { if (p === g.id) return i; p = (o.groups.find((q) => q.id === p) || {}).parent; } return -1; }).filter((i) => i >= 0) })).filter((g) => g.m.length);
  const within = groups.map((g) => { const s = new Set(g.m); return nodes.map((_, i) => s.has(i)); }), kin = groups.map((g, i) => groups.map((h, j) => { if (i === j) return true; for (let p = g.parent; p != null; p = (groups.find((q) => q.id === p) || {}).parent) if (p === h.id) return true; for (let p = h.parent; p != null; p = (groups.find((q) => q.id === p) || {}).parent) if (p === g.id) return true; return false; }));
  const tops = groups.filter((g) => g.parent == null), lone = nodes.filter((n) => n.group == null).length;
  // first columns: longest way from a start, crossing a lane needs no new column
  const c = new Int32Array(N), r = new Int32Array(N), state = new Int8Array(N), back = new Uint8Array(M);
  const dfs = (v) => { state[v] = 1; for (const e of out[v]) { const t = E[e].b; if (E[e].back || state[t] === 1) back[e] = 1; else if (!state[t]) dfs(t); } state[v] = 2; };
  nodes.forEach((_, i) => { if (!E.some((e) => e.b === i)) dfs(i); }); nodes.forEach((_, i) => { if (!state[i]) dfs(i); });
  for (let k = 0; k < N; k++) for (let i = 0; i < M; i++) if (!back[i]) { const e = E[i], need = c[e.a] + (o.lanes && lane[e.a] !== lane[e.b] ? 0 : 1); if (c[e.b] < need && need < C) c[e.b] = need; }
  const occ = new Int32Array(R * C).fill(-1), cell = (i) => (lane[i] * K + r[i]) * C + c[i];
  nodes.forEach((n, i) => { const k = o.keep && o.keep[n.id]; if (k) { c[i] = Math.min(C - 1, k[0]); r[i] = Math.min(K - 1, k[1]); } if (n.col != null) c[i] = n.col; if (n.row != null) r[i] = Math.min(K - 1, n.row); });
  const order = [...nodes.keys()].sort((a, b) => ((o.keep?.[nodes[b].id] ? 1 : 0) - (o.keep?.[nodes[a].id] ? 1 : 0)) || c[a] - c[b]);
  if (!o.lanes && !o.keep) { const cnt = {}; for (const i of order) { const k = cnt[c[i]] = (cnt[c[i]] ?? -1) + 1; if (nodes[i].row == null) r[i] = k % K; } }
  for (const i of order) { let t = 0; while (occ[cell(i)] >= 0) { t++; if (t < K && nodes[i].row == null) r[i] = (r[i] + 1) % K; else { t = 0; c[i]++; if (c[i] >= C) { c[i] = 0; } } } occ[cell(i)] = i; }

  const colOf = new Float64Array(C), rowY = new Float64Array(R), usedC = new Uint8Array(C), usedR = new Uint8Array(R);
  const bx = new Float64Array(M * 4), EA = Int32Array.from(E, (e) => e.a), EB = Int32Array.from(E, (e) => e.b); const S = new Float64Array(M * 3 * 4), nS = new Int32Array(M), exits = new Uint8Array(M), enters = new Uint8Array(M), one = nodes.map((n) => !!n.one), touches = nodes.map((_, i) => E.map((e, k) => k).filter((k) => E[k].a === i || E[k].b === i)); // up to three segments an edge: x0,y0,x1,y1 (sorted)
  const rowBlock = (y, a, b) => { let n = 0; for (let x = Math.min(a, b) + 1; x < Math.max(a, b); x++) if (occ[y * C + x] >= 0) n++; return n; }, colBlock = (x, a, b) => { let n = 0; for (let y = Math.min(a, b) + 1; y < Math.max(a, b); y++) if (occ[y * C + x] >= 0) n++; return n; };
  const seg = (i, k, x0, y0, x1, y1) => { const p = (i * 3 + k) * 4; S[p] = Math.min(x0, x1); S[p + 1] = Math.min(y0, y1); S[p + 2] = Math.max(x0, x1); S[p + 3] = Math.max(y0, y1); };
  const BL = 170, B1 = 26, RIGHT = 1, DOWN = 2, LEFT = 4, UP = 8;
  // tables of one subject stay near each other where it costs nothing
  const seqList = o.areas && o.areas.seq ? [...new Set(Object.values(o.areas.of))].map((a) => nodes.map((n, i) => (o.areas.of[n.id] === a ? i : -1)).filter((i) => i >= 0)).filter((m) => m.length) : [];
  /** Subjects are read from left to right in the order of the source: how far they are from it. */
  const turned = (c) => { let z = 0, last = -1e9; for (const m of seqList) { const at = m.reduce((a, i) => a + c[i], 0) / m.length; z += Math.max(0, last + 0.4 - at); last = Math.max(last, at); } return z; };
  const kinList = o.areas ? [...new Set(Object.values(o.areas.of))].map((a) => nodes.map((n, i) => (o.areas.of[n.id] === a ? i : -1)).filter((i) => i >= 0)).filter((m) => m.length > 1) : [];
  function cost() {
    usedC.fill(0); usedR.fill(0); for (let i = 0; i < N; i++) { usedC[c[i]] = 1; usedR[lane[i] * K + r[i]] = 1; }
    let x = 0, nc = 0; for (let i = 0; i < C; i++) { colOf[i] = x; if (usedC[i]) { x += P; nc++; } } let y = 0, nr = 0; for (let i = 0; i < R; i++) { const first = i % K === 0; let any = 0; if (first && o.lanes) for (let k = 0; k < K; k++) any |= usedR[i + k]; const on = usedR[i] || (first && o.lanes && !any); rowY[i] = y; if (on) { y += Q; nr++; } if (o.lanes && i % K === K - 1) y += Q * 0.35; }
    let z = seqList.length > 1 ? o.areas.seq * turned(c) : 0;
    if (o.areas) for (const m of kinList) { let c0 = 1e9, c1 = -1, r0 = 1e9, r1 = -1; for (const i of m) { c0 = Math.min(c0, c[i]); c1 = Math.max(c1, c[i]); r0 = Math.min(r0, r[i]); r1 = Math.max(r1, r[i]); } z += o.areas.k * (c1 - c0 + r1 - r0) + o.areas.k * 0.6 * Math.max(0, (c1 - c0 + 1) * (r1 - r0 + 1) - m.length); }
    z += (o.full ? Math.max(0, nc * nr - N) * o.full : 0) + nc * (flow ? 14 : 5) + nr * (o.lanes ? 40 : 8) + Math.max(0, nc - (o.cols || 99)) * 320 + Math.max(0, nr - (o.rows || 99)) * 320;
    for (let i = 0; i < M; i++) {
      const e = E[i], a = e.a, b = e.b, ca = c[a], cb = c[b], ra = lane[a] * K + r[a], rb = lane[b] * K + r[b], xa = colOf[ca], xb = colOf[cb], ya = rowY[ra], yb = rowY[rb], dist = Math.abs(xa - xb) + Math.abs(ya - yb), rev = back[i] || !flow ? false : cb < ca;
      let k; const w = e.w;
      if (ra === rb) { k = dist + BL * rowBlock(ra, ca, cb) + (Math.abs(ca - cb) === 1 && e.label ? 5 : 0); seg(i, 0, xa, ya, xb, yb); nS[i] = 1; exits[i] = cb > ca ? RIGHT : LEFT; enters[i] = cb > ca ? LEFT : RIGHT; } else if (ca === cb) { k = dist + 3 + (!o.lanes && flow && yb < ya ? 24 : 0) + BL * colBlock(ca, ra, rb); seg(i, 0, xa, ya, xb, yb); nS[i] = 1; exits[i] = yb > ya ? DOWN : UP; enters[i] = yb > ya ? UP : DOWN; } else {
        // corner at (cb, ra), corner at (ca, rb), step before b, step after a
        const s = Math.sign(cb - ca), h1 = rowBlock(ra, ca, cb), h2 = rowBlock(rb, ca, cb), q1 = B1 + BL * (h1 + (occ[ra * C + cb] >= 0 ? 1 : 0) + colBlock(cb, ra, rb)), q2 = B1 + BL * (h2 + (occ[rb * C + ca] >= 0 ? 1 : 0) + colBlock(ca, ra, rb)), q3 = 2 * B1 + 4 + BL * h1, q4 = 2 * B1 + 4 + BL * h2, m = Math.min(q1, q2, q3, q4);
        k = dist + m; if (m === q1) { seg(i, 0, xa, ya, xb, ya); seg(i, 1, xb, ya, xb, yb); nS[i] = 2; exits[i] = s > 0 ? RIGHT : LEFT; enters[i] = yb > ya ? UP : DOWN; } else if (m === q2) { seg(i, 0, xa, ya, xa, yb); seg(i, 1, xa, yb, xb, yb); nS[i] = 2; exits[i] = yb > ya ? DOWN : UP; enters[i] = s > 0 ? LEFT : RIGHT; } else { const g = m === q3 ? xb - s * P / 2 : xa + s * P / 2; seg(i, 0, xa, ya, g, ya); seg(i, 1, g, ya, g, yb); seg(i, 2, g, yb, xb, yb); nS[i] = 3; exits[i] = s > 0 ? RIGHT : LEFT; enters[i] = s > 0 ? LEFT : RIGHT; }
      }
      if (rev) k += 170 + (xa - xb) * 1.2; else if (back[i] && cb > ca && flow) k += 60;
      z += k * w;
    }
    for (let i = 0; i < M; i++) { const p = i * 12, n = p + nS[i] * 4, q = i * 4; let x0 = S[p], y0 = S[p + 1], x1 = S[p + 2], y1 = S[p + 3]; for (let k = p + 4; k < n; k += 4) { if (S[k] < x0) x0 = S[k]; if (S[k + 1] < y0) y0 = S[k + 1]; if (S[k + 2] > x1) x1 = S[k + 2]; if (S[k + 3] > y1) y1 = S[k + 3]; } bx[q] = x0; bx[q + 1] = y0; bx[q + 2] = x1; bx[q + 3] = y1; }
    for (let i = 0; i < M; i++) { const x0 = bx[i * 4], y0 = bx[i * 4 + 1], x1 = bx[i * 4 + 2], y1 = bx[i * 4 + 3], ai = EA[i], bi = EB[i], pe = i * 12 + nS[i] * 4;
      for (let j = i + 1; j < M; j++) {
        const u = j * 4; if (bx[u] > x1 || bx[u + 2] < x0 || bx[u + 1] > y1 || bx[u + 3] < y0) continue;
        const sib = ai === EA[j] || bi === EB[j], touch = sib || ai === EB[j] || bi === EA[j], qe = j * 12 + nS[j] * 4;
        for (let p = i * 12; p < pe; p += 4) { const hp = S[p + 1] === S[p + 3]; for (let q = j * 12; q < qe; q += 4) {
          const hq = S[q + 1] === S[q + 3];
          if (hp !== hq) { const h = hp ? p : q, v = hp ? q : p; if (S[v] > S[h] + 1 && S[v] < S[h + 2] - 1 && S[h + 1] > S[v + 1] + 1 && S[h + 1] < S[v + 3] - 1) z += 75; } else if (!sib) { const l = hp ? (S[p + 1] === S[q + 1] ? Math.min(S[p + 2], S[q + 2]) - Math.max(S[p], S[q]) : 0) : S[p] === S[q] ? Math.min(S[p + 3], S[q + 3]) - Math.max(S[p + 1], S[q + 1]) : 0; if (l > 2) z += touch ? 45 : 60; }
        } }
      } }
    // lines of one box go to different sides; a decision has only one place on each side
    for (let v = 0; v < N; v++) { let outS = 0, inS = 0; for (const i of touches[v]) if (E[i].b === v) inS |= enters[i]; for (const i of touches[v]) if (E[i].a === v) { const d = exits[i]; if (outS & d) z += one[v] ? 150 : 14; if (inS & d) z += one[v] ? 170 : 16; outS |= d; } }
    for (let g = 0; g < groups.length; g++) {
      let c0 = 1e9, c1 = -1, r0 = 1e9, r1 = -1; const G = groups[g]; for (const i of G.m) { c0 = Math.min(c0, c[i]); c1 = Math.max(c1, c[i]); r0 = Math.min(r0, r[i]); r1 = Math.max(r1, r[i]); } G.b = [c0, c1, r0, r1];
      for (let i = 0; i < N; i++) if (!within[g][i] && c[i] >= c0 && c[i] <= c1 && r[i] >= r0 && r[i] <= r1) z += 420; z += ((c1 - c0 + 1) * (r1 - r0 + 1) - G.m.length) * 48 + (c1 - c0 + r1 - r0) * 5;
    }
    // zones fill the picture instead of leaving a hole in a corner
    if (tops.length) { let q = 0; for (const G of tops) q += (G.b[1] - G.b[0] + 1) * (G.b[3] - G.b[2] + 1); z += Math.max(0, nc * nr - q - lone) * 16; }
    for (let g = 0; g < groups.length; g++) for (let h = g + 1; h < groups.length; h++) if (!kin[g][h]) { const a = groups[g].b, b = groups[h].b; if (a[0] <= b[1] && b[0] <= a[1] && a[2] <= b[3] && b[2] <= a[3]) z += 420; }
    if (o.keep) for (let i = 0; i < N; i++) { const k = o.keep[nodes[i].id]; if (k) z += 900 * Math.min(3, Math.abs(k[0] - c[i]) + Math.abs(k[1] - r[i])); }
    return z;
  }
  let now = cost(), best = now, bc = c.slice(), br = r.slice(); const steps = o.steps ?? Math.round(Math.min(60000, 9000 + N * 1600) * Math.min(1, (45 / Math.max(M, 1)) ** 1.5)), T0 = o.keep ? 30 : 170, T1 = 1.5;
  const free = nodes.map((n, i) => i).filter((i) => nodes[i].col == null || nodes[i].row == null);
  for (let t = 0; t < steps && free.length; t++) {
    const T = T0 * (T1 / T0) ** (t / steps), kind = rand(); let undo;
    if (kind < 0.62 || N < 2) { // one box to a near or any cell
      const i = free[Math.floor(rand() * free.length)], oc = c[i], or = r[i]; let nc = oc, nr = or;
      if (nodes[i].col == null) nc = rand() < 0.75 ? oc + Math.round((rand() - 0.5) * 4) : Math.floor(rand() * Math.min(C, (o.cols || 12) + 1)); if (nodes[i].row == null && rand() < 0.6) nr = rand() < 0.6 ? or + (rand() < 0.5 ? -1 : 1) : Math.floor(rand() * K);
      if (nc < 0 || nc >= C || nr < 0 || nr >= K || (nc === oc && nr === or)) continue; const from = cell(i), to = (lane[i] * K + nr) * C + nc, j = occ[to];
      if (j >= 0 && (nodes[j].col != null || nodes[j].row != null || lane[j] !== lane[i])) continue;
      occ[from] = j; if (j >= 0) { c[j] = oc; r[j] = or; } occ[to] = i; c[i] = nc; r[i] = nr; undo = () => { occ[from] = i; occ[to] = j; c[i] = oc; r[i] = or; if (j >= 0) { c[j] = nc; r[j] = nr; } };
    } else { // a column cut, a lane part or a whole group moves together
      let set; const g = groups.length && kind > 0.8 ? groups[Math.floor(rand() * groups.length)] : null; let dc = rand() < 0.5 ? -1 : 1, dr = 0;
      if (g) { set = g.m; if (rand() < 0.5) { dr = dc; dc = 0; } if (rand() < 0.3) { dc *= 2; dr *= 2; } } else { const cut = Math.floor(rand() * C), one = rand() < 0.4 ? Math.floor(rand() * L) : -1; set = free.filter((i) => c[i] >= cut && (one < 0 || lane[i] === one)); if (!set.length || set.length === N) continue; }
      if (set.some((i) => (dc && nodes[i].col != null) || (dr && nodes[i].row != null) || c[i] + dc < 0 || c[i] + dc >= C || r[i] + dr < 0 || r[i] + dr >= K)) continue;
      const old = set.map((i) => [i, c[i], r[i]]); for (const i of set) occ[cell(i)] = -1; if (set.some((i) => occ[(lane[i] * K + r[i] + dr) * C + c[i] + dc] >= 0)) { for (const i of set) occ[cell(i)] = i; continue; }
      for (const i of set) { c[i] += dc; r[i] += dr; occ[cell(i)] = i; } undo = () => { for (const i of set) occ[cell(i)] = -1; for (const [i, a, b] of old) { c[i] = a; r[i] = b; } for (const i of set) occ[cell(i)] = i; };
    }
    const next = cost(); if (next <= now || rand() < Math.exp((now - next) / T)) { now = next; if (now < best - 1e-9) { best = now; bc = c.slice(); br = r.slice(); } } else undo();
  }
  if (seqList.length > 1 && !o.keep && nodes.every((n) => n.col == null)) { const f = bc.map((v) => C - 1 - v); if (turned(f) < turned(bc)) bc = f; } // the mirror image has the same lines
  // empty columns and rows disappear
  const cs = [...new Set(bc)].sort((a, b) => a - b), res = { cost: best, c: {}, r: {}, cols: cs.length, rows: [] };
  for (let l = 0; l < L; l++) { const rs = [...new Set(nodes.map((_, i) => i).filter((i) => lane[i] === l).map((i) => br[i]))].sort((a, b) => a - b); res.rows.push(Math.max(1, rs.length)); nodes.forEach((n, i) => { if (lane[i] === l) res.r[n.id] = rs.indexOf(br[i]); }); }
  nodes.forEach((n, i) => { res.c[n.id] = cs.indexOf(bc[i]); }); return res;
}
/** Several tries, best first, without repeats. */
function grids(nodes, edges, o = {}, tries = 4) {
  const seen = new Set(), out = []; for (let k = 0; k < tries; k++) { const g = grid(nodes, edges, { ...o, seed: 11 + 97 * k }), key = JSON.stringify([g.c, g.r]); if (!seen.has(key)) { seen.add(key); out.push(g); } } return out.sort((a, b) => a.cost - b.cost);
}
module.exports = { grid, grids, rnd };
