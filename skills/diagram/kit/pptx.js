// Scenes -> PowerPoint file: native shapes, real text, connectors glued to the shapes they join.
const { OUT, parse, move, bounds, rim } = require('./shapes.js');
const { zip } = require('./files.js');
const { esc, gridPath } = require('./svg.js');
const { headSize, MARK, len, to } = require('./line.js');
const E = (v) => Math.round(v * 12700), c6 = (c) => c.replace('#', '').toUpperCase();
const solid = (c, a) => (c ? `<a:solidFill><a:srgbClr val="${c6(c)}">${a != null && a < 1 ? `<a:alpha val="${Math.round(a * 1e5)}"/>` : ''}</a:srgbClr></a:solidFill>` : '<a:noFill/>');
const PDASH = { dash: 'dash', dot: 'sysDot', long: 'lgDash' };
const HEAD = { arrow: 'triangle', triangle: 'triangle', open: 'arrow', diamond: 'diamond', dot: 'oval' };
const ends = (h, t) => (t && t !== 'none' && HEAD[t] ? `<a:headEnd type="${HEAD[t]}" w="sm" len="med"/>` : '') + (h && h !== 'none' && HEAD[h] ? `<a:tailEnd type="${HEAD[h]}" w="sm" len="med"/>` : '');
const ln = (c, w, dash, extra = '', cap = '', join = '<a:round/>') => (c ? `<a:ln w="${E(w)}"${cap}>${solid(c)}${dash ? `<a:prstDash val="${PDASH[dash === true ? 'dash' : dash] || 'dash'}"/>` : ''}${join}${extra}</a:ln>` : '<a:ln><a:noFill/></a:ln>');
const LOCK = '<a:spLocks noGrp="1" noRot="1" noMove="1" noResize="1" noEditPoints="1" noAdjustHandles="1" noChangeArrowheads="1" noChangeShapeType="1"/>'; // lanes and zones: not caught by accident when a box is meant
const AL = { left: 'l', center: 'ctr', right: 'r' }, AN = { top: 't', middle: 'ctr', bottom: 'b' };

function rpr(p, tag = 'a:rPr') { return `<${tag} lang="ko-KR" altLang="en-US" sz="${Math.round(p.size * 100)}" b="${p.bold ? 1 : 0}"${p.italic ? ' i="1"' : ''}${p.under ? ' u="sng"' : ''}${p.strike ? ' strike="sngStrike"' : ''} dirty="0">${solid(p.color)}${p.thin && FACE.thin ? `<a:latin typeface="${FACE.thin}"/><a:ea typeface="${FACE.thin}"/>` : '<a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/>'}</${tag}>`; }
const FACE = { thin: null }; // the light cut of the file's font, where the font has one
const run = (t, p) => (t === '' ? '' : `<a:r>${rpr(p)}<a:t>${esc(t)}</a:t></a:r>`);
/** Paragraphs. hard: keep the kit's own line breaks (shapes whose text area is not the box). */
function body(l, align, hard) {
  if (!l || !l.paras.length) return '<a:p><a:endParaRPr lang="ko-KR"/></a:p>';
  return l.paras.map((p) => {
    const ppr = `<a:pPr algn="${AL[p.align || align] || 'l'}" eaLnBrk="0" latinLnBrk="0" hangingPunct="0"><a:lnSpc><a:spcPts val="${Math.round(p.lh * 100)}"/></a:lnSpc><a:spcBef><a:spcPts val="${Math.round((p.gap || 0) * 100)}"/></a:spcBef><a:buNone/>`;
    if (p.cells) {
      const tabs = p.cells.filter((c) => c.x > 0.01), al = { left: 'l', right: 'r', center: 'ctr' };
      return `<a:p>${ppr}<a:tabLst>${tabs.map((c) => `<a:tab pos="${E(c.x)}" algn="${al[c.align || 'left']}"/>`).join('')}</a:tabLst></a:pPr>${p.cells.map((c) => (c.x > 0.01 ? run('\t', { ...p, ...c }) : '') + run(c.t, { ...p, ...c })).join('')}</a:p>`;
    }
    if (p.runs) return `<a:p>${ppr}</a:pPr>${p.runs.map((r) => run(r.t, { ...p, ...r })).join('')}</a:p>`;
    return `<a:p>${ppr}</a:pPr>${hard && p.lines.length > 1 ? p.lines.map((t) => run(t, p)).join(`<a:br>${rpr(p)}</a:br>`) : run(p.t, p)}</a:p>`;
  }).join('');
}
const custom = (cmds, w, h, sites, rect, noFill) => {
  const q = (v) => Math.round(v * 1000), pt = (x, y) => `<a:pt x="${q(x)}" y="${q(y)}"/>`;
  return `<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst>${sites.map((s) => `<a:cxn ang="${{ right: 0, bottom: 5400000, left: 10800000, top: 16200000 }[s.side]}"><a:pos x="${E(s.x)}" y="${E(s.y)}"/></a:cxn>`).join('')}</a:cxnLst>${rect ? `<a:rect l="${E(rect[0])}" t="${E(rect[1])}" r="${E(rect[2])}" b="${E(rect[3])}"/>` : '<a:rect l="0" t="0" r="r" b="b"/>'}<a:pathLst><a:path w="${q(w)}" h="${q(h)}"${noFill ? ' fill="none"' : ''}>${cmds.map((c) => (c[0] === 'M' ? `<a:moveTo>${pt(c[1], c[2])}</a:moveTo>` : c[0] === 'L' ? `<a:lnTo>${pt(c[1], c[2])}</a:lnTo>` : c[0] === 'C' ? `<a:cubicBezTo>${pt(c[1], c[2])}${pt(c[3], c[4])}${pt(c[5], c[6])}</a:cubicBezTo>` : '<a:close/>')).join('')}</a:path></a:pathLst></a:custGeom>`;
};
/** A right-angled connector as a formula: ends at the corners of its box, round corners of a fixed radius, the pieces between at a share of
 *  the width or height, or at a fixed distance outside. So a moved box pulls the line along and corners, gaps and heads keep their size,
 *  as with PowerPoint's own elbow connector, which knows no round corners. pts: start (0,0) to end (w,h). */
