// One page of a diagram: everything drawn on it as plain objects, which svg.js, pptx.js and drawio.js write out.
// All measures are points (1/72 inch) on the real page, so a text size of 11 is 11 pt on the slide or sheet.
const tx = require('./text.js');
const { inner, icon, like, NEUTRAL } = require('./shapes.js');

const PAGES = { slide: [960, 540, 12], 'slide-4x3': [720, 540, 12], a4: [595.3, 841.9, 10], 'a4-wide': [841.9, 595.3, 10], a3: [841.9, 1190.6, 12], 'a3-wide': [1190.6, 841.9, 12], a2: [1190.6, 1683.8, 17], 'a2-wide': [1683.8, 1190.6, 17], a1: [1683.8, 2383.9, 24], 'a1-wide': [2383.9, 1683.8, 24], web: [1200, 760, 14], square: [1080, 1080, 20], story: [1080, 1920, 24] };
PAGES.poster = PAGES.a2; PAGES.fit = [482, 420, 9]; // as wide as the text of a Word page, cut to the drawing afterwards
const MIN = { fit: 7, slide: 9, 'slide-4x3': 9, a4: 7, 'a4-wide': 7, a3: 7, 'a3-wide': 7, a2: 11, 'a2-wide': 11, poster: 11, a1: 15, 'a1-wide': 15, web: 9, square: 14, story: 18 };
const Z = { ground: 0, area: 1, link: 2, node: 3, top: 4 };

function pageOf(p = 'slide') {
  let v = PAGES[p];
  if (!v && typeof p === 'string') { const m = /^(\d+(?:\.\d+)?)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(mm|cm|in|px|pt)?$/.exec(p.trim()); if (m) { const k = { mm: 72 / 25.4, cm: 72 / 2.54, in: 72, px: 0.75, pt: 1 }[m[3] || 'mm'], w = m[1] * k, h = m[2] * k; v = [w, h, Math.max(7, 12 * Math.sqrt(w * h / 518400))]; } }
  if (!v) throw new Error(`page '${p}'? ${Object.keys(PAGES).join(', ')} or '300x200mm'`);
  return { name: p, w: v[0], h: v[1], u: v[2] };
}

