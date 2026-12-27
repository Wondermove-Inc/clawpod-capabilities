// Advice after drawing: what a colleague would mark on the page. Never stops anything.
const hit = (a, b, m) => a.x + m < b.x + b.w && b.x + m < a.x + a.w && a.y + m < b.y + b.h && b.y + m < a.y + a.h;
const words = (it) => (it.k === 'table' ? it.rows.flat().map((c) => c.l) : it.t ? [it.t] : []).flatMap((l) => l.paras.map((p) => (p.cells || p.runs ? (p.cells || p.runs).map((c) => c.t).join(' ') : p.t)));
const name = (it) => (words(it)[0] || it.name || it.id || it.k).slice(0, 24);

function check(S) {
  const out = [...S.advice, ...new Set(S.T.notes || [])], flat = (s) => String(s).replace(/\s+/g, ''), all = flat(S.items.flatMap(words).join('\u0001'));
  const lost = [...S.expected.keys()].filter((w) => !all.includes(flat(w)));
  if (lost.length) out.push(`원본에 있는데 그림에 없는 글 ${lost.length}개: ${lost.slice(0, 12).join(', ')}${lost.length > 12 ? ' …' : ''}`);
  const full = [], small = new Map(), solid = S.items.filter((i) => ((i.k === 'box' && i.z >= 3) || i.k === 'text' || i.k === 'table') && !i.free).map((i) => (i.k !== 'text' ? i : Object.assign(Object.create(i), { w: Math.min(i.w, i.t.w), x: i.x + Math.max(0, i.w - i.t.w) * (i.align === 'right' ? 1 : i.align === 'center' ? 0.5 : 0), h: i.t.h, y: i.y + (i.valign === 'middle' ? (i.h - i.t.h) / 2 : i.valign === 'bottom' ? i.h - i.t.h : 0) }))), min = S.floor;
  for (const it of S.items) {
    if (it.k === 'box' && it.t.paras.length && !it.title && (it.t.h > it.h - (it.inn[1] + it.inn[3]) * 0.5 + 1 || it.t.w > it.w - (it.inn[0] + it.inn[2]) * 0.8 + 1.5)) full.push(name(it));
    if (it.x != null && it.k !== 'icon' && !it.rot && (it.x < -0.5 || it.y < -0.5 || it.x + it.w > S.w + 0.5 || it.y + it.h > S.h + 0.5)) out.push(`'${name(it)}'이(가) 종이 밖으로 나갑니다.`);
    if (it.t) for (const p of it.t.paras) if (p.size < min - 0.05 && p.t !== '') small.set(p.size.toFixed(1), (small.get(p.size.toFixed(1)) || 0) + 1);
  }
  if (full.length) out.push(`글이 상자보다 큽니다: ${full.slice(0, 8).join(', ')}`);
  if (small.size) out.push(`작은 글씨 ${[...small].map(([s, n]) => `${s}pt ${n}곳`).join(', ')} (이 크기에서 권하는 최소 ${min}pt). ${/^a[123]/.test(S.page.name) ? '여러 쪽으로 나누면 잘 읽힙니다.' : "더 큰 종이(page: 'a3-wide')나 여러 쪽으로 나누는 방법이 있습니다."}`);
  const over = [];
  for (let i = 0; i < solid.length; i++) for (let j = i + 1; j < solid.length; j++) { const a = solid[i], b = solid[j]; if ((a.g && a.g === b.g) || a.title || b.title || !hit(a, b, 1.2)) continue; const inside = (p, q) => p.x >= q.x - 0.6 && p.y >= q.y - 0.6 && p.x + p.w <= q.x + q.w + 0.6 && p.y + p.h <= q.y + q.h + 0.6; if (inside(a, b) || inside(b, a)) { if (a.panel || b.panel) continue; if (a.k === 'box' && b.k === 'box' && !(a.id != null && b.id != null)) continue; if (a.k !== b.k) continue; } over.push(`${name(a)} / ${name(b)}`); }
  if (S.used && S.spec.kind !== 'tabledef' && (S.used[1] < 0.62 || S.used[0] < 0.62)) out.push(`그림이 종이 ${S.used[1] <= S.used[0] ? '높이' : '너비'}의 ${Math.round(Math.min(...S.used) * 100)}%만 씁니다. 사용자가 준 조건, 준비물, 숫자, 기한, 문의 가운데 빠진 것이 있으면 넣고, 없으면 그림에 맞는 종이(page: 'fit', 'a4-wide' 등)를 쓰세요.`);
  const twice = S.facts.filter(([v]) => flat(`${S.spec.title || ''} ${S.spec.subtitle || ''}`).includes(flat(v)) && /\D/.test(v)); if (S.spec.title && twice.length) out.push(`제목 옆 숫자가 제목이나 부제를 되풀이합니다: ${twice.map((t) => t[0]).join(', ')}. 다른 숫자를 놓거나 부제에서 빼세요.`);
  if (over.length) out.push(`겹침 ${over.length}곳: ${over.slice(0, 6).join(', ')}`);
  const thru = [];
  for (const l of S.links) for (let k = 0; l.pts && k + 1 < l.pts.length; k++) { const [a, b] = [l.pts[k], l.pts[k + 1]]; for (const it of solid) { if (it.id != null && (it.id === l.a || it.id === l.b)) continue; if (it.panel && l.pts.length) { const q = S.nodes.get(l.a), z = S.nodes.get(l.b); if ([q, z].some((n) => n && n.x >= it.x && n.x + n.w <= it.x + it.w && n.y >= it.y && n.y + n.h <= it.y + it.h)) continue; } if (it.ofLink === l || it.title || it.halo || (it.g && [l.a, l.b].some((id) => S.nodes.get(id)?.g === it.g))) continue; const q = it.shape === 'circle' ? it.w * 0.15 : it.shape === 'diamond' ? it.w * 0.25 : 0; if (cuts(a, b, q ? { x: it.x + q, y: it.y + q * it.h / it.w, w: it.w - 2 * q, h: it.h * (1 - 2 * q / it.w) } : it)) thru.push(`${l.a} → ${l.b} 선이 '${name(it)}' 위로`); } }
  if (thru.length) out.push(`선이 상자나 글 위로 지나갑니다: ${[...new Set(thru)].slice(0, 6).join(', ')}`);
  return out;
}
/** Words that place things and aren't printed as they stand. */
const PLACING = { forces: /^(신규|대체|공급|구매|경쟁)/, floors: /층$/, runofshow: /^모두$/, dfd: /^\(\d/ };
/** Compares the words of the source as they were typed with the words on all pages: whatever was read and does not stand there is named, however it was understood.
 *  First words of every line count for all kinds, the further cells for the kinds that print them; ids, options and remarks don't. */
const CELLS = new Set(['org', 'process', 'people', 'network', 'family', 'ecosystem', 'supply', 'contacts', 'approval', 'valuechain', 'matrixorg']);
function unsaid(spec, pages) {
  const { COMMENT } = require('./read.js'), tight = (t) => String(t).toLowerCase().replace(/(\d),(?=\d{3})/g, '$1').replace(/[\s()<>[\]*'"·,.:;~→\u2026‘’“”]|\\n/g, ''), all = tight(pages.flatMap((p) => p.items.flatMap(words)).join('\u0001')), lost = [], alias = [];
  const said = new Set(pages.flatMap((p) => [...(p.rewritten || [])]).map(tight)), there = (t) => { const k = tight(t); if (!k || all.includes(k) || said.has(k) || (/^\s*\d{1,3}[.)]\s+\S/.test(t) && all.includes(tight(String(t).replace(/^\s*\d{1,3}[.)]\s+/, '')))) || (/^\s*[-−]\d/.test(t) && all.includes(k.replace(/^[-−]/, '')))) return true; const w = String(t).split(/[\s,·/~]+/).map(tight).filter((q) => q.length > 1); return w.length > 1 && w.filter((q) => all.includes(q)).length >= w.length * 0.75; };
  const before = spec.left?.length ? [`가져온 자료에서 옮기지 못한 것 ${spec.left.length}개: ${spec.left.slice(0, 10).join(' / ')}${spec.left.length > 10 ? ' …' : ''}`] : []; if (spec.draw || !spec.kind) return before;
  const every = Object.values(spec).filter((v) => typeof v === 'string').join('\n');
  for (const [key, v] of Object.entries(spec)) {
    if (typeof v !== 'string' || !v.includes('\n') || ['title', 'subtitle', 'note', 'source', 'ending', 'areas'].includes(key)) continue; const link = key === 'links' || key === 'relations';
    for (const raw of v.split('\n')) {
      if (!raw.trim() || COMMENT.test(raw) || /\{[^{}]*\b(plain|nolabel)\b[^{}]*\}/.test(raw) || PLACING[spec.kind]?.test(raw.trim())) continue; const line = raw.trim().replace(/\s*\{[^{}]*\}/g, '');
      if (link) { const m = /:\s+(.+)$/.exec(line); if (m && !there(m[1].replace(/^\d{1,2}[.)]\s*/, ''))) lost.push(m[1]); continue; }
      if (/\s(=>|\.\.>|->|>|<>|--)\s/.test(line) || /^==|^(alt|else|loop|opt|par|end|note|wait)\b/i.test(line)) continue; const cells = line.split(/\s*\|\s*/); let head = cells.shift().replace(/^[-=+vx]\s+/, ''); const e = /^([^=<(]+?)\s=\s(.+)$/.exec(head);
      if (e) { if (there(e[2])) { if (CELLS.has(spec.kind) && !there(e[1]) && every.split(e[1].trim()).length < 3 && e[1].trim().length > 1 && /[가-힣]/.test(e[1])) alias.push(`'${line.slice(0, 40)}'의 '${e[1].trim()}'`); head = ''; } else head = e[2]; }
      const q = /^([^:]{1,12}):\s+(.+)$/.exec(head); if (q && !there(head)) { for (const t of q[2].split(/\s+\/\s+/)) if (!there(t) && !/^[\d.]+$/.test(t.trim())) lost.push(t); } else if (head && !there(head)) lost.push(head);
      if (CELLS.has(spec.kind)) for (const c of cells) for (const t of c.split(/\s+[/+]\s+/)) if (!there(t)) lost.push(t);
    }
  }
  const out = before; if (lost.length) out.push(`소스에 적힌 글 가운데 그림에 없는 것 ${lost.length}개: ${[...new Set(lost)].slice(0, 14).join(' / ')}${lost.length > 14 ? ' …' : ''}`); if (alias.length) out.push(`' = ' 왼쪽은 선을 이을 때 쓰는 짧은 이름이라 그림에 나오지 않습니다: ${alias.slice(0, 8).join(', ')}. 글로 보이려면 '='를 ':'로 바꾸세요.`); return out;
}
/** Does the segment enter the box (shrunk a little)? */
function cuts(a, b, r) {
  const m = 1; let t0 = 0, t1 = 1; const dx = b[0] - a[0], dy = b[1] - a[1];
  for (const [p, q] of [[-dx, a[0] - r.x - m], [dx, r.x + r.w - m - a[0]], [-dy, a[1] - r.y - m], [dy, r.y + r.h - m - a[1]]]) { if (Math.abs(p) < 1e-9) { if (q < 0) return false; } else { const t = q / p; if (p < 0) t0 = Math.max(t0, t); else t1 = Math.min(t1, t); } }
  return t0 < t1;
}
module.exports = { check, cuts, unsaid };