function softElbow(it, pts, w, h, S) {
  const gd = [], memo = new Map(), g = (f) => { if (memo.has(f)) return memo.get(f); const n = `g${gd.length}`; gd.push(`<a:gd name="${n}" fmla="${f}"/>`); memo.set(f, n); return n; }, K = (v) => E(v);
  const n = pts.length - 1, gap = S.T.gap ?? 2, R = (S.T.bend ?? 9) * S.u / 12 * Math.min(1, (S.k || 1) * 1.1), at = (v, d, name) => { if (v < 0.05) return g(`val ${K(Math.min(v, 0))}`); if (v > d - 0.05) return v > d + 0.05 ? g(`+- ${name} ${K(v - d)} 0`) : name; return g(`*/ ${name} ${Math.round(v / d * 1e6)} 1000000`); };
  let P = pts.map(([x, y], i) => [i === 0 ? g('val 0') : i === n ? 'w' : at(x, w, 'w'), i === 0 ? g('val 0') : i === n ? 'h' : at(y, h, 'h')]), dir = pts.slice(1).map(([x, y], i) => (Math.abs(x - pts[i][0]) > Math.abs(y - pts[i][1]) ? [Math.sign(x - pts[i][0]), 0] : [0, Math.sign(y - pts[i][1])]));
  // points on one level share the level of the end they belong to
  for (let i = 1; i < n; i++) { const lv = dir[i - 1][0] ? 1 : 0; P[i][lv] = P[i - 1][lv]; } for (let i = n - 1; i > 0; i--) { const lv = dir[i][0] ? 1 : 0; if (i === n - 1) P[i][lv] = P[n][lv]; }
  if (n === 1) { const lv = dir[0][0] ? 0 : 1, m = lv ? 'vc' : 'hc'; P = lv ? [P[0], [P[0][0], m], [P[1][0], m], P[1]] : [P[0], [m, P[0][1]], [m, P[1][1]], P[1]]; dir = [dir[0], lv ? [1, 0] : [0, 1], dir[0]]; }
  const add = (a, v) => (v ? g(`+- ${a} ${K(v)} 0`) : a), g0 = MARK.test(it.tail) || !it.tail || it.tail === 'none' ? 0 : gap, g1 = MARK.test(it.head) || !it.head || it.head === 'none' ? 0 : gap, m = P.length - 1;
  const start = [add(P[0][0], dir[0][0] * g0), add(P[0][1], dir[0][1] * g0)], end = [add(P[m][0], -dir[m - 1][0] * g1), add(P[m][1], -dir[m - 1][1] * g1)], Q = [start, ...P.slice(1, m), end], pt = (x, y) => `<a:pt x="${x}" y="${y}"/>`;
  const hops = it.cmds.reduce((l, c, i) => (i && c[0] === 'M' ? [...l, i] : l), []).map((i) => { const u = it.cmds[i - 1].slice(-2), v = it.cmds[i].slice(-2); return [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2]; }); // middles of the interruptions, in page points
  let d = `<a:moveTo>${pt(...start)}</a:moveTo>`;
  for (let i = 0; i < m; i++) {
    const a = Q[i], b = Q[i + 1], lv = dir[i][0] ? 0 : 1, s = dir[i][lv];
    if (hops.length && n > 1) for (const q of it.hopsAt.filter((z) => z.i === i).sort((x, y) => x.d - y.d)) { const c = at(q.local[lv], lv ? h : w, lv ? 'h' : 'w'), e = 3.2 * Math.max(0.8, S.u / 12), f = (v) => (lv ? pt(a[0], v) : pt(v, a[1])); d += `<a:lnTo>${f(add(c, -s * e))}</a:lnTo><a:moveTo>${f(add(c, s * e))}</a:moveTo>`; }
    if (i === m - 1) { const back = it.broken && g1 ? headSize(it.lw)[0] * 0.6 : 0; d += `<a:lnTo>${pt(add(b[0], -dir[i][0] * back), add(b[1], -dir[i][1] * back))}</a:lnTo>`; break; }
    // corner: the radius shrinks when a piece gets short, and turns with its direction
    const c = Q[i + 2], lw = dir[i + 1][0] ? 0 : 1, d1 = g(`+- ${b[lv]} 0 ${a[lv]}`), d2 = g(`+- ${c[lw]} 0 ${b[lw]}`), r = g(`min ${g(`min ${K(R)} ${g(`*/ ${g(`abs ${d1}`)} 1 2`)}`)} ${g(`*/ ${g(`abs ${d2}`)} 1 2`)}`), neg = (v) => g(`+- 0 0 ${v}`), flat = pts.length === 2, r1 = flat ? g(`min ${K(R)} ${g(`*/ ${g(`abs ${d1}`)} 1 2`)}`) : r, r2 = flat ? g(`min ${K(R)} ${g(`*/ ${g(`abs ${d2}`)} 1 2`)}`) : r;
    const back = g(`?: ${d1} ${neg(r1)} ${r1}`), on = g(`?: ${d2} ${r2} ${neg(r2)}`), half = (v) => g(`*/ ${v} 447715 1000000`), mv = (q, ax, by) => [ax === 0 ? g(`+- ${q[0]} ${by} 0`) : q[0], ax === 1 ? g(`+- ${q[1]} ${by} 0`) : q[1]];
    d += `<a:lnTo>${pt(...mv(b, lv, back))}</a:lnTo><a:cubicBezTo>${pt(...mv(b, lv, half(back)))}${pt(...mv(b, lw, half(on)))}${pt(...mv(b, lw, on))}</a:cubicBezTo>`;
  }
  // an interrupted line draws its head itself, because every piece of it would get one
  if (it.broken) for (const [type, tip, v] of [[it.head, end, dir[m - 1]], [it.tail, start, dir[0].map((q) => -q)]]) if (type && type !== 'none' && !MARK.test(type)) { const [L, hw] = headSize(it.lw), z = it.lw * 0.35, q = (back, side) => pt(add(tip[0], -v[0] * back - v[1] * side), add(tip[1], -v[1] * back + v[0] * side)); d += `<a:moveTo>${q(z, 0)}</a:moveTo><a:lnTo>${q(L, hw - z)}</a:lnTo><a:lnTo>${q(L, z - hw)}</a:lnTo><a:close/><a:moveTo>${q(L * 0.35, 0)}</a:moveTo><a:lnTo>${q(L, 0)}</a:lnTo>`; }
  return `<a:custGeom><a:avLst/><a:gdLst>${gd.join('')}</a:gdLst><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path fill="none">${d}</a:path></a:pathLst></a:custGeom>`;
}
const sideSites = (w, h) => [{ x: w / 2, y: 0, side: 'top' }, { x: 0, y: h / 2, side: 'left' }, { x: w / 2, y: h, side: 'bottom' }, { x: w, y: h / 2, side: 'right' }];

