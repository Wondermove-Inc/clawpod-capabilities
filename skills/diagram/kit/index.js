// Diagram kit. const { draw } = require('<skill>/kit'); draw('out/조직도', { kind: 'org', title: '…', … });
// One source gives .pptx, .drawio, .svg, .pdf and .png. Files: scene.js (drawing calls), route.js (connectors), place.js (arranging),
// kinds/*.js (one function per kind), svg.js, pptx.js, drawio.js (outputs), read.js (data in), check.js (advice).
const fs = require('fs'), path = require('path');
const { theme } = require('./theme.js');
const { keys } = require('./keys.js');
const { Scene } = require('./scene.js');
const { fill, scale, box } = require('./fill.js');
const { keepFoot, drawFoot } = require('./parts.js');

const KINDS = {};
for (const f of fs.readdirSync(path.join(__dirname, 'kinds')).filter((n) => n.endsWith('.js')).sort()) for (const [name, fn] of Object.entries(require(`./kinds/${f}`))) { if (KINDS[name]) throw new Error(`kind '${name}' is defined twice (kinds/${f})`); KINDS[name] = fn; }

/** Builds the page(s) of one source without writing files. */
function scene(spec, keep) {
  const k = keys(spec), pages = sheets(k.spec, keep, k); pages.notes.unshift(...k.notes); return pages;
}
function sheets(spec, keep, k) {
  let pages; try { if (k.missing.length && k.bare) throw new TypeError(); pages = build(spec, keep); } catch (e) {
    if (!k.missing.length && !(e instanceof TypeError)) throw e; // a message of the kind itself says it better
    const why = k.missing.length ? `kind '${spec.kind}'에 꼭 필요한 키가 없습니다: ${k.missing.join(', ')}.` : `kind '${spec.kind}'의 소스를 읽지 못했습니다(${e.message}).`; throw new Error(`${why}${k.takes ? ` 받는 키: ${k.takes}.` : ''} 받은 키: ${Object.keys(spec).join(', ')}. 쓰는 법은 references의 그 종류와 samples를 보세요.`, { cause: e });
  }
  if (k.missing.length) pages.notes.push(`kind '${spec.kind}'에 보통 있는 키가 없습니다: ${k.missing.join(', ')}. 받는 키: ${k.takes}`);
  if (spec.page != null || pages.length > 1 || spec.draw || spec.areas || pages[0].page.name !== 'slide') return pages; // with `areas` the author is told how to make room
  // nobody asked for a slide: what is too small to read there goes on a sheet twice as large
  const least = Math.min(...pages[0].items.flatMap((i) => (i.t ? i.t.paras.filter((p) => p.t !== '').map((p) => p.size) : []))); if (least >= pages[0].floor * 0.86) return pages;
  const big = build({ ...spec, page: 'a3-wide' }, keep); for (const p of big) p.say('슬라이드에서는 글씨가 너무 작아 A3 가로로 그렸습니다. page: \'slide\'로 정하면 슬라이드에 넣습니다.'); return big;
}
function build(spec, keep) {
  let brand = spec.brand; const own = [].concat(brand || []); if (own.some((b) => /\.\w{3,4}$/.test(b))) brand = own.flatMap((b) => (/\.\w{3,4}$/.test(b) ? require('./read.js').colours(b) : b));
  const T = theme(spec.theme, { ...spec, brand }), S = new Scene(spec, T); S.keep = keep || {};
  const kind = spec.draw ? (s) => spec.draw(s, s.area, T) : KINDS[spec.kind];
  if (!kind) throw new Error(`kind '${spec.kind}'? ${Object.keys(KINDS).sort().join(', ')}`);
  keepFoot(S); const made = kind(S, spec, T), pages = [].concat(made instanceof Scene || (Array.isArray(made) && made[0] instanceof Scene) ? made : S);
  for (const p of pages) {
    if (spec.extra && !spec.draw) spec.extra(p, p.area, T);
    if (p.links.some((l) => !l.pts) && !p.links.some((l) => l.pts)) fill(p); // the lines are laid at the final size
    if (p.links.some((l) => !l.pts)) p.route(p.routing || {});
    fill(p);
    const fits = p.spec.page === 'fit'; if (fits) { const b = box(p), f = p._foot(); scale(p, 1, 0, p.area.y - b[1]); p.h = p.area.y + b[3] - b[1] + f.h + p.m * 0.75; }
    drawFoot(p); if (fits || spec.crop) crop(p);
    p._frame();
  }
  pages.notes = require('./check.js').unsaid(spec, pages); pages.places = S.places || pages.find((p) => p.places)?.places; return pages;
}
/** Another page of the same source (overview and parts, for example). */
function page(S, more) { const s = new Scene({ ...S.spec, ...more }, S.T); s.keep = S.keep; return s; }
function crop(S) {
  S._frame(); let a = 1e9, b = 1e9, c = -1e9, d = -1e9; const { bounds, parse } = require('./shapes.js');
  for (const i of S.items) { const r = i.k === 'path' ? bounds(parse(i.d)) : i.k === 'icon' ? [i.x, i.y, i.x + i.size, i.y + i.size] : i.k === 'link' ? bounds((i.pts || []).map((p) => ['L', ...p])) : i.title ? [i.x, i.y, i.x + i.t.w, i.y + i.t.h] : [i.x, i.y, i.x + i.w, i.y + i.h]; a = Math.min(a, r[0]); b = Math.min(b, r[1]); c = Math.max(c, r[2]); d = Math.max(d, r[3]); }
  const m = S.u; S.crop = [a - m, b - m, c - a + 2 * m, d - b + 2 * m];
}

