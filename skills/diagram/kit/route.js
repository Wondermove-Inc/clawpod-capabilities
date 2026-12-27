// Right-angled ways for connectors on a page: around boxes and words, few bends, few crossings, never two on one track,
// then labels beside their line. A* on a grid of useful lines; every link is taken out and laid again until nothing improves.
const tx = require('./text.js');
const { finish } = require('./line.js');
const { bounds, parse } = require('./shapes.js');
const { rnd } = require('./place.js');
const { contrast } = require('./theme.js');
const DX = [1, 0, -1, 0], DY = [0, 1, 0, -1], SIDE = { right: 0, bottom: 1, left: 2, top: 3 }, NAME = ['right', 'bottom', 'left', 'top'];
const COST = { bend: 26, cross: 70, overlap: 9, near: 3, border: 1.2, port: 9, shared: 90 }, BIG = 45; // more lines than this get fewer rounds: every round costs lines times lines

function heap() {
  const k = [], v = [];
  return {
    get size() { return k.length; },
    push(key, val) { let i = k.length; k.push(key); v.push(val); while (i) { const p = (i - 1) >> 1; if (k[p] <= key) break; k[i] = k[p]; v[i] = v[p]; i = p; } k[i] = key; v[i] = val; },
    pop() { const top = v[0], key = k.pop(), val = v.pop(), m = k.length; if (m) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= m) break; if (c + 1 < m && k[c + 1] < k[c]) c++; if (k[c] >= key) break; k[i] = k[c]; v[i] = v[c]; i = c; } k[i] = key; v[i] = val; } return top; },
  };
}
/** Point where the line from the middle of a box towards (x, y) leaves its outline. */
function rimPoint(b, x, y) {
  const cx = b.x + b.w / 2, cy = b.y + b.h / 2, dx = x - cx, dy = y - cy; if (!dx && !dy) return [cx, cy];
  const a = b.w / 2, c = b.h / 2; let k;
  if (b.shape === 'circle') k = 1 / Math.hypot(dx / a, dy / c); else if (b.shape === 'diamond') k = 1 / (Math.abs(dx) / a + Math.abs(dy) / c); else k = 1 / Math.max(Math.abs(dx) / a, Math.abs(dy) / c);
  return [cx + dx * k, cy + dy * k];
}
const sideOf = (b, p) => { const l = Math.abs(p[0] - b.x), r = Math.abs(p[0] - b.x - b.w), t = Math.abs(p[1] - b.y), d = Math.abs(p[1] - b.y - b.h), m = Math.min(l, r, t, d); return m === t ? 'top' : m === d ? 'bottom' : m === l ? 'left' : 'right'; };

/** o: { flow: 'right'|'down'|null, clear, sep, passes, area:[x,y,w,h], free: ports anywhere on a side } */
function route(S, o = {}) {
  const u = S.u * (o.scale || Math.max(1, S.k || 1)), clear = o.clear ?? Math.max(9, u), sep = o.sep ?? Math.max(6, u * 0.66), todo = S.links.filter((l) => !l.pts);
  for (const l of todo) {
    const A = S.nodes.get(l.a), B = S.nodes.get(l.b);
    if (l.points) l.pts = l.points; else if (l.a === l.b && l.shape !== 'ortho') l.pts = loop(A, u);
    else if (l.shape === 'straight') l.pts = [rimPoint(A, B.x + B.w / 2, B.y + B.h / 2), rimPoint(B, A.x + A.w / 2, A.y + A.h / 2)];
    else if (l.shape === 'curve') {
      const mid = (b, s) => [b.x + (s === 'left' ? 0 : s === 'right' ? b.w : b.w / 2), b.y + (s === 'top' ? 0 : s === 'bottom' ? b.h : b.h / 2)], dx = B.x + B.w / 2 - A.x - A.w / 2, dy = B.y + B.h / 2 - A.y - A.h / 2, hz = l.from ? /left|right/.test(l.from) : Math.abs(dx) > Math.abs(dy);
      l.sideA = l.from || (hz ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'bottom' : 'top'); l.sideB = l.to || (hz ? (dx > 0 ? 'left' : 'right') : dy > 0 ? 'top' : 'bottom');
      const p = mid(A, l.sideA), q = mid(B, l.sideB), m = hz ? (p[0] + q[0]) / 2 : (p[1] + q[1]) / 2; l.pts = hz ? [p, [m, p[1]], [m, q[1]], q] : [p, [p[0], m], [q[0], m], q];
    }
    if (l.pts) { l.sideA = l.sideA || sideOf(A, l.pts[0]); l.sideB = l.sideB || sideOf(B, l.pts[l.pts.length - 1]); }
  }
  const nets = todo.filter((l) => !l.pts);
  if (nets.length) {
    // a first round tells which sides the lines take; then every line gets its own port, spread evenly, and the ways are laid again
    const p = { ...o, u, clear, sep }, first = ortho(S, nets, p), old = nets.map((l) => ({ pts: l.pts, sideA: l.sideA, sideB: l.sideB, lost: l.lost })); if (o.evenPorts !== false) even(S, nets, sep, u);
    if (o.evenPorts !== false) for (const l of nets) l.pts = null; let second = o.evenPorts === false ? first : ortho(S, nets, { ...p, passes: 3 });
    if (o.evenPorts !== false && nets.some((l) => l.lost)) { for (const l of nets) { if (l.lost) delete l.port2; l.pts = null; } second = ortho(S, nets, { ...p, passes: 3 }); } // a port shut by a word: that line chooses freely
    if (nets.filter((l) => l.lost).length > old.filter((l) => l.lost).length || second > first * 1.7 + 250) nets.forEach((l, i) => { Object.assign(l, old[i]); delete l.port2; });
    S.routeCost = (S.routeCost || 0) + Math.min(first, second);
  }
  finish(S); labels(S, u, o);
  // a line that runs through the label of another one is led around it
  if (nets.length && nets.some((l) => l.labelItem)) {
    const pill = S.links.filter((l) => l.labelItem).map((l) => ({ ...rect(l.labelItem), l })), bad = nets.some((l) => pill.some((r) => r.l !== l && through(l.pts, r)));
    if (bad) {
      const old = nets.map((l) => ({ pts: l.pts, sideA: l.sideA, sideB: l.sideB, lost: l.lost })), hits = () => nets.reduce((n, l) => n + S.links.filter((m) => m !== l && m.labelItem && through(l.pts, rect(m.labelItem))).length, 0), was = hits(), fresh = () => { const gone = new Set(S.links.flatMap((l) => [l.labelItem, l.signItem])); S.items = S.items.filter((i) => !gone.has(i)); for (const l of S.links) l.labelItem = null; S.advice = S.advice.filter((t) => !t.startsWith('연결선 글')); };
      fresh(); for (const l of nets) l.pts = null; ortho(S, nets, { ...o, u, clear, sep, passes: 3, pill }); finish(S); labels(S, u, o);
      if (hits() > was) { nets.forEach((l, i) => Object.assign(l, old[i])); fresh(); finish(S); labels(S, u, o); }
    }
  }
  for (const l of nets) if (l.lost) S.say(`'${l.a} → ${l.b}' 선이 지나갈 자리가 없어 직선으로 이었습니다. 상자 사이를 넓히거나 더 큰 종이를 쓰세요.`);
  for (const l of nets) delete l.port2;
  const dots = S.links.filter((l) => l.pts && l.a === l.b && l.pts.every((p) => Math.hypot(p[0] - l.pts[0][0], p[1] - l.pts[0][1]) < 1)); if (dots.length) { for (const l of dots) l.pts = loop(S.nodes.get(l.a), u); finish(S); }
  crow(S, u);
  return S.routeCost || 0;
}

