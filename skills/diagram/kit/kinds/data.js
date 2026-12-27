// Data and software: ERD, class diagram, sequence, git branches.
const { outline, flat, links, join } = require('../read.js');
const { flowchart } = require('../flow.js');
const { corner } = require('../nest.js');
const think = require('../think.js');
const { guess } = require('../shapes.js');
const { snug } = require('../parts.js');
const { bounds, parse } = require('../shapes.js');
const tx = require('../text.js');

/** One column line: "*회원ID bigint", "등급ID > 회원등급", "쿠폰ID > 쿠폰 {1:1}", "이메일 | varchar(120)". */
function column(n) {
  let s = n.label, to; const m = /^(.*?)\s*>\s*(.+?)\s*$/.exec(s); if (m) { s = m[1]; to = m[2]; }
  let type = n.cells[0] || ''; if (!type) { const t = /^(\S+)\s+((?:var|n|nvar)?char.*|big.*|small.*|tiny.*|int.*|num.*|dec.*|date.*|time.*|text|clob|blob|bool.*|json.*|uuid|serial.*|float.*|double.*|enum.*|number.*)$/i.exec(s); if (t) { s = t[1]; type = t[2]; } }
  return { uk: !!(n.uk || n.unique), name: s.trim(), type, pk: !!(n.focus || n.pk), fk: to, one: !!(n['1'] != null || n.one || /1:1/.test(Object.keys(n).join())) };
}
/** tables: outline "표 > 컬럼" or "영역 > 표 > 컬럼"; or the result of sql(text). relations: extra links "A > B". types: false hides the types. */
function erd(S0, spec) {
  const { page } = require('../index.js'), tree = Array.isArray(spec.tables) && spec.tables[0] && spec.tables[0].columns ? null : outline(spec.tables), grouped = tree && tree.some((n) => n.children.some((c) => c.children.length));
  const all = tree ? (grouped ? tree.flatMap((g) => g.children.map((t) => ({ ...t, area: g.label }))) : tree).map((t) => ({ id: t.id, name: t.label, note: t.cells.join(' '), area: t.area, focus: t.focus, columns: t.children.map(column) })) : spec.tables.map((t) => ({ id: t.name, ...t })), areas = [...new Set(all.map((t) => t.area).filter(Boolean))], there = new Set(all.flatMap((t) => [t.name, t.id]));
  for (const t of all) for (const c of t.columns) if (c.fk && !there.has(c.fk)) c.fk = [c.fk.replace(/\.[^.]*$/, ''), c.fk.split(/[.\s]/)[0]].find((k) => there.has(k)) || c.fk; // '> 회원.회원ID' names the column too
  think.erd(S0, all, links(spec.relations));
  if (!areas.length && all.length > 32 && spec.split !== false) { areas.push(...cluster(all)); S0.say(`표가 ${all.length}개라 서로 많이 이어진 것끼리 ${areas.length}쪽으로 나누고 첫 쪽에 전체를 그렸습니다. 업무 영역이 있으면 tables에 '영역 > 표 > 컬럼'으로 적으세요. 한 장으로 그리려면 split: false.`); }
  const big = spec.split ?? (all.length > 32 && areas.length > 1), around = (a) => { const own = all.filter((t) => t.area === a); return new Set([...own, ...own.flatMap((t) => t.columns.map((c) => all.find((q) => c.fk && (q.name === c.fk || q.id === c.fk))).filter(Boolean))]).size; }, where = spec.page || ((big ? Math.max(...areas.map(around)) <= 9 : all.length <= 8) ? 'slide' : 'a3-wide'); if (!big) {
    const P = page(S0, { ...spec, page: where }); sheet(P, P.spec, all, areas); const b = [...P.nodes.values()], y0 = Math.min(...b.map((n) => n.y)), y1 = Math.max(...b.map((n) => n.y + n.h)), used = (y1 - y0) / P.area.h; P.advice.push(...S0.advice); if (used > 0.84) return P;
    const Q = page(S0, { ...spec, page: where, _row: Math.min(1.75, 1.32 * 0.95 / used) }); Q.keep = P.places; sheet(Q, Q.spec, all, areas); Q.advice.push(...S0.advice); return (Q.judged ?? 0) <= (P.judged ?? 0) + 400 && Q.k > P.k * 0.95 ? Q : P; // room left above and below: the rows get more air
  }
  // an overview of the areas, then one page for each, with the tables of other areas it refers to as grey names
  const name = new Map(all.flatMap((t) => [[t.name, t], [t.id, t]])), refs = all.flatMap((t) => t.columns.filter((c) => c.fk && name.has(c.fk)).map((c) => [t, name.get(c.fk)])), P0 = page(S0, { ...spec, page: where, subtitle: spec.subtitle || `${areas.length}개 영역, 표 ${all.length}개` }), T = P0.T, count = new Map(); for (const [a, b] of refs) if (a.area !== b.area) { const k = `${a.area}\u0000${b.area}`; count.set(k, (count.get(k) || 0) + 1); }
  P0.advice.push(...S0.advice); P0.expect(areas, all.map((t) => t.name)); const w = (f) => Math.max(P0.u * f * 11, ...areas.map((a) => tx.width(a, P0.u * f, true) + P0.u * f * 4)), list = (a) => all.filter((t) => t.area === a), text = (a) => list(a).map((t) => t.name).join(', ');
  const tall = (f) => Math.max(...areas.map((a) => tx.layout([{ t: text(a), size: P0.u * f * 0.84, lh: P0.u * f * 1.2 }], w(f) - P0.u * f * 1.6).h)) + P0.u * f * 3.2;
  flowchart(P0, { nodes: areas.map((a) => ({ id: a, size: (f) => [w(f), tall(f)], draw: (P, x, y, bw, h, f) => { const u = P.u * f, c = T.hue(areas.indexOf(a)), face = P.look('card'); P.group(a, () => { P.box(a, x, y, bw, h, { ...face, align: 'left', valign: 'top', pad: [u * 0.8, u * 2.6, u * 0.8, 0], text: [{ t: text(a), size: u * 0.84, lh: u * 1.2, color: T.sub }], name: a }); const i = T.r ? u * 0.28 : 0; P.box(null, x + i, y + i, bw - 2 * i, u * 2, { fill: T.rule ? null : c.soft, line: null, r: Math.max(0, T.r * u / 12 - i), align: 'left', pad: [u * 0.55, 0, u * 0.4, 0], text: [{ runs: [{ t: a, bold: true, size: u, color: c.text }, { t: `  표 ${list(a).length}개`, size: u * 0.84, color: T.sub }], size: u }], name: a }); }); } })), edges: [...count].map(([k, n]) => { const [a, b] = k.split('\u0000'); return { a, b, ...P0.way('side'), label: n > 1 ? `${n}` : undefined }; }), order: false, gap: (f) => [P0.u * f * 3, P0.u * f * 2], inside: [P0.area.x - P0.u, P0.area.y - P0.u * 0.4, P0.area.w + 2 * P0.u, P0.area.h + P0.u * 0.8] });
  return [P0, ...areas.map((a) => { const own = list(a), far = [...new Set(refs.flatMap(([p, q]) => (p.area === a && q.area !== a ? [q] : [])))].map((t) => ({ ...t, columns: [], note: t.area, far: true, area: undefined, note2: t.area })), P = page(S0, { ...spec, page: where, _many: areas.length > 4, title: `${spec.title ? `${spec.title}: ` : ''}${a}`, subtitle: `표 ${own.length}개${far.length ? `, 회색은 다른 영역의 표 ${far.length}개` : ''}` }); sheet(P, { ...P.spec, relations: undefined }, [...own.map((t) => ({ ...t, hue: areas.indexOf(a), area: undefined })), ...far], []); return P; })];
}
/** Tables without areas: those that refer to each other most go together, up to 14 on a page; each group is named after its busiest table. Sets t.area, returns the names. */
function cluster(all) {
  const name = new Map(all.flatMap((t) => [[t.name, t], [t.id, t]])), sets = new Map(all.map((t) => [t, new Set([t])])), refs = all.flatMap((t) => t.columns.filter((c) => c.fk && name.has(c.fk) && name.get(c.fk) !== t).map((c) => [t, name.get(c.fk)])), busy = (t) => refs.filter((r) => r.includes(t)).length, join = (p, q) => { for (const t of q) { p.add(t); sets.set(t, p); } };
  for (;;) { const links = new Map(); for (const [a, b] of refs) { const p = sets.get(a), q = sets.get(b); if (p === q || p.size + q.size > 14) continue; const list = [...new Set(sets.values())], k = [p, q].sort((x, y) => list.indexOf(x) - list.indexOf(y)), key = `${list.indexOf(k[0])} ${list.indexOf(k[1])}`, e = links.get(key) || { p: k[0], q: k[1], n: 0 }; e.n++; links.set(key, e); } const best = [...links.values()].sort((x, y) => y.n / (y.p.size * y.q.size) - x.n / (x.p.size * x.q.size) || x.p.size + x.q.size - y.p.size - y.q.size)[0]; if (!best) break; join(best.p, best.q); }
  for (;;) { const small = [...new Set(sets.values())].sort((p, q) => p.size - q.size); if (small.length < 2 || small[0].size + small[1].size > 14) break; join(small[0], small[1]); } // what is left over shares a page
  return [...new Set(sets.values())].map((set) => { const hub = [...set].sort((a, b) => busy(b) - busy(a))[0], area = set.size > 1 ? `${hub.name} 외 ${set.size - 1}개` : hub.name; for (const t of set) t.area = area; return area; });
}
function sheet(S, spec, tables, areas) {
  const T = S.T, grouped = areas.length > 1, hue = (t) => (t.hue != null ? T.hue(t.hue) : t.far ? T.hue('gray') : areas.length ? T.hue(areas.indexOf(t.area)) : T.hue('gray')), byName = new Map(tables.flatMap((t) => [[t.name, t], [t.id, t]]));
  const types = spec.types !== false && tables.some((t) => t.columns.some((c) => c.type)), marks = spec.marks !== false, way = S.way('side'), lw = way.lw;
  const edges = []; for (const t of tables) t.columns.forEach((c, i) => { if (!c.fk) return; const to = byName.get(c.fk); if (!to) { S.say(`'${t.name}.${c.name}'이 가리키는 표 '${c.fk}'이(가) 없습니다.`); return; } if (to === t) { c.self = true; return; } edges.push({ a: t.id, b: to.id, row: i, one: c.one || (c.pk && t.columns.filter((q) => q.pk).length === 1) }); });
  for (const l of join(S, links(spec.relations), new Map([...byName].map(([k, t]) => [k, t.id])), 'tables')) edges.push({ a: byName.get(l.a)?.id ?? l.a, b: byName.get(l.b)?.id ?? l.b, row: 0, label: (l.label || '').replace(/^1:1\s*/, '') || undefined, one: /^1:1/.test(l.label || ''), many: l.both });
  S.expect(tables.map((t) => [t.name, ...t.columns.map((c) => c.name)]), areas);
  // the marks explained at the upper right: bar = one, ring = may be none, foot = many
  const n2 = (v) => v.toFixed(2), bar = (x, y, s) => `M${n2(x - s)} ${n2(y - s * 0.9)}V${n2(y + s * 0.9)}`, ring = (x, y, s) => `M${n2(x - s * 2.8)} ${n2(y)}A${n2(s * 0.6)} ${n2(s * 0.6)} 0 1 0 ${n2(x - s * 1.6)} ${n2(y)}A${n2(s * 0.6)} ${n2(s * 0.6)} 0 1 0 ${n2(x - s * 2.8)} ${n2(y)}Z`, foot = (x, y, s) => `M${n2(x)} ${n2(y - s * 0.9)}L${n2(x - s * 1.5)} ${n2(y)}L${n2(x)} ${n2(y + s * 0.9)}`;
  const key = [{ label: '하나', stroke: way.color, lw, mark: bar }, { label: '없거나 하나', stroke: way.color, lw, mark: (x, y, s) => bar(x, y, s) + ring(x, y, s) }, { label: '없거나 여럿', stroke: way.color, lw, mark: (x, y, s) => foot(x, y, s) + ring(x, y, s) }].filter((_, i) => edges.some((e) => (i === 0 ? !e.many : i === 1 ? e.one : e.many || !e.one))), up = marks && spec.legend !== false && corner(S, key); if (grouped && spec.legend !== false) { S.spec = { ...S.spec, legendAt: 'bottom' }; S.legend(areas.map((a, i) => ({ label: a, color: i, fill: T.print ? T.paper : T.rule || T.dark ? T.hue(i).mid : T.hue(i).text, shape: 'round' }))); if (T.print) tables = tables.map((t) => ({ ...t, note: [t.area, t.note].filter(Boolean).join(', ') })); }
  const dim = (t, f) => { const u = S.u * f, r = u * (spec._row || 1.32), sz = u * 0.86, key = u * (t.columns.some((c) => c.pk && c.fk) ? 3.1 : 1.7), name = Math.max(...t.columns.map((c) => tx.width(c.name, sz, c.pk)), 0), ty = types ? Math.max(...t.columns.map((c) => tx.width(c.type, u * 0.82)), 0) + u * 0.8 : 0; return { u, r, sz, key, head: u * 2.05, w: Math.max(u * 1.5 + key + name + ty, tx.width(t.name, u * 0.98, true) + (t.note ? tx.width(t.note, u * 0.82) + u : 0) + u * 2) }; };
  const wide = (f) => Math.max(S.u * f * 9, ...tables.map((t) => dim(t, f).w)), rowsOf = (t) => (t.far ? 0 : Math.max(1, t.columns.length));
  const draw = (t) => (P, x, y, w, h, f) => {
    const d = dim(t, f), u = d.u, c = hue(t), card = P.look('card'), inset = T.r ? u * 0.28 : 0; t.box = [x, y, w, h, d];
    P.group(t.name, () => {
      P.box(t.id, x, y, w, h, { ...card, line: T.dark ? card.line : T.mix(T.line, T.ink, 0.12), align: 'left', valign: 'top', pad: [u * 0.75, d.head + u * 0.42, u * 0.6, 0], text: t.columns.map((q) => ({ size: d.sz, lh: d.r, bold: q.pk, color: T.ink, cells: [{ t: q.pk && q.fk ? 'PK FK' : q.pk ? 'PK' : q.fk ? 'FK' : q.uk ? 'UK' : '', x: 0, size: u * 0.74, bold: true, color: q.pk ? c.text : T.sub }, { t: q.name, x: d.key }, ...(types && q.type ? [{ t: q.type, x: w - u * 1.35, align: 'right', size: u * 0.82, bold: false, color: T.sub }] : [])] })), name: t.name });
      const head = t.focus ? P.look('focus') : T.rule ? { fill: null, line: null, color: c.text } : t.far || T.dark || T.print ? { fill: c.soft, line: null, color: c.text } : areas.length || t.hue != null ? { fill: c.text, line: null, color: T.on(c.text) } : { fill: T.deep, line: null, color: T.on(T.deep) };
      P.box(null, x + inset, y + inset, w - 2 * inset, d.head - inset, { ...head, r: Math.max(0, T.r * u / 12 - inset), align: 'left', pad: [u * 0.75 - inset, 0, u * 0.6, 0], text: [{ runs: [{ t: t.name, bold: true, size: u * 0.98 }, t.note && { t: `  ${t.note}`, size: u * 0.82, color: head.color === c.text ? T.sub : head.color }].filter(Boolean), size: u * 0.98, color: head.color }], name: `${t.name} 이름` });
      if (T.rule) P.path(`M${x} ${y + d.head}H${x + w}`, { line: c.base, lw: 1.4, name: '괘선' });
    });
  };
  const at = (e) => (P) => { const t = tables.find((q) => q.id === e.a), b = P.nodes.get(e.a), d = t.box[4], y = b.y + d.head + d.u * 0.42 + d.r * (e.row + 0.5); return [{ side: 'left', x: b.x, y }, { side: 'right', x: b.x + b.w, y }]; };
  // the end that is referred to lands on the name or the key row, or on the upper or lower edge, which mean the table; an ordinary row only when all of that is taken
  const to = (e) => (P) => { const t = tables.find((q) => q.id === e.b), b = P.nodes.get(e.b), d = t.box[4], u = d.u, pk = Math.max(0, t.columns.findIndex((c) => c.pk)), key = d.head + u * 0.42 + d.r * (pk + 0.5), out = [], side = (y, cost) => { if (y > u * 0.5 && y < b.h - u * 0.5) out.push({ side: 'left', x: b.x, y: b.y + y, cost }, { side: 'right', x: b.x + b.w, y: b.y + y, cost }); };
    side(key, 0); side(d.head * 0.55, 2); side(key - u * 0.95, 8); side(d.head * 0.55 - u * 0.5, 9); side(key + u * 0.5, 9); for (const k of [0, 1, -1, 2, -2, 3, -3]) { const x = b.x + b.w / 2 + k * u * 1.7; if (x > b.x + u * 1.2 && x < b.x + b.w - u * 1.2) out.push({ side: 'top', x, y: b.y, cost: 10 + Math.abs(k) }, { side: 'bottom', x, y: b.y + b.h, cost: 14 + Math.abs(k) }); }
    if (!t.far) for (let i = 0; i < t.columns.length; i++) if (i !== pk) side(d.head + u * 0.42 + d.r * (i + 0.5), 150); return out; };
  // neighbours in a row stand so much higher or lower that the line from key to key is straight
  const shift = (g, f) => {
    const out = new Map(), rowY = (t, i) => { const d = dim(t, f); return t.columns.length ? d.head + d.u * 0.42 + d.r * (i + 0.5) : d.head * 0.55; }, keyY = (t) => rowY(t, Math.max(0, t.columns.findIndex((c) => c.pk))), lines = new Map(); for (const t of tables) { const k = g.r[t.id]; if (!lines.has(k)) lines.set(k, []); lines.get(k).push(t); }
    for (const list of lines.values()) { list.sort((a, b) => g.c[a.id] - g.c[b.id]); let run = [], y = 0; const close = () => { const least = Math.min(...run.map(([, v]) => v)); for (const [t, v] of run) out.set(t.id, v - least); run = []; y = 0; };
      list.forEach((t, i) => { const p = list[i - 1], e = p && edges.find((q) => !q.label && ((q.a === p.id && q.b === t.id) || (q.a === t.id && q.b === p.id))); if (p) { if (e) y += e.a === p.id ? rowY(p, e.row) - keyY(t) : keyY(p) - rowY(t, e.row); else close(); } run.push([t, y]); }); close(); } return out; };
  // a table that refers to itself: a small loop on the side that faces the edge of the page, where fewer lines are
  const selfs = tables.flatMap((t) => t.columns.flatMap((c, i) => (c.self ? [{ a: t.id, b: t.id, color: way.color, lw, head: marks ? 'zero-one' : 'arrow', tail: marks ? 'zero-many' : 'none', get points() { const [x, y, w, , d] = t.box || [0, 0, 0, 0, dim(t, 1)], y1 = y + d.head + d.u * 0.42 + d.r * (i + 0.5), left = x + w / 2 < S.w / 2 - 1, e = left ? x : x + w, o = left ? x - d.u * 2 : x + w + d.u * 2; return [[e, y1], [o, y1], [o, y + d.head * 0.5], [e, y + d.head * 0.5]]; } }] : [])));
  // areas are shown by the colour of the name bar, not by fields: tables stand where their lines are short
  const outer = S.area, side = S.u * 1.5; Object.defineProperty(S, 'area', { configurable: true, get: () => ({ x: outer.x + side, y: outer.y + S.u * 0.9, w: outer.w - 2 * side, h: outer.h - S.u * 3 }) }); // a lane all round, clear of title and legend
  flowchart(S, {
    nodes: tables.map((t) => ({ id: t.id, size: (f) => [wide(f), t.far ? dim(t, f).head + S.u * f * 0.28 : dim(t, f).head + S.u * f * (0.42 + 0.5) + dim(t, f).r * rowsOf(t)], draw: draw(t) })),
    edges: edges.map((e) => ({ a: e.a, b: e.b, label: e.label, color: way.color, lw, head: marks ? (e.many ? 'zero-many' : 'one') : 'arrow', tail: marks ? (e.one ? 'zero-one' : 'zero-many') : 'none', ports: at(e), portsTo: to(e) })).concat(selfs),
    order: false, gap: (f) => [S.u * f * 3.6, S.u * f * 2.4], clear: 1.45, evenPorts: false, tops: true, shift, fmax: 1.05, fmin: 0.4, loose: true, tries: spec._many ? 4 : tables.length <= 30 ? 16 : 6, search: spec._many ? 6 : undefined, best: spec._many ? 2 : undefined, full: 120, sep: tables.length > 18 ? undefined : 0.95, areas: grouped ? { k: 4, seq: 9, of: Object.fromEntries(tables.map((t) => [t.id, t.area])) } : undefined, inside: [outer.x, outer.y + 2, outer.w, outer.h - S.u * 1.4],
  });
  if (spec.counts !== false && marks) counts(S, way.color);
  if (up) up();
}
/** 1 and N beside the marks at both ends, where the line leaves the table; on the side that is free. */
function counts(S, color) {
  const T = S.T, u = S.u * (S.k || 1), size = u * 0.84, taken = S.items.filter((i) => (i.k === 'box' && i.z >= 3) || i.foot).map((i) => (i.foot ? bounds(parse(i.d)) : [i.x, i.y, i.x + i.w, i.y + i.h])), segs = S.links.flatMap((l) => (l.pts || []).slice(1).map((p, i) => [l.pts[i], p])), hit = (r) => taken.some((t) => r[0] < t[2] && r[2] > t[0] && r[1] < t[3] && r[3] > t[1]) || segs.some(([a, b]) => Math.min(a[0], b[0]) < r[2] && Math.max(a[0], b[0]) > r[0] && Math.min(a[1], b[1]) < r[3] && Math.max(a[1], b[1]) > r[1]);
  for (const l of S.links) if (l.pts) for (const [mark, id, p] of [[l.tail, l.a, l.pts], [l.head, l.b, [...l.pts].reverse()]]) {
    const t = /many/.test(mark) ? 'N' : /one/.test(mark) ? '1' : null; if (!t) continue; const [a, b] = p, dx = Math.sign(Math.round(b[0] - a[0])), dy = Math.sign(Math.round(b[1] - a[1])), w = tx.width(t, size, true), h = size * 0.78; let best = null; // as high as a figure really is: it fits between two rows
    for (const d of [u * 0.35, u * 1.5, u * 2.4]) for (const s of [-1, 1]) { const x = dx ? (dx > 0 ? a[0] + d : a[0] - d - w) : s < 0 ? a[0] + u * 0.6 : a[0] - u * 0.6 - w, y = dx ? (s < 0 ? a[1] - h - u * 0.42 : a[1] + u * 0.42) : dy > 0 ? a[1] + d * 0.8 : a[1] - d * 0.8 - h, r = [x, y, x + w, y + h]; if (!best && !hit(r)) best = r; }
    if (!best) continue; taken.push(best); const it = S.text(best[0], best[1] + h / 2 - size * 0.62, [{ t, size, lh: size * 1.24, bold: true, color: T.mix(color, T.ink, 0.45) }], { name: `관계 ${t}` }).item; it.g = S.nodes.get(id).g;
  }
}

