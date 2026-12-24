// Research report kit: one script in, DOCX + PDF (+ XLSX) out. Sources come from the notes file, so nothing is typed twice.
//   const r = require('<skill>/kit/report.js')({ notes: 'notes.md', theme: 'pine', title: '보고서 이름', org: '작성 조직' });
//   r.save('out/이름', [r.cover.answer({...}), r.h1('...'), r.p('문장 [@id]'), r.certainty({...}), r.sources()], { xlsx: [...] });
// [@id] is an id under "## 출처" in the notes. Numbers are given in the order the sources first appear.
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process');
const kit = require('./doc.js');

// ---------------------------------------------------------------- notes
const KEYS = { 기관: 'org', 제목: 'title', 날짜: 'date', 링크: 'url', 열람: 'seen', 등급: 'grade', 위치: 'where', 확인: 'check' };
function readNotes(given) {
  const files = [].concat(given || []).flatMap((f) => fs.statSync(f).isDirectory() ? fs.readdirSync(f).filter((x) => x.endsWith('.md')).sort().map((x) => path.join(f, x)) : [f]);
  const out = { sources: {}, warnings: [] };
  for (const f of files) {
    let part = '', cur = null;
    for (const line of fs.readFileSync(f, 'utf8').split(/\r?\n/)) {
      const h2 = line.match(/^##\s+(.+?)\s*$/), h3 = line.match(/^###\s+(.+?)\s*$/), kv = line.match(/^-\s*([^:：]+?)\s*[:：]\s*(.*)$/);
      if (h2) { part = h2[1]; cur = null; } else if (!part.startsWith('출처')) continue;
      else if (h3) { const id = h3[1]; cur = { id, quotes: [] };
        if (!/^[\w-]+$/.test(id)) out.warnings.push(`출처 id '${id}': 영문·숫자·_·-만 쓸 것`);
        if (!out.sources[id]) out.sources[id] = cur; else out.sources[id].again = cur; } else if (cur && kv && KEYS[kv[1]]) cur[KEYS[kv[1]]] = kv[2].trim();
      else if (cur && /^>\s?/.test(line)) cur.quotes.push(line.replace(/^>\s?/, ''));
    }
  }
  for (const s of Object.values(out.sources)) if (s.again && s.again.url !== s.url) out.warnings.push(`출처 id '${s.id}'가 서로 다른 링크로 두 번 있음: 하나의 이름을 바꿀 것`);
  return out;
}
const dots = (t) => String(t || '').replace(/(\d{4})-(\d{1,2})(?:-(\d{1,2}))?/g, (_, y, m, d) => `${y}.\u00a0${+m}.${d ? `\u00a0${+d}.` : ''}`); // 2026-12-01 → 2026. 12. 1.
const shortUrl = (u, max = 62) => { let t = u.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, ''); try { t = decodeURI(t); } catch { /* keep as is */ } return t.length > max ? `${t.slice(0, max)}…` : t; };

// ---------------------------------------------------------------- numbers: work them out, don't type them
const num = (v, d = 0) => { const t = v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }); return /[1-9]/.test(t) ? t.replace('-', '−') : t.replace('-', ''); }; // no −0.0
const rate = (now, before) => (now / before - 1) * 100;                               // growth in %
const growth = (now, before, d = 1) => { if (!before) return '–'; const v = rate(now, before); return `${v > 0 ? '+' : ''}${num(v, d)}%`; };
// won(27780000) → 2,778만 원; the unit is picked by size or given: won(v, '억', 1)
const won = (v, unit, d) => { const a = Math.abs(v), u = unit || (a >= 1e12 ? '조' : a >= 1e8 ? '억' : a >= 1e4 ? '만' : ''), x = v / ({ 조: 1e12, 억: 1e8, 만: 1e4 }[u] || 1); return `${num(x, d ?? (u === '조' || (u === '억' && Math.abs(x) < 100) ? 1 : 0))}${u}${u ? ' ' : ''}원`; };
const share = (part, whole, d = 1) => !whole ? '–' : `${num(part / whole * 100, d)}%`;
const cagr = (now, before, years, d = 1) => `${num(((now / before) ** (1 / years) - 1) * 100, d)}%`; // average yearly growth
const km = (a, b) => { const R = 6371.0088, t = Math.PI / 180, h = Math.sin((b.lat - a.lat) * t / 2) ** 2 + Math.cos(a.lat * t) * Math.cos(b.lat * t) * Math.sin((b.lon - a.lon) * t / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); }; // straight line