class Scene {
  constructor(spec, T) {
    this.spec = spec; this.T = T; this.advice = []; try { this.page = pageOf(spec.page); } catch (e) { this.page = pageOf(); this.advice.push(`종이 '${spec.page}'을(를) 몰라 슬라이드 크기로 그렸습니다. ${String(e.message).split('? ')[1]}`); } this.w = this.page.w; this.h = this.page.h; this.u = this.page.u;
    this.m = spec.margin ?? this.u * (this.w > this.h ? 2.8 : 3.2);
    this.items = []; this.nodes = new Map(); this.links = []; this.legends = []; this.facts = Array.isArray(spec.stats) ? spec.stats.map(([a, b]) => [String(a), String(b)]) : []; this.expected = new Map(); this._g = null; this._n = 0;
  }
  /** Body of the page below the title and above legend and notes. Call legend() and stats() before reading it. */
  get area() {
    const { m, u } = this, s = this.spec, top = this._head().h, bottom = this._foot().h;
    return { x: m, y: m * 0.8 + top, w: this.w - 2 * m, h: this.h - m * 0.8 - top - m * 0.75 - bottom };
  }
  _head() {
    const s = this.spec, u = this.u, big = u * this.T.big, W = this.w - 2 * this.m, fig = s.title ? this.facts : [];
    if (!s.title) return { h: 0 };
    const logo = s.logo ? this._logo() : null, fw = fig.length ? this._figW() : 0, right = (logo ? logo.w + u * 1.6 : 0) + (fw ? fw + u * 1.6 : 0);
    let w = W - right, under = false;
    if (fw && w < W * 0.45) { w = W - (logo ? logo.w + u * 1.6 : 0); under = true; } // narrow page: figures get their own row
    const t = tx.layout([{ t: s.title, size: big, bold: true, lh: big * 1.25 }], w), sub = s.subtitle ? tx.layout(tx.paras(s.subtitle, { size: u * 1.05, lh: u * 1.5 }), w) : { h: 0 };
    const th = t.h + (sub.h ? u * 0.3 + sub.h : 0), fh = u * 3.5;
    return { t, sub, logo, big, under, fw, w, th, h: (under ? th + u * 0.9 + fh : Math.max(th, fig.length ? fh : 0, logo ? logo.h : 0)) + u * (this.w > this.h ? 1.3 : 1.5) };
  }
  _figW() { const u = this.u; return this.facts.reduce((a, [v, l]) => a + Math.max(tx.width(v, u * 2.1), tx.width(l, u * 0.85)) + u * 2.4, 0) - u * 2.4; }
  _logo() { if (!this.picture(this.spec.logo)) return null; const f = this.image0 || (this.image0 = require('./files.js').picture(this.spec.logo)), h = this.u * 2.3, w = h * f.w / f.h, k = Math.min(1, this.u * 13 / w); return { w: w * k, h: h * k, f }; }
  /** The legend in one row at the right of the header, when the title leaves the room; else it stands below the drawing. */
  _aside(H) { if (!this.legends.length || !this.spec.title || this.facts.length || this.spec.legendAt === 'bottom') return 0; const u = this.u, W = this.legends.reduce((a, l) => a + (l.line || (l.dash && !l.shape) ? u * 2.1 : u * 1.6) + tx.width(l.label, u * 0.82) + u * 1.7, 0) - u * 1.7, used = H.sub.h ? Math.max(...H.sub.paras.slice(-1).flatMap((p) => p.lines.map((t) => tx.width(t, p.size)))) : H.t.w, logo = H.logo ? H.logo.w + u * 1.6 : 0; return used + W + u * 3 + (H.logo && !H.sub.h ? logo : 0) <= this.w - 2 * this.m ? W : 0; }
  _foot() {
    const u = this.u, s = this.spec, W = this.w - 2 * this.m, size = u * 0.82; let h = 0;
    const aside = this._aside(this._head()), rows = []; let row = [], x = 0;
    for (const l of this.legends) { const lead = l.line || (l.dash && !l.shape) ? u * 2.1 : u * 1.6, w = lead + tx.width(l.label, size) + u * 1.7; if (x + w - u * 1.7 > W && row.length) { rows.push(row); row = []; x = 0; } row.push({ ...l, x, w, lead }); x += w; }
    if (row.length) rows.push(row);
    const note = tx.layout(tx.paras(s.note, { size, lh: size * 1.45 }), W), src = tx.layout(tx.paras(s.source, { size: u * 0.75, lh: u * 1.05 }), W);
    if (rows.length && !aside) h += rows.length * u * 1.55 + u * 0.35; if (note.h) h += note.h + u * 0.35; if (src.h) h += src.h + u * 0.3;
    return { rows, aside, note, src, size, h: h ? h + u * 0.6 : 0 };
  }
  /** Key figures at the upper right: stats([['120명', '전체 인원'], …]). */
  stats(list) { if (this.spec.stats === false) return; this.facts = (Array.isArray(this.spec.stats) ? this.spec.stats : list).map(([a, b]) => [String(a), String(b)]); }
  /** Legend entries below the drawing: { label, color, shape, line: true, dash, head, icon }. */
  legend(list) { if (this.spec.legend === false) return; this.legends = Array.isArray(this.spec.legend) ? this.spec.legend : list; }
  /** Words of the source that must be readable in the picture; check() looks for them. */
  expect(...words) { for (const w of words.flat(3)) if (w != null && String(w).trim()) this.expected.set(String(w).trim(), 1); }
  /** A value that stands in the picture in other words (`-57` as `기원전 57`): the check for missing words lets it pass. */
  rewrote(...raw) { this.rewritten = [...(this.rewritten || []), ...raw.flat().map(String)]; }
  say(text) { this.advice.push(text); }

  add(it, z) { it.z = it.z ?? (Z[z] ?? Z.node); if (this._g) it.g = it.g || this._g; it.n = this._n++; this.items.push(it); return it; }
  /** Box options of a surface of the theme: S.look('card'), 'panel', 'end', 'decision', 'focus', 'tile'; `more` wins. */
  look(name, more = {}) { const k = this.u * (this.k || 1) / 12; return { r: (name === 'panel' ? this.T.R : this.T.r) * k, ...this.T.s[name], ...more }; }
  /** Box options of a state of work: 'done', 'running', 'late', 'planned', 'hold'; the same in every theme, told apart in grey print, never the brand colour. */
  state(name, more = {}) { return { r: this.T.r * this.u / 12, ...this.T.state[name], ...more }; }
  /** Link options of a rank of line: S.way('main'), 'side', 'back'. */
  way(rank = 'side') { const [color, lw, dash] = this.T.way[rank]; return { color, lw: lw * this.u / 12 * Math.sqrt(this.k || 1), dash }; }
  /** Smallest type this page can carry. */
  get floor() { return MIN[this.page.name] ?? this.u * 0.68; }
  /** Everything drawn inside fn becomes one group in PowerPoint and draw.io (a box with its icon and photo, for example). */
  group(name, fn) { const old = this._g; this._g = `${old ? old + '\u0001' : ''}${name}\u0000${this._n}`; try { return fn(); } finally { this._g = old; } }