/** The base name to write to: a file that is there and is not as the kit wrote it belongs to the user (edited, or somebody else's); then 'name-2' is used, or the next free one. */
function free(dir, base, ends) {
  const { ours } = require('./files.js'); for (let k = 1; ; k++) { const b = k > 1 ? `${base}-${k}` : base, taken = ends.map((e) => b + e).filter((f) => fs.existsSync(path.join(dir, f)) && !ours(path.join(dir, f), b)); if (!taken.length) return [b, k]; if (k === 1) free.taken = taken; }
}
/** Writes the files. what: a source, or a list of sources for several pages in one file.
 *  o.formats: any of pptx, drawio, svg, pdf, png, html (default: pptx, svg, pdf, png); o.px: width of the PNG (2400, upright pages 1920). */
function draw(out, what, o = {}) {
  out = path.resolve(out.replace(/\.(pptx|svg|png|pdf|drawio|html)$/i, (m, e) => { o = { formats: [e.toLowerCase()], ...o }; return ''; }));
  const specs = [].concat(what).map((s) => (o.connectors ? { ...s, connectors: o.connectors } : s)), formats = o.formats || specs[0].formats || ['pptx', 'svg', 'pdf', 'png'], t0 = Date.now(), dir = path.dirname(out), base = path.basename(out);
  fs.mkdirSync(dir, { recursive: true });
  // where everything stood last time: a changed source keeps the rest in its place
  const memo = path.join(dir, `.${base}.places.json`); let old = {}; if (o.fresh !== true) try { old = JSON.parse(fs.readFileSync(memo, 'utf8')); } catch { /* first time */ }
  const form = (s) => [s.kind, s.page, s.dir, s.layout, s.tiers, s.style, s.across, s.down, s.cols, s.fixed, ...(Object.values(s).filter((v) => typeof v === 'string').join(' ').match(/\b(across|down|cols: ?\d+|fixed|plain|strip|band|bar|col: ?\d+|row: ?\d+)\b(?=[^{}]*\})/g) || [])].join('|');
  const kept = specs.map((s, i) => { const q = old[s.id || i]; if (!q || q.form !== form(s)) return undefined; const k = Object.keys(q.cells || q.xy || {}), t = JSON.stringify(s); return !k.length || k.filter((n) => t.includes(n)).length * 2 >= k.length ? q : undefined; }); // laid out another way, or another diagram: the old places are forgotten
  const lines = specs.reduce((n, s) => n + (Object.values(s).filter((v) => typeof v === 'string').join('\n').match(/\s(=>|\.\.>|<>|->|>|--)\s/g) || []).length, 0); if (!o.quiet && lines > 60) console.log(`선이 ${lines}개인 큰 그림이라 약 ${Math.max(10, Math.round(lines * lines / 5000) * 10)}초 걸립니다. 끝나면 파일 이름이 나옵니다.`);
  const sets = specs.map((s, i) => scene(s, kept[i])), pages = sets.flat(), places = Object.fromEntries(specs.map((s, i) => [s.id || i, { ...sets[i].places, form: form(s) }]));
  const nth = pages.map((_, i) => (pages.length > 1 ? `-${i + 1}` : '')), ends = formats.flatMap((f) => (f === 'svg' || f === 'png' ? nth.map((n) => `${n}.${f}`) : [`.${f}`])), [mine, again] = free(dir, base, ends), extra = []; if (again > 1) { extra.push(`${free.taken.join(', ')}은(는) 만든 뒤에 고쳐졌거나 다른 파일이라 그대로 두고, 새 그림은 '${mine}'으로 저장했습니다.`); out = path.join(dir, mine); }
  const names = nth.map((n) => out + n), made = [], { svg } = require('./svg.js');
  const svgs = pages.map((p) => svg(p));
  const put = (f, d) => { fs.writeFileSync(f, d); made.push(f); };
  if (formats.includes('pptx')) put(`${out}.pptx`, require('./pptx.js').pptx(pages));
  if (formats.includes('drawio')) put(`${out}.drawio`, require('./drawio.js').drawio(pages));
  if (formats.includes('svg')) svgs.forEach((s, i) => put(`${names[i]}.svg`, s));
  if (formats.includes('html')) put(`${out}.html`, require('./html.js').html(pages, svgs));
  if (formats.includes('pdf') || formats.includes('png')) {
    const { pdf, png } = require('./files.js'), f = formats.includes('pdf') ? `${out}.pdf` : `${out}.tmp.pdf`;
    try {
      pdf(svgs, pages.map((p) => (p.crop ? [p.crop[2], p.crop[3]] : [p.w, p.h])), f); if (formats.includes('pdf')) made.push(f);
      if (formats.includes('png')) { const list = names.map((n) => `${n}.png`); png(f, list, pages.map((p) => { const [w, h] = p.crop ? p.crop.slice(2) : [p.w, p.h]; return o.px || p.spec.px || (w > h ? 2400 : 1920); })); made.push(...list); }
    } catch (e) { extra.push(`PDF·PNG는 만들지 못했습니다(${String(e.message).split('\n')[0].slice(0, 160)}). 다른 파일은 다 만들어졌습니다.`); }
    if (!formats.includes('pdf')) fs.rmSync(f, { force: true });
  }
  for (const f of made) require('./files.js').sign(f, mine); if (Object.values(places).some((p) => Object.keys(p).length > 1)) fs.writeFileSync(memo, JSON.stringify(places));
  const notes = [...new Set(pages.flatMap((p, i) => require('./check.js').check(p).map((t) => (pages.length > 1 ? `${i + 1}쪽: ${t}` : t))))];
  notes.unshift(...extra, ...sets.flatMap((q) => q.notes)); if (kept.some(Boolean)) notes.push(`지난번 자리를 이어 썼습니다(${path.basename(memo)}). 새로 배치하려면 그 파일을 지우거나 draw(…, …, { fresh: true }).`);
  if (!o.quiet) { console.log(`만든 파일 (${((Date.now() - t0) / 1000).toFixed(1)}초): ${made.map((f) => path.relative(process.cwd(), f)).join(', ')}`); for (const n of notes) console.log(`참고: ${n}`); }
  return { files: made, notes, pages };
}
module.exports = { draw, scene, page, KINDS, theme, Scene, ...require('./read.js'), ...require('./read-it.js'), iconNames: require('./shapes.js').iconNames };
