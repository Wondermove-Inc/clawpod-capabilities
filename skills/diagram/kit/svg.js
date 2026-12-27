// Scene -> SVG, the reference all other outputs follow. Only plain attributes, so Word, Figma and Illustrator read it too.
const { OUT, parse, move, str, n } = require('./shapes.js');
const tx = require('./text.js');
const { headSize, MARK } = require('./line.js');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const DASH = { dash: [4, 3], dot: [1.2, 2.6], long: [8, 4] };
const dashOf = (d, lw) => (!d ? '' : ` stroke-dasharray="${(DASH[d === true ? 'dash' : d] || DASH.dash).map((v) => n(v * Math.max(lw, 0.9))).join(' ')}"`);
/** Slim head at `tip`, coming from `from`: { d, fill } */
function head(type, from, tip, lw) {
  if (!type || type === 'none' || MARK.test(type)) return null;
  const [a, hw] = headSize(lw), L = Math.hypot(tip[0] - from[0], tip[1] - from[1]) || 1, ux = (tip[0] - from[0]) / L, uy = (tip[1] - from[1]) / L;
  const P = (back, side) => `${n(tip[0] - ux * back - uy * side)} ${n(tip[1] - uy * back + ux * side)}`;
  if (type === 'open') return { d: `M${P(a, hw * 1.1)}L${P(0, 0)}L${P(a, -hw * 1.1)}` };
  if (type === 'dot') { const r = a * 0.42; return { d: str(move(parse(OUT.circle(2 * r, 2 * r)), tip[0] - r, tip[1] - r)), fill: true }; }
  if (type === 'diamond') return { d: `M${P(0, 0)}L${P(a * 0.75, hw)}L${P(a * 1.5, 0)}L${P(a * 0.75, -hw)}Z`, fill: true };
  return { d: `M${P(0, 0)}L${P(a, hw)}L${P(a, -hw)}Z`, fill: true };
}
/** First and last direction of a way: [from, tip] for its end and its start. */
const tips = (c) => { const pt = (q) => q.slice(-2), z = c[c.length - 1], y = c[c.length - 2], f = c[1]; return { end: [z[0] === 'C' ? [z[3], z[4]] : pt(y), pt(z)], start: [f[0] === 'C' ? [f[1], f[2]] : pt(f), pt(c[0])] }; };
/** The way itself ends inside a filled head, so that its flat end never shows. */
const inHead = (c, h, t, lw) => { const o = c.map((q) => [...q]), [a] = headSize(lw), sh = (q, from) => { const x = q.length - 2, L = Math.hypot(q[x] - from[0], q[x + 1] - from[1]) || 1, k = Math.min(a * 0.6, L * 0.9) / L; q[x] += (from[0] - q[x]) * k; q[x + 1] += (from[1] - q[x + 1]) * k; }; const T = tips(c); if (h && h.fill) sh(o[o.length - 1], T.end[0]); if (t && t.fill) sh(o[0], T.start[0]); return o; };

function textSvg(l, x, y, w, h, align, valign) {
  if (!l.paras.length) return '';
  let cy = y + (valign === 'top' ? 0 : valign === 'bottom' ? h - l.h : (h - l.h) / 2), out = '';
  const put = (t, px, by, p, a) => { if (t !== '') out += `<text x="${n(px)}" y="${n(by)}" font-size="${n(p.size)}"${p.bold ? ' font-weight="700"' : p.thin ? ' font-weight="300"' : ''}${p.italic ? ' font-style="italic"' : ''} fill="${p.color}"${a === 'center' ? ' text-anchor="middle"' : a === 'right' ? ' text-anchor="end"' : ''}${p.strike ? ' text-decoration="line-through"' : p.under ? ' text-decoration="underline"' : ''}>${esc(t).replace(/^ +| +$| {2,}/g, (m) => '\u00a0'.repeat(m.length))}</text>`; };
  for (const p of l.paras) {
    cy += p.gap || 0; const a = p.align || align;
    for (const line of p.lines) {
      const by = cy + p.lh / 2 + p.size * 0.36;
      if (p.cells) for (const c of p.cells) put(c.t, x + c.x, by, { ...p, ...c }, c.align);
      else if (p.runs) { const W = p.runs.reduce((s, r) => s + tx.width(r.t, r.size || p.size, r.bold ?? p.bold), 0); let cx = a === 'center' ? x + (w - W) / 2 : a === 'right' ? x + w - W : x; for (const r of p.runs) { put(r.t, cx, by, { ...p, ...r }, 'left'); cx += tx.width(r.t, r.size || p.size, r.bold ?? p.bold); } }
      else put(line, a === 'center' ? x + w / 2 : a === 'right' ? x + w : x, by, p, a);
      cy += p.lh;
    }
  }
  return out;
}
const paint = (it) => `fill="${it.fill || 'none'}"${it.alpha != null ? ` fill-opacity="${it.alpha}"` : ''}${it.line ? ` stroke="${it.line}" stroke-width="${n(it.lw)}"${dashOf(it.dash, it.lw)}` : ''}`;