/** Every paragraph stands on one line. */
const oneLine = (t) => t.paras.every((p) => !p.lines || p.lines.length < 2);
/** Native outline of a box and its connection sites, in the order PowerPoint numbers them. */
function geometry(it) {
  const { w, h } = it, s4 = sideSites(w, h), av = (list) => `<a:avLst>${list.map(([k, v]) => `<a:gd name="${k}" fmla="val ${Math.round(v)}"/>`).join('')}</a:avLst>`, ss = Math.min(w, h);
  const P = (name, list = [], sites = s4) => ({ xml: `<a:prstGeom prst="${name}">${av(list)}</a:prstGeom>`, sites });
  let g = null;
  if (it.shape === 'rect') g = P('rect'); else if (it.shape === 'round') g = P('roundRect', [['adj', Math.min(50000, it.r / ss * 1e5)]]); else if (it.shape === 'pill') g = P('roundRect', [['adj', 50000]]);
  else if (it.shape === 'diamond') g = P('diamond'); else if (it.shape === 'circle') { const a = w / 2, b = h / 2, k = Math.SQRT1_2; g = P('ellipse', [], [s4[0], { x: a - a * k, y: b - b * k, side: 'left' }, s4[1], { x: a - a * k, y: b + b * k, side: 'left' }, s4[2], { x: a + a * k, y: b + b * k, side: 'right' }, s4[3], { x: a + a * k, y: b - b * k, side: 'right' }]); }
  else if (it.shape === 'cylinder') { const e = rim(w, h, it); g = P('can', [['adj', e * 2 / ss * 1e5]], [{ x: w / 2, y: 2 * e, side: 'bottom' }, s4[0], s4[1], s4[2], s4[3]]); } else if (it.shape === 'chevron') { const c = it.cut ?? h * 0.3; g = P('chevron', [['adj', c / ss * 1e5]], []); } else if (it.shape === 'pentagon') { const c = it.cut ?? h * 0.3; g = P('homePlate', [['adj', c / ss * 1e5]], []); } else if (it.shape === 'triangle') g = P('triangle', [], []);
  if (g) return g;
  const inn = it.inn || [0, 0, 0, 0];
  return { xml: custom(parse(OUT[it.shape](w, h, it)), w, h, s4, [inn[0], inn[1], w - inn[2], h - inn[3]]), sites: s4, own: true };
}
const xfrm = (x, y, w, h, a = '', tag = 'a:xfrm') => `<${tag}${a}><a:off x="${E(x)}" y="${E(y)}"/><a:ext cx="${Math.max(0, E(w))}" cy="${Math.max(0, E(h))}"/></${tag}>`;