// KOSIS and laws write 서울특별시 or 전북특별자치도; the map knows 서울 and 전북
const SIDO = ['서울', '부산', '대구', '인천', '전남광주', '광주', '대전', '울산', '세종', '경기', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주'];
const sido = (name) => { const t = name.replace(/\s/g, '').replace(/^(충|전|경)(?:청|라|상)(남|북)도?/, '$1$2').replace(/^광주전남|^전남광주/, '전남광주'); return SIDO.find((x) => t === x || (t.startsWith(x) && /^(특별|광역|통합|자치|시|도)/.test(t.slice(x.length)))); };

module.exports = function report(opt = {}) {
  const notes = readNotes(opt.notes), order = [], unknown = new Set();
  const cite = (id) => { if (!notes.sources[id]) { unknown.add(id); return 0; } if (!order.includes(id)) order.push(id); return order.indexOf(id) + 1; };
  const k = kit({ ...opt, cite }), { T, docx: d } = k, _ = k._, { para, cell, grid, fit, lh, runs, NONE, VA, AL, WT } = _;
  const L = _.line, pad = (top, bottom, left = 0, right = 100) => ({ top, bottom, left, right, marginUnitType: WT.DXA }), only = (o) => ({ top: NONE, bottom: NONE, left: NONE, right: NONE, ...o });
  const row = (children, o = {}) => new d.TableRow({ cantSplit: true, children, ...o });

  // from('kosis', 'motir', '비중은 계산값'): the line under a chart or table. Text that is no id is added as it is.
  const from = (...xs) => { const ids = xs.filter((x) => notes.sources[x]), rest = xs.filter((x) => !notes.sources[x]);
    const names = [...new Set(ids.map((i) => notes.sources[i].org))].map((o) => `${o}${ids.filter((i) => notes.sources[i].org === o).map((i) => `[@${i}]`).join('')}`);
    return [names.length && `자료: ${names.join(', ')}`, ...rest].filter(Boolean).join('. ').replace(/\.\. /g, '. '); };

  // ---------------------------------------------------------------- first page
  // brief({ kind, question, answer, lead, date }): top of a one- or two-page answer; band: true puts it on a dark band
  function brief({ kind = '조사 브리프', question, answer, lead, date, band }) {
    const w = k.W, ink = band ? 'FFFFFF' : undefined, size = _.shrink(answer.split('\n').sort((a, b) => _.em(b) - _.em(a))[0], 46, w * (answer.includes('\n') ? 1 : 1.95), 34);
    const n = _.lines(answer, size), high = 46 + n * size * 0.7 / 2.835 + (question ? 9 : 0);
    const body = [
      grid(fit([2, 1], w), [row([cell(para('Small', [opt.org, kind].filter(Boolean).join('  |  '), {}, { bold: true, size: 19, color: ink || T.accent }), fit([2, 1], w)[0]), cell(para('Small', dots(date), { alignment: AL.RIGHT }, { size: 19, color: ink }), fit([2, 1], w)[1])])]),
      k.gap(band ? 16 : 12), question && para('TableText', question, { spacing: { after: 60, ...lh(17) } }, { size: 23, color: ink || T.sub }),
      para('Title', answer, { spacing: { before: 0, after: band ? 0 : 60, ...lh(size * 0.7) } }, { size, color: ink })];
    return [band && new d.Paragraph({ spacing: { line: 20, lineRule: 'exact' }, children: [_.rect(0, 0, 211, high, T.ink)] }), ...body, band ? k.gap(40) : grid([w], [row([cell(k.gap(4), w, { borders: only({ bottom: L(T.ink, 12) }) })])]), k.gap(band ? 2 : 9), lead && k.lead(lead)].filter(Boolean).flat();
  }
  const cover = { ...k.cover,
    // the question, its answer, and the one chart or map that shows it
    answer: ({ kind = '조사 보고서', question, answer, figure, caption, numbers = [], meta = [] }) => _.page([_.rect(0, 0, 211, 5, T.accent)], [
      [20, () => _.topRow(kind)],
      [20, () => [para('TableText', question, { spacing: { ...lh(19) } }, { size: 26, color: T.sub })], VA.BOTTOM],
      [70, () => [k.gap(8), _.title(answer, 66, undefined, 62)]],
      [104, () => [caption && para('TableText', caption, { spacing: { after: 60, ...lh(15) } }, { bold: true, size: 20 }), ...(figure ? [].concat(figure()) : k.kpis(numbers))].filter(Boolean), VA.BOTTOM],
      [42, () => _.metaRow(meta), VA.BOTTOM]]),
    // the one number, very large, on a full page of colour
    number: ({ kind = '조사 보고서', question, value, unit = '', answer, meta = [] }) => { const uz = Math.max(28, Math.min(64, Math.floor(_.mm(162) * 0.4 / 10 / (_.em(unit) || 1)))), size = _.shrink(value, 290, _.mm(162) * 0.94 - _.em(` ${unit}`) * uz * 11, 60);
      return _.page([_.rect(0, 0, 211, 298, T.accent)], [
        [20, () => _.topRow(kind, 'FFFFFF')],
        [30, () => para('TableText', question, { spacing: { ...lh(19) } }, { size: 26, color: 'FFFFFF' }), VA.BOTTOM],
        [68, () => new d.Paragraph({ style: 'Title', spacing: { ...lh(size * 0.64) }, children: [new d.TextRun({ text: value, size, color: 'FFFFFF' }), new d.TextRun({ text: ` ${unit}`, size: uz, color: 'FFFFFF' })] }), VA.BOTTOM],
        [84, () => [k.gap(10), _.title(answer, 46, 'FFFFFF', 70)]],
        [56, () => _.metaRow(meta, { sub: 'FFFFFF', ink: 'FFFFFF', rule: 'FFFFFF' }), VA.BOTTOM]]); },
  };

  // ---------------------------------------------------------------- blocks of a research report
  // verdict({ claim, at: '사실 아님', by }): what was said and where it stands on the scale
  function verdict({ claim, by, at, scale = ['사실', '대체로 사실', '절반만 사실', '대체로 사실 아님', '사실 아님'] }) {
    if (!scale.includes(at)) console.warn(`verdict: '${at}'이 척도에 없음(${scale.join(' / ')})`);
    const w = k.W, ws = fit(scale.map(() => 1), w), said = [para('CalloutLabel', '확인한 말'), para('Lead', `“${claim}”`, { spacing: { before: 20, after: by ? 40 : 0, ...lh(T.lead + 5) } }, { bold: true, size: 28 }), by && para('Small', by)].filter(Boolean);
    return [grid([w], [row([cell(said, w, { fill: T.pale, margins: pad(200, 180, 260, 260) })])]), k.gap(1),
      grid(ws, [row(scale.map((s, i) => cell(para('TableText', s, { alignment: AL.CENTER, spacing: { ...lh(16) } }, s === at ? { bold: true, size: 23, color: 'FFFFFF' } : { size: 18, color: T.sub }), ws[i], { fill: s === at ? T.accent : undefined, margins: pad(130, 140, 20, 20), borders: only({ top: L(T.accent, 12), bottom: L(T.accent, 12) }) })))]), k.gap(16)];
  }
  // answers([{ q, a, sure: '높음' | '중간' | '낮음' }]): the sub-questions with their answers on one table
  const answers = (items, o = {}) => k.table({ title: '질문별 답', widths: [30, 58, 12], align: 'llc', valign: VA.TOP, ...o, head: ['질문', '답', '확신'], rows: items.map((x) => [{ text: x.q, bold: true }, x.a, { text: x.sure || '', bold: x.sure === '높음', color: x.sure === '낮음' ? T.bad : x.sure === '높음' ? T.accent : T.sub }]) });
  // certainty({ sure: [...], split: [...], unknown: [...] }): items are strings or [소제목, 설명]
  function certainty({ sure = [], split = [], unknown: open = [] }) {
    const ws = fit([20, 80], k.W), parts = [['확실한 것', '1차 자료로 확인', sure, T.accent], ['엇갈리는 것', '자료마다 다름', split, T.ink], ['모르는 것', '찾지 못했거나 미정', open, T.sub]].filter((x) => x[2].length);
    return [k.gap(8), grid(ws, parts.flatMap(([name, note, items, color], i) => items.map((x, j) => {
      const [h, t] = Array.isArray(x) ? x : ['', x], last = j === items.length - 1, b = only({ top: j ? NONE : L(color, 14), bottom: last && i === parts.length - 1 ? L(T.rule) : NONE });
      return row([...(j ? [] : [cell([para('CalloutLabel', name, { keepNext: true }, { size: 23, color }), para('Small', note)], ws[0], { rowSpan: items.length > 1 ? items.length : undefined, verticalAlign: VA.TOP, borders: only({ top: L(color, 14), bottom: i === parts.length - 1 ? L(T.rule) : NONE }), margins: pad(110, 150, 0, 60) })]),
        cell(para('Callout', `${h ? `**${h}**  ` : ''}${t}`, { keepNext: !last, spacing: { after: 0, ...lh(T.lead - 0.5) } }), ws[1], { verticalAlign: VA.TOP, borders: b, margins: pad(j ? 20 : 110, last ? 160 : 20, 0, 60) })]); }))), k.gap(14)];
  }
  // timeline([{ date, text, on }], { title, source }): three to six moments from left to right; on marks the ones that matter to the reader
  function timeline(items, { title, source } = {}) {
    const ws = fit(items.map(() => 1), k.W), keep = { keepNext: true };
    return [title && _.caption('그림', title), grid(ws, [
      row(items.map((x, i) => cell(para('TableText', x.date, { ...keep, spacing: { after: 40, ...lh(16) } }, { bold: true, size: 21, color: x.on ? T.accent : T.ink }), ws[i], { verticalAlign: VA.BOTTOM, margins: pad(60, 60, 0, 120), borders: only({ bottom: L(x.on ? T.accent : T.mute, 36) }) }))),
      row(items.map((x, i) => cell(para('TableText', x.text, { ...(source ? keep : {}), spacing: { ...lh(15.5) } }), ws[i], { verticalAlign: VA.TOP, margins: pad(110, 80, 0, 170) })))]), source ? para('Source', source) : k.gap(14)].filter(Boolean);
  }
  // steps([{ what, who, when }]): what to do after reading
  const steps = (items, o = {}) => { const has = (f) => items.some((x) => x[f]); return k.table({ align: `cl${has('who') ? 'l' : ''}${has('when') ? 'l' : ''}`, widths: [6, 60, ...(has('who') ? [16] : []), ...(has('when') ? [18] : [])], ...o, head: ['', '할 일', ...(has('who') ? ['누가'] : []), ...(has('when') ? ['언제'] : [])],
    rows: items.map((x, i) => [{ text: String(i + 1), bold: true, color: T.accent, align: 'c' }, x.what, ...(has('who') ? [x.who || ''] : []), ...(has('when') ? [x.when || ''] : [])]) }); };

  // map({ points: [{ name, lat, lon, pick, ref, note, side }], links: [[from, to]], area: [west, south, east, north], values: { 서울: 1.2 }, unit, fmt, height, title, source }): real positions on a map of Korea
  // links draw straight lines with their length; values colour the 시·도 (names as in 서울, 경기, 전남).
  function map({ points: spots = [], links: pairs = [], values: given, digits = 0, unit = '', area, height = 90, title, source, aside, alt }) {
    const values = given && {}, odd = [];
    for (const [name, v] of Object.entries(given || {})) { const at = sido(name); if (at) values[at] = v; else if (!/^(전국|합계|계|소계|평균)$/.test(name.trim())) odd.push(name); }
    if (odd.length) console.log(`참고: 지도에 없는 이름이라 뺌: ${odd.join(', ')}`);
    const base = JSON.parse(fs.readFileSync(path.join(__dirname, 'korea.json'), 'utf8')), wmm = values ? Math.min(height * 0.9, k.W / 56.693) : k.W / 56.693, W = values ? 700 : 1000, H = Math.round(W * height / wmm);
    if (!area) { const xs = spots.map((p) => p.lon), ys = spots.map((p) => p.lat); area = spots.length && !values ? [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] : [124.9, 33.0, 130.5, 38.7];
      const m = Math.max((area[2] - area[0]) * 0.8, area[3] - area[1], 0.05) * (spots.length && !values ? 0.2 : 0.01); area = [area[0] - m, area[1] - m, area[2] + m, area[3] + m]; }
    const [w, s, e, n] = area, cos = Math.cos((s + n) / 2 * Math.PI / 180), scale = Math.min(W / ((e - w) * cos), H / (n - s)), cx = (w + e) / 2, cy = (s + n) / 2;
    const X = (lon) => W / 2 + (lon - cx) * cos * scale, Y = (lat) => H / 2 - (lat - cy) * scale, ring = (c) => c.map(([a, b], i) => `${i ? 'L' : 'M'}${X(a).toFixed(1)} ${Y(b).toFixed(1)}`).join(''), esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;');
    // points that would lie on top of each other share one mark
    const points = [], into = {};
    for (const p of spots) { const o = points.find((q) => Math.hypot(X(q.lon) - X(p.lon), Y(q.lat) - Y(p.lat)) < 16); into[p.name] = o || p; if (!o) { points.push({ ...p }); into[p.name] = points.at(-1); continue; }
      console.log(`참고: 지도에서 '${o.name}'와 '${p.name}'는 거의 같은 자리라 한 점으로 묶음`); o.name += ` · ${p.name}`; o.pick ||= p.pick; o.ref &&= p.ref; }
    const links = pairs.map((l) => l.map((x) => into[x]?.name)).filter(([a, b]) => a && b && a !== b);
    const merged = values && { ...values, ...(values['전남광주'] != null ? { 전남: values['전남광주'], 광주: values['전남광주'] } : {}) }, vs = merged ? Object.values(merged).filter((v) => v != null) : [], lo = Math.min(...vs), hi = Math.max(...vs);
    if (values && !vs.length) { console.log('참고: 지도에 그릴 값이 없어 지도를 뺌'); return []; }
    const shade = (v) => v == null ? T.mute : _.mix(T.pale, T.accent, 0.12 + 0.88 * (hi === lo ? 1 : (v - lo) / (hi - lo))), svg = [];
    svg.push(`<rect width="${W}" height="${H}" fill="#${_.mix(T.mute, 'FFFFFF', 0.45)}"/>`);
    base.north.forEach((r) => svg.push(`<path d="${ring(r)}Z" fill="#F4F4F2" stroke="#${T.rule}" stroke-width="1"/>`));
    const labels = [];
    for (const [name, polys] of Object.entries(base.regions)) {
      const v = merged?.[name]; svg.push(`<path fill-rule="evenodd" d="${polys.map((p) => p.map((r) => `${ring(r)}Z`).join('')).join('')}" fill="#${merged ? shade(v) : 'FDFDFC'}" stroke="#${merged ? 'FFFFFF' : T.rule}" stroke-width="1.6" stroke-linejoin="round"/>`);
      const big = polys.map((p) => p[0]).sort((a, b) => b.length - a.length)[0], at = { 경기: [127.45, 37.2], 전남: [126.95, 34.8], 인천: [126.5, 37.55], 경남: [128.25, 35.35], 충남: [126.85, 36.45], 경북: [128.75, 36.4], 강원: [128.3, 37.75], 부산: [129.08, 35.2] }[name] || [big.reduce((a, c) => a + c[0], 0) / big.length, big.reduce((a, c) => a + c[1], 0) / big.length];
      if (merged && v != null && !(name === '광주' && values['전남광주'] != null)) labels.push([X(at[0]), Y(at[1]), name, v]);
    }
    if (!merged) { // roads would need another data set; the river is enough to find one's way
      base.rivers.forEach((r) => svg.push(`<path d="${ring(r)}" fill="none" stroke="#${_.mix(T.mute, 'FFFFFF', 0.25)}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>`));
      Object.entries({ 서울: [127.0, 37.6], 경기: [127.3, 37.42], 인천: [126.62, 37.5], 강원: [128.3, 37.75], 충남: [126.85, 36.45], 충북: [127.8, 36.85], 대전: [127.4, 36.33], 세종: [127.27, 36.56], 전북: [127.15, 35.75], 전남: [126.95, 34.8], 광주: [126.83, 35.15], 경북: [128.75, 36.4], 대구: [128.57, 35.87], 경남: [128.25, 35.35], 부산: [129.05, 35.18], 울산: [129.25, 35.55], 제주: [126.55, 33.38] }).forEach(([t, [a, b]]) => { if (a > w && a < e && b > s && b < n) svg.push(`<text x="${X(a)}" y="${Y(b)}" font-size="19" fill="#${_.mix(T.sub, 'FFFFFF', 0.45)}" text-anchor="middle" letter-spacing="6">${t}</text>`); });
    }
    const near = Object.fromEntries(points.map((p) => [p.name, p])), boxes = [], hit = (b) => boxes.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]) || b[0] < 4 || b[2] > W - 4 || b[1] < 4 || b[3] > H - 4;
    points.forEach((p) => boxes.push([X(p.lon) - 13, Y(p.lat) - 13, X(p.lon) + 13, Y(p.lat) + 13]));
    const put = (t, x, y, size, style, spots) => { const tw = _.em(t) * size, b = spots.map(([dx, dy, a]) => { const x0 = x + dx - (a === 'end' ? tw : a === 'middle' ? tw / 2 : 0); return [x0 - 3, y + dy - size, x0 + tw + 3, y + dy + size * 0.3, dx, dy, a]; }), g = b.find((c) => !hit(c)) || b[0]; boxes.push(g.slice(0, 4));
      return `<text x="${x + g[4]}" y="${y + g[5]}" font-size="${size}" text-anchor="${g[6]}" ${style} paint-order="stroke" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round">${esc(t)}</text>`; };
    links.forEach(([a, b]) => { const p = near[a], q = near[b]; if (p && q) svg.push(`<path d="M${X(p.lon)} ${Y(p.lat)}L${X(q.lon)} ${Y(q.lat)}" stroke="#${p.pick || q.pick ? T.accent : T.sub}" stroke-width="${p.pick || q.pick ? 3.5 : 2}" ${p.pick || q.pick ? '' : 'stroke-dasharray="3 7"'} stroke-linecap="round"/>`); });
    points.forEach((p) => svg.push(p.ref ? `<rect x="${X(p.lon) - 8}" y="${Y(p.lat) - 8}" width="16" height="16" fill="#${T.sub}" stroke="#fff" stroke-width="3"/>` : `<circle cx="${X(p.lon)}" cy="${Y(p.lat)}" r="${p.pick ? 15 : 11}" fill="#${p.pick ? T.accent : T.ink}" stroke="#fff" stroke-width="4"/>`));
    [...points].sort((a, b) => !!b.pick - !!a.pick).forEach((p) => { const z = p.pick ? 30 : 25, all = { right: [22, z * 0.36, 'start'], left: [-22, z * 0.36, 'end'], up: [0, -24, 'middle'], down: [0, z + 18, 'middle'] }, spots = [p.side, 'right', 'left', 'up', 'down'].filter(Boolean).map((x) => all[x]);
      svg.push(put(p.name, X(p.lon), Y(p.lat), z, `font-weight="700" fill="#${p.pick ? T.accent : p.ref ? T.sub : T.ink}"`, spots)); });
    links.forEach(([a, b]) => { const p = near[a], q = near[b]; if (!p || !q) return; const t = `${num(km(p, q), 0)}km`; svg.push(put(t, (X(p.lon) + X(q.lon)) / 2, (Y(p.lat) + Y(q.lat)) / 2, 22, `font-weight="600" fill="#${T.ink}"`, [[0, -8, 'middle'], [10, 26, 'start'], [-10, -10, 'end'], [0, 40, 'middle']])); });
    const out = { 서울: [125.75, 38.0], 인천: [125.45, 37.3], 세종: [125.4, 36.75], 대전: [125.45, 36.15], 광주: [125.35, 35.35], 대구: [130.1, 36.2], 울산: [130.05, 35.6], 부산: [129.75, 34.9] }; // small ones are named beside the coast
    labels.forEach(([x, y, name, v]) => { const o = out[name], dark = !o && (v - lo) / (hi - lo || 1) > 0.55, tx = o ? X(o[0]) : x, ty = o ? Y(o[1]) : y; if (o) svg.push(`<path d="M${tx + (tx < x ? 26 : -26)} ${ty}L${x} ${y}" stroke="#${T.sub}" stroke-width="1.2"/><circle cx="${x}" cy="${y}" r="2.5" fill="#${T.sub}"/>`);
      svg.push(`<text x="${tx}" y="${ty}" text-anchor="middle" font-size="18" fill="#${dark ? 'FFFFFF' : T.ink}"><tspan>${name}</tspan><tspan x="${tx}" dy="21" font-weight="700">${num(v, digits)}</tspan></text>`); });
    if (!merged) { const kmw = scale / 111.2, step = [1, 2, 5, 10, 20, 50, 100, 200].reverse().find((x) => x * kmw < W * 0.22) || 1, y = H - 24; svg.push(`<path d="M26 ${y - 8}V${y}H${26 + step * kmw}V${y - 8}" fill="none" stroke="#${T.ink}" stroke-width="2.5"/><text x="${34 + step * kmw}" y="${y}" font-size="20" fill="#${T.ink}">${step}km</text>`); }
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'map-')), html = path.join(dir, 'm.html'), png = path.join(dir, 'm.png');
    fs.writeFileSync(html, `<html lang="ko"><meta charset="utf-8"><style>*{margin:0}svg{display:block;font-family:"Noto Sans CJK KR",sans-serif}</style><svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${svg.join('')}</svg>`);
    const run = cp.spawnSync('chromium', ['--headless', '--no-sandbox', '--hide-scrollbars', '--force-device-scale-factor=2', `--window-size=${W},${H}`, `--screenshot=${png}`, `file://${html}`], { encoding: 'utf8', timeout: 60000 });
    if (!fs.existsSync(png)) { console.warn(`map: 그림을 만들지 못함(${run.error?.message || 'chromium 확인'}). 지도 없이 계속함`); return []; }
    const words = alt || (values ? `시·도별 지도. ${Object.entries(values).map(([a, b]) => `${a} ${b == null ? '자료 없음' : `${num(b, digits)}${unit}`}`).join(', ')}` : `위치 지도. ${points.map((p) => p.name).join(', ')}${links.length ? `. 직선거리 ${links.filter(([a, b]) => near[a] && near[b]).map(([a, b]) => `${a}~${b} ${num(km(near[a], near[b]))}km`).join(', ')}` : ''}`);
    return k.figure({ title, unit: values ? unit : undefined, aside, image: { file: png, alt: words, width: values ? wmm : undefined }, source: [source, '바탕 지도: Natural Earth'].filter(Boolean).join('. ') });
  }

  // sources(): every cited source, numbered as in the text. Place it once, near the end.
  let placed = false, spill = false;
  const link = (s) => { try { new URL(s.url); return true; } catch { return false; } };
  function sources({ title = '출처', note, columns } = {}) {
    placed = columns ? 'set' : true;
    // more than a dozen sources go in two columns, so that a short brief does not end in pages of links
    const make = () => { const two = columns === 2 || (!columns && (order.length > 12 || spill)), seen = new Set(order.map((id) => notes.sources[id].seen || '')), day = seen.size === 1 && [...seen][0], list = () => order.map((id, i) => entry(id, i, two, !day)), head = [note, day && `모든 링크는 ${dots(day)}에 열어 보았다.`].filter(Boolean).join(' ');
      return [k.h1(title, { number: false }), head && k.small(head, { keepNext: true, spacing: { after: 140, ...lh(13) } }), two ? [k.columns(list), k.gap(2)] : list()].flat(); }; // the empty line after the columns makes them end level
    const entry = (id, i, two, when) => { const s = notes.sources[id];
      return new d.Paragraph({ style: 'Small', keepLines: true, indent: { left: 520, hanging: 520 }, tabStops: [{ type: 'left', position: 520 }], spacing: { after: 110, ...lh(13.5) }, children: [
        new d.Bookmark({ id: `src_${id}`, children: [new d.TextRun({ text: `${i + 1}`, bold: true, color: T.accent, size: 18 })] }), new d.TextRun({ children: [new d.Tab()] }),
        new d.TextRun({ text: s.grade ? `${s.grade.split(/[\s(]/)[0]}  ` : '', bold: /^1차/.test(s.grade), color: /^1차/.test(s.grade) ? T.accent : T.sub, size: 17 }), new d.TextRun({ text: `${s.org || ''}, ${/[「」]/.test(s.title) ? s.title : `「${s.title || id}」`}${/^\d{4}/.test(s.date) ? `, ${dots(s.date.match(/^\d{4}(?:-\d{1,2}){0,2}/)[0])}` : ''}`, color: T.ink, size: 18 }),
        ...(s.url ? [new d.TextRun({ text: '', break: 1 }), link(s) ? new d.ExternalHyperlink({ link: new URL(s.url).href, children: [new d.TextRun({ text: shortUrl(s.url, two ? 34 : 78), color: T.accent, size: 16 })] }) : new d.TextRun({ text: s.url, size: 16 })] : []),
        new d.TextRun({ text: `${!two && s.where && s.where.length < 14 ? `  ·  ${s.where}` : ''}${when && s.seen ? `  ·  ${dots(s.seen)} 열람` : ''}`, size: 16 })] }); };
    return make; // resolved when saving, after every marker has its number
  }

  // ---------------------------------------------------------------- save
  // save('out/이름', body, { xlsx: [sheet…], footer, footnotes, pdf: false }) → 이름.docx, 이름.pdf, 이름-pages.png, 이름.xlsx
  async function save(name, body, { xlsx, pdf = true, ...o } = {}) {
    fs.mkdirSync(path.dirname(path.resolve(name)), { recursive: true });
    const say = [...notes.warnings], py = (f, ...a) => cp.spawnSync('python3', [path.join(__dirname, f), ...a], { encoding: 'utf8', maxBuffer: 1e8 });
    await k.save(`${name}.docx`, body, o);
    if (pdf) { let x = py('pdf.py', `${name}.docx`);
      if (!x.status && placed === true && order.length > 7 && order.length < 13 && /출처가 다음 쪽으로 넘어감/.test(x.stdout)) { spill = true; await k.save(`${name}.docx`, body, o); x = py('pdf.py', `${name}.docx`); } // short lists take two columns only when one runs over
      process.stdout.write((x.stdout || '').replace(/.*출처가 다음 쪽으로 넘어감\n/, '')); if (x.status) say.push(`PDF를 만들지 못함: ${(x.stderr || '').trim().split('\n').pop()}`); }
    if (xlsx) { const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'xl-')), 's.json');
      fs.writeFileSync(tmp, JSON.stringify({ title: opt.title, theme: T, sheets: xlsx, sources: order.map((id, i) => ({ n: i + 1, ...notes.sources[id] })) }));
      const x = py('xlsx.py', tmp, `${name}.xlsx`); process.stdout.write(x.stdout || ''); if (x.status) say.push(`엑셀을 만들지 못함: ${(x.stderr || '').trim().split('\n').pop()}`); }
    if (opt.notes) process.stdout.write(py('check.py', '--numbers', ...[].concat(opt.notes), `${name}.docx`, process.argv[1]).stdout || '');
    if (unknown.size) say.push(`노트에 없는 출처 표시: ${[...unknown].join(', ')} (문서에서는 빠짐)`);
    if (order.length && !placed) say.push('본문에 출처 표시가 있는데 sources()가 없음');
    const thin = order.filter((id) => !notes.sources[id].url || !notes.sources[id].org || !notes.sources[id].title); if (thin.length) say.push(`기관·제목·링크 중 빠진 것이 있는 출처: ${thin.join(', ')}`);
    say.forEach((t) => console.log(`참고: ${t}`));
  }
  return { ...k, notes, cover, brief, verdict, answers, certainty, timeline, steps, map, sources, from, save, num, won, rate, growth, share, cagr, km, dots };
};
module.exports.themes = kit.themes;
module.exports.readNotes = readNotes;
