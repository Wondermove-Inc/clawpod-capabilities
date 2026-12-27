// Text measuring with the real advance widths of Noto Sans CJK KR (맑은 고딕 is equal for Hangul and a little narrower in Latin).
const W = require('./widths.json');
const table = {};
for (const k of ['regular', 'medium', 'bold']) table[k] = new Map([...W.chars].map((c, i) => [c, W[k][i] / 1000]));
const wide = (c) => { const o = c.codePointAt(0); return o >= 0xac00 && o <= 0xd7a3 ? 0.92 : o < 0x1100 ? 0.6 : 1; };
const LH = 1.32; // line height, em

function width(s, size, bold) {
  const t = table[bold ? 'bold' : 'regular'];
  let w = 0;
  for (const c of String(s)) w += t.get(c) ?? wide(c);
  return w * size;
}
/** Lines of `s` in `max` points: breaks at spaces, only a word longer than the line is cut. '\n' stays a break. */
function wrap(s, max, size, bold) {
  const out = [];
  for (const para of String(s).split('\n')) {
    let line = '';
    for (let word of para.split(' ')) {
      const next = line ? line + ' ' + word : word;
      if (width(next, size, bold) <= max + 0.01) { line = next; continue; }
      if (line) out.push(line);
      while (width(word, size, bold) > max && word.length > 1) {
        let n = word.length - 1;
        while (n > 1 && width(word.slice(0, n), size, bold) > max) n--;
        out.push(word.slice(0, n)); word = word.slice(n);
      }
      line = word;
    }
    out.push(line);
  }
  return out;
}
/** Narrowest width at which `s` takes at most `lines` lines (so that a short title breaks into even halves). */
function balance(s, lines, size, bold) {
  const full = Math.max(...String(s).split('\n').map((p) => width(p, size, bold)));
  if (lines <= 1) return full;
  const n = String(s).split('\n').length;
  let lo = Math.max(...String(s).split(/\s/).map((w) => width(w, size, bold))), hi = full;
  if (wrap(s, lo, size, bold).length <= Math.max(lines, n)) return lo;
  for (let i = 0; i < 12; i++) { const m = (lo + hi) / 2; if (wrap(s, m, size, bold).length <= Math.max(lines, n)) hi = m; else lo = m; }
  return hi + 0.1;
}
/** Paragraphs as given to box()/text(): 'a\nb', {t,size,bold,color,align,gap,runs,cells} or a list of them -> full objects. */
function paras(t, d) {
  if (t == null || t === '') return [];
  return (Array.isArray(t) ? t : [t]).filter((p) => p != null && p !== false && p !== '').flatMap((p) => {
    p = typeof p === 'object' ? { ...d, ...p } : { ...d, t: String(p) };
    p.size = p.size || d.size;
    if (p.runs || p.cells) return [p];
    return String(p.t).split('\n').map((line, i) => ({ ...p, t: line, gap: i ? 0 : p.gap }));
  });
}
/** Breaks paragraphs to a width. Returns [{…para, lines:[…], h}] and the total height. */
function layout(ps, w) {
  let h = 0, max = 0;
  const out = ps.map((p, i) => {
    const lh = p.lh || p.size * LH;
    if (p.runs || p.cells) {
      const pw = p.runs ? p.runs.reduce((a, r) => a + width(r.t, r.size || p.size, r.bold ?? p.bold), 0) : w;
      max = Math.max(max, pw); const gap = i ? p.gap || 0 : 0; h += lh + gap;
      return { ...p, lh, gap, lines: [null] };
    }
    const lines = p.nowrap ? [p.t] : wrap(p.t, w, p.size, p.bold), gap = i ? p.gap || 0 : 0;
    max = Math.max(max, ...lines.map((l) => width(l, p.size, p.bold)));
    h += lines.length * lh + gap;
    return { ...p, lh, gap, lines };
  });
  return { paras: out, h, w: max };
}
module.exports = { width, wrap, balance, paras, layout, LH };
