// Work: processes across departments, flowcharts.
const { outline, flat, links, join } = require('../read.js');
const { flowchart } = require('../flow.js');
const tx = require('../text.js');

/** steps: with lanes an outline of department > step, without a plain list. Step: "id = 이름 | 설명 {icon:truck}", (시작), <판단>, *강조.
 *  links: "a > b: 글" (=> main way, ..> return or exception). dir: 'right' (default) | 'down' */
function process(S, spec) {
  if (spec.phases) return phases(S, spec);
  const T = S.T, tree = outline(spec.steps), hasLanes = spec.lanes !== false && tree.some((n) => n.children.length), lanes = hasLanes ? tree : null, nodes = hasLanes ? tree.flatMap((l) => flat(l.children).map((n) => ({ ...n, lane: l.id }))) : flat(tree), down = spec.dir ? spec.dir === 'down' : S.area.h > S.area.w * 1.1;
  let edges = links(spec.links).map((e) => ({ ...e })); if (!edges.length) edges = nodes.slice(1).map((n, i) => ({ a: nodes[i].id, b: n.id }));
  const id = new Map(nodes.flatMap((n) => [[n.label.replace(/\n/g, ' '), n.id], [n.id, n.id]])); edges = join(S, edges, id, 'steps');
  S.expect(nodes.map((n) => [n.label, ...n.cells]), edges.map((e) => e.label), lanes && lanes.map((l) => [l.label, ...l.cells, l.line]));
  // a plain chain of many steps runs in rows, there and back, with numbers
  const plain = !hasLanes && nodes.length > 1 && edges.length === nodes.length - 1 && edges.every((e, i) => e.a === nodes[i].id && e.b === nodes[i + 1].id && !e.label), chain = plain && nodes.length > 6;
  if (plain && !chain && !nodes.some((n) => n.col != null)) nodes.forEach((n, i) => { n[down || S.area.w > S.area.h ? 'col' : 'row'] = i; n[down || S.area.w > S.area.h ? 'row' : 'col'] = 0; });
  let chainCols = 1, no = spec.startNo || 1; if (chain) { const A = S.area, n = nodes.length, wide = down ? A.h / A.w : A.w / A.h; let per = Math.max(2, Math.round(Math.sqrt(n * wide * 0.62))); if (n % per === 1) per = n % (per - 1) !== 1 && per > 3 ? per - 1 : per + 1; chainCols = per; nodes.forEach((q, i) => { const r = Math.floor(i / per), c = i % per; q.row = r; q.col = r % 2 ? per - 1 - c : c; if (spec.numbers !== false && !q.off) q.no = no++; }); }
  const ranked = edges.some((e) => e.main), into = {}; for (const e of edges) if (!e.label) (into[e.b] = into[e.b] || []).push(e);
  const L = edges.map((e) => ({ ...S.way(e.dash ? 'back' : e.main || !ranked ? 'main' : 'side'), ...(ranked ? {} : { lw: S.way('main').lw * 0.85 }), ...e, color: e.color ? T.hue(e.color).base : S.way(e.dash ? 'back' : e.main || !ranked ? 'main' : 'side').color, head: e.plain ? 'none' : 'arrow', label: e.label, near: e.label && edges.filter((q) => q.a === e.a && q.label).length > 1 ? 'start' : undefined, w: e.main ? 1.6 : 1 }));
  for (const list of Object.values(into)) if (list.length > 1) for (const e of list) { const l = L[edges.indexOf(e)]; l.bus = `in:${e.b}:${l.lw}:${l.dash || ''}`; }
  const fine = (u) => Math.max(u * 0.82, Math.min(S.floor, u * 0.94));
  const longest = (f, m) => { const u = S.u * f; let w = u * 4.4; for (const n of nodes) { const k = n.shape === 'decision' ? 0 : u * (n.icon ? 3.3 : 1.5); w = Math.max(w, tx.balance(n.label, m === 3 ? 1 : m, u * 0.95, true) + k); for (const c of n.cells) w = Math.max(w, tx.balance(c, m === 3 ? 1 : 2, fine(u)) + k); } return Math.min(w, u * (m === 3 ? 16 : m === 1 ? 12 : 9.5)); };
  // all steps equally high: one line or two, the row looks calm
  const tall = (f, w) => { const u = S.u * f; return Math.max(u * 2.5, ...nodes.filter((n) => n.shape !== 'decision').map((n) => tx.layout(tx.paras([{ t: n.label, size: u * 0.95, bold: true }, ...n.cells.map((c) => ({ t: c, size: fine(u), gap: u * 0.08 }))], { size: u }), w - u * (n.icon ? 3 : 0.8)).h + u * 0.95)); };
  const size = (n, f, m) => {
    const u = S.u * f, w = Math.max(longest(f, m), n.no ? Math.max(u * 9, S.area.w / chainCols - u * 3) : 0), body = (iw) => tx.layout(tx.paras([{ t: n.label, size: u * 0.95, bold: true }, ...n.cells.map((c) => ({ t: c, size: fine(u) }))], { size: u }), iw).h;
    if (n.shape === 'decision') { const h = body(w * 0.8); const dw = Math.max(u * 6.3, tx.balance(n.label, 2, u * 0.95, true) * 1.75 + u * 1.2); return [Math.min(dw, u * 11), Math.max(u * 4, h * 1.6 + u * 0.9)]; }
    return [w, n.shape === 'end' && !n.cells.length && !n.no ? Math.max(u * 2.3, body(w - u * 0.8) + u * 0.85) : tall(f, w) + (n.no ? u * 1.5 : 0)];
  };
  const draw = (n) => (P, x, y, w, h, f) => {
    const u = P.u * f, face = P.look(n.focus ? 'focus' : n.shape === 'decision' ? 'decision' : n.shape === 'end' ? 'end' : 'card'), c = face.color || T.ink, text = [n.no && { t: String(n.no).padStart(2, '0'), size: u * 0.82, bold: true, color: face.color || T.s.tile.color || T.sub }, { t: n.label, size: u * 0.95, bold: true, color: c, gap: n.no ? u * 0.15 : 0 }, ...n.cells.map((t) => ({ t, size: fine(u), color: face.color || T.sub, gap: u * 0.08 }))];
    const put = () => { P.box(n.id, x, y, w, h, { ...face, ...(n.color ? { fill: T.hue(n.color).soft, line: null } : {}), ...(n.off ? { fill: T.paper, line: T.mix(T.line, T.sub, 0.5), dash: 'dash' } : {}), shape: n.shape === 'decision' ? 'diamond' : n.shape === 'end' ? 'pill' : undefined, r: n.shape === 'decision' ? T.r * 0.7 * u / 12 : face.r, align: (n.icon || n.no) && n.shape !== 'decision' ? 'left' : 'center', pad: n.icon && n.shape !== 'decision' ? [u * 2.5, 0, u * 0.5, 0] : n.no ? [u * 0.85, 0, u * 0.5, 0] : u * 0.4, text, name: n.label }); if (n.icon && n.shape !== 'decision') P.icon(n.icon, x + u * 0.7, y + h / 2 - u * 0.75, u * 1.5, face.color || T.s.tile.color); };
    if (n.icon) P.group(n.label, put); else put();
  };
  if (spec.legend !== false && (ranked || edges.some((e) => e.dash))) S.legend([ranked && { label: '주 흐름', line: true, stroke: S.way('main').color, lw: S.way('main').lw }, ranked && edges.some((e) => !e.main && !e.dash) && { label: '갈래', line: true, stroke: S.way('side').color, lw: S.way('side').lw }, edges.some((e) => e.dash) && { label: '예외·되돌림', dash: 'dash', stroke: S.way('back').color, lw: S.way('back').lw }, nodes.some((n) => n.shape === 'decision') && { label: '판단', shape: 'diamond', fill: T.s.decision.fill }].filter(Boolean));
  const chart = (search) => flowchart(S, { search, ...(lanes && lanes.some((l) => l.line) && lanes.every((l) => nodes.filter((n) => n.lane === l.id).length <= 8) ? { sub: 1 } : {}),
    nodes: nodes.map((n) => ({ id: n.id, lane: n.lane, col: n.col, row: n.row, one: n.shape === 'decision', size: (f, m) => size(n, f, m), draw: draw(n) })), edges: L, lanes: lanes && lanes.map((l) => ({ id: l.id, label: l.label, sub: l.cells.join(' '), icon: l.icon, line: l.line })), flow: down ? 'down' : 'right',
    head: (f) => (down ? S.u * f * 3 : Math.max(...lanes.map((l) => tx.balance(l.label, 2, S.u * f * 1.05, true))) + S.u * f * (lanes.some((l) => l.icon) ? 3.6 : 2)),
    lane: (P, l, x, y, w, h, f, head, i) => {
      const u = P.u * f; if (!T.rule) P.box(null, x, y, w, h, { ...P.look('panel'), ...(i % 2 ? { fill: null, line: T.line, lw: 0.8 } : { line: null }), z: 'area', lane: true, name: `${l.label} 줄` }); if (T.rule || T.print) P.path(down ? `M${x} ${y}V${y + h}` : `M${x} ${y}H${x + w}`, { line: i ? T.line : T.ink, lw: i ? 0.75 : 1.2, z: 'area', name: '괘선', border: true });
      // the lines of a service blueprint: interaction, visibility, internal
      if (l.line && !down) { const lw2 = tx.width(l.line, u * 0.78, true) + u * (T.rule ? 0 : 0.95); P.path(`M${x + lw2 + u * 0.6} ${y + h}H${x + w}`, { line: P.way('back').color, lw: 1.1, dash: 'dash', z: 'area', name: l.line, border: true }).z = 1.5; P.text(x + u * (T.rule ? 0 : 0.95), y + h - u * 0.55, [{ t: l.line, size: u * 0.78, bold: true, color: T.sub }], { name: l.line }).item.z = 1.5; }
      const ix = T.rule && !down ? x : x + u * 0.95; if (down) P.text(x + w / 2, y + u * 0.85, [{ t: l.label, size: u * 1.05, bold: true, align: 'center' }], { align: 'center', z: 'area', name: l.label }); else { if (l.icon) P.icon(l.icon, ix, y + h / 2 - u * 0.8, u * 1.6, T.s.tile.color); P.text(ix + (l.icon ? u * 2.2 : 0), y, [{ t: l.label, size: u * 1.05, bold: true }, l.sub && { t: l.sub, size: fine(u), color: T.sub }], { w: head - u * (l.icon ? 3 : 1), h, valign: 'middle', z: 'area', name: l.label }); }
    },
    top: hasLanes, modes: nodes.some((n) => n.cells.length) ? [2, 1, 3] : [2, 1], order: !chain, ...(chain ? { gap: (f) => [S.u * f * 2.6, S.u * f * 1.8], sizes: [1.7, 1.58, 1.46, 1.35, 1.25, 1.15, 1.06, 1, 0.9, 0.8, 0.7] } : {}),
  });
  // u of the type from which the small print can be read
  const ok = S.floor / 0.94 / S.u, whole = nodes.length <= (chain ? 30 : 28); if (spec.part || spec.pages === 1 || whole) chart(spec.part ? 60 : true); if (spec.part || spec.pages === 1 || (whole && S.k >= Math.min(0.78, ok))) return undefined;
  // too much for one page: the steps in their order are cut where the fewest lines cross, again and again until every page can be read; dashed boxes name where the way goes on
  const rank = new Map(), out = new Map(nodes.map((n) => [n.id, []])), state = {}; for (const e of edges) { out.get(e.a).push(e); if (e.dash && edges.some((q) => q.b === e.b && !q.dash)) e.back = true; } // a dashed line to a step nothing else leads to goes forward
  const walk = (v) => { state[v] = 1; for (const e of out.get(v)) { if (e.back) continue; if (state[e.b] === 1) e.back = true; else if (!state[e.b]) walk(e.b); } state[v] = 2; }; nodes.forEach((n) => { if (!edges.some((e) => e.b === n.id && !e.back)) walk(n.id); }); nodes.forEach((n) => { if (!state[n.id]) walk(n.id); });
  nodes.forEach((n) => rank.set(n.id, 0)); for (let k = 0, more = true; more && k < nodes.length; k++) { more = false; for (const e of edges) if (!e.back && rank.get(e.b) < rank.get(e.a) + 1) { rank.set(e.b, rank.get(e.a) + 1); more = true; } }
  const row = chain ? nodes : [...nodes.keys()].sort((a, b) => rank.get(nodes[a].id) - rank.get(nodes[b].id) || a - b).map((i) => nodes[i]), byId = new Map(nodes.map((n) => [n.id, n]));
  const halve = (list, k) => { const res = []; let rest = list; for (; k > 1; k--) { const want = Math.round(rest.length / k); let best = null; for (let c = Math.max(3, want - 4); c <= Math.min(rest.length - 3, want + 4); c++) { const left = new Set(rest.slice(0, c).map((n) => n.id)), n = edges.filter((e) => left.has(e.a) !== left.has(e.b) && rest.some((q) => q.id === e.a) && rest.some((q) => q.id === e.b)).length * 2 + Math.abs(c - want) * 0.7; if (!best || n < best.n) best = { n, c }; } if (!best) break; res.push(rest.slice(0, best.c)); rest = rest.slice(best.c); } return [...res, rest]; };
  let sets = halve(row, Math.max(2, Math.ceil(nodes.length / (chain ? 24 : 15)))), pages;
  for (let turn = 0; turn < 4; turn++) {
    const on = new Map(sets.flatMap((l, i) => l.map((n) => [n.id, i]))), K = sets.length; let start = 1;
    pages = sets.map((mine, k) => {
      const more = new Map(), list = []; for (const e of edges) { const a = on.get(e.a), b = on.get(e.b); if (a === k && b === k) list.push(e); else if (a === k || b === k) { const o = a === k ? e.b : e.a, key = `${a === k ? 'to' : 'from'} ${o}`; if (!more.has(key)) more.set(key, { ...byId.get(o), id: key, label: `${on.get(o) + 1}쪽 ${byId.get(o).label.replace(/\n/g, ' ')}`, cells: [], icon: undefined, focus: false, shape: 'end', off: true, no: undefined, col: undefined, row: undefined, children: [] }); list.push(a === k ? { ...e, b: key } : { ...e, a: key }); } }
      const off = [...more.values()], every = [...off.filter((n) => n.id.startsWith('from')), ...mine.map((n) => ({ ...n, no: undefined, col: chain ? undefined : n.col, row: chain ? undefined : n.row })), ...off.filter((n) => n.id.startsWith('to'))], names = mine.filter((n) => n.shape !== 'end');
      const P = new S.constructor({ ...S.spec, part: true, startNo: start, subtitle: `${k + 1}/${K}  ${names[0]?.label || ''}부터 ${names[names.length - 1]?.label || ''}까지`.replace(/\n/g, ' '), steps: lanes ? lanes.map((l) => ({ ...l, children: every.filter((n) => n.lane === l.id) })).filter((l) => l.children.length) : every, links: list }, T);
      P.keep = {}; process(P, P.spec); start += mine.length; return P;
    });
    if (!pages.some((p, i) => p.k < ok && sets[i].length > 6)) break; sets = sets.flatMap((l, i) => (pages[i].k < ok && l.length > 6 ? halve(l, 2) : [l]));
  }
  return pages;
}
/** A long way in stages: phases: outline "단계 이름 | 기간" with its steps below. One band per phase, steps numbered through, the next band goes on below. */
function phases(S, spec) {
  const T = S.T, list = outline(spec.phases), all = list.flatMap((p) => p.children), A = S.area, N = Math.max(...list.map((p) => p.children.length)); S.expect(list.map((p) => [p.label, ...p.cells]), all.map((n) => [n.label, ...n.cells])); let L = null, no = 0;
  // the largest type for which bands of up to so many steps fit
  for (let f = 1.7; !L && f > 0.6; f -= 0.03) for (const per of [N, Math.ceil(N / 2), Math.ceil(N / 3)]) { const u = S.u * f, head = Math.max(...list.map((p) => Math.max(tx.balance(p.label, 1, u * 1.2, true), ...p.cells.map((c) => tx.width(c, u * 0.86))))) + u * 3.2, gx = u * 1.5, w = (A.w - head - u * 0.9 - gx * (per - 1)) / per, tall = (n) => tx.layout(tx.paras([{ t: n.label, size: u, bold: true }, ...n.cells.map((t) => ({ t, size: u * 0.86, gap: u * 0.1 }))], { size: u }), w - u * 1.4).h; if (w < u * 5.5 || all.some((n) => n.label.split(' ').some((q) => tx.width(q, u, true) > w - u * 1.4) || tx.wrap(n.label, w - u * 1.4, u, true).length > 2)) continue; const h = Math.max(...all.map(tall)) + u * 2.3, rows = list.map((p) => Math.ceil(p.children.length / per)), bands = rows.map((r) => r * h + (r - 1) * u * 0.7 + u * 1.5), gy = u * 1.1, H = bands.reduce((a, b) => a + b, 0) + gy * (list.length - 1); if (H > A.h) continue; const more = Math.min((A.h - H) / rows.reduce((a, b) => a + b, 0), u * 1.4); L = { f, u, head, gx, w, per, gy, h: h + more, bands: bands.map((b, i) => b + rows[i] * more) }; break; }
  if (!L) { S.say("한 장에 다 들어가지 않습니다. page: 'a3-wide'를 권합니다."); return flowOf(S, spec, all); }
  const { u, head, gx, w, per, gy, h, bands } = L; S.k = L.f; let y = A.y; const total = bands.reduce((a, b) => a + b, 0) + gy * (list.length - 1); y += Math.max(0, (A.h - total) / 2);
  list.forEach((p, i) => { const b = bands[i]; S.box(null, A.x, y, A.w, b, { ...S.look('panel'), z: 'ground', name: `${p.label} 띠` }); if (T.rule) S.path(`M${A.x} ${y}H${A.x + A.w}`, { line: T.ink, lw: 1.1, z: 'ground', name: '괘선' });
    S.text(A.x + (T.rule ? 0 : u * 1.2), y, [{ t: p.label, size: u * 1.2, bold: true, color: T.hue('accent').text }, ...p.cells.map((t) => ({ t, size: u * 0.86, color: T.sub, gap: u * 0.15 }))], { w: head - u * 1.6, h: b, valign: 'middle', name: p.label });
    if (i) S.path(`M${A.x + u * 2.2} ${y - gy + 1.5}V${y - 2}`, { line: S.way('main').color, lw: S.way('main').lw, head: 'arrow', name: '다음 단계로' });
    p.children.forEach((n, k) => { const c = k % per, r = Math.floor(k / per), x = A.x + head + c * (w + gx), yy = y + u * 0.75 + r * (h + u * 0.7), face = S.look(n.focus ? 'focus' : 'card'); no++; S.box(n.id, x, yy, w, h, { ...face, align: 'left', pad: [u * 0.75, 0, u * 0.5, 0], text: [{ t: String(no).padStart(2, '0'), size: u * 0.84, bold: true, color: face.color || T.s.tile.color || T.sub }, { t: n.label, size: u, bold: true, color: face.color || T.ink, gap: u * 0.1 }, ...n.cells.map((t) => ({ t, size: u * 0.86, color: face.color || T.sub, gap: u * 0.1 }))], name: n.label }); if (c) S.link(p.children[k - 1].id, n.id, { ...S.way('main'), points: [[x - gx, yy + h / 2], [x, yy + h / 2]] }); }); y += b + gy;  });
  return undefined;
}
const flowOf = (S, spec, all) => process(S, { ...spec, phases: undefined, steps: all, pages: 1 });
module.exports = { process };