function item(it, T) {
  if (it.k === 'box') {
    const e = it.shape === 'cylinder' ? require('./shapes.js').rim(it.w, it.h, it) : 0;
    let s = it.fill || it.line ? it.shape === 'rect' ? `<rect x="${n(it.x)}" y="${n(it.y)}" width="${n(it.w)}" height="${n(it.h)}" ${paint(it)}/>`
      : it.shape === 'round' || it.shape === 'pill' ? `<rect x="${n(it.x)}" y="${n(it.y)}" width="${n(it.w)}" height="${n(it.h)}" rx="${n(it.shape === 'pill' ? Math.min(it.w, it.h) / 2 : Math.min(it.r, it.w / 2, it.h / 2))}" ${paint(it)}/>`
        : `<path d="${str(move(parse(OUT[it.shape](it.w, it.h, it)), it.x, it.y))}" ${paint(it)} stroke-linejoin="round"/>` : '';
    if (e) { const k = e * 0.5522847498, a = it.w / 2, p = a * 0.5522847498; s += `<path d="M${n(it.x)} ${n(it.y + e)}C${n(it.x)} ${n(it.y + e + k)} ${n(it.x + a - p)} ${n(it.y + 2 * e)} ${n(it.x + a)} ${n(it.y + 2 * e)}C${n(it.x + a + p)} ${n(it.y + 2 * e)} ${n(it.x + it.w)} ${n(it.y + e + k)} ${n(it.x + it.w)} ${n(it.y + e)}" fill="none" stroke="${it.line || T.paper}" stroke-width="${n(it.lw)}"/>`; }
    s += textSvg(it.t, it.x + it.pad[0] + it.inn[0], it.y + it.pad[1] + it.inn[1], it.tw, it.th, it.align, it.valign);
    return it.link ? `<a href="${esc(it.link)}" target="_blank">${s}</a>` : s;
  }
  if (it.k === 'text') { const s = textSvg(it.t, it.x, it.y, it.w, it.h, it.align, it.valign), bg = it.halo ? `<rect x="${n(it.x - 2)}" y="${n(it.y)}" width="${n(it.w + 4)}" height="${n(it.h)}" fill="${it.halo === true ? T.paper : it.halo}"/>` : ''; return it.rot ? `<g transform="rotate(${it.rot} ${n(it.x + it.w / 2)} ${n(it.y + it.h / 2)})">${bg}${s}</g>` : bg + s; }
  if (it.k === 'icon') return `<path d="${str(move(parse(it.d), it.x, it.y, it.size / 24))}" fill="none" stroke="${it.color}" stroke-width="${n(it.lw)}" stroke-linecap="round" stroke-linejoin="round"/>`;
  if (it.k === 'image') {
    const id = `c${it.n}`, r = it.round === true ? Math.min(it.w, it.h) / 2 : it.round || 0;
    return `${r ? `<clipPath id="${id}"><rect x="${n(it.x)}" y="${n(it.y)}" width="${n(it.w)}" height="${n(it.h)}" rx="${n(r)}"/></clipPath>` : ''}<image href="${it.f.uri}" x="${n(it.x)}" y="${n(it.y)}" width="${n(it.w)}" height="${n(it.h)}" preserveAspectRatio="xMidYMid ${it.fit === 'contain' ? 'meet' : 'slice'}"${r ? ` clip-path="url(#${id})"` : ''}/>`;
  }
  if (it.k === 'table') {
    let s = '', y = it.y;
    it.rows.forEach((r, i) => { let x = it.x, j = 0; for (const c of r) { const w = it.cols.slice(j, j + (c.span || 1)).reduce((a, b) => a + b, 0); j += c.span || 1; if (c.fill) s += `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(it.hs[i])}" fill="${c.fill}"/>`; s += textSvg(c.l, x + it.px, y + it.py, w - 2 * it.px, it.hs[i] - 2 * it.py, c.align, 'middle'); x += w; } y += it.hs[i]; s += `<path d="M${n(it.x)} ${n(y)}H${n(it.x + it.w)}" stroke="${it.headLine && i === it.head - 1 ? it.headLine : it.line}" stroke-width="${it.lw}" fill="none"/>`; });
    return s;
  }
  // paths and links
  const col = it.k === 'link' ? it.color : it.line, cmds = it.k === 'link' ? it.cmds : it.head || it.tail ? parse(it.d) : null; if (it.k === 'link' && !cmds) return '';
  let h, t; if (cmds) { const e = tips(cmds); h = head(it.head, ...e.end, it.lw); t = head(it.tail, ...e.start, it.lw); }
  // lines of one trunk are one path, so that the shared piece is not drawn twice
  if (it.k === 'link' && it.trunk === 'done') return [h, t].filter(Boolean).map((g) => `<path d="${g.d}" fill="${col}" stroke="${col}" stroke-width="0.6" stroke-linejoin="round"/>`).join('');
  const d = it.trunk ? it.trunk.map((l) => { const e = tips(l.cmds); return str(inHead(l.cmds, head(l.head, ...e.end, l.lw), head(l.tail, ...e.start, l.lw), l.lw)); }).join('') : cmds ? str(inHead(cmds, h, t, it.lw)) : it.d;
  let s = `<path d="${d}" ${it.k === 'link' ? `fill="none" stroke="${col}" stroke-width="${n(it.lw)}"${dashOf(it.dash, it.lw)}` : paint(it)}${it.cap || it.k === 'link' ? ` stroke-linecap="${it.cap || (it.dash ? 'butt' : 'round')}"` : ''} stroke-linejoin="round"/>`;
  for (const g of [h, t]) if (g) s += `<path d="${g.d}" ${g.fill ? `fill="${col}" stroke="${col}" stroke-width="0.6" stroke-linejoin="round"` : `fill="none" stroke="${col}" stroke-width="${n(it.lw)}" stroke-linecap="round" stroke-linejoin="round"`}/>`;
  return s;
}