/** A line from a box to itself: round its upper right corner. */
const loop = (b, u) => { const o = u * 1.3, rim = b.shape && !/^(round|rect|pill)$/.test(b.shape), x = rim ? b.x + b.w / 2 : b.x + b.w - Math.min(b.w / 2, u * 1.6), y = rim ? b.y + b.h / 2 : b.y + Math.min(b.h / 2, u * 1.4); return [[x, b.y], [x, b.y - o], [b.x + b.w + o, b.y - o], [b.x + b.w + o, y], [b.x + b.w, y]]; };
/** Zones and rules on the ground: crossing them is fine, running along them is not. */
const edges = (S) => S.items.filter((i) => i.z >= 1 && i.z < 2 && (i.k === 'box' || i.border)).map((i) => { if (i.k === 'box') return { x: i.x, y: i.y, w: i.w, h: i.h, line: i.line || i.fill }; const [a, b, c, d] = bounds(parse(i.d)); return { x: a, y: b, w: c - a, h: d - b, line: i.line }; });
/** The place a free text really covers, not the room it was given. */
const inked = (i) => (i.k !== 'text' || !i.t ? i : { ...i, w: Math.min(i.w, i.t.w), x: i.x + Math.max(0, i.w - i.t.w) * (i.align === 'right' ? 1 : i.align === 'center' ? 0.5 : 0), h: i.t.h, y: i.y + (i.valign === 'middle' ? (i.h - i.t.h) / 2 : i.valign === 'bottom' ? i.h - i.t.h : 0) });
/** Zones on the ground, up to 30, without the lanes of a process. */
const foreign = (S) => S.items.filter((i) => i.k === 'box' && i.z === 1 && !i.lane && i.w > S.u * 3 && i.h > S.u * 3).slice(0, 30), holds = (z, b) => b && b.x + b.w / 2 > z.x - 1 && b.x + b.w / 2 < z.x + z.w + 1 && b.y + b.h / 2 > z.y - 1 && b.y + b.h / 2 < z.y + z.h + 1;
const rect = (i) => ({ x: i.x, y: i.y, w: i.w, h: i.h });
/** Names of zones that lines may cross but should not: along them costs most, across them a little, so a line enters beside the name. */
const names = (S) => { const m = new Map(); for (const i of S.items) if (i.headOf) { const r = i.k === 'icon' ? { x: i.x, y: i.y, w: i.size, h: i.size } : rect(inked(i)), q = m.get(i.headOf); if (!q) m.set(i.headOf, r); else { const x1 = Math.max(q.x + q.w, r.x + r.w), y1 = Math.max(q.y + q.h, r.y + r.h); q.x = Math.min(q.x, r.x); q.y = Math.min(q.y, r.y); q.w = x1 - q.x; q.h = y1 - q.y; } } const a = S.u * (S.k || 1) * 0.35; return [...m.values()].map((q) => ({ x: q.x - a, y: q.y, w: q.w + 2 * a, h: q.h })); }, NAME_ALONG = 4, NAME_ACROSS = 3;
const through = (pts, r) => pts.some((a, k) => { const b = pts[k + 1]; return b && Math.min(a[0], b[0]) < r.x + r.w && Math.max(a[0], b[0]) > r.x && Math.min(a[1], b[1]) < r.y + r.h && Math.max(a[1], b[1]) > r.y; });
function ortho(S, nets, o) {
  const { u, clear, sep } = o, ar = o.area || [S.m * 0.4, S.area.y - S.u, S.w - S.m * 0.8, S.area.h + S.u * 1.6];
  const ob = S.items.filter((i) => !(i.free && i.k !== 'text') && ((i.k === 'box' && i.z >= 3 && !i.title) || i.k === 'table' || (i.k === 'text' && !i.free && (i.z === 1 || i.z >= 3)) || (i.k === 'image' && i.z >= 3) || (i.k === 'icon' && i.solid))).map(inked).map((i) => ({ x0: i.x, y0: i.y, x1: i.x + (i.w ?? i.size), y1: i.y + (i.h ?? i.size), id: i.id, word: i.k === 'text' || i.k === 'icon' })).filter((a, k, all) => !all.some((b) => b !== a && b.id != null && a.x0 >= b.x0 && a.y0 >= b.y0 && a.x1 <= b.x1 && a.y1 <= b.y1)); // what lies inside a box is part of it
  const borders = edges(S);
  // how far a line keeps away from each side: the full distance, or half of a narrow gap
  for (const a of ob) {
    a.m = a.word ? [3, 2, 3, 2] : [clear, clear, clear, clear]; if (a.word) continue;
    for (const b of ob) if (a !== b && !b.word) {
      const yo = a.y0 < b.y1 && b.y0 < a.y1, xo = a.x0 < b.x1 && b.x0 < a.x1;
      if (yo) { if (b.x0 >= a.x1) a.m[0] = Math.min(a.m[0], (b.x0 - a.x1) / 2); if (b.x1 <= a.x0) a.m[2] = Math.min(a.m[2], (a.x0 - b.x1) / 2); }
      if (xo) { if (b.y0 >= a.y1) a.m[1] = Math.min(a.m[1], (b.y0 - a.y1) / 2); if (b.y1 <= a.y0) a.m[3] = Math.min(a.m[3], (a.y0 - b.y1) / 2); }
    }
  }
  const byId = new Map(ob.filter((a) => a.id != null).map((a) => [a.id, a]));
  const margin = (id, d) => (byId.get(id) ? byId.get(id).m[d] : clear);
  const free = (id, d, x, y, more) => { const X = x + DX[d] * (clear + more), Y = y + DY[d] * (clear + more); return ob.some((a) => a.id !== id && X > a.x0 - a.m[2] && X < a.x1 + a.m[0] && Y > a.y0 - a.m[3] && Y < a.y1 + a.m[1]) ? 0 : more; };
  // places where a link may leave or enter
  const ports = (l, id, other, end) => {
    const b = S.nodes.get(id), t = S.nodes.get(other), want = end ? l.to : l.from, m2 = l.port2 && l.port2[end ? 'b' : 'a'], own = m2 ? rail(S, m2) : end ? l.portsB : l.portsA, list = [];
    const flow = o.flow === 'down' ? 1 : o.flow === 'right' ? 0 : -1;
    const joined = l.bus != null && nets.some((n) => n !== l && n.bus === l.bus && (end ? n.b === l.b : n.a === l.a)), add = (d, x, y, c) => { const m0 = margin(id, d), m = joined && m0 > clear * 0.98 ? m0 + free(id, d, x, y, u * 0.9) : m0; list.push({ d, x, y, sx: x + DX[d] * m, sy: y + DY[d] * m, c }); };
    if (own) { for (const p of own) add(SIDE[p.side], p.x, p.y, p.cost || 0); return list; }
    // of two lines there and back the stronger one gets the short way
    const rival = nets.some((n) => n !== l && n.a === l.b && n.b === l.a && n.lw > l.lw + 0.01), ddx = t.x + t.w / 2 - b.x - b.w / 2, ddy = t.y + t.h / 2 - b.y - b.h / 2, facing = Math.abs(ddx) > Math.abs(ddy) ? (ddx > 0 ? 0 : 2) : ddy > 0 ? 1 : 3;
    const wants = want ? [].concat(want) : null;
    for (let d = 0; d < 4; d++) {
      if (wants && !wants.includes(NAME[d])) continue;
      let c = 0; if (flow >= 0) { const good = end ? (flow + 2) % 4 : flow, bad = (good + 2) % 4; c = d === good ? 0 : d === bad ? 60 : 16; } if (rival && d === facing) c += 110;
      const cx = b.x + b.w / 2, cy = b.y + b.h / 2, hz = d % 2 === 0, len = hz ? b.h : b.w, mid = hz ? cy : cx, e = hz ? (d ? b.x : b.x + b.w) : d === 1 ? b.y + b.h : b.y;
      const at = (v, cost) => (hz ? add(d, e, v, c + cost) : add(d, v, e, c + cost));
      at(mid, 0);
      if (b.shape === 'diamond' || b.shape === 'circle' || b.shape === 'hex' || o.free === false) continue;
      const room = len / 2 - Math.max(u * 0.45, b.r || 0); if (room <= sep * 0.6) continue;
      const line = hz ? t.y + t.h / 2 : t.x + t.w / 2; for (const v of [line, ...((end ? l.portsA : l.portsB) || []).filter((q) => (/left|right/.test(q.side)) === hz).map((q) => (hz ? q.y : q.x))]) if (Math.abs(v - mid) > 0.5 && Math.abs(v - mid) < room) at(v, COST.port * 0.7);
      const step = Math.max(sep * 1.25, room / 5); for (let k = 1; k * step <= room; k++) { at(mid + k * step, COST.port + k * 1.5); at(mid - k * step, COST.port + k * 1.5); }
    }
    return list;
  };
  for (const l of nets) { l.pa = ports(l, l.a, l.b, 0); l.pb = ports(l, l.b, l.a, 1); }
  // the grid: port lines and box margins first, filled up at the track distance
  const axis = (must, lo, hi) => { const a = [...new Set(must.filter((v) => v >= lo - 0.01 && v <= hi + 0.01).map((v) => Math.round(v * 20) / 20))].sort((p, q) => p - q), out = []; let last = lo; for (const v of [...a, hi]) { const g = v - last, k = Math.floor(g / sep); if (k > 1) for (let i = 1; i < k; i++) out.push(last + g * i / k); out.push(v); last = v; } out.push(lo); return [...new Set(out)].sort((p, q) => p - q); };
  const mx = [], my = [];
  for (const a of ob) { mx.push(a.x0 - a.m[2], a.x1 + a.m[0]); my.push(a.y0 - a.m[3], a.y1 + a.m[1]); }
  for (const l of nets) for (const p of [...l.pa, ...l.pb]) { p.sx = Math.round(p.sx * 20) / 20; p.sy = Math.round(p.sy * 20) / 20; if (p.d % 2) { p.sx = p.x = Math.round(p.x * 20) / 20; } else p.sy = p.y = Math.round(p.y * 20) / 20; mx.push(p.sx); my.push(p.sy); }
  const allX = nets.flatMap((l) => [...l.pa, ...l.pb].map((p) => p.sx)), allY = nets.flatMap((l) => [...l.pa, ...l.pb].map((p) => p.sy));
  const xs = axis(mx, Math.min(ar[0], ...allX), Math.max(ar[0] + ar[2], ...allX)), ys = axis(my, Math.min(ar[1], ...allY), Math.max(ar[1] + ar[3], ...allY)), nx = xs.length, ny = ys.length, N = nx * ny;
  const ix = (v) => find(xs, v), iy = (v) => find(ys, v);
  const wall = new Uint8Array(N), pen = [new Float32Array(N), new Float32Array(N)]; // pen[0]: moving in x from i to i+1
  // a point is closed inside a box and its margin; the last line of the margin is open
  for (const a of ob) for (let i = 0; i < nx; i++) if (xs[i] > a.x0 - a.m[2] + 0.06 && xs[i] < a.x1 + a.m[0] - 0.06) for (let j = 0; j < ny; j++) if (ys[j] > a.y0 - a.m[3] + 0.06 && ys[j] < a.y1 + a.m[1] - 0.06) wall[i + j * nx] = 1;
  // words are thinner than the grid: moves across them are closed too
  const shut = [new Uint8Array(N), new Uint8Array(N)];
  for (const a of ob) { const x0 = a.x0 - a.m[2] + 0.06, x1 = a.x1 + a.m[0] - 0.06, y0 = a.y0 - a.m[3] + 0.06, y1 = a.y1 + a.m[1] - 0.06; for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { if (i + 1 < nx && ys[j] > y0 && ys[j] < y1 && xs[i] < x1 && xs[i + 1] > x0) shut[0][i + j * nx] = 1; if (j + 1 < ny && xs[i] > x0 && xs[i] < x1 && ys[j] < y1 && ys[j + 1] > y0) shut[1][i + j * nx] = 1; } }
  for (const b of borders) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const X = xs[i], Y = ys[j]; if ((Math.abs(Y - b.y) < sep * 0.9 || Math.abs(Y - b.y - b.h) < sep * 0.9) && X >= b.x - 1 && X < b.x + b.w) pen[0][i + j * nx] += COST.border;
    if ((Math.abs(X - b.x) < sep * 0.7 || Math.abs(X - b.x - b.w) < sep * 0.7) && Y >= b.y - 1 && Y < b.y + b.h) pen[1][i + j * nx] += COST.border;
  }
  // lines cross a bar, they never run along inside it
  for (const b of S.items) if (b.barrier) for (let j = 0; j < ny; j++) if (ys[j] > b.y - 3 && ys[j] < b.y + b.h + 3) for (let i = 0; i < nx; i++) if (xs[i] > b.x - 3 && xs[i] < b.x + b.w + 3) pen[0][i + j * nx] += 12;
  for (const b of names(S)) for (let j = 0; j < ny; j++) if (ys[j] > b.y - 40 && ys[j] < b.y + b.h) for (let i = 0; i < nx; i++) { if (i + 1 < nx && ys[j] > b.y && xs[i] < b.x + b.w && xs[i + 1] > b.x) pen[0][i + j * nx] += NAME_ALONG; if (j + 1 < ny && xs[i] > b.x && xs[i] < b.x + b.w && ys[j + 1] > b.y) pen[1][i + j * nx] += NAME_ACROSS; }
  const pills = [new Int16Array(N), new Int16Array(N)]; (o.pill || []).forEach((r, k) => { for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const e = i + j * nx; if (i + 1 < nx && ys[j] > r.y - 1 && ys[j] < r.y + r.h + 1 && xs[i] < r.x + r.w && xs[i + 1] > r.x) pills[0][e] = k + 1; if (j + 1 < ny && xs[i] > r.x - 1 && xs[i] < r.x + r.w + 1 && ys[j] < r.y + r.h && ys[j + 1] > r.y) pills[1][e] = k + 1; } });
  // zones that hold neither end of a line are gone through only when the way round is much longer
  const zones = foreign(S), inZone = zones.length ? [new Int32Array(N), new Int32Array(N)] : null; zones.forEach((z, k) => { for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const e = i + j * nx, X = xs[i], Y = ys[j]; if (i + 1 < nx && Y > z.y && Y < z.y + z.h && (X + xs[i + 1]) / 2 > z.x && (X + xs[i + 1]) / 2 < z.x + z.w) inZone[0][e] |= 1 << k; if (j + 1 < ny && X > z.x && X < z.x + z.w && (Y + ys[j + 1]) / 2 > z.y && (Y + ys[j + 1]) / 2 < z.y + z.h) inZone[1][e] |= 1 << k; } });
  for (const l of nets) l.alien = zones.reduce((m, z, k) => (holds(z, S.nodes.get(l.a)) || holds(z, S.nodes.get(l.b)) ? m : m | (1 << k)), 0);
  const occ = [new Float32Array(N), new Float32Array(N)], pass = [new Uint8Array(N), new Uint8Array(N)], used = new Map();
  const nearX = xs.map((v) => xs.map((q, i) => [i, Math.abs(q - v)]).filter(([, d]) => d < sep * 0.98)), nearY = ys.map((v) => ys.map((q, i) => [i, Math.abs(q - v)]).filter(([, d]) => d < sep * 0.98));
  const mark = (l, s) => {
    const p = l.way; if (!p) return;
    for (let k = 0; k + 1 < p.length; k++) {
      const [a, b] = p[k], [c, d] = p[k + 1];
      if (b === d) { for (let i = Math.min(a, c); i < Math.max(a, c); i++) for (const [j, g] of nearY[b]) occ[0][i + j * nx] += s * (g < 0.5 ? COST.overlap : COST.near); for (let i = Math.min(a, c); i <= Math.max(a, c); i++) pass[0][i + b * nx] += s; } else { for (let j = Math.min(b, d); j < Math.max(b, d); j++) for (const [i, g] of nearX[a]) occ[1][i + j * nx] += s * (g < 0.5 ? COST.overlap : COST.near); for (let j = Math.min(b, d); j <= Math.max(b, d); j++) pass[1][a + j * nx] += s; }
    }
    // nothing crosses close to an end, where the head or the port is
    for (const [e, n] of [[p[0], p[1]], [p[p.length - 1], p[p.length - 2]]]) if (n) { const h = e[1] === n[1]; let [i, j] = e; const di = Math.sign(n[0] - i), dj = Math.sign(n[1] - j), x0 = xs[i], y0 = ys[j]; while (i >= 0 && j >= 0 && i < nx && j < ny && Math.abs(xs[i] - x0) + Math.abs(ys[j] - y0) < clear * 0.45) { pass[h ? 0 : 1][i + j * nx] += s * 2; if (i === n[0] && j === n[1]) break; i += di; j += dj; } }
    if (p.length === 1) { pass[l.qa.d % 2][p[0][0] + p[0][1] * nx] += s; }
    for (const [id, q] of [[l.a, l.qa], [l.b, l.qb]]) { const key = `${id}/${q.d}`; if (s > 0) { if (!used.has(key)) used.set(key, []); used.get(key).push({ l, v: q.d % 2 ? q.x : q.y }); } else used.set(key, used.get(key).filter((e) => e.l !== l)); }
  };
  const g = new Float64Array(N * 4), from = new Int32Array(N * 4), stamp = new Int32Array(N * 4), done = new Int32Array(N * 4); let turn = 0;
  const busy = (l, id, p) => { let c = 0; for (const e of used.get(`${id}/${p.d}`) || []) { const d = Math.abs(e.v - (p.d % 2 ? p.x : p.y)); if (l.bus != null && e.l.bus === l.bus) continue; if (d < 0.5) c += COST.shared * 2.6; else if (d < sep) c += COST.shared * (o.free2 ? 1.6 : 0.5); } return c; };
  function find1(l) {
    const own = o.trunks && l.bus != null ? new Set() : null; if (own) for (const m of nets) if (m !== l && m.bus === l.bus && m.way) for (let k = 0; k + 1 < m.way.length; k++) { const [a, b] = m.way[k], [c, d] = m.way[k + 1]; if (b === d) for (let i = Math.min(a, c); i < Math.max(a, c); i++) own.add((i + b * nx) * 2); else for (let j = Math.min(b, d); j < Math.max(b, d); j++) own.add((a + j * nx) * 2 + 1); } // lines of one trunk like to run on it
    turn++; const q = heap(), goal = new Map(), w = l.weight || 1; let gx0 = 1e9, gx1 = -1e9, gy0 = 1e9, gy1 = -1e9, cmin = 1e9;
    for (const p of l.pb) { const i = ix(p.sx), j = iy(p.sy), key = (i + j * nx) * 4 + (p.d + 2) % 4, c = p.c + busy(l, l.b, p) + Math.abs(p.sx - p.x) + Math.abs(p.sy - p.y); if (!goal.has(key) || goal.get(key).c > c) goal.set(key, { c, p }); gx0 = Math.min(gx0, xs[i]); gx1 = Math.max(gx1, xs[i]); gy0 = Math.min(gy0, ys[j]); gy1 = Math.max(gy1, ys[j]); cmin = Math.min(cmin, c); }
    const est = (i, j) => Math.max(0, gx0 - xs[i], xs[i] - gx1) + Math.max(0, gy0 - ys[j], ys[j] - gy1);
    const start = new Map();
    for (const p of l.pa) { const s = (ix(p.sx) + iy(p.sy) * nx) * 4 + p.d, c = p.c + busy(l, l.a, p) + Math.abs(p.sx - p.x) + Math.abs(p.sy - p.y); if (stamp[s] !== turn || g[s] > c) { stamp[s] = turn; g[s] = c; from[s] = -1; start.set(s, p); q.push(c + est(ix(p.sx), iy(p.sy)), s); } }
    let best = Infinity, end = -1;
    while (q.size) {
      const s = q.pop(); if (done[s] === turn) continue; done[s] = turn;
      const d = s & 3, c = s >> 2, i = c % nx, j = (c - i) / nx, gs = g[s]; if (gs + est(i, j) + cmin >= best) break;
      const hit = goal.get(s); if (hit && gs + hit.c < best) { best = gs + hit.c; end = s; }
      for (let t = 0; t < 4; t++) {
        if (t === (d + 2) % 4) continue; const i2 = i + DX[t], j2 = j + DY[t]; if (i2 < 0 || j2 < 0 || i2 >= nx || j2 >= ny) continue;
        const v = i2 + j2 * nx, e = t < 2 ? c : v, a = t & 1; if (wall[v] || shut[a][e]) continue;
        const len = a ? Math.abs(ys[j2] - ys[j]) : Math.abs(xs[i2] - xs[i]);
        let k = gs + (own && own.has(e * 2 + a) ? 0.45 : 1) * len * (1 + pen[a][e] + occ[a][e] * w) + COST.cross * Math.min(3, pass[1 - a][v]); if (inZone && inZone[a][e] & l.alien) k += len * (o.alien ?? 0.9); if (pills[a][e] && o.pill[pills[a][e] - 1].l !== l) k += 160; if (t !== d && from[s] === -1) k += 16; if (t !== d) k += COST.bend + (pass[a][c] || pass[1 - a][c] ? COST.cross * 0.6 : 0);
        const s2 = v * 4 + t; if (done[s2] === turn || (stamp[s2] === turn && g[s2] <= k)) continue; stamp[s2] = turn; g[s2] = k; from[s2] = s; q.push(k + est(i2, j2), s2);
      }
    }
    if (end < 0) return null;
    const way = []; let s = end; const qb = goal.get(end).p; let first = s; while (s >= 0) { const c = s >> 2; way.push([c % nx, (c - c % nx) / nx]); first = s; s = from[s]; } way.reverse();
    const w2 = way.filter((p, k) => !k || k === way.length - 1 || !((way[k - 1][0] === p[0] && way[k + 1][0] === p[0]) || (way[k - 1][1] === p[1] && way[k + 1][1] === p[1])));
    const plain = w2.reduce((q, p, k) => (k ? q + Math.abs(xs[p[0]] - xs[w2[k - 1][0]]) + Math.abs(ys[p[1]] - ys[w2[k - 1][1]]) : 0), 0) + Math.max(0, w2.length - 2) * COST.bend; return { way: w2, qa: start.get(first), qb, cost: best, plain };
  }
  const mates = (l) => (l.bus != null ? nets.filter((m) => m.bus === l.bus && m.way) : l.way ? [l] : []);
  const dist = (l) => { const a = S.nodes.get(l.a), b = S.nodes.get(l.b); return Math.abs(a.x + a.w / 2 - b.x - b.w / 2) + Math.abs(a.y + a.h / 2 - b.y - b.h / 2); };
  const order = [...nets].sort((a, b) => dist(a) - dist(b)); if (o.variant === 1) order.reverse(); else if (o.variant === 2) order.sort((a, b) => b.lw - a.lw || dist(a) - dist(b)); else if (o.variant > 2) { const r = rnd(o.variant); const k = new Map(order.map((l) => [l, r()])); order.sort((a, b) => k.get(a) - k.get(b)); } let total = 0;
  const big = nets.length > BIG; for (let k = 0, passes = Math.min(o.passes ?? 4, big ? 3 : 9); k < passes; k++) {
    let sum = 0;
    for (const l of order) { if (big && k && l.way && l.cost < l.alone * 1.12 + 30) { sum += l.cost; continue; } /* nothing is in its way */ const m = mates(l); for (const x of m) mark(x, -1); const r = find1(l); if (r) { Object.assign(l, r); if (!k) l.alone = r.plain; } for (const x of m) if (x !== l) mark(x, 1); if (l.way) mark(l, 1); sum += r ? r.cost : 5000; }
    if (k && sum > total - 1) { total = sum; break; } total = sum; order.reverse();
  }
  // two lines of one box may stand in each other's way: both are taken out and laid in the other order, the cheaper order stays
  if (!big && nets.some((l) => !l.port2)) for (const l of nets) for (const m of nets) {
    if (l.n >= m.n || !l.way || !m.way || l.bus != null || m.bus != null || l.port2 || m.port2 || ![m.a, m.b].includes(l.a) && ![m.a, m.b].includes(l.b)) continue;
    const was = [l, m].map((q) => ({ way: q.way, qa: q.qa, qb: q.qb, cost: q.cost })), lay = (x, y) => { const r = find1(x); if (!r) return null; Object.assign(x, r); mark(x, 1); const t = find1(y); mark(x, -1); return t ? { sum: r.cost + t.cost, x, y, r, t } : null; };
    mark(l, -1); mark(m, -1); const p = [lay(l, m), lay(m, l)].filter(Boolean).sort((a, b) => a.sum - b.sum)[0]; if (p) { total += p.sum - was[0].cost - was[1].cost; Object.assign(p.x, p.r); Object.assign(p.y, p.t); } else { Object.assign(l, was[0]); Object.assign(m, was[1]); } mark(l, 1); mark(m, 1);
  }
    for (const l of nets) {
    if (!l.way) { const A = S.nodes.get(l.a), B = S.nodes.get(l.b); l.pts = [rimPoint(A, B.x + B.w / 2, B.y + B.h / 2), rimPoint(B, A.x + A.w / 2, A.y + A.h / 2)]; l.sideA = sideOf(A, l.pts[0]); l.sideB = sideOf(B, l.pts[1]); l.lost = true; continue; } l.lost = false;
    const p = l.way.map(([i, j]) => [xs[i], ys[j]]); p.unshift([l.qa.x, l.qa.y]); p.push([l.qb.x, l.qb.y]); l.pts = clean(p); l.sideA = NAME[l.qa.d]; l.sideB = NAME[l.qb.d];
  }
  polish(S, nets.filter((l) => l.way), ob, sep, o.pill || []); spread(S, nets.filter((l) => l.way), ob, sep, clear);
  for (const l of nets) { delete l.pa; delete l.pb; delete l.way; delete l.qa; delete l.qb; delete l.alien; delete l.alone; delete l.plain; }
  return total;
}
/** One port per line (one per trunk) on every side of every box, in the order in which the lines arrive. */
function even(S, nets, sep, u) {
  const sides = new Map(); for (const l of nets) { l.port2 = {}; for (const [e, id, side] of [['a', l.a, l.sideA], ['b', l.b, l.sideB]]) { if (e === 'a' ? l.portsA : l.portsB) continue; const k = `${id}\u0000${side}`; if (!sides.has(k)) sides.set(k, []); const p = e === 'a' ? l.pts[0] : l.pts[l.pts.length - 1], q = e === 'a' ? l.pts[2] || l.pts[1] : l.pts[l.pts.length - 3] || l.pts[0]; sides.get(k).push({ l, e, id, side, v: /left|right/.test(side) ? p[1] : p[0], far: /left|right/.test(side) ? q[1] : q[0] }); } }
  const slots = []; for (const list of sides.values()) {
    const b = S.nodes.get(list[0].id), hz = /left|right/.test(list[0].side), len = hz ? b.h : b.w, mid = hz ? b.y + b.h / 2 : b.x + b.w / 2, groups = [];
    list.sort((p, q) => p.v - q.v || p.far - q.far); for (const m of list) { const g = m.l.bus != null && groups.find((x) => x[0].l.bus === m.l.bus); if (g) g.push(m); else groups.push([m]); }
    const only = b.shape === 'diamond' || b.shape === 'circle' || b.shape === 'hex', k = groups.length, room = len - 2 * Math.max(u * 0.5, b.r || 0), step = k > 1 ? Math.min(room / (k - 1), Math.max(sep * 2.6, room / (k + 1))) : 0;
    groups.forEach((g, i) => { const slot = { g, k, v: only ? mid : mid + (i - (k - 1) / 2) * step, b, hz, only, lo: mid - room / 2, hi: mid + room / 2 }; slots.push(slot); for (const m of g) m.slot = slot; });
    for (const m of list) m.l.port2[m.e] = m;
  }
  // two boxes that face each other are joined by a straight line; the other ports of that side make room
  for (const l of [...nets].sort((a, b) => b.lw - a.lw)) {
    const { a, b } = l.port2; if (!a || !b || l.pts.length > 4) continue; const f = { right: 'left', left: 'right', top: 'bottom', bottom: 'top' }; if (f[a.side] !== b.side) continue;
    const p = a.slot, q = b.slot, d = Math.abs(p.v - q.v); if (d < 0.05 || d > u * (l.pts.length > 2 ? 1.5 : 3)) continue;
    const shift = (s, v) => { if (s.only || s.held || v < s.lo || v > s.hi) return false; const row = slots.filter((t) => t.b === s.b && t.g[0].side === s.g[0].side), by = v - s.v; if (row.some((t) => t.held)) { if (row.some((t) => t !== s && (Math.abs(t.v - v) < sep * 1.3 || (t.v - v) * (t.v - s.v) < 0))) return false; s.v = v; s.held = true; return true; } if (row.every((t) => t.v + by >= t.lo && t.v + by <= t.hi)) for (const t of row) t.v += by; else { const i = row.indexOf(s); row.forEach((t, j) => { if (t === s) t.v = v; else { const room = j < i ? v - t.lo : t.hi - v, n = j < i ? i : row.length - 1 - i, st = Math.min(room / n, sep * 1.9); t.v = v + (j - i) * st; } }); } s.held = true; return true; };
    if (p.k <= q.k ? shift(p, q.v) || shift(q, p.v) : shift(q, p.v) || shift(p, q.v)) { p.held = q.held = true; }
  }
}
const rail = (S, m) => { const { b, v, hz } = m.slot, side = m.side; return [{ side, x: hz ? (side === 'left' ? b.x : b.x + b.w) : v, y: hz ? v : side === 'top' ? b.y : b.y + b.h }]; };