/** Way of a link -> connector preset, flips, turn and adjust values. */
function connector(pts, shape) {
  const P = pts.map((p) => [p[0], p[1]]), a = P[0], b = P[P.length - 1];
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]), W = Math.abs(a[0] - b[0]), H = Math.abs(a[1] - b[1]);
  if (P.length === 2) return { x, y, w: W, h: H, attr: `${b[0] < a[0] ? ' flipH="1"' : ''}${b[1] < a[1] ? ' flipV="1"' : ''}`, prst: shape === 'curve' ? 'curvedConnector2' : 'straightConnector1', adj: [] };
  const seg = P.length - 1; if (seg > 5) return null;
  const cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2;
  for (const rot of [0, 1, 3, 2]) for (const fh of [0, 1]) for (const fv of [0, 1]) {
    const w0 = Math.max(rot % 2 ? H : W, 0.05), h0 = Math.max(rot % 2 ? W : H, 0.05), t = -rot * Math.PI / 2, c = Math.round(Math.cos(t)), s = Math.round(Math.sin(t));
    const L = P.map(([px, py]) => { const dx = px - cx, dy = py - cy; let u = c * dx - s * dy, v = s * dx + c * dy; if (fh) u = -u; if (fv) v = -v; return [u + w0 / 2, v + h0 / 2]; });
    const e = L[seg]; if (Math.hypot(L[0][0], L[0][1]) > 0.1 || Math.abs(e[0] - w0) > 0.1 || Math.abs(e[1] - h0) > 0.1 || Math.abs(L[1][1]) > 0.1) continue;
    const adj = seg === 2 ? [] : seg === 3 ? [L[1][0] / w0] : seg === 4 ? [L[1][0] / w0, L[2][1] / h0] : [L[1][0] / w0, L[2][1] / h0, L[3][0] / w0];
    return { x: cx - w0 / 2, y: cy - h0 / 2, w: w0, h: h0, attr: `${rot ? ` rot="${rot * 5400000}"` : ''}${fh ? ' flipH="1"' : ''}${fv ? ' flipV="1"' : ''}`, prst: `${shape === 'curve' ? 'curved' : 'bent'}Connector${seg}`, adj };
  }
  return null;
}