function svg(S, o = {}) {
  S._frame(); const T = S.T; let out = '';
  const buses = new Map(); for (const l of S.links) if (l.bus != null && l.cmds) { const k = [l.bus, l.color, l.lw, l.dash].join(); if (!buses.has(k)) buses.set(k, []); buses.get(k).push(l); } for (const list of buses.values()) if (list.length > 1) { list.forEach((l) => { l.trunk = 'done'; }); list.reduce((a, b) => (S.items.indexOf(a) < S.items.indexOf(b) ? a : b)).trunk = list; }
  let path = [];
  for (const it of S.items) { const to = it.g ? it.g.split('\u0001') : []; let k = 0; while (k < path.length && k < to.length && path[k] === to[k]) k++; out += '</g>'.repeat(path.length - k) + to.slice(k).map((g) => `<g><title>${esc(g.split('\u0000')[0])}</title>`).join(''); path = to; out += item(it, T); }
  out += '</g>'.repeat(path.length);
  const v = S.crop || [0, 0, S.w, S.h];
  let bg = o.transparent ? '' : `<rect x="${n(v[0])}" y="${n(v[1])}" width="${n(v[2])}" height="${n(v[3])}" fill="${T.paper}"/>`;
  if (T.grid && !o.transparent) bg += `<path d="${gridPath(v, S.u)}" stroke="${T.mix(T.paper, T.line, 0.35)}" stroke-width="0.4" fill="none"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${n(v[2])}pt" height="${n(v[3])}pt" viewBox="${v.map(n).join(' ')}" font-family="${esc([T.font, 'Malgun Gothic', '맑은 고딕', 'Apple SD Gothic Neo', 'Noto Sans CJK KR', 'sans-serif'].filter((f, i, a) => a.indexOf(f) === i).map((f) => (f === 'sans-serif' ? f : `'${f}'`)).join(','))}" role="img"><title>${esc(S.spec.title || S.spec.kind || '도식')}</title>${bg}${out}</svg>`;
}
const gridPath = (v, u) => { let d = ''; const s = u * 1.5; for (let x = v[0] + s; x < v[0] + v[2]; x += s) d += `M${n(x)} ${n(v[1])}V${n(v[1] + v[3])}`; for (let y = v[1] + s; y < v[1] + v[3]; y += s) d += `M${n(v[0])} ${n(y)}H${n(v[0] + v[2])}`; return d; };
module.exports = { svg, item, head, tips, esc, DASH, gridPath };