/** members: outline "클래스 | <<interface>> > +필드: 타입, +메서드()". links: "A ..|> B" inherit etc. through {type:…} or words: "Dog extends Animal", "Order has Item", "A uses B". */
function classes(S, spec) {
  const T = S.T, list = outline(spec.classes).map((n) => ({ ...n, kind: n.cells.join(' '), attrs: n.children.filter((c) => !/\(/.test(c.label)), ops: n.children.filter((c) => /\(/.test(c.label)) }));
  const W = { extends: ['inherit'], implements: ['inherit', true], has: [null, false, 'aggregate'], owns: [null, false, 'compose'], uses: ['open', true] }, edges = [];
  for (const l of String(spec.links || '').split('\n').map((q) => q.trim()).filter(Boolean)) { const m = /^(\S+)\s+(extends|implements|has|owns|uses)\s+([^:]+?)(?::\s*(.+))?$/.exec(l); if (m) { const [head, dash, tail] = W[m[2]]; for (const b of m[3].split(/\s*,\s*/)) edges.push({ a: m[1], b, head: head || 'none', tail: tail || 'none', dash, label: m[4] }); } else for (const e of links(l)) edges.push({ a: e.a, b: e.b, head: e.plain ? 'none' : 'open', dash: e.dash, label: e.label }); }
  edges.splice(0, edges.length, ...join(S, edges, new Map(list.flatMap((c) => [[c.label, c.id], [c.id, c.id]])), 'classes'));
  S.expect(list.map((c) => [c.label, ...c.children.map((q) => q.label)]));
  const u0 = (f) => S.u * f, w = (c, f) => { const u = u0(f); return Math.max(u * 9, tx.width(c.label, u, true) + u * 2, ...c.children.map((q) => tx.width(q.label, u * 0.82) + u * 1.6)); }, h = (c, f) => u0(f) * ((c.kind ? 3.1 : 2.2) + (c.attrs.length ? 0.7 + c.attrs.length * 1.3 : 0) + (c.ops.length ? 0.7 + c.ops.length * 1.3 : 0));
  flowchart(S, {
    nodes: list.map((c) => ({ id: c.id, size: (f) => [Math.max(...list.map((q) => w(q, f))), h(c, f)], draw: (P, x, y, bw, bh, f) => { const u = u0(f), face = P.look('card'), hd = u * (c.kind ? 3.1 : 2.2), inset = T.r ? u * 0.28 : 0; P.group(c.label, () => {
      P.box(c.id, x, y, bw, bh, { ...face, align: 'left', valign: 'top', pad: [u * 0.8, hd + u * 0.35, u * 0.5, 0], text: [...c.attrs, ...c.ops].map((q, i) => ({ t: q.label, size: u * 0.82, lh: u * 1.3, color: T.ink, gap: i === c.attrs.length && i ? u * 0.7 : 0, nowrap: true })), name: c.label });
      const top = c.focus ? P.look('focus') : { fill: T.rule ? null : T.s.decision.fill, line: null, color: T.s.decision.color }; P.box(null, x + inset, y + inset, bw - 2 * inset, hd - inset, { ...top, r: Math.max(0, T.r * u / 12 - inset), text: [c.kind && { t: c.kind, size: u * 0.74, color: c.focus ? top.color : T.sub }, { t: c.label, size: u, bold: true, color: top.color }], name: `${c.label} 이름` });
      if (c.attrs.length && c.ops.length) P.path(`M${x + u * 0.8} ${y + hd + u * (0.7 + c.attrs.length * 1.3)}H${x + bw - u * 0.8}`, { line: T.line, lw: 0.8, name: '구분선' });
    }); } })),
    edges: edges.map((e) => (e.head === 'inherit' ? { ...e, a: e.b, b: e.a, head: e.tail, tail: 'inherit' } : e)).map((e) => ({ ...S.way(e.dash ? 'back' : 'main'), lw: S.way('main').lw * 0.72, color: S.way('main').color, ...e, dash: e.dash ? 'dash' : undefined })), flow: 'down', order: true, up: true, gap: (f) => [u0(f) * 3.4, u0(f) * 2.2], clear: 1.5, loose: true, fmin: 0.45,
  });
}

/** actors: "id = 이름 | 설명 {icon:…}" lines; steps: "a > b: 글", "a ..> b: 응답", "a > a: 자기 처리", "== 단계 이름", "note a: 글", "alt 조건" … "else 조건" … "end" (also loop, opt). */
function sequence(S0, spec) {
  // one page: a slide, a wide sheet, or an upright sheet when there are many steps
  if (spec.pages > 1 && !spec._from) return halves(S0, spec);
  const S = S0; if (!spec.page && !spec._tried) { const { page } = require('../index.js'), at = (where) => { const P = page(S0, { ...spec, page: where, _tried: true }); sequence(P, P.spec); return P; }, P = at('slide'); if (P.lettering >= 8.6) return P; const W = at('a4-wide'); if (W.lettering >= 7.3) return W; const Q = at('a4'), R = Q.lettering > W.lettering * 1.05 ? Q : W; R.say('단계가 많습니다. 발표용으로는 pages: 2가 가로 두 장으로 나눕니다.'); return R; }
  const T = S.T, who = outline(spec.actors), id = new Map(who.flatMap((n) => [[n.id, n.id], [n.label, n.id]])), steps = []; let num = spec._from || 0;
  for (let l of (Array.isArray(spec.steps) ? spec.steps : String(spec.steps).split('\n'))) {
    l = l.trim(); if (!l) continue; let m;
    if ((m = /^==\s*(.+?)\s*(?:==)?$/.exec(l))) steps.push({ k: 'part', t: m[1] }); else if ((m = /^wait(?:\s*:)?\s+(.+)$/i.exec(l))) steps.push({ k: 'wait', t: m[1] }); else if ((m = /^note\s+([^:]+):\s*(.+)$/i.exec(l))) steps.push({ k: 'note', a: id.get(m[1].trim()) ?? m[1], t: m[2] });
    else if ((m = /^(alt|loop|opt|par)\s+(.+)$/i.exec(l))) steps.push({ k: 'open', kind: m[1].toLowerCase(), t: m[2].replace(/^\[|\]$/g, '') }); else if ((m = /^else\s*(.*)$/i.exec(l))) steps.push({ k: 'else', t: m[1] }); else if (/^end$/i.test(l)) steps.push({ k: 'close' });
    else for (const e of join(S, links(l), id, 'actors')) { steps.push({ k: 'msg', ...e, a: id.get(e.a), b: id.get(e.b), n: ++num }); }
  }
  if (spec.wait) S.say('기다림은 단계 사이에 한 줄로 적습니다: wait 24시간 안에 링크를 누를 때까지'); if (!spec._half) think.sequence(S, who, steps); if (who.some((q) => q.icon)) for (const n of who) n.icon = n.icon || guess(n.label) || 'box';
  S.expect(who.map((n) => [n.label, ...n.cells]), steps.map((s) => s.t || s.label)); const A = S.area, N = who.length, x = {}, numbered = spec.numbers !== false;
  let f = 1.15, H, u, gap; const icons = who.some((n) => n.icon), wrapW = (s, g) => (s.a === s.b ? g * 0.8 : Math.max(1, Math.abs(who.findIndex((n) => n.id === s.a) - who.findIndex((n) => n.id === s.b))) * g - u * 1.6);
  // words stay in the gap beside the sender when they fit there in two lines, so that no life line runs through them
  const span = (s) => { if (s.a === s.b) return wrapW(s, gap); const k = numbered ? u * 1.7 : 0, one = gap - u * 1.7, w = wrapW(s, gap); return w > one + 1 && tx.wrap(s.label || '', one - k, u * 0.9).length <= 2 ? one : w; }, rows = (s) => { const k = numbered ? u * 1.7 : 0; return s.k === 'msg' ? tx.wrap(s.label || '', span(s) - k, u * 0.9).length : 1; }, size = (s) => (s.k === 'msg' ? u * (s.a === s.b ? 2.2 : 0.85) + rows(s) * u * 1.2 : s.k === 'part' ? u * 2.6 : s.k === 'wait' ? u * 2.7 : s.k === 'note' ? u * 2.5 : s.k === 'close' ? u * 1.15 : u * 2.5);
  for (;; f -= 0.05) { u = S.u * f; const hw = Math.max(...who.map((n) => Math.max(tx.width(n.label, u, true), ...n.cells.map((c) => tx.width(c, u * 0.78))) + u * (icons ? 4 : 2))); gap = (A.w - hw) / Math.max(1, N - 1); H = u * (who.some((n) => n.cells.length) ? 3.3 : 2.5) + steps.reduce((a, s) => a + size(s), 0) + u * 2.2; if ((H <= A.h && hw <= gap - u * 0.8) || f <= 0.45) break; }
  S.lettering = u * 0.9; gap = Math.min(gap, u * 26); const hw = Math.min(u * 15, Math.max(u * 8, ...who.map((n) => Math.max(tx.width(n.label, u, true), ...n.cells.map((c) => tx.width(c, u * 0.78))) + u * (icons ? 4 : 2)))), hh = u * (who.some((n) => n.cells.length) ? 3.3 : 2.5), x0 = A.x + (A.w - gap * (N - 1)) / 2, air = Math.min((A.h - H) / Math.max(1, steps.length), u * 1.1); if (f <= 0.45) S.say('단계가 많아 글씨가 작습니다. page를 a4나 a3로 바꾸거나 나누세요.');
  // what goes wrong has a colour of its own: the branch, its band and its lines
  { const on = []; for (const s of steps) { if (s.k === 'open') { s.bad = BAD.test(s.t); on.push(s.bad); } else if (s.k === 'else') { s.bad = BAD.test(s.t); on[on.length - 1] = s.bad; } else if (s.k === 'close') on.pop(); else s.bad = on.some(Boolean); } }
  const red = T.print ? null : T.hue(4); let y = A.y + hh + u * 1.1; const lines = [], open = [], frames = [], act = [], from = {};
  for (const s of steps) { s.y = y; y += size(s) + air; if (s.k === 'open') { open.push({ s, cuts: [], who: new Set(), deep: open.length }); } else if (s.k === 'else') open[open.length - 1]?.cuts.push(s); else if (s.k === 'close') { const o = open.pop(); if (o) { o.end = s.y + u * 0.45; frames.push(o); if (open.length) o.who.forEach((w) => open[open.length - 1].who.add(w)); } } else if (s.k === 'msg') open.forEach((o) => { o.who.add(s.a); o.who.add(s.b); }); }
  const bottom = y + u * 0.4; who.forEach((n, i) => { x[n.id] = x0 + i * gap; });
  who.forEach((n, i) => { const X = x[n.id], face = S.look(n.focus ? 'focus' : 'card'); S.path(`M${X} ${A.y + hh}V${bottom}`, { line: T.mix(T.line, T.sub, 0.35), lw: 1, z: 'area', name: `${n.label} 생명선` }); S.group(n.label, () => { S.box(n.id, X - hw / 2, A.y, hw, hh, { ...face, align: n.icon ? 'left' : 'center', pad: n.icon ? [u * 2.9, 0, u * 0.4, 0] : u * 0.4, text: [{ t: n.label, size: u, bold: true, color: face.color || T.ink }, ...n.cells.map((c) => ({ t: c, size: u * 0.82, color: face.color || T.sub }))], name: n.label }); if (n.icon) { const k = u * 1.9, ty = A.y + hh / 2 - k / 2, tl = T.s.tile; if (tl.fill && !n.focus) S.box(null, X - hw / 2 + u * 0.6, ty, k, k, { fill: tl.fill, line: null, r: T.r * 0.7 * u / 12, name: '아이콘 바탕' }); const q = k * 0.68; S.icon(n.icon, X - hw / 2 + u * 0.6 + (k - q) / 2, ty + (k - q) / 2, q, face.color || tl.color); } }); void i; });
  // time a participant is at work: from the request to its answer
  // it ends with the answer, or with the last thing done before a wait or before the same one asks again
  let stack = {}; const saved = [], last = {}, stop = (w) => { if (stack[w] != null && last[w] > stack[w] + 1) act.push([w, stack[w], last[w]]); delete stack[w]; };
  for (const s of steps) if (s.k === 'open') saved.push({ ...stack }); else if (s.k === 'close') saved.pop(); else if (s.k === 'wait') { Object.keys(stack).forEach(stop); for (const q of saved) for (const w of Object.keys(q)) delete q[w]; } else if (s.k === 'else') { const was = saved[saved.length - 1] || {}; for (const w of Object.keys(stack)) if (!(w in was)) stop(w); stack = Object.fromEntries(Object.keys(was).map((w) => [w, stack[w] ?? s.y + u * 1.9])); }
    else if (s.k === 'msg' && s.a !== s.b) { const Y = s.y + rows(s) * u * 1.2 + u * 0.25; if (s.dash) { last[s.a] = Y; if (stack[s.a] != null && (from[s.a] === s.b || from[s.a] == null)) stop(s.a); } else { if (stack[s.b] != null && from[s.b] === s.a && s.a === who[0].id) stop(s.b); if (stack[s.b] == null) { stack[s.b] = Y; from[s.b] = s.a; } last[s.a] = Y; last[s.b] = Math.max(last[s.b] || 0, Y); } }
  Object.keys(stack).forEach(stop);
  for (const [w, a, b] of act) S.box(null, x[w] - u * 0.28, a, u * 0.56, Math.max(u, b - a), { fill: T.s.tile.fill || T.s.end.fill, line: T.mix(T.line, T.sub, 0.4), lw: 0.8, r: u * 0.28, z: 'area', name: '처리 중' }); const half = (w, Y) => (act.some(([q, a, b]) => q === w && Y >= a - 0.1 && Y <= b + 0.1) ? u * 0.28 : 0);
  // frames: outer ones first, inner ones a little narrower; their condition stands in a band that no life line crosses
  for (const o of frames.sort((a, b) => a.s.y - b.s.y || a.deep - b.deep)) {
    const xs = [...o.who].map((w) => x[w]), most = Math.max(...frames.map((q) => q.deep)), inset = (most - o.deep) * u * 0.8, l = Math.min(...xs) - u * 2.3 - inset, r = Math.max(...xs) + u * 2.3 + inset, words = { alt: '조건', loop: '반복', opt: '만약', par: '동시' }[o.s.kind], edge = T.mix(T.line, T.sub, 0.45);
    S.box(null, l, o.s.y, r - l, o.end - o.s.y, { ...S.look('panel'), r: T.r * u / 12, line: edge, z: 'ground', name: `${words} 묶음` });
    if (red && !T.rule) [o.s, ...o.cuts].forEach((c, i, all) => { if (c.bad) S.box(null, l + 0.5, c.y + 0.5, r - l - 1, (all[i + 1] ? all[i + 1].y : o.end) - c.y - 1, { fill: red.softer, line: null, r: T.r * u / 12, z: 'ground', name: '실패 갈래' }); });
    const band = (t, Y, word, first, bad) => { const h = u * 1.75, w = tx.width(word, u * 0.8, true) + u * 1.2; S.box(null, l + 0.5, Y + 0.5, r - l - 1, h, { fill: T.print ? T.paper : bad && red ? red.soft : first ? T.s.decision.fill : T.mix(T.s.decision.fill, T.paper, 0.35), line: null, r: first ? T.r * u / 12 : 0, z: 'link', align: 'left', pad: [w + u * 0.6, 0, u * 0.4, 0], text: [{ t, size: u * 0.9, bold: true, color: bad && red ? red.text : T.s.decision.color || T.ink, nowrap: true }], name: t }); S.text(l + u * 0.8, Y + h / 2 - u * 0.52, [{ t: word, size: u * 0.8, bold: true, color: T.sub }], { name: word }); };
    band(o.s.t, o.s.y, words, true, o.s.bad); for (const c of o.cuts) { S.path(`M${l} ${c.y}H${r}`, { line: edge, lw: 0.9, dash: 'dash', z: 'link', name: '구분선' }); band(c.t || '그 밖의 경우', c.y, '아니면', false, c.bad); }
  }
  for (const s of steps) {
    if (s.k === 'part') { const w = tx.width(s.t, u * 0.95, true); S.path(`M${A.x} ${s.y + u * 1.3}H${A.x + A.w}`, { line: T.line, lw: 1, z: 'area', name: '단계 선' }); S.box(null, A.x, s.y + u * 0.45, w + u * 1.8, u * 1.7, { ...S.look('end'), fill: T.s.end.fill, shape: 'pill', text: [{ t: s.t, size: u * 0.95, bold: true, color: T.ink }], pad: 0, name: s.t }); continue; }
    if (s.k === 'wait') { // time goes by: the lines of life are broken, a clock says how long
      const y0 = s.y + u * 0.35, h = u * 1.9, k = u * 1.15, w = tx.width(s.t, u * 0.9, true) + k + u * 2, a = Math.min(...who.map((n) => x[n.id])) - u * 1.2, b = Math.max(...who.map((n) => x[n.id])) + u * 1.2, mid = x[who[0].id] + gap / 2, left = Math.max(A.x, Math.min(A.x + A.w - w, mid - w / 2));
      for (const n of who) S.box(null, x[n.id] - u * 0.5, y0 + h * 0.16, u, h * 0.68, { shape: 'rect', fill: frames.some((o) => o.s.y < s.y && o.end > s.y) ? S.look('panel').fill || T.paper : T.paper, line: null, z: 'area', name: '끊긴 시간' });
      S.path(`M${a} ${y0 + h / 2}H${b}`, { line: T.mix(T.line, T.sub, 0.55), lw: 1, dash: 'dash', z: 'link', name: '기다림' }); S.group(`기다림 ${s.t}`, () => { S.box(null, left, y0, w, h, { ...S.look('decision'), shape: 'pill', align: 'left', pad: [k + u * 1.15, 0, u * 0.4, 0], text: [{ t: s.t, size: u * 0.9, bold: true, color: T.s.decision.color || T.ink, nowrap: true }], name: s.t }); S.icon('hourglass', left + u * 0.75, y0 + h / 2 - k / 2, k, T.s.decision.color || T.ink); }); continue;
    }
    if (s.k === 'note') { const w = Math.min(gap * 1.4, tx.width(s.t, u * 0.84) + u * 1.6); S.box(null, Math.min(A.x + A.w - w, x[s.a] + u * 0.7), s.y + u * 0.25, w, u * 1.9, { fill: T.s.decision.fill, line: null, shape: 'note', text: [{ t: s.t, size: u * 0.84, color: T.ink }], name: '메모' }); continue; }
    if (s.k !== 'msg') continue;
    const n = rows(s), Y = s.y + n * u * 1.2 + u * 0.25, way0 = S.way(s.dash ? 'back' : s.main || !steps.some((q) => q.main) ? 'main' : 'side'), way = { ...way0, color: T.print ? way0.color : T.mix(way0.color, S.way('main').color, 0.45) }, self = s.a === s.b, dir = x[s.b] >= x[s.a] ? 1 : -1, k = numbered ? u * 1.7 : 0;
    const p = self ? null : [[x[s.a] + dir * half(s.a, Y), Y], [x[s.b] - dir * half(s.b, Y), Y]], tw = Math.min(span(s), snug([{ t: s.label || '', size: u * 0.9 }], span(s) - k, u * 0.9) + k), one = Math.abs(who.findIndex((q) => q.id === s.a) - who.findIndex((q) => q.id === s.b)) > 1 && tw < gap - u * 1.4, mid = self ? x[s.a] + u * 1.1 : (one ? x[s.a] + dir * gap / 2 : (p[0][0] + p[1][0]) / 2) - tw / 2, ink = s.focus ? T.accent : s.bad && red ? red.base : way.color;
    S.group(`${s.n}. ${s.label || ''}`, () => {
      if (self) S.path(`M${x[s.a] + half(s.a, Y)} ${Y}H${x[s.a] + u * 2.2}Q${x[s.a] + u * 2.8} ${Y} ${x[s.a] + u * 2.8} ${Y + u * 0.6}V${Y + u * 0.6}Q${x[s.a] + u * 2.8} ${Y + u * 1.2} ${x[s.a] + u * 2.2} ${Y + u * 1.2}H${x[s.a] + half(s.a, Y) + 2}`, { line: ink, lw: way.lw * 0.85, dash: way.dash, head: 'arrow', z: 'link', name: '자기 호출' });
      else S.path(`M${p[0][0]} ${Y}L${p[1][0] - dir * 1.5} ${Y}`, { line: ink, lw: way.lw * 0.85, dash: way.dash, head: s.dash ? 'open' : 'arrow', z: 'link', name: `화살표 ${s.n}` });
      if (s.label) { S.text(mid + k, s.y, [{ t: s.label, size: u * 0.9, lh: u * 1.2, color: T.ink }], { w: tw - k + 2, name: s.label }).item.hard = true; // its line breaks are written into the pptx
      if (numbered) S.box(null, mid, s.y - u * 0.03, u * 1.28, u * 1.24, { ...S.look('end'), shape: 'pill', pad: 0, text: [{ t: String(s.n), size: u * 0.8, bold: true, color: T.sub, nowrap: true }], name: `번호 ${s.n}` }); }
    });
  }
}
const BAD = /실패|오류|거절|부족|초과|불일치|만료|틀리|틀림|차단|중단|거부|장애|응답 ?없|없으면|not found|fail|error|timeout|denied|reject/i;
/** A long exchange on two wide pages: cut where a part begins, or between two steps outside every frame, nearest to the middle; the numbers run on. */
function halves(S0, spec) {
  const { page } = require('../index.js'), lines = (Array.isArray(spec.steps) ? spec.steps : String(spec.steps).split('\n')).map((l) => l.trim()).filter(Boolean), cuts = []; let deep = 0; lines.forEach((l, i) => { if (!deep && i > 1 && i < lines.length - 1) cuts.push([i, Math.abs(i - lines.length / 2) - (/^==/.test(l) ? lines.length * 0.2 : 0)]); if (/^(alt|loop|opt|par)\s/i.test(l)) deep++; else if (/^end$/i.test(l)) deep--; });
  const at = cuts.sort((a, b) => a[1] - b[1])[0]?.[0], where = spec.page || 'slide'; if (!at) { S0.say('나눌 자리가 없어 한 장에 그렸습니다.'); return sequence(S0, { ...spec, pages: undefined }); }
  const n = links(lines.slice(0, at).filter((l) => !/^(==|note|wait|alt|loop|opt|par|else|end)\b/i.test(l) && !/^==/.test(l))).length;
  const both = (where) => [lines.slice(0, at), lines.slice(at)].map((steps, i) => { const P = page(S0, { ...spec, page: where, pages: undefined, _from: i ? n : 0, _half: true, title: `${spec.title || ''} (${i + 1}/2)`, _tried: true }); sequence(P, { ...P.spec, steps }); return P; }), made = both(where), whole = page(S0, { ...spec, pages: undefined, _tried: true });
  sequence(whole, whole.spec); made[0].advice.push(...whole.advice.filter((t) => t.startsWith('생각할 점'))); return spec.page || made.every((P) => P.lettering >= 8.6) ? made : both('a4-wide');
}
module.exports = { erd, classes, sequence };