  /** A shape with text. id (or null), left, top, width, height, options:
   *  shape rect|round|pill|circle|diamond|cylinder|hex|para|chevron|pentagon|triangle|trapezoid|doc|note|cloud, fill, line, lw, dash, r, cut,
   *  text (string or paragraphs), size, bold, color, align left|center|right, valign top|middle|bottom, pad or [l,t,r,b], z ground|area|node|top, name */
  box(id, x, y, w, h, o = {}) {
    const T = this.T, shape = o.shape || (T.r ? 'round' : 'rect');
    const it = { k: 'box', id: id ?? null, x, y, w, h, shape: shape === 'round' && (o.r ?? T.r) <= 0 ? 'rect' : shape, r: o.r ?? T.r, cut: o.cut, fill: o.fill === undefined ? T.paper : o.fill, alpha: o.alpha, line: o.line === undefined ? T.line : o.line, lw: o.lw ?? T.lw, dash: o.dash, align: o.align || 'center', valign: o.valign || 'middle', name: o.name, link: o.link, panel: o.panel, lane: o.lane };
    const p = o.pad ?? this.u * 0.45, pad = Array.isArray(p) ? p : [p, p, p, p], inn = inner(it.shape, w, h, it);
    it.pad = pad; it.inn = inn;
    const ps = tx.paras(o.text, { size: o.size || this.u, bold: o.bold, color: o.color || (it.fill ? T.on(it.fill) === '#FFFFFF' && !T.dark ? '#FFFFFF' : T.dark ? (T.on(it.fill)) : T.ink : T.ink), lh: o.lh, nowrap: o.nowrap });
    const tw = w - pad[0] - pad[2] - inn[0] - inn[2], th = h - pad[1] - pad[3] - inn[1] - inn[3];
    it.t = tx.layout(ps, tw); it.tw = tw; it.th = th;
    this.add(it, o.z || 'node'); if (id != null) this.nodes.set(id, it);
    return it;
  }
  /** Free text. With w it wraps, without it stays on one line; x is the left edge, centre or right edge according to align. Returns { h, w }. */
  text(x, y, t, o = {}) {
    const ps = tx.paras(t, { size: o.size || this.u, bold: o.bold, color: o.color || this.T.ink, lh: o.lh });
    const l = tx.layout(ps.map((p) => (o.w ? p : { ...p, nowrap: true })), o.w || 1e6), w = o.w || l.w + 0.5, a = o.align || 'left', h = o.h ?? l.h;
    const left = o.w ? x : a === 'center' ? x - w / 2 : a === 'right' ? x - w : x;
    const it = { k: 'text', x: left, y, w, h, t: l, tw: w, th: h, align: a, valign: o.valign || 'top', wrap: !!o.w, name: o.name, id: o.id ?? null, halo: o.halo, rot: o.rot };
    this.add(it, o.z || 'top'); return { ...l, item: it };
  }
  /** Any outline: an SVG path string in page coordinates. */
  path(d, o = {}) { return this.add({ k: 'path', d, fill: o.fill ?? null, alpha: o.alpha, line: o.line ?? null, lw: o.lw ?? this.T.lw, dash: o.dash, head: o.head, tail: o.tail, name: o.name, cap: o.cap, border: o.border }, o.z || 'node'); }
  /** A line that belongs to no box: rule, axis, bracket. pts [[x,y],…] */
  line(pts, o = {}) { return this.path('M' + pts.map((p) => p.map((v) => Math.round(v * 100) / 100).join(' ')).join('L'), { line: this.T.line, z: 'area', ...o }); }
  /** An icon in a square of `size` whose upper left corner is x, y. */
  icon(name, x, y, size, color, o = {}) {
    let d = icon(name); if (!d) { const near = like(name); this.say(near === NEUTRAL ? `아이콘 '${name}'은(는) 없고 비슷한 것도 없어 점으로 표시했습니다. 있는 이름: iconNames('낱말')` : `아이콘 '${name}'이(가) 없어 '${near}'(으)로 그렸습니다. 다른 이름: iconNames('낱말')`); d = icon(near); }
    if (!d) { this.say(`아이콘 '${name}'이 없습니다. kit/icons.json의 이름을 쓰거나 npm install -g @tabler/icons 로 전체를 받습니다.`); return null; }
    return this.add({ k: 'icon', d, x, y, size, color: color || this.T.ink, lw: o.lw ?? Math.max(0.9, size / 24 * 1.7), name: o.name || name }, o.z || 'node');
  }
  /** Can this picture be read? If not it is named once and the drawing goes on without it. */
  picture(file) { try { require('./files.js').picture(file); return true; } catch { const t = `그림 파일을 읽을 수 없어 빼고 그렸습니다: ${file}`; if (!this.advice.includes(t)) this.say(t); return false; } }
  /** A picture file; round: true cuts a circle (portraits), a number rounds the corners. It fills the box, cropped to the middle. */
  image(file, x, y, w, h, o = {}) { if (!this.picture(file)) return null; const f = require('./files.js').picture(file); return this.add({ k: 'image', f, x, y, w, h, round: o.round, fit: o.fit || 'cover', name: o.name || 'image' }, o.z || 'node'); }
  /** A real table (native in PowerPoint). cols: widths; rows: [[cell]], a cell is text or { t, fill, color, bold, align, size, span }. */
  table(x, y, cols, rows, o = {}) {
    const T = this.T, size = o.size || this.u * 0.9, px = o.px ?? size * 0.6, py = o.py ?? size * 0.4;
    const cells = rows.map((r, i) => r.map((c) => { c = c && typeof c === 'object' && !Array.isArray(c) ? c : { t: c }; const head = i < (o.head ?? 1); return { align: 'left', size, bold: head, color: head ? (o.color != null ? T.hue(o.color).on : T.sub) : T.ink, fill: head && o.color != null ? T.hue(o.color).base : null, ...c }; }));
    const hs = cells.map((r, i) => { let j = 0; return Math.max(o.rowH?.[i] ?? o.rowH ?? 0, ...r.map((c) => { const w = cols.slice(j, j + (c.span || 1)).reduce((a, b) => a + b, 0) - 2 * px; j += c.span || 1; c.l = tx.layout(tx.paras(c.t, { size: c.size, bold: c.bold, color: c.color }), w); return c.l.h + 2 * py; })); });
    const extra = o.h ? Math.max(0, o.h - hs.reduce((a, b) => a + b, 0)) / hs.length : 0, H = hs.map((h) => h + extra);
    const it = this.add({ k: 'table', x, y, w: cols.reduce((a, b) => a + b, 0), h: H.reduce((a, b) => a + b, 0), cols, rows: cells, hs: H, px, py, head: o.head ?? 1, headLine: o.color != null ? null : T.ink, line: o.line || T.line, lw: o.lw ?? 0.75, name: o.name || '표' }, o.z || 'node'); return it;
  }
  /** A connector between two boxes; route() finds its way later. o: label, dash, both, head, tail (arrow|open|triangle|diamond|dot|none|one|many|zero-one|zero-many),
   *  color, lw, from/to side ('left','right','top','bottom'), shape ortho|straight|curve, points (fixed way) */
  link(a, b, o = {}) {
    for (const id of [a, b]) if (!this.nodes.has(id)) throw new Error(`연결할 상자 '${id}'가 없습니다. 있는 이름: ${[...this.nodes.keys()].slice(0, 60).join(', ')}`);
    const it = { k: 'link', a, b, label: o.label, dash: o.dash, head: o.both && o.head === 'none' ? 'arrow' : o.head ?? 'arrow', tail: o.both ? 'arrow' : o.tail ?? 'none', color: o.color || this.T.sub, lw: o.lw ?? this.T.lw * 1.15, from: o.from, to: o.to, shape: o.shape || 'ortho', points: o.points, labelSize: o.labelSize, labelColor: o.labelColor, near: o.near, name: o.name, portsA: o.portsA, portsB: o.portsB, weight: o.weight, bus: o.bus, w: o.w, sign: o.sign, signColor: o.signColor, no: o.no };
    this.add(it, o.z || 'link'); this.links.push(it); return it;
  }
  route(o) { return require('./route.js').route(this, o); }