const find = (a, v) => { let lo = 0, hi = a.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] < v - 0.03) lo = m + 1; else hi = m; } return lo; };
const clean = (p) => { const o = []; for (const q of p) { const n = o.length; if (n && Math.hypot(o[n - 1][0] - q[0], o[n - 1][1] - q[1]) < 0.02) continue; if (n > 1 && ((Math.abs(o[n - 1][0] - q[0]) < 0.02 && Math.abs(o[n - 2][0] - q[0]) < 0.02) || (Math.abs(o[n - 1][1] - q[1]) < 0.02 && Math.abs(o[n - 2][1] - q[1]) < 0.02))) o[n - 1] = q; else o.push(q); } return o; };

/** After the search: takes out small steps, and swaps neighbouring ports where that saves a crossing. */
function polish(S, nets, ob, sep, pill) {
  const zones = foreign(S), heads = names(S), all = S.links.filter((l) => l.pts && l.shape === 'ortho'), flatY = (a, b) => Math.abs(a[1] - b[1]) < 0.05;
  const cost = (l, pts) => {
    let c = 0;
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1], h = flatY(a, b), x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]), y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]), L = x1 - x0 + y1 - y0; c += L + (i ? COST.bend : 0); if (i && i + 2 < pts.length && L < sep * 2) c += 12;
      for (const o of ob) { const own = o.id != null && ((o.id === l.a && i === 0) || (o.id === l.b && i + 2 === pts.length)), m = own ? -0.5 : 0.9, q = o.m; if (x0 < o.x1 + q[0] * m - 0.05 && x1 > o.x0 - q[2] * m + 0.05 && y0 < o.y1 + q[1] * m - 0.05 && y1 > o.y0 - q[3] * m + 0.05) return 1e6; }
      for (const z of zones) if (!holds(z, S.nodes.get(l.a)) && !holds(z, S.nodes.get(l.b))) { const w = Math.min(x1, z.x + z.w) - Math.max(x0, z.x), h2 = Math.min(y1, z.y + z.h) - Math.max(y0, z.y); if (w >= 0 && h2 >= 0) c += (w + h2) * 0.9; }
      for (const b of heads) { const w = Math.min(x1, b.x + b.w) - Math.max(x0, b.x), h2 = Math.min(y1, b.y + b.h) - Math.max(y0, b.y); if (w >= 0 && h2 >= 0) c += w * NAME_ALONG + h2 * NAME_ACROSS; }
      for (const r of pill) if (r.l !== l && x0 < r.x + r.w && x1 > r.x && y0 < r.y + r.h && y1 > r.y) c += 160;
      for (const k of all) if (k !== l && k.pts) for (let j = 0; j + 1 < k.pts.length; j++) { const p = k.pts[j], q = k.pts[j + 1], h2 = flatY(p, q); if (h !== h2) { const [f, g, u, v] = h ? [a, b, p, q] : [p, q, a, b]; if (u[0] > Math.min(f[0], g[0]) + 0.1 && u[0] < Math.max(f[0], g[0]) - 0.1 && f[1] > Math.min(u[1], v[1]) + 0.1 && f[1] < Math.max(u[1], v[1]) - 0.1 && !(k.bus != null && k.bus === l.bus)) c += COST.cross; } else if (!(k.bus != null && k.bus === l.bus)) { const w = h ? 0 : 1, d = Math.abs(a[1 - w] - p[1 - w]), t = Math.min(Math.max(a[w], b[w]), Math.max(p[w], q[w])) - Math.max(Math.min(a[w], b[w]), Math.min(p[w], q[w])); if (t > 0.5 && d < sep * 0.95) c += t * (d < 0.5 ? COST.overlap : COST.near); } }
    }
    return c;
  };
  for (let round = 0; round < (nets.length > BIG ? 1 : 4); round++) {
    let better = false;
    for (const l of nets) for (let i = 1; i + 2 < l.pts.length; i++) {
      const p = l.pts, v = flatY(p[i], p[i + 1]) ? 0 : 1, now = cost(l, p); // the piece i…i+1 goes, its neighbours fall into one line
      for (const at of [p[i - 1][v], p[i + 2][v]]) { const first = i === 1, last = i + 3 === p.length; const slides = (id) => { const b = S.nodes.get(id); return b.barrier && v === 0 && at > b.x + b.r + 4 && at < b.x + b.w - b.r - 4; }; /* a line may leave a bar anywhere */ if ((at === p[i - 1][v] && last && !slides(l.b)) || (at === p[i + 2][v] && first && !slides(l.a))) continue; const n = p.map((q) => [...q]); for (const j of [i - 1, i, i + 1, i + 2]) n[j][v] = at; const m = clean(n); if (cost(l, m) < now - 1) { l.pts = m; better = true; break; } }
      if (better) break;
    }
    for (const l of nets) for (const k of nets) {
      if (l.n >= k.n) continue;
      for (const e of [0, 1]) for (const f of [0, 1]) {
        if ((e ? l.b : l.a) !== (f ? k.b : k.a) || (e ? l.sideB : l.sideA) !== (f ? k.sideB : k.sideA) || (l.bus != null && l.bus === k.bus) || l.pts.length < 3 || k.pts.length < 3 || (e ? l.portsB : l.portsA) || (f ? k.portsB : k.portsA)) continue;
        const v = /left|right/.test(e ? l.sideB : l.sideA) ? 1 : 0, get = (p, z) => (z ? p[p.length - 1] : p[0])[v], put = (p, z, at) => { const n = p.map((q) => [...q]), i = z ? n.length - 1 : 0, j = z ? i - 1 : 1; n[i][v] = at; n[j][v] = at; return n; };
        const a = get(l.pts, e), b = get(k.pts, f); if (Math.abs(a - b) < 0.5) continue; const was = [l.pts, k.pts], before = cost(l, l.pts) + cost(k, k.pts); l.pts = put(was[0], e, b); k.pts = put(was[1], f, a); if (cost(l, l.pts) + cost(k, k.pts) < before - 10) better = true; else [l.pts, k.pts] = was;
      }
    }
    if (!better) break;
  }
}
/** Moves the inner segments to the middle of their channel, so that lines stand evenly between boxes. */
function spread(S, nets, ob, sep, clear) {
  const zones = foreign(S), memo = new Map(), alien = (l) => { if (!memo.has(l)) memo.set(l, zones.filter((z) => !holds(z, S.nodes.get(l.a)) && !holds(z, S.nodes.get(l.b)))); return memo.get(l); }, rules = edges(S), segs = []; for (const l of nets) for (let i = 1; i + 2 < l.pts.length; i++) segs.push({ l, i });
  for (let it = 0; it < 12; it++) {
    let moved = 0;
    for (const { l, i } of segs) {
      const p = l.pts, a = p[i], b = p[i + 1], v = Math.abs(a[0] - b[0]) < 0.02 ? 0 : 1, w = 1 - v, at = a[v], s0 = Math.min(a[w], b[w]), s1 = Math.max(a[w], b[w]), pr = p[i - 1][v], nx = p[i + 2][v];
      let lo = -1e9, hi = 1e9; const X0 = v ? 'y0' : 'x0', X1 = v ? 'y1' : 'x1', Y0 = v ? 'x0' : 'y0', Y1 = v ? 'x1' : 'y1';
      for (const o of ob) if (o[Y0] < s1 - 0.1 && o[Y1] > s0 + 0.1) { if (o[X1] <= at + 0.1) lo = Math.max(lo, o[X1]); else if (o[X0] >= at - 0.1) hi = Math.min(hi, o[X0]); }
      for (const z of alien(l)) { const [a0, a1, b0, b1] = v ? [z.y, z.y + z.h, z.x, z.x + z.w] : [z.x, z.x + z.w, z.y, z.y + z.h]; if (b0 < s1 - 0.1 && b1 > s0 + 0.1) { if (a1 <= at + 0.1) lo = Math.max(lo, a1); else if (a0 >= at - 0.1) hi = Math.min(hi, a0); } }
      for (const m of nets) if (m !== l && !(m.bus != null && m.bus === l.bus)) for (let k = 0; k + 1 < m.pts.length; k++) { const c = m.pts[k], d = m.pts[k + 1]; if (Math.abs(c[v] - d[v]) > 0.02 || Math.abs(c[w] - d[w]) < 0.02) continue; if (Math.max(c[w], d[w]) < s0 - sep * 0.6 || Math.min(c[w], d[w]) > s1 + sep * 0.6) continue; if (c[v] < at - 0.02) lo = Math.max(lo, c[v]); else if (c[v] > at + 0.02) hi = Math.min(hi, c[v]); }
      // the neighbouring segments keep their direction and a minimum length
      const e1 = i === 1 ? clear * 0.99 : sep, e2 = i + 3 === p.length ? clear * 0.99 : sep; let l2 = lo, h2 = hi;
      if (pr < at) l2 = Math.max(l2, pr + Math.min(e1, at - pr)); else h2 = Math.min(h2, pr - Math.min(e1, pr - at)); if (nx < at) l2 = Math.max(l2, nx + Math.min(e2, at - nx)); else h2 = Math.min(h2, nx - Math.min(e2, nx - at));
      if (lo < -1e8 || hi > 1e8) continue; let to = Math.max(l2, Math.min(h2, (lo + hi) / 2));
      // beside all borders of zones in this channel, not on one of them
      const es = rules.flatMap((b) => ((v ? b.x < s1 && b.x + b.w > s0 : b.y < s1 && b.y + b.h > s0) ? (v ? [b.y, b.y + b.h] : [b.x, b.x + b.w]) : [])), clearOf = (t) => es.every((e) => Math.abs(t - e) >= sep * 0.93);
      if (!clearOf(to)) { const a0 = Math.max(l2, lo + sep * 0.7), a1 = Math.min(h2, hi - sep * 0.7), ok = es.flatMap((e) => [e - sep, e + sep]).filter((t) => t >= a0 && t <= a1 && clearOf(t)); if (ok.length) to = ok.sort((p, q) => Math.abs(p - to) - Math.abs(q - to))[0]; }
      if (h2 < l2 || Math.abs(to - at) < 0.3) continue;
      // no new contact with a crossing line's end
      a[v] = to; b[v] = to; moved++;
    }
    if (!moved) break;
  }
}