function slide(S, media) {
  const T = S.T; S._frame(); let id = 2, out = ''; const ids = new Map(), sites = new Map();
  const [ox, oy] = S.crop ? S.crop : [0, 0];
  for (const it of S.items) it.pid = id++; for (const [k, b] of S.nodes) ids.set(k, b.pid);
  const nv = (it, name, tag = 'Sp', extra = '', alt = '') => `<p:nv${tag}Pr><p:cNvPr id="${it.pid}" name="${esc(name)}"${alt ? ` descr="${esc(alt)}"` : ''}/>${extra}`;
  const X = (it) => it.x - ox, Y = (it) => it.y - oy;
  const pieces = S.items.map((it) => {
    if (it.k === 'box') {
      const g = geometry(it); if (it.id != null) sites.set(it.id, g.sites);
      const label = it.t.paras.map((p) => p.t || (p.runs || p.cells || []).map((r) => r.t).join(' ')).join(' ').slice(0, 60), name = it.name || label || it.id || '도형';
      const round = (it.shape === 'round' || it.shape === 'pill') && !g.own ? 0.29289 * Math.min(it.shape === 'pill' ? 1e9 : it.r, it.w / 2, it.h / 2) : 0;
      const free = it.shape === 'diamond' || it.shape === 'circle' || it.shape === 'pill', hard = free || it.t.paras.some((p) => p.nowrap) || (oneLine(it.t) && it.t.w > it.tw * 0.86); // a word that just fits must not break in the user's font
      const extra = !g.own && (it.shape === 'cylinder') ? [0, it.inn[1] - 2 * rim(it.w, it.h, it), 0, it.inn[3]] : !g.own && (it.shape === 'chevron' || it.shape === 'pentagon') ? null : [0, 0, 0, 0];
      const ins = extra ? it.pad.map((p, i) => Math.max(0, E(p + extra[i] - round))) : [0, E(it.pad[1]), 0, E(it.pad[3])];
      return `<p:sp>${nv(it, it.title ? '제목' : name)}<p:cNvSpPr${it.title ? '><a:spLocks noGrp="1"/></p:cNvSpPr>' : it.z < 2 ? `>${LOCK}</p:cNvSpPr>` : '/>'}<p:nvPr>${it.title ? '<p:ph type="title"/>' : ''}</p:nvPr></p:nvSpPr><p:spPr>${xfrm(X(it), Y(it), it.w, it.h)}${g.xml}${solid(it.fill, it.alpha)}${ln(it.line, it.lw, it.dash, '', '', '<a:miter lim="800000"/>')}</p:spPr><p:txBody><a:bodyPr vertOverflow="overflow" horzOverflow="overflow" wrap="${hard ? 'none' : 'square'}" lIns="${ins[0]}" tIns="${ins[1]}" rIns="${ins[2]}" bIns="${ins[3]}" anchor="${AN[it.valign]}" anchorCtr="0"><a:noAutofit/></a:bodyPr><a:lstStyle/>${body(it.t, it.align, hard)}</p:txBody></p:sp>`;
    }
    if (it.k === 'text') {
      const label = it.name || it.t.paras.map((p) => p.t || '').join(' ').slice(0, 40) || '글';
      return `<p:sp>${nv(it, label)}<p:cNvSpPr txBox="1"${it.z < 2 ? `>${LOCK}</p:cNvSpPr>` : '/>'}<p:nvPr/></p:nvSpPr><p:spPr>${xfrm(X(it), Y(it), it.w, it.h, it.rot ? ` rot="${Math.round(((it.rot % 360) + 360) % 360 * 60000)}"` : '')}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>${it.halo ? solid(it.halo === true ? T.paper : it.halo) : '<a:noFill/>'}</p:spPr><p:txBody><a:bodyPr vertOverflow="overflow" horzOverflow="overflow" wrap="${it.wrap && !oneLine(it.t) && !it.hard ? 'square' : 'none'}" lIns="0" tIns="0" rIns="0" bIns="0" anchor="${AN[it.valign]}"><a:noAutofit/></a:bodyPr><a:lstStyle/>${body(it.t, it.align, !!it.hard)}</p:txBody></p:sp>`;
    }
    if (it.k === 'icon') return `<p:sp>${nv(it, `아이콘 ${it.name}`)}<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(X(it), Y(it), it.size, it.size)}${custom(parse(it.d), 24, 24, [], null, true)}<a:noFill/>${ln(it.color, it.lw, null, '', ' cap="rnd"')}</p:spPr></p:sp>`;
    if (it.k === 'image') {
      const r = it.round === true ? 50000 : it.round ? Math.min(50000, it.round / Math.min(it.w, it.h) * 1e5) : 0, a = it.f.w / it.f.h, b = it.w / it.h; let { x, y, w, h } = it, crop = '';
      if (it.fit === 'contain') { if (a > b) { h = w / a; y += (it.h - h) / 2; } else { w = h * a; x += (it.w - w) / 2; } } else if (a > b) { const c = Math.round((1 - b / a) / 2 * 1e5); crop = `<a:srcRect l="${c}" r="${c}"/>`; } else { const c = Math.round((1 - a / b) / 2 * 1e5); crop = `<a:srcRect t="${c}" b="${c}"/>`; }
      return `<p:pic>${nv(it, it.name, 'Pic', '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/>', it.name)}</p:nvPicPr><p:blipFill><a:blip r:embed="${media(it.f)}"/>${crop}<a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>${xfrm(x - ox, y - oy, w, h)}<a:prstGeom prst="${r ? 'roundRect' : 'rect'}"><a:avLst>${r ? `<a:gd name="adj" fmla="val ${Math.round(r)}"/>` : ''}</a:avLst></a:prstGeom></p:spPr></p:pic>`;
    }
    if (it.k === 'table') {
      const ruled = (i) => (it.headLine && i === it.head - 1 ? it.headLine : it.line), cell = (c, i) => `<a:tc${c.span > 1 ? ` gridSpan="${c.span}"` : ''}><a:txBody><a:bodyPr/><a:lstStyle/>${body(c.l, c.align)}</a:txBody><a:tcPr marL="${E(it.px)}" marR="${E(it.px)}" marT="${E(it.py)}" marB="${E(it.py)}" anchor="ctr"><a:lnL w="0"><a:noFill/></a:lnL><a:lnR w="0"><a:noFill/></a:lnR><a:lnT w="${E(it.lw)}">${i ? solid(ruled(i - 1)) : '<a:noFill/>'}</a:lnT><a:lnB w="${E(it.lw)}">${solid(ruled(i))}</a:lnB>${solid(c.fill)}</a:tcPr></a:tc>${'<a:tc hMerge="1"><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></a:txBody><a:tcPr/></a:tc>'.repeat((c.span || 1) - 1)}`;
      return `<p:graphicFrame>${nv(it, it.name, 'GraphicFrame', '<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/>')}</p:nvGraphicFramePr>${xfrm(X(it), Y(it), it.w, it.h, '', 'p:xfrm')}<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1"/><a:tblGrid>${it.cols.map((w) => `<a:gridCol w="${E(w)}"/>`).join('')}</a:tblGrid>${it.rows.map((r, i) => `<a:tr h="${E(it.hs[i])}">${r.map((c) => cell(c, i)).join('')}</a:tr>`).join('')}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>`;
    }
    if (it.k === 'path') {
      const cmds = parse(it.d), [a, b, c, d] = bounds(cmds), w = Math.max(c - a, 0.01), h = Math.max(d - b, 0.01), closed = !!it.fill;
      return `<p:sp>${nv(it, it.name || (it.fill ? '도형' : '선'))}<p:cNvSpPr${it.z < 2 ? `>${LOCK}</p:cNvSpPr>` : '/>'}<p:nvPr/></p:nvSpPr><p:spPr>${xfrm(a - ox, b - oy, w, h)}${custom(move(cmds, -a, -b), w, h, [], null, !closed)}${solid(it.fill, it.alpha)}${ln(it.line, it.lw, it.dash, ends(it.head, it.tail), it.cap ? ` cap="${{ round: 'rnd', square: 'sq' }[it.cap] || 'flat'}"` : '')}</p:spPr></p:sp>`;
    }
    return null; // links need the connection sites of all boxes
  });
  // what belongs to a box is written behind it, inside its group; a box without a group gets one
  const inside = (b, xml) => { b.extra = (b.extra || '') + xml; if (!b.g) b.g = `${b.name || b.id}\u0000a${b.n}`; };
  for (const it of S.items) delete it.extra;
  S.items.forEach((it, i) => {
    if (it.k !== 'link' || !it.pts) return;
    // rounded: noise in the last digits would mark a level line as flipped
    const p = it.pts.map(([x, y]) => [Math.round((x - ox) * 1000) / 1000, Math.round((y - oy) * 1000) / 1000]), c = connector(p, it.shape);
    // where a line starts away from the middle of a side, a tiny invisible anchor inside the box's group holds it there
    const hold = (node, q) => { const b = S.nodes.get(node), list = sites.get(node) || [], j = list.findIndex((s) => Math.hypot(b.x + s.x - q[0], b.y + s.y - q[1]) < 0.6); if (j >= 0) return [ids.get(node), j]; const pid = id++; inside(b, `<p:sp><p:nvSpPr><p:cNvPr id="${pid}" name="연결점"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(q[0] - ox - 0.05, q[1] - oy - 0.05, 0.1, 0.1)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr></p:sp>`); return [pid, 0]; };
    const uTurn = it.shape === 'ortho' && it.pts.length === 4 && S.spec.connectors !== 'native' && (() => { const [a, m, , z] = it.pts, k = Math.abs(a[1] - m[1]) < 0.05 ? 0 : 1, out = Math.max(m[k] - Math.max(a[k], z[k]), Math.min(a[k], z[k]) - m[k]); return out > 0 && Math.abs(a[k] - z[k]) < out * 1.5; })();
    if (uTurn) {
      // a way that returns to the side it came from can't be stretched: its two bends belong to the boxes, the straight piece between them is glued
      const [a, m, n, z] = it.pts, r = Math.min((T.bend ?? 9) * S.u / 12 * Math.min(1, (S.k || 1) * 1.1), len(a, m) / 2, len(m, n) / 2, len(n, z) / 2), u = to(m, n, r), v = to(n, m, r), e = to(z, n, MARK.test(it.head) || it.head === 'none' ? 0 : T.gap ?? 2), s0 = to(a, m, MARK.test(it.tail) || it.tail === 'none' ? 0 : T.gap ?? 2);
      const bow = (p0, c, p1, h, t, name) => { const pre = to(c, p0, r), cm = [['M', ...p0], ['L', ...pre], ['C', pre[0] + (c[0] - pre[0]) * 0.5523, pre[1] + (c[1] - pre[1]) * 0.5523, p1[0] + (c[0] - p1[0]) * 0.5523, p1[1] + (c[1] - p1[1]) * 0.5523, ...p1]], [x, y, x2, y2] = bounds(cm); return `<p:sp><p:nvSpPr><p:cNvPr id="${id++}" name="${esc(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(x - ox, y - oy, x2 - x, y2 - y)}${custom(move(cm, -x, -y), x2 - x, y2 - y, [], null, true)}<a:noFill/>${ln(it.color, it.lw, it.dash, ends(h, t))}</p:spPr></p:sp>`; };
      const title = `${it.a} → ${it.b}`; inside(S.nodes.get(it.a), bow(s0, m, u, 'none', it.tail, `${title} 시작`)); inside(S.nodes.get(it.b), bow(e, n, v, 'none', it.head, `${title} 끝`));
      const [i1, j1] = hold(it.a, u), [i2, j2] = hold(it.b, v), fx = v[0] < u[0], fy = v[1] < u[1], dx = Math.abs(v[0] - u[0]), dy = Math.abs(v[1] - u[1]), line = { ...it, head: 'none', tail: 'none', broken: false };
      pieces[i] = `<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="${it.pid}" name="${esc(`연결선: ${title}`)}"/><p:cNvCxnSpPr><a:stCxn id="${i1}" idx="${j1}"/><a:endCxn id="${i2}" idx="${j2}"/></p:cNvCxnSpPr><p:nvPr/></p:nvCxnSpPr><p:spPr>${xfrm(Math.min(u[0], v[0]) - ox, Math.min(u[1], v[1]) - oy, Math.max(0.05, dx), Math.max(0.05, dy), `${fx ? ' flipH="1"' : ''}${fy ? ' flipV="1"' : ''}`)}${softElbow(line, [[0, 0], [dx, dy]], dx, dy, S)}${ln(it.color, it.lw, it.dash)}</p:spPr></p:cxnSp>`; return;
    }
    const [i1, g1] = hold(it.a, it.pts[0]), [i2, g2] = hold(it.b, it.pts[it.pts.length - 1]);
    const nvx = `<p:nvCxnSpPr><p:cNvPr id="${it.pid}" name="${esc(it.name || `연결선: ${it.a} → ${it.b}`)}"/><p:cNvCxnSpPr><a:stCxn id="${i1}" idx="${g1}"/><a:endCxn id="${i2}" idx="${g2}"/></p:cNvCxnSpPr><p:nvPr/></p:nvCxnSpPr>`;
    const A = p[0], B = p[p.length - 1], fx = B[0] < A[0], fy = B[1] < A[1], dx = Math.abs(B[0] - A[0]), dy = Math.abs(B[1] - A[1]), w = Math.max(0.05, dx), h = Math.max(0.05, dy); let geo, headed = true;
    let way = it.cmds.map((q) => [q[0], ...q.slice(1).map((v, k) => (k % 2 ? (fy ? A[1] - (v - oy) : v - oy - A[1]) : fx ? A[0] - (v - ox) : v - ox - A[0]))]);
    if (c && it.shape !== 'curve' && S.spec.connectors === 'native') geo = `${xfrm(c.x, c.y, c.w, c.h, c.attr)}<a:prstGeom prst="${c.prst}"><a:avLst>${c.adj.map((v, k) => `<a:gd name="adj${k + 1}" fmla="val ${Math.round(v * 1e5)}"/>`).join('')}</a:avLst></a:prstGeom>`;
    else {
      const loc = ([x, y]) => [fx ? A[0] - x : x - A[0], fy ? A[1] - y : y - A[1]], box = xfrm(Math.min(A[0], B[0]), Math.min(A[1], B[1]), w, h, `${fx ? ' flipH="1"' : ''}${fy ? ' flipV="1"' : ''}`);
      if (it.shape === 'ortho') { it.hopsAt = (it.hopsAt || []).map((q) => ({ ...q, local: loc([q.at[0] - ox, q.at[1] - oy]) })); geo = `${box}${softElbow(it, p.map(loc), dx, dy, S)}`; headed = !it.broken; } else geo = `${box}${custom(way, w, h, [], null, true)}`;
    }
    pieces[i] = `<p:cxnSp>${nvx}<p:spPr>${geo}${ln(it.color, it.lw, it.dash, headed ? ends(it.head, it.tail) : '')}</p:spPr></p:cxnSp>`;
  });
  let path = [];
  S.items.forEach((it, i) => {
    const goal = it.g ? it.g.split('\u0001') : []; let k = 0; while (k < path.length && k < goal.length && path[k] === goal[k]) k++;
    out += '</p:grpSp>'.repeat(path.length - k);
    for (let d = k; d < goal.length; d++) { const key = goal.slice(0, d + 1).join('\u0001'), m = S.items.filter((q) => q.g && (q.g === key || q.g.startsWith(`${key}\u0001`))).map(box4), x = Math.min(...m.map((b) => b[0])) - ox, y = Math.min(...m.map((b) => b[1])) - oy, w = Math.max(...m.map((b) => b[2])) - ox - x, h = Math.max(...m.map((b) => b[3])) - oy - y; out += `<p:grpSp><p:nvGrpSpPr><p:cNvPr id="${id++}" name="${esc(goal[d].split('\u0000')[0])}"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="${E(x)}" y="${E(y)}"/><a:ext cx="${E(w)}" cy="${E(h)}"/><a:chOff x="${E(x)}" y="${E(y)}"/><a:chExt cx="${E(w)}" cy="${E(h)}"/></a:xfrm></p:grpSpPr>`; }
    path = goal; out += (pieces[i] || '') + (it.extra || '');
  });
  out += '</p:grpSp>'.repeat(path.length);
  return `<p:cSld name="${esc(S.spec.title || '')}"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>${out}</p:spTree></p:cSld>`;
}
function box4(it) { if (it.k === 'path') return bounds(parse(it.d)); if (it.k === 'icon') return [it.x, it.y, it.x + it.size, it.y + it.size]; if (it.k === 'link') { const c = (it.pts || []).map((p) => ['L', ...p]); return bounds(c); } return [it.x, it.y, it.x + it.w, it.y + it.h]; }

const NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"';
const HD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n', REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', PK = 'http://schemas.openxmlformats.org/package/2006';
const rels = (list) => `${HD}<Relationships xmlns="${PK}/relationships">${list.map(([id, type, target]) => `<Relationship Id="${id}" Type="${/^http/.test(type) ? type : `${REL}/${type}`}" Target="${target}"/>`).join('')}</Relationships>`;
/** o.font: another face (the pod's own font, to look at the slides here). */
function pptx(scenes, o = {}) {
  const S0 = scenes[0], T = S0.T, F = {}, pics = new Map(), font = esc(o.font || T.font), light = { 'Malgun Gothic': 'Malgun Gothic Semilight', 'Noto Sans CJK KR': 'Noto Sans CJK KR Light', Pretendard: 'Pretendard Light' }, size = (S) => (S.crop ? [S.crop[2], S.crop[3]] : [S.w, S.h]);
  const W = Math.max(...scenes.map((s) => size(s)[0])), H = Math.max(...scenes.map((s) => size(s)[1])), tree = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
  FACE.thin = light[o.font || T.font] || null;
  scenes.forEach((S, i) => {
    const mine = []; const media = (f) => { let p = pics.get(f.file); if (!p) { let { data, ext } = f; if (ext === 'svg') { data = require('./files.js').run('convert', ['-background', 'none', '-density', '300', f.file, 'png:-'], { encoding: 'buffer' }); ext = 'png'; } p = `image${pics.size + 1}.${ext}`; pics.set(f.file, p); F[`ppt/media/${p}`] = data; } let k = mine.indexOf(p); if (k < 0) k = mine.push(p) - 1; return `rId${k + 2}`; };
    const xml = slide(S, media);
    F[`ppt/slides/slide${i + 1}.xml`] = `${HD}<p:sld ${NS}>${xml.replace('<p:spTree>', () => `<p:bg><p:bgPr>${solid(S.T.paper)}<a:effectLst/></p:bgPr></p:bg><p:spTree>`)}<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>`;
    F[`ppt/slides/_rels/slide${i + 1}.xml.rels`] = rels([['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ...mine.map((p, k) => [`rId${k + 2}`, 'image', `../media/${p}`])]);
  });
  const title = (x) => `<p:sp><p:nvSpPr><p:cNvPr id="2" name="제목"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr><p:spPr>${xfrm(S0.m, S0.m * 0.8, W - 2 * S0.m, S0.u * 2.6)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR"/><a:t>${x}</a:t></a:r></a:p></p:txBody></p:sp>`;
  let grid = ''; if (T.grid) { const cmds = parse(gridPath([0, 0, W, H], S0.u)); grid = `<p:sp><p:nvSpPr><p:cNvPr id="9" name="모눈"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr>${xfrm(0, 0, W, H)}${custom(cmds, W, H, [], null, true)}<a:noFill/>${ln(T.mix(T.paper, T.line, 0.35), 0.4)}</p:spPr></p:sp>`; }
  const bg = `<p:bg><p:bgPr>${solid(T.paper)}<a:effectLst/></p:bgPr></p:bg>`, clr = (n, c) => `<a:${n}><a:srgbClr val="${c6(c)}"/></a:${n}>`;
  F['ppt/slideLayouts/slideLayout1.xml'] = `${HD}<p:sldLayout ${NS} type="titleOnly" preserve="1"><p:cSld name="제목과 도식"><p:spTree>${tree}${grid}${title('제목')}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>`;
  F['ppt/slideLayouts/_rels/slideLayout1.xml.rels'] = rels([['rId1', 'slideMaster', '../slideMasters/slideMaster1.xml']]);
  const lvl = (tag, sz, b) => `<a:${tag} algn="l" eaLnBrk="0" latinLnBrk="0"><a:buNone/><a:defRPr sz="${Math.round(sz * 100)}" b="${b}"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/></a:defRPr></a:${tag}>`;
  F['ppt/slideMasters/slideMaster1.xml'] = `${HD}<p:sldMaster ${NS}><p:cSld>${bg}<p:spTree>${tree}${title('제목')}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle>${lvl('lvl1pPr', S0.u * 1.95, 1)}</p:titleStyle><p:bodyStyle>${lvl('lvl1pPr', S0.u, 0)}</p:bodyStyle><p:otherStyle>${lvl('lvl1pPr', S0.u, 0)}</p:otherStyle></p:txStyles></p:sldMaster>`;
  F['ppt/slideMasters/_rels/slideMaster1.xml.rels'] = rels([['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ['rId2', 'theme', '../theme/theme1.xml']]);
  const h = (i) => T.hue(i).base, face = `<a:latin typeface="${font}"/><a:ea typeface="${font}"/><a:cs typeface=""/>`, fill3 = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>', ln3 = '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>', ef3 = '<a:effectStyle><a:effectLst/></a:effectStyle>';
  F['ppt/theme/theme1.xml'] = `${HD}<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="도식"><a:themeElements><a:clrScheme name="도식">${clr('dk1', T.ink)}${clr('lt1', T.paper)}${clr('dk2', T.deep)}${clr('lt2', T.tint)}${[0, 1, 2, 3, 4, 5].map((i) => clr(`accent${i + 1}`, h(i))).join('')}${clr('hlink', T.hue('accent').text)}${clr('folHlink', T.sub)}</a:clrScheme><a:fontScheme name="도식"><a:majorFont>${face}</a:majorFont><a:minorFont>${face}</a:minorFont></a:fontScheme><a:fmtScheme name="도식"><a:fillStyleLst>${fill3.repeat(3)}</a:fillStyleLst><a:lnStyleLst>${ln3.repeat(3)}</a:lnStyleLst><a:effectStyleLst>${ef3.repeat(3)}</a:effectStyleLst><a:bgFillStyleLst>${fill3.repeat(3)}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>`;
  const N = scenes.length;
  F['ppt/presentation.xml'] = `${HD}<p:presentation ${NS} saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>${scenes.map((_, i) => `<p:sldId id="${256 + i}" r:id="rId${i + 3}"/>`).join('')}</p:sldIdLst><p:sldSz cx="${E(W)}" cy="${E(H)}"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle>${lvl('lvl1pPr', S0.u, 0)}</p:defaultTextStyle></p:presentation>`;
  F['ppt/_rels/presentation.xml.rels'] = rels([['rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'], ['rId2', 'theme', 'theme/theme1.xml'], ...scenes.map((_, i) => [`rId${i + 3}`, 'slide', `slides/slide${i + 1}.xml`])]);
  F['docProps/core.xml'] = `${HD}<cp:coreProperties xmlns:cp="${PK}/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>${esc(S0.spec.title || '도식')}</dc:title></cp:coreProperties>`;
  F['docProps/app.xml'] = `${HD}<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Microsoft Office PowerPoint</Application></Properties>`;
  F['_rels/.rels'] = rels([['rId1', 'officeDocument', 'ppt/presentation.xml'], ['rId2', `${PK}/relationships/metadata/core-properties`, 'docProps/core.xml'], ['rId3', 'extended-properties', 'docProps/app.xml']]);
  const ct = 'application/vnd.openxmlformats-officedocument.presentationml', part = (p, t) => `<Override PartName="/${p}" ContentType="${t}"/>`;
  const all = { '[Content_Types].xml': `${HD}<Types xmlns="${PK}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/><Default Extension="gif" ContentType="image/gif"/>${part('ppt/presentation.xml', `${ct}.presentation.main+xml`)}${part('ppt/slideMasters/slideMaster1.xml', `${ct}.slideMaster+xml`)}${part('ppt/slideLayouts/slideLayout1.xml', `${ct}.slideLayout+xml`)}${part('ppt/theme/theme1.xml', 'application/vnd.openxmlformats-officedocument.theme+xml')}${Array.from({ length: N }, (_, i) => part(`ppt/slides/slide${i + 1}.xml`, `${ct}.slide+xml`)).join('')}${part('docProps/core.xml', 'application/vnd.openxmlformats-package.core-properties+xml')}${part('docProps/app.xml', 'application/vnd.openxmlformats-officedocument.extended-properties+xml')}</Types>`, ...F };
  return zip(all);
}
module.exports = { pptx, connector, geometry };