  _frame() {
    if (this._framed) return; this._framed = true; this._g = null;
    const s = this.spec, T = this.T, u = this.u, m = this.m, y0 = m * 0.8, H = this._head(), F = this._foot();
    if (T.rule && s.title) this.path(`M${m} ${y0 - u * 0.75}H${this.w - m}`, { line: T.ink, lw: 1.6 * u / 12, z: 'ground', name: '괘선' });
    if (s.title) {
      const it = this.box('@title', m, y0, H.w, H.t.h, { shape: 'rect', fill: null, line: null, pad: 0, align: 'left', valign: 'top', text: [{ t: s.title, size: H.big, bold: true, lh: H.big * 1.25 }], z: 'top', name: '제목' }); it.title = true;
      if (H.sub.h) this.text(m, y0 + H.t.h + u * 0.3, tx.paras(s.subtitle, { size: u * 1.05, color: T.sub, lh: u * 1.5 }), { w: H.w, name: '부제' });
      let right = this.w - m;
      if (H.logo) { this.add({ k: 'image', f: H.logo.f, x: right - H.logo.w, y: y0, w: H.logo.w, h: H.logo.h, fit: 'contain', name: '로고' }, 'top'); right -= H.logo.w + u * 1.6; }
      let x = H.under ? m : right - H.fw; const y = H.under ? y0 + H.th + u * 0.9 : y0;
      this.facts.forEach(([v, l], i) => { const w = Math.max(tx.width(v, u * 2.1), tx.width(l, u * 0.85)); this.text(x, y, [{ t: v, size: u * 2.1, thin: true, lh: u * 2.3, color: T.ink }, { t: l, size: u * 0.85, color: T.sub, lh: u * 1.15 }], { name: `수치 ${l}` }); x += w + u * 2.4; });
    }
    let y = this.h - m * 0.75 - F.h + u * 0.6; const foot = y; if (F.aside) y = y0 + (H.sub.h ? H.t.h + u * 0.3 + H.sub.h - u * 1.5 : H.t.h / 2 - u * 0.75);
    for (const row of F.rows) {
      for (const l of row) {
        const h = T.hue(l.color ?? 'gray'), cx = (F.aside ? this.w - m - F.aside : m) + l.x, cy = y + u * 0.75;
        if (l.icon) this.icon(l.icon, cx, cy - u * 0.6, u * 1.2, h.text, { z: 'top' });
        else if (l.line || (l.dash && !l.shape)) this.path(`M${cx} ${cy}H${cx + u * 1.6}`, { line: l.stroke || (l.color == null ? T.sub : h.base), lw: l.lw || T.lw * 1.3, dash: l.dash, head: l.head ?? 'none', z: 'top', name: '범례' });
        else this.box(null, cx, cy - u * 0.42, u * (l.shape === 'diamond' || l.shape === 'pill' ? 1.3 : 1), u * 0.84, { shape: l.shape || 'rect', fill: l.fill !== undefined ? l.fill : l.dash ? null : h.base, dash: l.edgeDash || l.dash, line: l.edge || (l.dash ? T.sub : null) || (T.print ? T.ink : null), z: 'top', name: '범례' });
        this.text(cx + l.lead, cy - F.size * 0.66, l.label, { size: F.size, color: T.sub, name: '범례' });
      }
      y += u * 1.55;
    }
    if (F.aside) y = foot; else if (F.rows.length) y += u * 0.35;
    if (F.note.h) { this.text(m, y, tx.paras(s.note, { size: F.size, lh: F.size * 1.45, color: T.ink }), { w: this.w - 2 * m, name: '주' }); y += F.note.h + u * 0.35; }
    if (F.src.h) this.text(m, y, tx.paras(s.source, { size: u * 0.75, lh: u * 1.05, color: T.sub }), { w: this.w - 2 * m, name: '출처' });
    this.items.sort((a, b) => a.z - b.z || a.n - b.n);
    // members of a group stay together, at the place of the first one; groups may hold groups
    const pack = (list, depth) => { const seen = new Map(), out = []; for (const it of list) { const path = it.g ? it.g.split('\u0001') : []; if (path.length <= depth) { out.push([it]); continue; } const k = path[depth]; if (seen.has(k)) seen.get(k).push(it); else { const l = [it]; l.sub = true; seen.set(k, l); out.push(l); } } return out.flatMap((l) => (l.sub ? pack(l, depth + 1) : l)); };
    this.items = pack(this.items, 0);
  }
}
module.exports = { Scene, PAGES, pageOf, Z };