/** Marks of cardinality and inheritance at the end of a line; they belong to the box, so they move with it. */
function crow(S, u) {
  for (const l of S.links) for (const [end, id] of [['tail', l.a], ['head', l.b]]) {
    const type = l[end]; if (!/^(one|many|zero-one|zero-many|one-many|inherit|aggregate|compose)$/.test(type) || !l.pts) continue;
    const p = end === 'head' ? [...l.pts].reverse() : l.pts, [x, y] = p[0], L = Math.hypot(p[1][0] - x, p[1][1] - y) || 1, ux = (p[1][0] - x) / L, uy = (p[1][1] - y) / L, s = Math.max(4.2, u * 0.42), P = (k, t) => `${(x + ux * k - uy * t).toFixed(2)} ${(y + uy * k + ux * t).toFixed(2)}`;
    const far = s * 1.9; let d = '', fill = null;
    const ring = (k, r) => { const [cx, cy] = P(k, 0).split(' ').map(Number); return `M${cx - r} ${cy}A${r} ${r} 0 1 0 ${cx + r} ${cy}A${r} ${r} 0 1 0 ${cx - r} ${cy}Z`; };
    if (type === 'one') d = `M${P(s * 1.05, s * 0.8)}L${P(s * 1.05, -s * 0.8)}`; else if (/many$/.test(type)) d = `M${P(0, s * 0.85)}L${P(s * 1.5, 0)}L${P(0, -s * 0.85)}`;
    if (type === 'one-many') d += `M${P(far, s * 0.8)}L${P(far, -s * 0.8)}`; if (type === 'zero-many') { d += ring(s * 2.15, s * 0.6); fill = S.T.paper; } if (type === 'zero-one') { d = `M${P(s * 0.9, s * 0.8)}L${P(s * 0.9, -s * 0.8)}` + ring(s * 1.95, s * 0.6); fill = S.T.paper; }
    if (type === 'inherit') { d = `M${P(0, 0)}L${P(s * 1.9, s)}L${P(s * 1.9, -s)}Z`; fill = S.T.paper; } if (type === 'aggregate' || type === 'compose') { d = `M${P(0, 0)}L${P(s * 1.3, s * 0.75)}L${P(s * 2.6, 0)}L${P(s * 1.3, -s * 0.75)}Z`; fill = type === 'compose' ? l.color : S.T.paper; }
    const node = S.nodes.get(id), it = S.path(d, { line: l.color, lw: l.lw, fill, z: 'node', name: { one: '1', many: 'N', 'one-many': '1..N', 'zero-many': '0..N', 'zero-one': '0..1', inherit: '상속', aggregate: '집합', compose: '합성' }[type] });
    it.g = node.g; it.foot = true;
  }
}

const hit = (a, b, m = 0) => a.x < b.x + b.w + m && b.x < a.x + a.w + m && a.y < b.y + b.h + m && b.y < a.y + a.h + m;
function labels(S, u, o) {
  const size0 = Math.min(Math.max(u * 0.86, S.u * 0.8), u * 0.95), boxes = S.items.filter((i) => !(i.free && i.k !== 'text') && ((i.k === 'box' && i.z >= 3 && !i.title) || i.k === 'text' || i.k === 'table' || (i.k === 'icon' && i.z >= 3) || (i.k === 'image' && i.z >= 3)) ).map((i) => (i.k === 'icon' ? { x: i.x, y: i.y, w: i.size, h: i.size } : inked(i)));
  const segs = []; for (const l of S.links) for (let k = 0; l.pts && k + 1 < l.pts.length; k++) { const [a, b] = [l.pts[k], l.pts[k + 1]]; segs.push({ l, k, a, b, x: Math.min(a[0], b[0]) - 0.6, y: Math.min(a[1], b[1]) - 0.6, w: Math.abs(a[0] - b[0]) + 1.2, h: Math.abs(a[1] - b[1]) + 1.2 }); }
  const lineHit = (r, s) => { if (!hit(r, s)) return false; if (Math.abs(s.a[0] - s.b[0]) < 0.1 || Math.abs(s.a[1] - s.b[1]) < 0.1) return true; for (let t = 0; t <= 24; t++) { const x = s.a[0] + (s.b[0] - s.a[0]) * t / 24, y = s.a[1] + (s.b[1] - s.a[1]) * t / 24; if (x > r.x && x < r.x + r.w && y > r.y && y < r.y + r.h) return true; } return false; };
  const placed = [], area = o.area || [S.m * 0.3, 0, S.w - S.m * 0.6, S.h], borders = edges(S);
  const todo = S.links.filter((l) => l.label && l.pts && !l.labelItem);
  todo.sort((a, b) => way(a) - way(b));
  function way(l) { return l.pts.reduce((s, p, i) => (i ? s + Math.hypot(p[0] - l.pts[i - 1][0], p[1] - l.pts[i - 1][1]) : 0), 0); }
  const look = S.T.s.label || { fill: S.T.paper, line: S.T.line };
  for (const l of todo) {
    const size = l.labelSize || size0, text = String(l.label), rows = text.split('\n'), px = size * 0.62, py = size * 0.16, sign = l.no ? size * 1.65 : l.sign ? size * 1.35 : 0, w = Math.max(...rows.map((t) => tx.width(t, size, true))) + 1 + 2 * px + sign, h = size * 1.3 * rows.length + 2 * py, whole = way(l); let best = null, run = 0; const pad = u * 0.3;
    for (const s of segs.filter((q) => q.l === l)) {
      const L = Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1]), hz = Math.abs(s.a[1] - s.b[1]) < Math.abs(s.a[0] - s.b[0]), slant = Math.min(Math.abs(s.a[1] - s.b[1]), Math.abs(s.a[0] - s.b[0])) > 1, need = (hz && !slant ? w : h) / 2, steps = Math.max(2, Math.ceil(L / 3)), end = s.k + 2 === l.pts.length;
      for (let k = 0; k <= steps; k++) {
        const t = k / steps, x = s.a[0] + (s.b[0] - s.a[0]) * t, y = s.a[1] + (s.b[1] - s.a[1]) * t, d = L * t, at = run + d;
        for (const side of [0, -1, 1]) { const near = o.above && side && !slant && L < (hz ? w : h) + u * 2.4, thin = near && hz ? px * 1.7 : 0; // in a short gap the word stands above its line or beside it, not on it
          const r = near ? (hz ? { x: x - w / 2 + thin / 2, y: side < 0 ? y - h - pad * 0.1 : y + pad * 0.1, w: w - thin, h } : { x: side < 0 ? x + pad * 0.3 : x - w - pad * 0.3, y: y - h / 2, w, h }) : side === 0 ? { x: x - w / 2, y: y - h / 2, w, h } : hz ? { x: x - w / 2, y: side < 0 ? y - h - pad * 0.5 : y + pad * 0.5, w, h } : { x: side < 0 ? x + pad : x - w - pad, y: y - h / 2, w, h };
          let c = side === 0 ? 0 : near ? (side < 0 ? 5 : 9) : slant ? 60 : side === 1 ? 74 : 70;
          // on the line there has to be line to see on both sides of the pill, more before an arrowhead
          if (side === 0) { const turn = (S.T.bend ?? 9) * S.u / 12, a0 = d - need - (s.k ? turn : 0), a1 = L - d - need - (end ? u * 0.55 : turn); const m = Math.min(a0, a1); const see = Math.min(u * 0.7, 9); if (m < see) c += 30 + (see - m) * 5; }
          const want = l.near === 'start' ? Math.min(need + u * 1.1, whole / 2) : l.near === 'end' ? whole - need - u * 1.6 : whole / 2; c += Math.abs(at - want) * (l.near ? 0.4 : 0.12) + (hz ? 0 : 2);
          if (hz && L < w && side && !near) c += 8 + (w - L) * 0.3;
          if (r.x < area[0] || r.x + r.w > area[0] + area[2] || r.y < area[1] || r.y + r.h > area[1] + area[3]) c += 300;
          for (const b of boxes) if (hit(r, b, 1)) c += 260; for (const b of placed) if (hit(r, b, 2)) c += 260;
          for (const q of segs) if (!(side === 0 && q === s) && lineHit({ x: r.x - 1, y: r.y - 1, w: r.w + 2, h: r.h + 2 }, q)) c += q.l === l ? 70 : 130; else if (q.l !== l && lineHit({ x: r.x - 7, y: r.y - 7, w: r.w + 14, h: r.h + 14 }, q)) c += 12;
          for (const b of borders) if (b.line && ((r.x <  b.x + b.w && r.x + r.w > b.x && ((r.y < b.y && r.y + r.h > b.y) || (r.y < b.y + b.h && r.y + r.h > b.y + b.h))) || (r.y < b.y + b.h && r.y + r.h > b.y && ((r.x < b.x && r.x + r.w > b.x) || (r.x < b.x + b.w && r.x + r.w > b.x + b.w))))) c += 14;
          if (!best || c < best.c) best = { c, r, at, side, x, y, whole, end: s.k > 0 && end };
        }
      }
      run += L;
    }
    const r = best.r; placed.push(r); l.labelAt = best; l.squeezed = best.c >= 28;
    // the label belongs to the box its piece of line hangs on: the last piece to the target, all others to the start
    const home = S.nodes.get(best.end || (l.pts.length === 2 && l.near === 'end') ? l.b : l.a); if (home.z >= 3 && !home.g) home.g = `${home.name || home.id}\u0000n${home.n}`;
    const old = S._g; S._g = home.z >= 3 ? home.g : null; l.labelItem = S.box(null, r.x, r.y, r.w, h, { ...look, lw: S.T.lw * 0.8, shape: 'pill', ...(best.side ? { fill: null, line: null } : {}), pad: [sign, 0, 0, 0], text: rows.map((t) => ({ t, size, bold: true, lh: size * 1.3, color: l.labelColor || look.color || S.T.ink, nowrap: true })), z: 'node', name: `글: ${text}` }); if (l.no) { const q = size * 1.32; l.signItem = S.box(null, r.x + px * 0.45, r.y + (h - q) / 2, q, q, { shape: 'circle', fill: S.T.dark || contrast('#FFFFFF', l.color) >= 3.5 ? l.color : S.T.mix(l.color, S.T.ink, 0.45), line: null, pad: 0, text: [{ t: String(l.no), size: size * 0.82, bold: true, color: S.T.dark ? S.T.on(l.color) : '#FFFFFF', nowrap: true }], z: 'node', name: `순서 ${l.no}` }); l.signItem.ofLink = l; } else if (sign) { l.signItem = S.icon(l.sign, r.x + px * 0.85, r.y + (h - size * 1.2) / 2, size * 1.2, l.signColor || l.color, { lw: size * 0.13 }); if (l.signItem) l.signItem.ofLink = l; } S._g = old; l.labelItem.ofLink = l; if (best.c >= 260) S.say(`연결선 글 '${text}'(${l.a} → ${l.b})의 자리가 좁습니다.`);
  }
}
module.exports = { route, rimPoint, clean };
