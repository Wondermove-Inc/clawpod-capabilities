// Deck kit for pptxgenjs. Usage and every component: references/kit.md. Finished decks: scripts/samples/.
//   const { createDeck } = require('<skill>/scripts/kit/deck.js');
//   const d = createDeck({ theme: 'board', title: '…', org: '…', date: '…' });
//   d.cover({…}); const p = d.slide({ title: '…', source: '…', notes: '…' }); p.chart(p.body, {…}); d.save('out.pptx');
// All sizes are inches on a 13.333 x 7.5 slide; font sizes are points.
const path = require('path');
const lib = require.resolve('pptxgenjs', { paths: [process.cwd(), __dirname] }); // local or global install
const pptxgen = require(lib);
const JSZip = require(require.resolve('jszip', { paths: [path.dirname(lib)] }));

const W = 13.333, H = 7.5, MX = 0.6, CW = W - 2 * MX;

// ---------------------------------------------------------------- themes
// ink/sub: text. deep: dark panels and slides. tint: quiet panel. accent: the one highlight colour.
// pop: rare second colour (cover art, recommended tag). mute: non-highlighted chart series. pos/neg/warn: status.
const THEMES = {
  // 이사회·경영진 보고, 투자 심의: calm, paper-white, pine green
  board: { ink: '18211E', sub: '56645F', line: 'D3DBD7', deep: '12312B', deep2: '1E463D', tint: 'EFF4F1', accent: '0E6B55', pop: 'D79A3C', mute: 'B9C6C0', pos: '1B7A4B', neg: 'B4321F', warn: '8F5D07', onDeepSub: 'BFD1CA', onDeepLine: '3C5F55', onDeepAccent: 'F0C070', cover: 'type', art: 'arcs' },
  // 고객 제안서, 영업·마케팅: warm, confident, vermilion
  proposal: { ink: '261A16', sub: '6B5B55', line: 'E6DAD4', deep: '2C1712', deep2: '45261E', tint: 'FAF2EE', accent: 'C93710', pop: 'F4A940', mute: 'D2C4BD', pos: '2B7A4B', neg: '9F1D35', warn: '96600A', onDeepSub: 'DCC8C0', onDeepLine: '63443B', onDeepAccent: 'FF9466', cover: 'split' },
  // 월간·분기 실적, 데이터 보고: graphite and cobalt, tighter type
  report: { ink: '18202E', sub: '566176', line: 'D8DEE8', deep: '141C2E', deep2: '24304A', tint: 'F1F4F9', accent: '1D53D0', pop: '12A5A0', mute: 'BBC5D4', pos: '10784F', neg: 'C22F2B', warn: '92620A', onDeepSub: 'BCC6DA', onDeepLine: '3B4964', onDeepAccent: '8FB2FF', cover: 'figures' },
  // 사내 교육, 제품 소개, 캠페인: black on yellow, large type
  campus: { ink: '1D1D1B', sub: '5E5D57', line: 'DCDAD2', deep: '1D1D1B', deep2: '33322E', tint: 'F4F3EF', accent: 'F6BE00', pop: 'FFD84A', mute: 'CDCBC2', pos: '1F7A45', neg: 'C23A22', warn: '8A5E00', onDeepSub: 'CFCDC4', onDeepLine: '4B4A44', onDeepAccent: 'FFD84A', onAccent: '1D1D1B', accentText: '1D1D1B', cover: 'poster' },
  // 이사회·투자자·디자인 중심 기업: black, white and grey, red only as a spark
  mono: { ink: '161616', sub: '5B5B5B', line: 'DADADA', deep: '1B1B1B', deep2: '333333', tint: 'F3F3F3', accent: 'C9361C', pop: '8A8A8A', spark: 'accent1', artHue: 'C3C3C3', mute: 'C3C3C3', pos: '1E7A48', neg: '8E1B36', warn: '8A5C06', onDeepSub: 'C9C9C9', onDeepLine: '4D4D4D', onDeepAccent: 'FF8E78', cover: 'plain' },
  // 금융·법무·문화·프리미엄, 경영진 보고: wine and brass
  wine: { ink: '241519', sub: '69575C', line: 'E4D8DB', deep: '35101D', deep2: '53202F', tint: 'F8F2F4', accent: '86203F', pop: 'C79A3B', mute: 'CDBFC3', pos: '26764A', neg: 'B3301C', warn: '8E5E0A', onDeepSub: 'DCC5CC', onDeepLine: '6B3A49', onDeepAccent: 'E9BE68', cover: 'band' },
  // 공공기관·협회·학교: conventional navy and sky
  public: { ink: '17222E', sub: '536273', line: 'D3DDE6', deep: '15304E', deep2: '24486E', tint: 'EEF4F9', accent: '0A66A6', pop: 'E39A1C', mute: 'BAC8D5', pos: '1B7A4B', neg: 'BC3426', warn: '8E610B', onDeepSub: 'BDD0E2', onDeepLine: '3D5F83', onDeepAccent: '8CC8F2', cover: 'type', art: 'steps' },
};
// Theme slots, so PowerPoint's own colour picker shows the deck palette and "Design > Colors" recolours everything.
const SLOT = { ink: 'tx1', paper: 'bg1', deep: 'tx2', tint: 'bg2', accent: 'accent1', pop: 'accent2', mute: 'accent3', pos: 'accent4', neg: 'accent5', warn: 'accent6' };

/** '#e4002b', 'E4002B' or 'f00' -> 'E4002B'; anything else -> null. */
const hex = (c) => { const m = /^#?([0-9a-f]{6}|[0-9a-f]{3})$/i.exec(String(c).trim()); return m ? (m[1].length === 3 ? [...m[1]].map((x) => x + x).join('') : m[1]).toUpperCase() : null; };
const contrast = (a, b) => { const L = (c) => [0, 2, 4].map((i) => parseInt(c.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((x, v, i) => x + v * [0.2126, 0.7152, 0.0722][i], 0), [p, q] = [L(a), L(b)].sort((x, y) => y - x); return (p + 0.05) / (q + 0.05); };
const soften = (c, k) => [0, 2, 4].map((i) => Math.round(parseInt(c.slice(i, i + 2), 16) * (1 - k) + 255 * k).toString(16).padStart(2, '0')).join('').toUpperCase(); // mixed with white
// ---------------------------------------------------------------- text measuring (Malgun Gothic widths, em)
const chw = (c) => /[\u1100-\u11ff\u3000-\u9fff\uac00-\ud7af\uff00-\uffef]/.test(c) ? 0.93 : /[\s.,:;'|!()\[\]iljI·]/.test(c) ? 0.33 : /[→▲△▼■●…]/.test(c) ? 1 : /[A-Z%@&MWmw+]/.test(c) ? 0.74 : 0.56;
const widthIn = (s, pt, bold) => [...String(s)].reduce((a, c) => a + chw(c), 0) * pt / 72 * (bold ? 1.04 : 1);
function lineCount(text, w, pt, bold) {
  let n = 0;
  for (const para of String(text).split('\n')) {
    let x = 0; n++;
    for (const word of para.split(' ')) {
      const ww = widthIn(word, pt, bold), sp = x ? 0.33 * pt / 72 : 0;
      if (x && x + sp + ww > w) { n++; x = ww; } else x += sp + ww;
      while (x > w) { n++; x -= w; }
    }
  }
  return n;
}
const LH = 1.36; // line height of Malgun Gothic, em
const textH = (text, w, pt, bold, mult = 1.05) => lineCount(text, w, pt, bold) * pt * LH * mult / 72;
/** Largest size between max and min at which the text fits the box. */
function fit(text, w, h, max, min = 10, bold = false, mult = 1.05, keep = 0) {
  for (let q = max; keep && q >= keep; q -= 2) if (lineCount(text, w, q, bold) === String(text).split('\n').length && textH(text, w, q, bold, mult) <= h) return q; // keep the author's line breaks if a size down to `keep` allows it
  let pt = max;
  while (pt > min && (textH(text, w, pt, bold, mult) > h || Math.max(...String(text).split(/\s/).map((t) => widthIn(t, pt, bold))) > w)) pt -= pt > 40 ? 2 : pt > 16 ? 1 : 0.5;
  return pt;
}

/** 1234.5 -> "1,234.5" (digits rounds); negatives as △ (Korean finance style). */
const num = (v, digits = decimals(v)) => v == null ? '–' : (v < 0 ? '△' : '') + Math.abs(v).toLocaleString('ko-KR', { minimumFractionDigits: digits, maximumFractionDigits: digits });
const pct = (v, digits = 1) => num(v, digits) + '%';

// ---------------------------------------------------------------- areas
class Area {
  constructor(x, y, w, h) { Object.assign(this, { x, y, w, h }); }
  cols(weights, gap = 0.45) {
    const t = weights.reduce((a, b) => a + b, 0), u = (this.w - gap * (weights.length - 1)) / t; let x = this.x;
    return weights.map((k) => { const a = new Area(x, this.y, u * k, this.h); x += u * k + gap; return a; });
  }
  rows(weights, gap = 0.35) {
    const t = weights.reduce((a, b) => a + b, 0), u = (this.h - gap * (weights.length - 1)) / t; let y = this.y;
    return weights.map((k) => { const a = new Area(this.x, y, this.w, u * k); y += u * k + gap; return a; });
  }
  /** Both return [upper, lower]: top(h) fixes the height of the first, bottom(h) of the second. */
  top(h, gap = 0.3) { return [new Area(this.x, this.y, this.w, h), new Area(this.x, this.y + h + gap, this.w, this.h - h - gap)]; }
  bottom(h, gap = 0.3) { return [new Area(this.x, this.y, this.w, this.h - h - gap), new Area(this.x, this.y + this.h - h, this.w, h)]; }
  inset(dx, dy = dx) { return new Area(this.x + dx, this.y + dy, this.w - 2 * dx, this.h - 2 * dy); }
}

// ---------------------------------------------------------------- native chart XML
// pptxgenjs writes the chart part and its Excel data; the kit replaces the drawing XML so that single points can be
// highlighted, series labelled at their end, and Korean text gets a real East Asian font. "Edit data" keeps working.
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const clr = (c) => /^[0-9A-Fa-f]{6}$/.test(c) ? `<a:srgbClr val="${c.toUpperCase()}"/>` : `<a:schemeClr val="${c}"/>`;
const fillX = (c) => c ? `<a:solidFill>${clr(c)}</a:solidFill>` : '<a:noFill/>';
const colName = (i) => { let n = i + 2, t = ''; for (; n > 0; n = Math.floor((n - 1) / 26)) t = String.fromCharCode(65 + (n - 1) % 26) + t; return t; }; // 0 -> B, 25 -> AA
/** A number format whose negatives print as △, like the text on the slides: '0"%"' -> '0"%";"△"0"%"'. */
const signed = (f) => (f.includes(';') ? f : `${f};"△"${f}`);
function chartXml(o) {
  const n = o.cats.length, F = esc(o.font);
  const rpr = (tag, sz, color, bold) => `<a:${tag} lang="ko-KR" sz="${Math.round(sz * 100)}" b="${bold ? 1 : 0}">${fillX(color)}<a:latin typeface="${F}"/><a:ea typeface="${F}"/></a:${tag}>`;
  const txPr = (sz, color, bold) => `<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr>${rpr('defRPr', sz, color, bold).replace(' lang="ko-KR"', '')}</a:pPr><a:endParaRPr lang="ko-KR"/></a:p></c:txPr>`;
  const L = colName;
  const cat = `<c:cat><c:strRef><c:f>Sheet1!$A$2:$A$${n + 1}</c:f><c:strCache><c:ptCount val="${n}"/>${o.cats.map((c, i) => `<c:pt idx="${i}"><c:v>${esc(c)}</c:v></c:pt>`).join('')}</c:strCache></c:strRef></c:cat>`;
  const ser = (s, i) => {
    const line = s.type === 'line' || s.type === 'stackedLine', lb = s.label || {};
    const pos = lb.pos || (line ? 't' : o.stacked ? 'ctr' : 'outEnd');
    const fmt = `<c:numFmt formatCode="${esc(signed(lb.fmt || o.fmt))}" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>`;
    const flags = (v) => `<c:showLegendKey val="0"/><c:showVal val="${v}"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/>`;
    const P = lb.pts || {};
    const hot = Object.keys(P).map(Number).sort((p, q) => p - q).map((k) => { const q = P[k] || {}; return `<c:dLbl><c:idx val="${k}"/>${q.dy ? `<c:layout><c:manualLayout><c:x val="0"/><c:y val="${(q.dy / o.frameH).toFixed(4)}"/></c:manualLayout></c:layout>` : ''}${fmt}${txPr(q.size || lb.size, q.color || lb.color, q.bold ?? lb.bold)}<c:dLblPos val="${pos}"/>${flags(1)}</c:dLbl>`; }).join('');
    const labels = !s.label ? `<c:dLbls>${flags(0)}</c:dLbls>` : `<c:dLbls>${hot}${fmt}${txPr(lb.size, lb.color, lb.bold)}<c:dLblPos val="${pos}"/>${flags(1)}</c:dLbls>`;
    const ln = `<a:ln w="${Math.round((s.width || 2.5) * 12700)}" cap="rnd">${s.none ? '<a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:solidFill>' : fillX(s.color)}<a:round/></a:ln>`;
    const mk = (c) => `<c:marker><c:symbol val="circle"/><c:size val="8"/><c:spPr>${fillX(c)}<a:ln w="19050">${fillX('bg1')}</a:ln></c:spPr></c:marker>`;
    const sp = line ? `<c:spPr>${ln}</c:spPr>` : `<c:spPr>${s.none ? '<a:noFill/>' : fillX(s.color)}<a:ln${s.none ? '' : ` w="${o.stacked ? 9525 : 0}"`}>${o.stacked && !s.none ? fillX('bg1') : '<a:noFill/>'}</a:ln></c:spPr>`;
    const pts = Object.entries(s.points || {}).map(([k, c]) => line
      ? `<c:dPt><c:idx val="${k}"/>${mk(c)}<c:bubble3D val="0"/><c:spPr>${ln}</c:spPr></c:dPt>`
      : `<c:dPt><c:idx val="${k}"/><c:invertIfNegative val="0"/><c:bubble3D val="0"/><c:spPr>${c.hatch ? `<a:pattFill prst="wdUpDiag"><a:fgClr>${clr(c.hatch)}</a:fgClr><a:bgClr>${clr('bg1')}</a:bgClr></a:pattFill>` : fillX(c)}<a:ln><a:noFill/></a:ln></c:spPr></c:dPt>`).join('');
    const val = `<c:val><c:numRef><c:f>Sheet1!$${L(i)}$2:$${L(i)}$${n + 1}</c:f><c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="${n}"/>${s.values.map((v, k) => v == null ? '' : `<c:pt idx="${k}"><c:v>${v}</c:v></c:pt>`).join('')}</c:numCache></c:numRef></c:val>`;
    return `<c:ser><c:idx val="${i}"/><c:order val="${i}"/><c:tx><c:strRef><c:f>Sheet1!$${L(i)}$1</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>${esc(s.name)}</c:v></c:pt></c:strCache></c:strRef></c:tx>${sp}${line ? (s.marker ? mk(s.color) : '<c:marker><c:symbol val="none"/></c:marker>') : '<c:invertIfNegative val="0"/>'}${pts}${labels}${cat}${val}${line ? '<c:smooth val="0"/>' : ''}</c:ser>`;
  };
  const all = o.series.map((s, i) => ({ s, x: ser(s, i) }));
  const pick = (t, a) => all.filter(({ s }) => (s.type || 'bar') === t && (s.axis || 1) === a).map(({ x }) => x).join('');
  const bar = pick('bar', 1), line1 = pick('line', 1), line2 = pick('line', 2), stack = pick('stackedLine', 1);
  const group = (k, xml, a, b) => !xml ? '' : k === 'bar'
    ? `<c:barChart><c:barDir val="${o.horiz ? 'bar' : 'col'}"/><c:grouping val="${o.stacked ? 'stacked' : 'clustered'}"/><c:varyColors val="0"/>${xml}<c:gapWidth val="${o.gap}"/><c:overlap val="${o.stacked ? 100 : o.overlap || 0}"/><c:axId val="${a}"/><c:axId val="${b}"/></c:barChart>`
    : `<c:lineChart><c:grouping val="${k === 'stack' ? 'stacked' : 'standard'}"/><c:varyColors val="0"/>${xml}<c:marker val="1"/><c:axId val="${a}"/><c:axId val="${b}"/></c:lineChart>`;
  const catAx = (id, cross, del) => `<c:catAx><c:axId val="${id}"/><c:scaling><c:orientation val="${o.horiz ? 'maxMin' : 'minMax'}"/></c:scaling><c:delete val="${del ? 1 : 0}"/><c:axPos val="${o.horiz ? 'l' : 'b'}"/><c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/><c:spPr><a:ln w="9525">${o.horiz ? '<a:noFill/>' : fillX(o.axisColor)}</a:ln></c:spPr>${txPr(o.catSize, o.catColor)}<c:crossAx val="${cross}"/><c:crosses val="autoZero"/><c:auto val="0"/><c:lblAlgn val="ctr"/><c:lblOffset val="60"/><c:noMultiLvlLbl val="1"/></c:catAx>`;
  const valAx = (id, cross, sc, second) => `<c:valAx><c:axId val="${id}"/><c:scaling><c:orientation val="minMax"/>${sc.max != null ? `<c:max val="${sc.max}"/>` : ''}${sc.min != null ? `<c:min val="${sc.min}"/>` : ''}</c:scaling><c:delete val="${sc.show ? 0 : 1}"/><c:axPos val="${second ? 'r' : o.horiz ? 't' : 'l'}"/>${sc.grid ? `<c:majorGridlines><c:spPr><a:ln w="6350">${fillX(o.lineColor)}</a:ln></c:spPr></c:majorGridlines>` : ''}<c:numFmt formatCode="${esc(signed(sc.fmt || o.fmt))}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr><a:ln><a:noFill/></a:ln></c:spPr>${txPr(o.catSize - 1, o.catColor)}<c:crossAx val="${cross}"/><c:crosses val="${second ? 'max' : 'autoZero'}"/><c:crossBetween val="between"/>${sc.major ? `<c:majorUnit val="${sc.major}"/>` : ''}</c:valAx>`;
  const p = o.plot;
  return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><c:date1904 val="0"/><c:roundedCorners val="0"/><c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="${p.x.toFixed(4)}"/><c:y val="${p.y.toFixed(4)}"/><c:w val="${p.w.toFixed(4)}"/><c:h val="${p.h.toFixed(4)}"/></c:manualLayout></c:layout>${group('bar', bar, 1001, 1002)}${group('line', line1, 1001, 1002)}${group('stack', stack, 1001, 1002)}${group('line', line2, 1003, 1004)}${catAx(1001, 1002)}${valAx(1002, 1001, o.val)}${line2 ? catAx(1003, 1004, true) + valAx(1004, 1003, o.val2, true) : ''}<c:spPr><a:noFill/></c:spPr></c:plotArea><c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>${txPr(o.base, o.textColor)}<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>`;
}
// The plot rectangle is fixed (PowerPoint) to where DeckCraft lays it out by itself: 4% inset, then text-size gutters.
// Target lines and callouts drawn on the slide therefore meet the bars in both apps.
const frameFor = (P, gx, gy) => { const w = (P.w + gx) / 0.92, h = (P.h + gy) / 0.92; return new Area(P.x + P.w - 0.96 * w, P.y - 0.04 * h, w, h); };
// The Excel sheet behind a chart: series in B, C, …; formulas keep totals and waterfalls right when the user edits a number.
function sheetXml(cats, series, { f = {}, extra = [] } = {}) {
  const S = (r, v) => `<c r="${r}" t="inlineStr"><is><t>${esc(v)}</t></is></c>`, col = colName, L = [...series.map((s) => [s.name, s.values]), ...extra];
  const cell = (r, v) => (f[r] ? `<c r="${r}"><f>${esc(f[r])}</f><v>${v ?? 0}</v></c>` : v == null ? '' : `<c r="${r}"><v>${v}</v></c>`);
  return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cols><col min="1" max="1" width="18" customWidth="1"/><col min="2" max="${L.length + 1}" width="14" customWidth="1"/></cols><sheetData><row r="1">${L.map(([n], i) => S(`${col(i)}1`, n)).join('')}</row>${cats.map((c, k) => `<row r="${k + 2}">${S(`A${k + 2}`, c)}${L.map(([, v], i) => cell(`${col(i)}${k + 2}`, v[k])).join('')}</row>`).join('')}</sheetData></worksheet>`;
}
const decimals = (v) => (v == null || !Number.isFinite(+v) ? 0 : Math.min(3, (String(Math.round(v * 1e6) / 1e6).split('.')[1] || '').length)); // decimals actually given, float noise removed
const niceStep = (v) => { const e = 10 ** Math.floor(Math.log10(v)); return [1, 2, 2.5, 5, 10].map((k) => k * e).find((k) => k >= v * 0.999); };
const lineW = (s, pt) => Math.max(...String(s).split('\n').map((x) => widthIn(x, pt)));
/** Long bar names go on two lines, split at the space nearest the middle. */
const breakName = (s, w) => { if (widthIn(s, 14) <= w || !s.includes(' ')) return s; const at = [...s].flatMap((c, i) => (c === ' ' ? [i] : [])).sort((p, q) => Math.abs(p - s.length / 2) - Math.abs(q - s.length / 2))[0]; return s.slice(0, at) + '\n' + s.slice(at + 1); };
const lastOf = (v) => v.reduce((m, x, k) => (x == null ? m : k), -1);
const show = (v) => (typeof v === 'number' ? num(v) : v == null ? '' : String(v));
const blank = (v) => v == null || /^[-–—]?$/.test(String(typeof v === 'object' ? (v.runs ? 'x' : v.t ?? '') : v).trim());

// ---------------------------------------------------------------- page: one slide plus its components
class Page {
  constructor(deck, s, body, dark) {
    this.d = deck; this.s = s; this.body = body; this.dark = dark;
    const t = deck.t;
    this.c = dark
      ? { ink: 'bg1', sub: t.onDeepSub, line: t.onDeepLine, tint: t.deep2, accent: t.onDeepAccent, accentText: t.onDeepAccent, onAccent: t.deep, paper: 'tx2', mute: t.onDeepLine, pos: 'bg1', neg: t.onDeepAccent, warn: t.onDeepAccent, deep: t.deep2, pop: 'accent2' }
      : { ...SLOT, sub: t.sub, line: t.line, accentText: t.accentText || SLOT.accent, onAccent: t.onAccent ? 'tx1' : 'bg1' };
  }
  col(c) { return this.c[c] || hex(c) || c; }

  // ---- primitives
  /** Text box without padding. text: string (\n = new paragraph) or [{ t, bold, color, size, br }]. */
  text(a, text, o = {}) {
    if (Array.isArray(text)) text = text.filter((r) => r.br || String(r.t ?? '') !== ''); // an empty run breaks the paragraph XML
    if (!text.length) return;
    let k = 1; if (!o.nowrap) { // a box that is too full shrinks its text instead of spilling
      const paras = []; let cur = { t: '', z: 0, b: false }; for (const r of Array.isArray(text) ? text : [{ t: text }]) { cur.t += r.t; cur.z = Math.max(cur.z, r.size || o.size || 14); cur.b ||= r.bold ?? !!o.bold; if (r.br) { paras.push(cur); cur = { t: '', z: 0, b: false }; } } if (cur.t) paras.push(cur);
      const need = () => paras.reduce((x, q) => x + textH(q.t, a.w, q.z * k, q.b, o.lh || 1.05), 0) + (o.after || 0) * (paras.length - 1) / 72;
      while (need() > a.h * 1.04 + 0.02 && k > 0.62) k -= 0.04; if (need() > a.h * 1.15 + 0.05) this.d.crowded(paras[0].t);
    }
    const Z = (z) => Math.round(z * k * 2) / 2;
    const base = { x: a.x, y: a.y, w: Math.max(0.05, a.w), h: Math.max(0.05, a.h), margin: 0, fontFace: this.d.font, fontSize: Z(o.size || 14), bold: !Array.isArray(text) && !!o.bold, color: this.col(o.color || 'ink'), align: o.align || 'left', valign: o.valign || 'top', lineSpacingMultiple: o.lh || 1.05, ...(o.after ? { paraSpaceAfter: o.after } : {}), ...(o.nowrap ? { wrap: false } : {}), ...(o.name ? { objectName: o.name } : {}) };
    const runs = Array.isArray(text)
      ? text.map((r) => ({ text: String(r.t), options: { fontSize: r.size ? Z(r.size) : base.fontSize, bold: r.bold ?? !!o.bold, color: this.col(r.color || o.color || 'ink'), ...(r.br ? { breakLine: true } : {}), ...(r.link ? { hyperlink: { url: r.link } } : {}) } }))
      : String(text);
    this.s.addText(runs, base);
  }
  rect(a, color, o = {}) { this.s.addShape(o.shape || 'rect', { x: a.x, y: a.y, w: Math.max(0.02, a.w), h: Math.max(0.02, a.h), fill: color ? { color: this.col(color) } : { type: 'none' }, line: o.line ? { color: this.col(o.line), width: o.lw || 1, dashType: o.dash || 'solid' } : { type: 'none' }, ...(o.name ? { objectName: o.name } : {}) }); }
  hline(x, y, w, color = 'line', width = 0.75, dash) { this.s.addShape('line', { x, y, w, h: 0, line: { color: this.col(color), width, dashType: dash || 'solid' } }); }
  vline(x, y, h, color = 'line', width = 0.75, dash) { this.s.addShape('line', { x, y, w: 0, h, line: { color: this.col(color), width, dashType: dash || 'solid' } }); }
  arrow(x1, y1, x2, y2, color = 'sub', width = 1.25) { this.s.addShape('line', { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1, line: { color: this.col(color), width, endArrowType: 'triangle' } }); }
  /** Small block title ("월별 출하량 (단위: 천 박스)"); returns the area below it. */
  heading(a, text, unit, right) {
    const plainR = Array.isArray(right) ? right.map((r) => r.t).join('') : right || '', two = right && widthIn(text, 14, true) + widthIn(unit ? `  (${unit})` : '', 11) + widthIn(plainR, 12) + 0.3 > a.w && (text || unit);
    if (two) { const b = this.heading(a, text, unit); this.text(new Area(a.x, a.y + 0.3, a.w, 0.3), right, { size: fit(plainR, a.w, 0.3, 11, 8), color: 'sub' }); return new Area(b.x, b.y + 0.25, b.w, b.h - 0.25); }
    this.text(new Area(a.x, a.y, a.w * (right && !text && !unit ? 0.4 : 1), 0.3), [{ t: text, bold: true, size: 14 }, ...(unit ? [{ t: `  (${unit})`, size: 11, color: 'sub', bold: false }] : [])]);
    if (right) this.text(new Area(a.x + a.w * 0.45, a.y, a.w * 0.55, 0.3), right, { size: 11, align: 'right', color: 'sub' });
    return new Area(a.x, a.y + 0.42, a.w, a.h - 0.42);
  }

  // ---- text blocks
  /** Reading panel beside a chart. points: [{ t: claim, d: explanation }]. fill: true puts it on the tint panel. */
  insight(a, { head, points, fill, size = 15 }) {
    if (fill) { this.rect(a, 'tint', { name: '해석 패널' }); a = a.inset(0.3, 0.28); }
    if (head) { this.text(new Area(a.x, a.y, a.w, 0.3), head, { size: 13, bold: true, color: 'accentText' }); a = new Area(a.x, a.y + 0.42, a.w, a.h - 0.42); }
    let d = 13; const needs = () => points.map((q) => textH(q.t, a.w, size, true) + (q.d ? 0.08 + textH(q.d, a.w, d) : 0) + 0.16), sum = (v) => v.reduce((x, y) => x + y, 0);
    while (sum(needs()) > a.h && size > 11) { size -= 0.5; d = Math.max(10, d - 0.5); }
    const need = needs(), slack = Math.max(0, a.h - sum(need)) / points.length; if (sum(need) > a.h + 0.05) this.d.crowded(head || points[0].t);
    let y = a.y;
    points.forEach((q, i) => {
      const h = need[i] + slack;
      this.hline(a.x, y, a.w);
      this.text(new Area(a.x, y + 0.14, a.w, h - 0.16), [{ t: q.t, bold: true, size, br: !!q.d }, ...(q.d ? [{ t: q.d, size: d, color: 'sub', bold: false }] : [])], { after: 4, name: `해석 ${i + 1}` });
      y += h;
    });
  }
  /** Executive summary: rows of { k: '배경', t: statement, d: support, n: '42억 원', nl: '연간 절감' }. */
  summary(a, rows) {
    const h = a.h / rows.length, hasN = rows.some((r) => r.n), nw = hasN ? 2.7 : 0, kw = 1.55, w0 = a.w - kw - nw - (hasN ? 0.4 : 0.2);
    let z = 17, dz = 13; const over = () => rows.some((r) => textH(r.t, w0, z, true) + (r.d ? textH(r.d, w0, dz) + 0.04 : 0) > h - 0.1); while (over() && z > 11) { z--; dz = Math.max(10, dz - 0.5); } if (over()) this.d.crowded(rows[0].t);
    rows.forEach((r, i) => {
      const y = a.y + i * h, focus = r.focus, tw = a.w - kw - nw - (hasN ? 0.4 : 0.2);
      if (focus) this.rect(new Area(a.x - 0.2, y, a.w + 0.4, h), 'tint');
      this.hline(a.x, y, a.w, i ? 'line' : 'ink', i ? 0.75 : 1.25);
      this.text(new Area(a.x, y, kw, h), r.k, { size: 14, bold: true, color: 'accentText', valign: 'middle' });
      this.text(new Area(a.x + kw, y, tw, h), [{ t: r.t, bold: true, size: z, br: !!r.d }, ...(r.d ? [{ t: r.d, size: dz, color: 'sub', bold: false }] : [])], { valign: 'middle', after: 3 });
      if (r.n) this.text(new Area(a.x + a.w - nw, y, nw, h), [{ t: show(r.n), bold: true, size: fit(show(r.n), nw, Math.min(0.5, h * 0.55), 26, 11, true), color: focus ? 'accentText' : 'ink', br: !!r.nl }, ...(r.nl ? [{ t: r.nl, size: 12, color: 'sub', bold: false }] : [])], { align: 'right', valign: 'middle' });
    });
    this.hline(a.x, a.y + a.h, a.w);
  }
  /** Numbered or plain statement columns: [{ t, d, n? }]. For principles, features, tips. */
  columns(a, items, { number = false, size = 17 } = {}) {
    a.cols(items.map(() => 1)).forEach((c, i) => {
      const it = items[i]; let y = c.y;
      this.hline(c.x, y, c.w, 'ink', 1.25); y += 0.2;
      if (number || it.n) { this.text(new Area(c.x, y, c.w, 0.62), it.n || String(i + 1), { size: 32, bold: true, color: 'accentText' }); y += 0.75; }
      const th = textH(it.t, c.w, size, true);
      this.text(new Area(c.x, y, c.w, th), it.t, { size, bold: true }); y += th + 0.12;
      this.text(new Area(c.x, y, c.w, c.y + c.h - y), it.d, { size: 14, color: 'sub', after: 6, lh: 1.12 });
    });
  }
  /** Quote on any page. */
  quote(a, { text, who, role, size = 28 }) {
    const pt = fit(text, a.w, a.h - 1.1, size, 16, true, 1.15);
    const h = textH(text, a.w, pt, true, 1.15);
    const y = a.y + Math.max(0, (a.h - h - 0.9) / 2);
    this.text(new Area(a.x, y, a.w, h), text, { size: pt, bold: true, lh: 1.15, name: '인용' });
    this.text(new Area(a.x, y + h + 0.3, a.w, 0.6), [{ t: who, bold: true, size: 14, br: !!role }, ...(role ? [{ t: role, size: 12, color: 'sub', bold: false }] : [])]);
  }

  // ---- numbers
  /** KPI strip. items: [{ label, value, unit, delta, good, note, spark: [..], focus }]. good: true=green, false=red. */
  kpis(a, items) {
    items = items.map((k) => ({ ...k, value: show(k.value) }));
    const gap = 0.3, w = (a.w - gap * (items.length - 1)) / items.length;
    const own = items.map((k) => { let z = items.length > 4 ? 32 : 40; while (z > 11 && widthIn(k.value, z, true) + (k.unit ? widthIn(' ' + k.unit, Math.max(11, z * 0.42), true) : 0) > w - 0.42) z -= 0.5; return z; }), same = Math.min(...own.filter((z) => z >= 22), 40); // one size for all, except a very long number
    items.forEach((k, i) => {
      const vs = Math.min(own[i], same), x = a.x + i * (w + gap), f = k.focus, ink = f ? 'onAccent' : 'ink', sub = f ? 'onAccent' : 'sub';
      const b = new Area(x, a.y, w, a.h);
      if (f) this.rect(b, 'accent'); else this.rect(b, 'tint');
      const q = b.inset(0.2, 0.2); let y = q.y;
      this.text(new Area(q.x, y, q.w, 0.28), k.label, { size: 13, bold: true, color: sub }); y += 0.36;
      this.text(new Area(q.x, y, q.w, vs * LH / 72 + 0.03), [{ t: k.value, size: vs, bold: true, color: ink }, ...(k.unit ? [{ t: ' ' + k.unit, size: Math.max(11, vs * 0.42), bold: true, color: ink }] : [])], { valign: 'middle', nowrap: true }); y += vs * LH / 72 + 0.1;
      if (k.delta) { this.text(new Area(q.x, y, q.w, 0.26), k.delta, { size: 13, bold: true, color: f ? ink : k.good == null ? 'ink' : k.good ? 'pos' : 'neg' }); y += 0.3; }
      const rest = q.y + q.h - y;
      if (k.spark && rest - (k.note ? textH(k.note, q.w, 12) : 0) > 0.7) {
        const nh = k.note ? textH(k.note, q.w, 12) + 0.08 : 0;
        if (k.note) this.text(new Area(q.x, y, q.w, nh), k.note, { size: 12, color: sub });
        this.spark(new Area(q.x, y + nh + 0.05, q.w, rest - nh - 0.05), k.spark, f);
      } else if (k.note) this.text(new Area(q.x, y, q.w, rest), k.note, { size: 12, color: sub });
    });
  }
  /** Small native column chart, last column highlighted. sp: values or { cats, values }. */
  spark(a, sp, onAccent) {
    const values = Array.isArray(sp) ? sp : sp.values, cats = sp.cats || values.map(() => ' ');
    const hi = onAccent ? this.c.onAccent : this.c.accent, lo = onAccent ? this.d.t.onDeepSub : this.c.mute;
    this._chart(new Area(a.x, a.y, a.w, a.h - (sp.cats ? 0.2 : 0)), { cats, val: { min: Math.min(0, ...values), max: Math.max(...values, 0) || 1 }, gap: 45, base: 9, catSize: 9, catColor: onAccent ? this.c.onAccent : this.c.sub, series: [{ name: '추이', values, color: lo, points: { [values.length - 1]: hi } }], alt: '추이' });
  }
  /** One huge number with its meaning; facts: [{ v, t }] are supporting numbers on the right. */
  stat(a, { value, unit, claim, detail, facts }) {
    value = show(value);
    const [l, r] = facts ? a.cols([7, 5], 0.8) : [a];
    const vs = fit(value + (unit || ''), l.w * (unit ? 0.9 : 1), 9, 138, 24, true), vh = vs * 1.2 / 72;
    const cs = 22, ch = textH(claim, l.w, cs, true), dh = detail ? textH(detail, l.w, 14) + 0.2 : 0;
    let y = l.y + Math.max(0, (l.h - vh - ch - dh - 0.25) / 2);
    this.text(new Area(l.x, y, l.w, vh), [{ t: value, size: vs, bold: true, color: 'accentText' }, ...(unit ? [{ t: ' ' + unit, size: vs * 0.36, bold: true, color: 'accentText' }] : [])], { valign: 'middle', lh: 0.9, nowrap: true }); y += vh + 0.2;
    this.text(new Area(l.x, y, l.w, ch), claim, { size: cs, bold: true }); y += ch + 0.12;
    if (detail) this.text(new Area(l.x, y, l.w, dh), detail, { size: 14, color: 'sub' });
    if (facts) {
      const h = r.h / facts.length;
      facts.forEach((f, i) => {
        const fy = r.y + i * h; this.hline(r.x, fy, r.w);
        this.text(new Area(r.x, fy, r.w, h), [{ t: f.v, bold: true, size: 26, br: true }, { t: f.t, size: 14, color: 'sub', bold: false }], { valign: 'middle', after: 2 });
      });
      this.hline(r.x, r.y + r.h, r.w);
    }
  }

  // ---- charts (native, editable). Every data value is a native data label, so it follows "데이터 편집".
  /** P: the plot rectangle itself; axis labels fall outside it. sheet: formulas for the chart's Excel data. */
  _chart(P, o) {
    const cats = o.cats.map(String), b = (o.base || 14) / 72, gx = o.gutter ?? 0.5 * b, gy = (o.horiz ? 1.6 : 1.8) * b, f = frameFor(P, gx, gy);
    this.s.addChart('bar', o.series.map((s) => ({ name: s.name, labels: cats, values: s.values })), { x: f.x, y: f.y, w: f.w, h: f.h, altText: o.alt || '차트', objectName: `차트: ${o.alt || ''}` });
    const rel = this.s._relsChart[this.s._relsChart.length - 1];
    const full = { font: this.d.font, gap: 60, base: 14, catSize: 13, catColor: this.c.sub, textColor: this.c.ink, axisColor: this.dark ? this.d.t.onDeepLine : this.d.t.mute, lineColor: this.c.line, fmt: '#,##0', frameH: f.h, ...o, cats, plot: { x: (P.x - f.x) / f.w, y: (P.y - f.y) / f.h, w: P.w / f.w, h: P.h / f.h } };
    this.d._charts[rel.fileName] = { xml: chartXml(o.free ? { ...full, val: { ...full.val, max: null } } : full), preview: chartXml({ ...full, series: o.series.map((s) => (s.drawn ? { ...s, label: null } : s)) }) };
    this.d._sheets[rel.globalId] = sheetXml(cats, o.series, o.sheet);
  }
  /** Annotation drawn on a chart (callout, target caption); saved in one group with it. preview: a stand-in for a native label that DeckCraft cannot draw, kept only in the preview file. */
  _tag(x, y, w, text, { preview, ...o } = {}) { this.text(new Area(x, y, w, o.h || 0.26), text, { size: 13, align: 'center', valign: 'middle', lh: 1, ...o, name: `${preview ? '미리' : '주석'}: ${String(text).replace(/\n/g, ' ')}` }); }
  /**
   * type: 'column' | 'bar' (horizontal ranking) | 'line' | 'combo' (columns + last series as a line) | 'stacked' | 'stackedBar' | 'waterfall'
   * title, unit: text above the chart; a short unit (%, 년, 시간) goes on the values. cats: labels. series: [{ name, values, color?, fmt? }]. fmt: '#,##0', '#,##0.0', '0.0"%"'
   * highlight: category index(es) or a series name; the rest is muted. forecast: first category index that is an estimate (hatched).
   * target: { value, label }. callout: { at, text, series? }. min: cut the axis (noted automatically). totals: sums over a stack.
   * percent: 100% stack; values are shares. waterfall: items [{ name, value, total?, color? }], upBad: true when an increase is bad news.
   */
  chart(a, o) {
    const clean = (v) => (v == null || v === '' || !Number.isFinite(+v) ? null : +v); if (o.series) o = { ...o, series: o.series.map((s) => ({ ...s, values: o.cats.map((_, k) => clean(s.values[k])) })) }; // text numbers read, gaps become blanks
    const c = this.c, t = this.d.t, wf = o.type === 'waterfall', horiz = o.type === 'bar' || o.type === 'stackedBar', stacked = o.type === 'stacked' || o.type === 'stackedBar', isLine = o.type === 'line', combo = o.type === 'combo';
    const names = (wf ? o.items.map((i) => i.name) : o.cats).map(String), cats = horiz ? names.map((x) => breakName(x, a.w * 0.34)) : names, nC = cats.length, nS = wf ? 1 : o.series.length, R = (v) => Math.round(v * 1e6) / 1e6, given = (list) => { const n = Math.max(0, ...list.map(decimals)); return '#,##0' + (n ? '.' + '0'.repeat(n) : ''); }; // never rounds what was given
    if (o.percent) { const sums = o.cats.map((_, k) => o.series.reduce((x, s) => x + (s.values[k] || 0), 0)); if (sums.some((x) => x && Math.abs(x - 100) > 0.6)) o = { ...o, series: o.series.map((s) => ({ ...s, values: s.values.map((v, k) => (v == null || !sums[k] ? v : Math.round(v / sums[k] * 1000) / 10)) })) }; } // counts become shares
    if (wf) o = { ...o, items: o.items.map((i) => ({ ...i, value: Number.isFinite(i.value) ? i.value : null })) };
    const fmt = o.fmt || given(wf ? o.items.map((i) => i.value) : combo ? o.series[0].values : o.series.flatMap((s) => s.values)) + (o.percent ? '"%"' : ''), onValue = o.unit && o.unit.length <= 2 && !/["%;]/.test(fmt) && nC <= 8 && nS === 1 && !wf, vfmt = onValue ? `${fmt}"${o.unit}"` : fmt; // unit on the value: 61%
    const F = (v, f = vfmt) => this.d.fmtNum(v, f), sumAt = (k) => R(o.series.reduce((x, s) => x + (s.values[k] || 0), 0));
    const at = (i) => (i < 0 ? nC + i : i), hiName = typeof o.highlight === 'string' ? o.highlight : o.type === 'column' && nS > 1 ? o.series[nS - 1].name : null; // plan vs actual: actual comes last
    const hiSet = o.highlight == null || typeof o.highlight === 'string' ? null : [].concat(o.highlight).map(at);
    let base = nC > 14 ? 11 : nC > 9 ? 13 : 14;
    while (base > 10 && (horiz ? Math.max(...cats.map((x) => lineW(x, base))) > a.w * 0.4 : cats.some((x) => lineCount(x, a.w * 0.92 / nC, base) > 2))) base--; // long category names
    const b = base / 72, val = { min: o.min ?? 0, max: o.max }, lineAll = isLine && nS === 1 && nC <= 9 && o.axis !== true;
    const small = !horiz && a.h < 2.7, lsz = nC > 14 ? 10 : nC > 9 || small ? 12 : 14, big = nC > 9 || small ? lsz + 2 : lsz + 4, tall = (big * LH / 72 + 0.06) / Math.max(0.6, a.h - 1.3); // label size, highlighted label size
    const lab = (x) => ({ fmt: vfmt, size: lsz, color: c.ink, ...x });
    let series, val2, steps, sheet;
    if (wf) {
      // Stacked bars grow up from zero and down from zero separately, so a step that crosses zero has a part above and a part below.
      let run = 0; const f1 = fmt.split(';')[0], last = nC - 1, up = o.upBad ? c.neg : c.pos, down = o.upBad ? c.pos : c.neg;
      steps = o.items.map((it, i) => {
        const from = it.total ? 0 : run, sum = run, fits = !it.total || (i > 0 && (it.value == null || Math.abs(run - it.value) < 1e-6)), v = it.value ?? (it.total ? run : 0); run = it.total ? v : R(run + v);
        if (it.total && i && !fits) console.warn(`폭포 차트 '${o.title || ''}': '${it.name}' ${v}이(가) 앞 항목의 합 ${sum}과 다릅니다.`);
        return { total: it.total, none: it.value == null && !it.total, fits, v, run, lo: Math.min(from, run), hi: Math.max(from, run), own: it.color && this.col(it.color) };
      });
      const pick = (is, f) => steps.map((q) => (is(q) ? R(f(q)) : null)), inc = (q) => !q.total && q.v > 0, dec = (q) => !q.total && q.v < 0, step = (q) => !q.total && !q.none, sumOf = (q) => q.total, top = (q) => Math.max(0, q.hi) - Math.max(0, q.lo), low = (q) => Math.min(0, q.lo) - Math.min(0, q.hi);
      const over = Object.fromEntries(steps.flatMap((q, i) => (q.own ? [[i, q.own]] : []))), all = [0, ...steps.flatMap((q) => [q.lo, q.hi])], hi = Math.max(...all), lo = Math.min(...all), span = (hi - lo - Math.max(0, val.min)) || 1;
      val.max = o.max ?? hi + span * Math.max(0.16, tall); if (lo < 0) val.min = o.min ?? lo - span * 0.04;
      // Numbers: hidden lines stacked so that each point ends at the top of its bar. A stacked line prints its own value there, in PowerPoint and in DeckCraft.
      const line = (name, values, label) => ({ name, values, type: 'stackedLine', none: true, drawn: true, label });
      series = [{ name: '받침', values: pick(step, (q) => Math.max(0, q.lo) + Math.min(0, q.hi)), none: true }, { name: '증가', values: pick(inc, top), color: up, points: over }, { name: '감소', values: pick(dec, top), color: down, points: over }, { name: '합계', values: pick(sumOf, (q) => q.v), color: c.mute, points: steps[last].total ? { [last]: c.deep } : {} },
        { name: '증가(0 아래)', values: pick(inc, low), color: up, points: over }, { name: '감소(0 아래)', values: pick(dec, low), color: down, points: over }, line('위치', steps.map((q) => (q.none ? null : R(q.hi - q.v)))),
        line('변동(이 열을 고치세요)', pick(step, (q) => q.v), lab({ fmt: `+${f1};"△"${f1};${f1}`, size: 15, bold: true })), line('합계 값', pick(sumOf, (q) => q.v), lab({ fmt: f1, size: 16, bold: true }))];
      // Formulas derive every bar and label from the one column to edit.
      const L = (name) => colName(series.findIndex((s) => s.name === name)), I = L('변동(이 열을 고치세요)'), K = colName(series.length);
      sheet = { extra: [['누계', steps.map((q) => q.run)]], f: {} };
      steps.forEach((q, i) => {
        const r = i + 2, p = i ? `${K}${r - 1}` : '0', d = `${I}${r}`, put = (name, f) => { sheet.f[`${L(name)}${r}`] = f; }, A = `MAX(${p},${p}+${d})`, Z = `MIN(${p},${p}+${d})`;
        if (q.total) { if (q.fits) put('합계 값', p); sheet.f[`${K}${r}`] = `${L('합계 값')}${r}`; put('합계', `${K}${r}`); put('위치', `MAX(${K}${r},0)-${K}${r}`); return; }
        sheet.f[`${K}${r}`] = `${p}+${d}`; if (q.none) return;
        put('받침', `MAX(0,${Z})+MIN(0,${A})`); put('위치', `${A}-${d}`); const hiPart = `MAX(0,${A})-MAX(0,${Z})`, loPart = `MIN(0,${Z})-MIN(0,${A})`;
        put('증가', `IF(${d}>0,${hiPart},0)`); put('감소', `IF(${d}<0,${hiPart},0)`); put('증가(0 아래)', `IF(${d}>0,${loPart},0)`); put('감소(0 아래)', `IF(${d}<0,${loPart},0)`);
      });
    } else {
      const strong = !this.dark && t.onAccent ? c.deep : c.accent; // a yellow line on white is too weak
      const palette = stacked && !this.dark ? [soften(t.accent, t.onAccent ? 0 : 0.42), c.mute, soften(t.pop, 0.35), soften(t.sub, 0.45), soften(t.mute, 0.5)] : [isLine ? strong : c.accent, c.mute, c.deep, c.pop, t.sub]; // in a stack every part is light enough for a dark number
      series = o.series.map((s, i) => {
        const line = isLine || (combo && i === nS - 1), hot = hiName ? s.name === hiName : i === 0;
        const color = s.color ? this.col(s.color) : hiName ? (hot ? (stacked ? palette[0] : isLine ? strong : c.accent) : stacked ? palette[1 + (i - (o.series.findIndex((q) => q.name === hiName) < i ? 1 : 0)) % 4] : [c.mute, t.sub, c.deep][(i - (o.series.findIndex((q) => q.name === hiName) < i ? 1 : 0)) % 3]) : (nS === 1 || combo) && hiSet && !line ? c.mute : line && combo ? c.ink : palette[i % 5];
        const points = {}, single = nS === 1 || combo;
        if (hiSet && !stacked && !line && single) hiSet.forEach((k) => { points[k] = c.accent; });
        if (o.forecast != null && !line && !stacked && (!single || i === 0)) for (let k = at(o.forecast); k < nC; k++) points[k] = { hatch: color === c.mute && points[k] !== c.accent ? c.accent : color };
        const r = { name: s.name, values: s.values, type: line ? 'line' : 'bar', color, points, axis: line && combo ? 2 : 1, width: isLine && !hot ? 2 : 3, marker: combo || nC <= 13 };
        if (o.labels === 'none') return r;
        const hotPts = (list) => Object.fromEntries((list || []).map((k) => [k, { color: c.accentText, size: big, bold: true }]));
        if (stacked) r.label = lab({ fmt: s.fmt || fmt, size: Math.min(lsz, 13), bold: i === 0 || hot, color: c.ink });
        else if (isLine && !lineAll) r.label = lab({ fmt: s.fmt || vfmt, bold: true, color: color === c.mute ? c.sub : color === c.accent ? c.accentText : color });
        else r.label = line ? lab({ fmt: s.fmt || (combo ? given(s.values) + (/%/.test(o.unit || '') ? '"%"' : '') : vfmt), size: combo ? 13 : lsz, bold: true, color: c.ink }) : lab({ fmt: s.fmt || vfmt, bold: single && !hiSet, pts: single ? hotPts(hiSet) : {} });
        return r;
      });
      const prim = stacked ? cats.map((_, k) => sumAt(k)) : series.filter((s) => s.axis === 1).flatMap((s) => s.values).filter((v) => v != null), top = Math.max(...prim, o.target ? o.target.value : 0, 0), low = Math.min(...prim, 0);
      const posTop = stacked ? Math.max(0, ...cats.map((_, k) => o.series.reduce((x, s) => x + Math.max(0, s.values[k] || 0), 0))) : top, negLow = stacked ? Math.min(0, ...cats.map((_, k) => o.series.reduce((x, s) => x + Math.min(0, s.values[k] || 0), 0))) : low;
      // Axis range: zero is always inside for bars, with room for a number beyond the longest bar on each side that has one.
      const span = (posTop - negLow) || 1, room = (r) => { const sides = (posTop > 0 || negLow === 0 ? 1 : 0) + (negLow < 0 ? 1 : 0), full = span / (1 - Math.min(0.32, r) * sides); val.max ??= posTop + (posTop > 0 || negLow === 0 ? (full - span) / sides : 0); if (negLow < 0) val.min = o.min ?? negLow - (full - span) / sides; };
      if (combo) { // the line floats above the columns on a hidden second axis
        const v2 = series.filter((s) => s.axis === 2).flatMap((s) => s.values).filter((v) => v != null), lo = Math.min(...v2, Infinity), hi = Math.max(...v2, -Infinity), sp = hi - lo || Math.abs(hi) || 1;
        val2 = Number.isFinite(lo) ? { min: lo - sp * 4.2, max: hi + sp * 0.75 } : { min: 0, max: 1 }; if (negLow < 0) val.min = o.min ?? negLow - span * 0.12; val.max ??= Math.max(posTop, 0) + (posTop - val.min || 1) * 0.5;
      } else if (o.percent) val.max = 100;
      else if (isLine && !lineAll) { const lo = low < 0 ? low : val.min, st = niceStep(((o.max ?? top) - lo || 1) / 5); val.max ??= Math.ceil(R(top / st)) * st; if (low < 0) val.min = o.min ?? Math.floor(R(low / st)) * st; if (o.axis !== false) Object.assign(val, { show: true, grid: true, fmt: o.fmt || given([st, val.min]), major: st }); }
      else room(horiz ? (stacked ? (o.totals ? 0.8 : 0) : Math.max(...prim.map((v) => widthIn(F(v), big, true)), 0) + 0.2) / Math.max(1, a.w - Math.max(...cats.map((x) => lineW(x, base))) - 0.1) : lineAll ? Math.max(0.12, tall) : stacked ? (o.totals ? 0.12 : 0.04) : negLow < 0 ? tall : 0.07);
    }
    const shown = series.filter((s) => !s.none && s.type !== 'stackedLine'), legend = wf || shown.length < 2 ? [] : shown;
    const unit = [o.unit && !onValue && `단위: ${o.unit}`, val.min > 0 && '세로축 일부 생략'].filter(Boolean).join(', ');
    const key = legend.flatMap((s, i) => [{ t: (i ? '     ' : '') + (s.type === 'line' ? '● ' : '■ '), color: s.color, size: 12 }, { t: s.name, color: 'sub', size: 12 }]);
    if (o.title || unit) a = this.heading(a, o.title || '', unit, key.length ? key : null);

    // plot rectangle
    const endW = isLine && !lineAll ? Math.max(0, Math.max(0, ...o.series.map((s) => widthIn(F(s.values[lastOf(s.values)], s.fmt), 14, true))) - a.w / nC / 2) : o.target && !horiz ? Math.max(widthIn(o.target.label || '목표', 13, true), widthIn(F(o.target.value), 13, true)) + 0.25 : 0;
    const gutter = horiz ? 4.5 * b : val.show ? (Math.max(this.d.fmtNum(val.max, val.fmt || fmt).length, this.d.fmtNum(val.min, val.fmt || fmt).length) * 0.55 + 0.6) * b : 0.5 * b;
    const left = horiz ? Math.max(...cats.map((x) => lineW(x, base))) + 0.4 * b + 0.05 : val.show ? gutter : 0;
    const wrapCats = !horiz && cats.some((x) => [...String(x)].length * base * 0.5 / 72 > (a.w - left - endW) / nC);
    const topPad = horiz ? 0 : o.callout ? 0.72 : isLine && !lineAll ? 0.08 : 0.32, bot = horiz ? 0 : (wrapCats ? 2.9 : 1.6) * b;
    const P = new Area(a.x + left, a.y + topPad, a.w - left - endW, a.h - topPad - bot), band = (horiz ? P.h : P.w) / nC, per = !stacked && !wf && !isLine ? nS - (combo ? 1 : 0) : 1;
    // Bars never grow into slabs: at most 0.6 in thick lying down, 1.15 in standing.
    const cap = horiz ? 0.6 : 1.15, g = Math.min(500, Math.max(o.gap || (wf ? 28 : horiz ? 45 : 55), (band / cap - per) * 100)), bar = band / (per + g / 100);
    if (per === 1 && !horiz && !stacked && !wf && !isLine && series[0].label) { const l = series[0].label, widest = Math.max(0.01, ...series[0].values.filter((v) => v != null).map((v) => widthIn(F(v), big, true))), q = Math.min(1, band * 1.05 / widest); if (q < 1) { l.size = Math.max(9, Math.floor(l.size * q)); for (const z of Object.values(l.pts || {})) z.size = Math.max(9, Math.floor(z.size * q)); } } // long numbers stay on one line
    if (per > 1) series.forEach((s) => { if (s.label) s.label.size = Math.max(10, Math.min(s.label.size, ...s.values.filter((v) => v != null).map((v) => Math.floor(s.label.size * bar * 1.12 / widthIn(F(v, s.label.fmt), s.label.size))))); });
    const mixedNeg = val.min < 0, v0 = val.min, vy = (v) => P.y + P.h * (1 - (v - v0) / (val.max - v0)), cx = (i) => P.x + band * (i + 0.5), over = (k) => (hiSet && hiSet.includes(k) ? big : lsz) * LH / 72;

    const cy = (k) => P.y + band * (k + 0.5) - 0.13, main = series[0];
    if ((!isLine || lineAll) && !stacked && !wf && main.label && (nS === 1 || combo)) { main.drawn = true; main.values.forEach((v, k) => {
      if (v == null) return;
      const z = { ...main.label, ...(main.label.pts || {})[k] }, h = z.size * LH / 72, tx = F(v, z.fmt), st = { preview: true, h, size: z.size, bold: z.bold, color: z.color };
      if (horiz) return this._later(() => v < 0 ? this._tag(P.x + P.w * (v - v0) / (val.max - v0) - 1.57, cy(k) + 0.13 - h / 2, 1.5, tx, { ...st, align: 'right' }) : this._tag(P.x + P.w * (v - v0) / (val.max - v0) + 0.07, cy(k) + 0.13 - h / 2, 1.5, tx, { ...st, align: 'left' }));
      let y = v < 0 && !isLine ? vy(v) + 0.03 : vy(v) - h - (isLine ? 0.08 : 0.03); const ty = o.target && vy(o.target.value);
      if (ty && y < ty + 0.02 && y + h > ty) { const dy = ty - h - 0.03 - y; y += dy; main.label.pts = { ...main.label.pts, [k]: { ...(main.label.pts || {})[k], dy } }; } // a number that would touch the target line moves above it
      this._later(() => this._tag(cx(k) - band / 2, y, band, tx, st));
    }); }
    if (stacked && o.labels !== 'none') {
      const U = (horiz ? P.w : P.h) / (val.max - v0), at0 = horiz ? P.x - v0 * U : P.y + P.h + v0 * U, drop = R(0.19 / U), plus = cats.map(() => 0), minus = cats.map(() => 0); // U: inches per unit
      const cum = cats.map(() => 0), pads = [], prints = [], f = {}, first = nS, rows = cats.map((_, k) => k + 2);
      // Vertical stacks: hidden stacked lines end just under the middle of each part (or on top, for the total) and print their own value.
      const carry = (name, values, target, formula, label) => {
        const pad = values.map((v, k) => (v == null ? null : R(target(k) - v - cum[k]))), at1 = colName(first + pads.length + prints.length), at2 = colName(first + pads.length + prints.length + 1), before = colName(first + pads.length + prints.length - 1);
        pads.push({ name: `위치 ${pads.length + 1}`, values: pad, type: 'stackedLine', none: true }); prints.push({ name: `${name} 표시`, values, type: 'stackedLine', none: true, drawn: true, label }); series.push(pads[pads.length - 1], prints[prints.length - 1]);
        values.forEach((v, k) => { if (v == null) return; const r = rows[k], own = formula(r), prev = cum[k] || pads.length > 1 ? `-SUM(${colName(first)}${r}:${before}${r})` : ''; f[`${at2}${r}`] = own.value; f[`${at1}${r}`] = `${own.target}-${at2}${r}${prev}`; cum[k] = R(cum[k] + pad[k] + v); });
      };
      shown.forEach((s, i) => {
        const z = s.label.size, st = { preview: true, color: s.label.color, size: z, bold: s.label.bold }, mids = [], values = s.values.map((v, k) => {
          const len = Math.abs(v || 0) * U, base = v < 0 ? minus[k] : plus[k], tx = F(v, s.label.fmt); mids[k] = R(base + (v || 0) / 2 - drop); if (v < 0) minus[k] = R(minus[k] + v); else plus[k] = R(plus[k] + (v || 0));
          if (!v || len < (horiz ? widthIn(tx, z, true) + 0.04 : z * 1.1 / 72)) return null; // too thin to hold its number
          this._later(() => horiz ? this._tag(at0 + Math.min(base, base + v) * U, cy(k), len, tx, st) : this._tag(cx(k) - bar / 2, at0 - Math.max(base, base + v) * U + len / 2 - 0.13, bar, tx, st)); return v;
        });
        if (horiz) { s.drawn = true; s.label.pos = 'ctr'; return; }
        const c0 = colName(0), c1 = colName(i - 1), own = colName(i);
        carry(s.name, values, (k) => mids[k], (r) => ({ value: `${own}${r}`, target: i ? `IF(${own}${r}<0,SUMIF(${c0}${r}:${c1}${r},"<0"),SUMIF(${c0}${r}:${c1}${r},">0"))+${own}${r}/2-${drop}` : `${own}${r}/2-${drop}` }), s.label); s.label = null;
      });
      if (o.totals) {
        const label = lab({ fmt, bold: true, size: 15 }), sums = cats.map((_, k) => sumAt(k)), c0 = colName(0), cN = colName(nS - 1), st = { preview: true, size: 15, bold: true, h: 0.28 };
        if (horiz) { series.push({ name: '합계', values: sums, none: true, drawn: true, label: { ...label, pos: 'inBase' } }); rows.forEach((r) => { f[`${colName(nS)}${r}`] = `SUM(${c0}${r}:${cN}${r})`; }); }
        else carry('합계', sums, (k) => plus[k], (r) => ({ value: `SUM(${c0}${r}:${cN}${r})`, target: `SUMIF(${c0}${r}:${cN}${r},">0")` }), label);
        sums.forEach((v, k) => this._later(() => horiz ? this._tag(v < 0 ? at0 + minus[k] * U - 0.88 : at0 + plus[k] * U + 0.08, cy(k), 0.8, F(v, fmt), { ...st, align: v < 0 ? 'right' : 'left' }) : this._tag(cx(k) - band / 2, at0 - plus[k] * U - 0.31, band, F(v, fmt), st)));
      }
      sheet = { f };
    }
    if (wf) steps.forEach((q, i) => { if (!q.none) this._later(() => this._tag(cx(i) - band / 2, vy(q.hi) - 0.31, band, this.d.fmtNum(q.v, fmt).replace(/^(?=\d)/, !q.total && q.v > 0 ? '+' : ''), { preview: true, h: 0.28, bold: true, size: q.total ? 16 : 15, color: c.ink })); });
    if (isLine && !lineAll && o.labels !== 'none') { // last values, pushed apart when they would collide
      const ends = series.map((s) => ({ s, k: lastOf(s.values) })).filter((e) => e.k >= 0).map((e) => ({ ...e, y0: vy(e.s.values[e.k]) })).sort((p, q) => p.y0 - q.y0), f = {};
      series.forEach((s) => { s.last = s.label; s.label = null; }); // the number hangs on a hidden one-point series: DeckCraft labels whole series only
      ends.forEach((e, i) => {
        e.y = i && ends[i - 1].k === e.k ? Math.max(e.y0, ends[i - 1].y + 0.27) : e.y0; const { s, k } = e, dy = e.y - e.y0;
        f[`${colName(series.length)}${k + 2}`] = `${colName(series.indexOf(s))}${k + 2}`;
        series.push({ name: `${s.name} 끝값`, values: s.values.map((v, j) => (j === k ? v : null)), type: 'line', none: true, drawn: true, label: { ...s.last, pos: 'r', pts: dy > 0.01 ? { [k]: { dy } } : {} } });
        this._later(() => this._tag(cx(k) + 0.1, e.y - 0.13, 1.2, F(s.values[k], s.last.fmt), { preview: true, size: 14, bold: true, align: 'left', color: s.last.color }));
      }); sheet = { f };
    }
    const free = !(mixedNeg || stacked || o.callout || o.target || wf || horiz || combo || o.percent || o.max || (isLine && !lineAll)); // nothing drawn against the scale: let the axis follow edited data
    this._chart(P, { cats, series, fmt, val, val2, free, sheet, horiz, stacked: wf || stacked, gap: Math.round(g), base, catSize: base - 1, catColor: horiz || stacked ? c.ink : c.sub, gutter, alt: o.alt || o.title });
    this._flush();

    if (o.target && !horiz) {
      this.s.addShape('line', { x: P.x, y: vy(o.target.value), w: P.w, h: 0, line: { color: this.col('ink'), width: 1.25, dashType: 'dash' }, objectName: '주석: 기준선' });
      if (isLine) this._tag(P.x + 0.06, vy(o.target.value) - 0.28, 3, `${o.target.label || '목표'} ${F(o.target.value)}`, { bold: true, align: 'left' });
      else this._tag(P.x + P.w + 0.08, vy(o.target.value) - 0.25, endW, `${o.target.label || '목표'}\n${F(o.target.value)}`, { bold: true, align: 'left', h: 0.5 });
    }
    if (o.callout && !horiz) {
      const k = at(o.callout.at), v = wf ? steps[k].hi : stacked ? sumAt(k) : (o.series.find((s) => s.name === (o.callout.series || hiName)) || o.series[0]).values[k] ?? null;
      const w = Math.max(...o.callout.text.split('\n').map((q) => widthIn(q, 14, true))) + 0.25, x = Math.min(Math.max(cx(k) - w / 2, a.x), a.x + a.w - w), y1 = a.y + 0.55, y2 = vy(v) - (isLine && !lineAll ? 0.1 : over(k) + 0.06);
      this._tag(x, a.y, w, o.callout.text, { h: 0.5, size: 14, bold: true, color: 'accentText', valign: 'bottom' });
      if (v != null && y2 - y1 > 0.08) this.s.addShape('line', { x: cx(k), y: y1, w: 0, h: y2 - y1, line: { color: this.col('accentText'), width: 1 }, objectName: '주석: 지시선' });
    }
  }
  _later(fn) { (this._queue ??= []).push(fn); } // preview stand-ins are added after the chart, on top of it
  _flush() { (this._queue || []).forEach((fn) => fn()); this._queue = []; }
  /**
   * Two or three values side by side, instead of a chart with two bars. labels: ['현재', '도입 후'].
   * items: [{ label, note?, before, after, unit?, delta?, good? }]; numbers in full size, the later one stands out.
   */
  change(a, { labels = ['이전', '이후'], items }) {
    const hh = 0.42, h = Math.min(1.75, (a.h - hh) / items.length), hasD = items.some((i) => i.delta), W = hasD ? [3.4, 2.6, 0.7, 3.2, 1.6] : [3.4, 2.8, 0.7, 3.4], tw = W.reduce((x, y) => x + y, 0), X = W.map((_, i) => a.x + a.w * W.slice(0, i).reduce((x, y) => x + y, 0) / tw), w = (i) => a.w * W[i] / tw;
    items = items.map((i) => ({ ...i, before: show(i.before), after: show(i.after) }));
    const pt = Math.min(44, ...items.map((i) => fit(`${i.after}${i.unit || ''}`, w(3) - 0.1, h * 0.8, 44, 12, true)));
    this.text(new Area(X[1], a.y, w(1), 0.3), labels[0], { size: 13, bold: true, color: 'sub' }); this.text(new Area(X[3], a.y, w(3), 0.3), labels[1], { size: 13, bold: true, color: 'accentText' });
    items.forEach((it, i) => {
      const y = a.y + hh + i * h, v = (s, z, color) => [{ t: s, size: z, bold: true, color }, ...(it.unit ? [{ t: ` ${it.unit}`, size: Math.max(13, z * 0.45), bold: true, color }] : [])], one = { valign: 'middle', lh: 1 };
      this.hline(a.x, y, a.w, i ? 'line' : 'ink', i ? 0.75 : 1.25);
      this.text(new Area(a.x, y, w(0) - 0.2, h), [{ t: it.label, size: 17, bold: true, br: !!it.note }, ...(it.note ? [{ t: it.note, size: 13, color: 'sub', bold: false }] : [])], { valign: 'middle', after: 2 });
      this.text(new Area(X[1], y, w(1), h), v(it.before, pt * 0.66, 'sub'), one); this.arrow(X[2], y + h / 2, X[2] + w(2) * 0.6, y + h / 2, 'sub', 1.5); this.text(new Area(X[3], y, w(3), h), v(it.after, pt, 'accentText'), one);
      if (it.delta) this.text(new Area(X[4], y, w(4), h), it.delta, { size: 18, bold: true, align: 'right', valign: 'middle', color: it.good == null ? 'ink' : it.good ? 'pos' : 'neg' });
    });
    const end = a.y + hh + items.length * h; this.hline(a.x, end, a.w); return new Area(a.x, end + 0.3, a.w, Math.max(0, a.y + a.h - end - 0.3));
  }
  /** One-line conclusion under a chart or table: '문장' or { t, d }. Returns nothing; needs about 0.9 in. */
  takeaway(a, q) { q = typeof q === 'object' ? q : { t: q }; this.rect(a, 'tint', { name: '결론' }); this.text(a.inset(0.25, 0.08), [{ t: q.t, bold: true, size: 17, br: !!q.d }, ...(q.d ? [{ t: q.d, size: 13, color: 'sub', bold: false }] : [])], { valign: 'middle', after: 2 }); }

  // ---- tables (native, editable)
  /**
   * head: ['항목', …]; rows: arrays of cells. cell: string | number | { t, bold, color, fill, tone: 'pos'|'neg'|'warn', align, colspan, rowspan, size } | { runs: [{ t, … }] }
   * widths: relative column widths (default: from the content). align: ['left','right',…] (default: first left, rest right when numeric). total: true = last row is a total.
   * hlCol / hlRow: index to emphasise. group: row indexes that are group headings. unit: '백만 원'. title: text above. size: body pt (default 13-16 by room).
   * Rows stretch to fill the area; note: '문장' or { t, d } prints a conclusion below. A column with nothing in it is left out.
   */
  table(a, o) {
    if (![o.head, ...o.rows].some((r) => r.some((v) => v && (v.colspan || v.rowspan)))) { // rows and head of unequal length are padded to the longest
      const n = Math.max(o.head.length, ...o.rows.map((r) => r.length)), pad = (r) => [...r, ...Array(n - r.length).fill('')];
      o = { ...o, head: pad(o.head), rows: o.rows.map(pad), widths: n > o.head.length ? undefined : o.widths };
    }
    const keep = o.head.map((_, i) => !i || o.rows.some((r) => r.length !== o.head.length || !blank(r[i])));
    if (keep.includes(false)) { const k = (r) => r && r.filter((_, i) => keep[i]); o = { ...o, head: k(o.head), rows: o.rows.map(k), widths: k(o.widths), align: k(o.align), hlCol: o.hlCol == null ? undefined : keep.slice(0, o.hlCol).filter(Boolean).length }; }
    if (o.note) { const nh = 0.55 + (o.note.d ? textH(o.note.d, a.w - 0.5, 13) : 0) + textH(o.note.t || o.note, a.w - 0.5, 17, true) - 0.3, [rest, foot] = a.bottom(nh, 0.25); this.takeaway(foot, o.note); a = rest; }
    if (o.title || o.unit) a = this.heading(a, o.title || '', o.title && o.unit ? `단위: ${o.unit}` : null, !o.title && o.unit ? `(단위: ${o.unit})` : null);
    const isYear = o.head.map((h, i) => (!i || /연도|년도|^년$|year/i.test(String((h && h.t) ?? h))) && o.rows.every((r) => typeof r[i] !== 'number' || (Number.isInteger(r[i]) && r[i] >= 1900 && r[i] <= 2100)));
    const places = o.head.map((_, i) => Math.max(0, ...o.rows.map((r) => (typeof r[i] === 'number' ? decimals(r[i]) : 0)))); // one column, one number of decimals
    const cellOf = (v, i) => v && typeof v === 'object' ? (typeof v.t === 'number' ? { ...v, t: isYear[i] ? String(v.t) : num(v.t, o.digits ?? Math.max(places[i], decimals(v.t))) } : v) : { t: v == null ? '' : typeof v === 'number' ? (isYear[i] ? String(v) : num(v, o.digits ?? places[i])) : String(v) };
    const plain = (v, i) => { const c = cellOf(v, i); return c.runs ? c.runs.map((r) => r.t + (r.br ? '\n' : '')).join('') : String(c.t ?? ''); };
    const t = this.d.t, natural = (i) => Math.min(3.2, Math.max(0.7, ...[o.head, ...o.rows].map((r) => (r[i] && r[i].colspan ? 0 : Math.max(...plain(r[i], i).split('\n').map((x) => widthIn(x, 13, true))) + 0.3))));
    const W0 = o.widths || o.head.map((_, i) => natural(i)), tw = W0.reduce((x, y) => x + y, 0), colW = W0.map((k) => a.w * k / tw);
    const isNum = (i) => o.rows.every((r) => /^[△▲▼+\-–]?[\d,.]*\s?(%p?|배|건|명|점|일|년|개월|개|대|회|[십백천만억조]*\s?원)?$/.test(plain(r[i], i).trim()) || (o.group || []).includes(o.rows.indexOf(r)));
    const align = o.align || o.head.map((_, i) => i && isNum(i) ? 'right' : 'left');
    const roomy = (a.h - 0.4) / o.rows.length; let size = o.size || (roomy > 0.75 ? 16 : roomy > 0.55 ? 14.5 : 13); const mx = 0.1, all = [o.head, ...o.rows];
    const needAt = (pt) => all.map((r, ri) => Math.max(...r.map((v, i) => { const c = cellOf(v, i); let w = colW[i]; for (let k = 1; k < (c.colspan || 1); k++) w += colW[i + k]; return c.rowspan ? 0 : textH(plain(v, i), w - 2 * mx, c.size || (ri ? pt : Math.min(pt, 13)), true, 1); })) + 0.13);
    let need = needAt(size); const sum = (x) => x.reduce((p, q) => p + q, 0);
    const split = (pt) => o.rows.some((r) => r.some((v, i) => i && align[i] === 'right' && !(v && v.colspan) && widthIn(plain(v, i), pt, true) > colW[i] - 2 * mx)); // a number never breaks over two lines
    while ((sum(need) > a.h && size > 10) || (split(size) && size > 7)) { size -= 0.5; need = needAt(size); }
    const maxRow = o.maxRow || 1.15, slack = Math.max(0, a.h - sum(need)) / o.rows.length;
    const rowH = need.map((h, i) => i ? Math.max(h, Math.min(h + slack, maxRow)) : h);
    if (sum(need) > a.h + 0.05) console.warn(`표 '${o.title || o.head[0]}'가 영역보다 ${(sum(need) - a.h).toFixed(1)}인치 깁니다. 행을 나누거나 글을 줄이세요.`);
    const bd = (color, pt) => ({ type: 'solid', pt, color }), none = { type: 'none' };
    const ink = this.dark ? 'FFFFFF' : t.ink, line = this.dark ? t.onDeepLine : t.line;
    const data = all.map((r, ri) => { let ci = -1; return r.map((v) => {
      ci += 1; const i = ci, c = cellOf(v, i); ci += (c.colspan || 1) - 1;
      const head = !ri, total = o.total && ri === o.rows.length, group = (o.group || []).includes(ri - 1), hl = o.hlCol === i, hr = o.hlRow === ri - 1;
      const color = c.tone ? c.tone : c.color ? c.color : head ? (hl ? 'accentText' : 'sub') : hl || hr ? 'accentText' : 'ink';
      const bold = c.bold ?? (head || total || group || hl || hr);
      const pt = c.size || (head ? Math.min(size, 13) : size);
      const fillC = c.fill ? this.col(c.fill) : total || hl || hr || group ? this.c.tint : null;
      const opt = { fontFace: this.d.font, fontSize: pt, bold: !c.runs && bold, // pptxgenjs lets a bold cell overwrite a run's bold: false
        color: this.col(color), align: c.align || align[i], valign: head ? 'bottom' : c.valign || 'middle', margin: [0.03, mx, head ? 0.07 : 0.03, i && align[i] === 'left' && align[i - 1] === 'right' ? 0.4 : mx], border: [none, none, head ? bd(ink, 1.25) : total ? bd(ink, 1.25) : o.total && ri === o.rows.length - 1 ? bd(ink, 0.75) : bd(line, 0.75), none], ...(fillC ? { fill: { color: fillC } } : {}), ...(c.colspan ? { colspan: c.colspan } : {}), ...(c.rowspan ? { rowspan: c.rowspan } : {}) };
      const runs = c.runs ? c.runs.map((q) => ({ text: String(q.t), options: { fontFace: this.d.font, fontSize: q.size || pt, bold: q.bold ?? bold, color: this.col(q.color || color), ...(q.br ? { breakLine: true } : {}) } })) : String(c.t ?? '');
      return { text: runs, options: opt };
    }); });
    this.s.addTable(data, { x: a.x, y: a.y, w: a.w, colW, rowH, objectName: o.title || o.name || '표' });
    return new Area(a.x, a.y + sum(rowH), a.w, a.h - sum(rowH));
  }
  /** Options side by side. options: [{ name, sub }]; rows: [[criterion, cellForOption1, …]]; pick: index of the recommended option. */
  options(a, { options, rows, pick = -1, tag = '추천' }) {
    const kw = 1.9, w = (a.w - kw) / options.length, hh = 0.95, x0 = a.x + kw, px = x0 + pick * w;
    if (pick >= 0) { this.rect(new Area(px, a.y, w, a.h), 'tint', { name: '추천안 강조' }); this.rect(new Area(px, a.y, w, hh), 'accent'); }
    options.forEach((op, i) => {
      const on = i === pick, x = x0 + i * w;
      this.text(new Area(x + 0.2, a.y, w - 0.4, hh), [{ t: op.name, bold: true, size: 17, color: on ? 'onAccent' : 'ink', br: !!op.sub }, ...(op.sub ? [{ t: op.sub, size: 12, bold: false, color: on ? 'onAccent' : 'sub' }] : [])], { valign: 'middle' });
      if (on && tag) this.text(new Area(x + w - 1.2, a.y + 0.14, 1.0, 0.26), tag, { size: 12, bold: true, color: 'onAccent', align: 'right' });
    });
    const t = this.d.t, none = { type: 'none' }, h = (a.h - hh) / rows.length;
    this.s.addTable(rows.map((r, ri) => r.map((v, i) => { const c = v && typeof v === 'object' ? { ...v, t: show(v.t) } : { t: blank(v) ? '' : show(v) }, on = pick >= 0 && i === pick + 1; return {
      text: c.sub ? [{ text: String(c.t), options: { fontFace: this.d.font, breakLine: true, fontSize: 15, bold: i ? on || c.bold : true, color: this.col(c.tone || (i && on ? 'accentText' : 'ink')) } }, { text: c.sub, options: { fontFace: this.d.font, fontSize: 12, bold: false, color: this.c.sub } }] : String(c.t),
      options: { fontFace: this.d.font, fontSize: i ? 15 : 13, bold: !c.sub && (i ? on || !!c.bold : true), color: this.col(c.tone || (i ? (on ? 'accentText' : 'ink') : 'sub')), valign: 'middle', align: 'left', margin: [0.03, 0.15, 0.03, i ? 0.2 : 0], border: [ri ? none : { type: 'solid', pt: 1.25, color: t.ink }, none, { type: 'solid', pt: 0.75, color: t.line }, none] } }; })),
      { x: a.x, y: a.y + hh, w: a.w, colW: [kw, ...options.map(() => w)], rowH: rows.map(() => h), objectName: '대안 비교표' });
  }
  /** Risks: rows [{ risk, detail?, level: '상'|'중'|'하', impact?, plan, owner? }]. A column nobody filled in is left out. */
  risks(a, rows, { heads = ['위험', '수준', '영향', '대응', '담당·시점'] } = {}) {
    const tone = { 상: 'neg', 중: 'warn', 하: 'pos' };
    return this.table(a, { head: heads, widths: [3.3, 0.85, 2.6, 4.1, 1.5], align: ['left', 'left', 'left', 'left', 'left'], maxRow: 1.4, size: 14, name: '위험 관리표',
      rows: rows.map((r) => [{ runs: [{ t: r.risk, bold: true, br: !!r.detail, size: 16 }, ...(r.detail ? [{ t: r.detail, size: 13, color: 'sub', bold: false }] : [])] }, r.level ? { runs: [{ t: '● ', color: tone[r.level], size: 12 }, { t: r.level, bold: true, size: 15, color: tone[r.level] }] } : '', r.impact, r.plan, r.owner]) });
  }

  // ---- diagrams
  /** 2x2: x/y: { label, low, high }; quads: [좌상, 우상, 좌하, 우하] names; items: [{ label, x: 0-1, y: 0-1, focus }]; hot: quadrant index. */
  matrix(a, { x, y, quads, items, hot = 1 }) {
    const g = new Area(a.x + 0.45, a.y, a.w - 0.45, a.h - 0.42), cw = g.w / 2, ch = g.h / 2;
    quads.forEach((q, i) => {
      const b = new Area(g.x + (i % 2) * cw, g.y + (i >> 1) * ch, cw, ch);
      this.rect(new Area(b.x + 0.03, b.y + 0.03, cw - 0.06, ch - 0.06), i === hot ? 'accent' : 'tint');
      this.text(new Area(b.x + 0.22, b.y + 0.18, cw - 0.44, 0.3), q, { size: 13, bold: true, color: i === hot ? 'onAccent' : 'sub' });
    });
    items.forEach((it) => {
      const cx = g.x + it.x * g.w, cy = g.y + (1 - it.y) * g.h, on = it.x > 0.5 === (hot % 2 === 1) && it.y > 0.5 === (hot < 2), r = it.focus ? 0.2 : 0.15, w = widthIn(it.label, 13, true) + 0.15, left = cx + r + 0.08 + w > g.x + (it.x > 0.5 ? g.w : cw);
      this.rect(new Area(cx - r, cy - r, 2 * r, 2 * r), on ? 'onAccent' : it.focus ? 'accent' : 'ink', { shape: 'ellipse', name: it.label });
      this.text(new Area(left ? cx - r - 0.08 - w : cx + r + 0.08, cy - 0.16, w, 0.32), it.label, { size: 13, bold: true, color: on ? 'onAccent' : 'ink', align: left ? 'right' : 'left', valign: 'middle' });
    });
    const yb = a.y + a.h - 0.28;
    this.text(new Area(g.x, yb, g.w / 3, 0.28), x.low || '낮음', { size: 11, color: 'sub' });
    this.text(new Area(g.x + g.w / 3, yb, g.w / 3, 0.28), x.label + ' →', { size: 12, bold: true, align: 'center' });
    this.text(new Area(g.x + g.w * 2 / 3, yb, g.w / 3, 0.28), x.high || '높음', { size: 11, color: 'sub', align: 'right' });
    const vt = (yy, hh, tx, o) => this.s.addText(tx, { x: a.x, y: yy, w: 0.32, h: hh, vert: 'vert270', margin: 0, fontFace: this.d.font, fontSize: 11, color: this.c.sub, ...o });
    vt(g.y, g.h / 3, y.high || '높음', { align: 'right' }); vt(g.y + g.h / 3, g.h / 3, y.label + ' →', { align: 'center', bold: true, fontSize: 12, color: this.c.ink }); vt(g.y + g.h * 2 / 3, g.h / 3, y.low || '낮음', { align: 'left' });
  }
  /** Horizontal flow. steps: [{ t, d, meta, focus }]; meta is printed at the foot (산출물, 담당, 소요). */
  process(a, steps, { metaLabel } = {}) {
    const n = steps.length, gap = 0.08, w = (a.w - 0.2 - gap * (n - 1)) / n, bh = 0.78, foot = steps.some((s) => s.meta) ? 0.95 : 0, dw = w - 0.3, room = a.h - bh - 0.3 - foot - 0.95;
    let ds = 18; while (ds > 11 && Math.max(...steps.map((s) => textH(s.d || '', dw, ds, false, 1.12) + 0.09 * (String(s.d || '').split('\n').length - 1))) > room) ds -= 0.5; // text grows into the space it has
    if (ds <= 11) this.d.crowded(steps[0].t);
    const tp = Math.min(...steps.map((s) => fit(s.t, w - 0.75, 0.62, 17, 12, true)));
    steps.forEach((s, i) => {
      const x = a.x + i * (w + gap), on = s.focus;
      this.s.addText(s.t, { shape: i ? 'chevron' : 'homePlate', x, y: a.y, w: w + 0.2, h: bh, fill: { color: this.col(on ? 'accent' : i === n - 1 && !steps.some((q) => q.focus) ? 'accent' : 'tint') }, line: { type: 'none' }, fontFace: this.d.font, fontSize: tp, bold: true, color: this.col(on || (i === n - 1 && !steps.some((q) => q.focus)) ? 'onAccent' : 'ink'), align: 'center', valign: 'middle', margin: 0, objectName: `단계 ${i + 1}` });
      const c = new Area(x + 0.1, a.y + bh + 0.3, w - 0.3, a.h - bh - 0.3 - foot);
      this.text(new Area(c.x, c.y, c.w, 0.7), String(i + 1).padStart(2, '0'), { size: 34, bold: true, color: 'accentText' });
      this.text(new Area(c.x, c.y + 0.75, c.w, c.h - 0.75), s.d, { size: ds, lh: 1.12, after: 6 });
      if (foot) { const fy = a.y + a.h - foot; this.hline(c.x, fy, c.w); this.text(new Area(c.x, fy + 0.12, c.w, foot - 0.12), [...(metaLabel ? [{ t: metaLabel, size: 11, color: 'sub', br: true }] : []), { t: s.meta || '', size: 16, bold: true }]); }
    });
  }
  /** Milestones on a line. items: [{ when, t, d, meta, done, focus }]; meta is printed at the foot. */
  timeline(a, items) {
    const n = items.length, w = a.w / n, ly = a.y + 0.62;
    this.hline(a.x, ly, a.w, 'mute', 2);
    items.forEach((m, i) => {
      const x = a.x + i * w, r = m.focus ? 0.14 : 0.1;
      this.text(new Area(x, a.y, w - 0.25, 0.4), m.when, { size: 17, bold: true, color: m.focus ? 'accentText' : 'ink' });
      this.rect(new Area(x, ly - r, 2 * r, 2 * r), m.focus ? 'accent' : m.done ? 'ink' : 'paper', { shape: 'ellipse', line: m.focus ? 'accent' : 'ink', lw: 1.75 });
      const cw = w - 0.3, b = new Area(x, ly + 0.35, cw, a.y + a.h - ly - 0.35);
      if (m.focus) this.rect(new Area(x - 0.02, b.y, cw + 0.1, b.h), 'tint');
      const q = m.focus ? b.inset(0.16, 0.16) : new Area(x, b.y + 0.16, cw, b.h - 0.16), th = textH(m.t, q.w, 16, true);
      this.text(new Area(q.x, q.y, q.w, th), m.t, { size: 16, bold: true });
      this.text(new Area(q.x, q.y + th + 0.12, q.w, q.h - th - 0.12), m.d, { size: 14, color: 'sub', after: 6, lh: 1.12 });
      if (m.meta) this.text(new Area(q.x, a.y + a.h - 0.62, q.w, 0.46), m.meta, { size: 13, bold: true, valign: 'bottom' });
    });
  }
  /** Roadmap. periods: ['1월',…]; groups?: [{ t: '2027년', span }]; rows: [{ t, owner, bars: [{ from, to, label, focus }], marks: [{ at, t }] }] with from/to/at in period units (0 = start). now: position of today. */
  gantt(a, { periods, groups, rows, now }) {
    const kw = 3.0, hh = groups ? 0.72 : 0.42, g = new Area(a.x + kw, a.y + hh, a.w - kw, a.h - hh), u = g.w / periods.length, rh = g.h / rows.length;
    if (groups) { let k = 0; groups.forEach((q) => { this.text(new Area(g.x + k * u + 0.05, a.y, q.span * u - 0.1, 0.3), q.t, { size: 12, bold: true }); if (k) this.vline(g.x + k * u, a.y, a.h, 'mute'); k += q.span; }); }
    periods.forEach((q, i) => { this.text(new Area(g.x + i * u, a.y + hh - 0.36, u, 0.28), q, { size: 11, color: 'sub', align: 'center', valign: 'middle' }); if (i && !groups) this.vline(g.x + i * u, g.y, g.h, 'line', 0.5); });
    this.hline(a.x, g.y, a.w, 'ink', 1.25);
    if (now != null) { const x = g.x + now * u; this.vline(x, g.y, g.h, 'accentText', 1.25, 'dash'); this.text(new Area(x - 0.4, g.y + g.h + 0.02, 0.8, 0.2), '오늘', { size: 10, bold: true, color: 'accentText', align: 'center' }); }
    rows.forEach((r, i) => {
      const y = g.y + i * rh, bh = Math.min(0.46, rh * 0.62);
      this.text(new Area(a.x, y, kw - 0.2, rh), [{ t: r.t, size: 14, bold: true, br: !!r.owner }, ...(r.owner ? [{ t: r.owner, size: 11, color: 'sub', bold: false }] : [])], { valign: 'middle', lh: 1 });
      this.hline(a.x, y + rh, a.w);
      const N = periods.length, lanes = [], placed = (r.bars || []).slice().sort((p, q) => p.from - q.from).flatMap((b) => {
        const from = Math.min(N, Math.max(0, b.from)), to = Math.max(0, Math.min(N, b.to));
        if (from !== b.from || to !== b.to) console.warn(`일정 '${r.t}'의 '${b.label || ''}'(${b.from}~${b.to})가 기간(0~${N})을 벗어나 잘라 그렸습니다.`);
        if (to <= from) return [];
        const lw = widthIn(b.label || '', 12, true) + 0.1, inside = lw + 0.06 < (to - from) * u, right = g.x + to * u + 0.08 + lw < a.x + a.w, x0 = from - (inside || right ? 0 : (lw + 0.08) / u), x1 = to + (inside || !right ? 0 : (lw + 0.08) / u);
        let k = lanes.findIndex((end) => end <= x0 + 0.02); if (k < 0) k = lanes.length; lanes[k] = x1; return [{ ...b, from, to, lw, inside, right, k }];
      });
      const nL = Math.max(1, lanes.length), lh = rh * (nL > 1 ? 0.88 : 1) / nL, bh2 = Math.min(bh, lh * (nL > 1 ? 0.84 : 0.62)), bs = Math.min(12, Math.max(8, bh2 * 72 / 1.5));
      placed.forEach((b) => {
        const x = g.x + b.from * u, w = (b.to - b.from) * u, cy = y + (rh - lh * nL) / 2 + lh * (b.k + 0.5);
        this.s.addText(b.inside ? b.label || '' : '', { shape: 'rect', x, y: cy - bh2 / 2, w, h: bh2, fill: { color: this.col(b.focus ? 'accent' : 'mute') }, line: { type: 'none' }, color: b.focus ? this.col('onAccent') : 'tx1', align: 'center', objectName: `${r.t} 일정`, fontFace: this.d.font, fontSize: bs, bold: true, margin: 0, valign: 'middle' });
        if (!b.inside && b.label) this.text(new Area(b.right ? x + w + 0.08 : x - b.lw - 0.08, cy - 0.15, b.lw, 0.3), b.label, { size: bs, valign: 'middle', align: b.right ? 'left' : 'right' });
      });
      (r.marks || []).forEach((m) => {
        const x = g.x + Math.min(periods.length, Math.max(0, m.at)) * u, lw = widthIn(m.t, 12, true) + 0.1, rt = x + 0.16 + lw < a.x + a.w;
        this.rect(new Area(x - 0.11, y + rh / 2 - 0.11, 0.22, 0.22), 'ink', { shape: 'diamond', name: m.t });
        this.text(new Area(rt ? x + 0.17 : x - 0.17 - lw, y, lw, rh), m.t, { size: 12, bold: true, valign: 'middle', align: rt ? 'left' : 'right' });
      });
    });
  }
  /** Before / after by aspect. rows: [{ k, from, to }]; from/to: string or { t, d }. */
  beforeAfter(a, { before = '현재', after = '개선 후', rows }) {
    const kw = 1.7, gap = 0.12, w = (a.w - kw - gap) / 2, hh = 0.62, h = (a.h - hh - 0.1) / rows.length, xb = a.x + kw, xa = xb + w + gap;
    this.rect(new Area(xb, a.y, w, a.h), 'tint'); this.rect(new Area(xa, a.y, w, a.h), 'deep');
    const onD = 'FFFFFF', onS = this.d.t.onDeepSub;
    this.text(new Area(xb + 0.3, a.y + 0.05, w - 0.6, hh), before, { size: 15, bold: true, color: 'sub', valign: 'middle' });
    this.text(new Area(xa + 0.3, a.y + 0.05, w - 0.6, hh), after, { size: 15, bold: true, color: this.d.t.onDeepAccent, valign: 'middle' });
    rows.forEach((r, i) => {
      const y = a.y + hh + i * h, v = (q) => typeof q === 'object' ? q : { t: q }, f = v(r.from), t = v(r.to);
      this.hline(a.x, y, kw + w, 'mute'); this.hline(xa, y, w, this.d.t.onDeepLine);
      this.text(new Area(a.x, y, kw - 0.2, h), r.k, { size: 14, bold: true, valign: 'middle' });
      this.text(new Area(xb + 0.3, y, w - 0.6, h), [{ t: f.t, size: 18, br: !!f.d }, ...(f.d ? [{ t: f.d, size: 13, color: 'sub' }] : [])], { valign: 'middle', after: 2 });
      this.text(new Area(xa + 0.3, y, w - 0.6, h), [{ t: t.t, size: 20, bold: true, color: onD, br: !!t.d }, ...(t.d ? [{ t: t.d, size: 13, color: onS }] : [])], { valign: 'middle', after: 2 });
    });
  }
  /** Org chart: { t, d, children: [{ t, d, members: [..], focus }] }. */
  org(a, { t, d, children }) {
    const rw = 3.6, rh = 0.95, cx = a.x + a.w / 2, cols = a.cols(children.map(() => 1), 0.3), y2 = a.y + rh + 0.6, bh = 0.85;
    this.s.addText([{ text: t, options: { fontSize: 17, bold: true, breakLine: !!d } }, ...(d ? [{ text: d, options: { fontSize: 12, bold: false } }] : [])], { shape: 'rect', x: cx - rw / 2, y: a.y, w: rw, h: rh, fill: { color: this.c.deep }, line: { type: 'none' }, color: 'FFFFFF', fontFace: this.d.font, align: 'center', valign: 'middle', margin: 0.05 });
    this.vline(cx, a.y + rh, 0.3, 'sub', 1.25); this.hline(cols[0].x + cols[0].w / 2, a.y + rh + 0.3, cols[cols.length - 1].x - cols[0].x, 'sub', 1.25);
    children.forEach((k, i) => {
      const c = cols[i]; this.vline(c.x + c.w / 2, a.y + rh + 0.3, 0.3, 'sub', 1.25);
      this.s.addText([{ text: k.t, options: { fontSize: 15, bold: true, breakLine: !!k.d } }, ...(k.d ? [{ text: k.d, options: { fontSize: 12, bold: false } }] : [])], { shape: 'rect', x: c.x, y: y2, w: c.w, h: bh, fill: { color: this.col(k.focus ? 'accent' : 'tint') }, line: { type: 'none' }, color: this.col(k.focus ? 'onAccent' : 'ink'), fontFace: this.d.font, align: 'center', valign: 'middle', margin: 0.05 });
      const m = k.members || [], mh = Math.min(0.85, (a.y + a.h - y2 - bh - 0.1) / Math.max(1, m.length));
      m.forEach((q, j) => { const y = y2 + bh + 0.1 + j * mh; this.text(new Area(c.x + 0.05, y, c.w - 0.1, mh), q, { size: 13, valign: 'middle', align: 'center' }); this.hline(c.x, y + mh, c.w); });
    });
  }
  /** Architecture in layers: [{ k: '사용자', items: ['…', { t, d, focus }], focus }]. side: { t, items } spans all layers on the right. */
  layers(a, rows, { side } = {}) {
    const main = side ? new Area(a.x, a.y, a.w - 2.5, a.h) : a, kw = 1.7, gap = 0.14, h = (a.h - gap * (rows.length - 1)) / rows.length;
    rows.forEach((r, i) => {
      const b = new Area(main.x, a.y + i * (h + gap), main.w, h);
      this.rect(b, r.focus ? 'accent' : 'tint');
      this.text(new Area(b.x + 0.22, b.y, kw - 0.3, h), r.k, { size: 14, bold: true, color: r.focus ? 'onAccent' : 'ink', valign: 'middle' });
      new Area(b.x + kw, b.y + 0.14, b.w - kw - 0.14, h - 0.28).cols(r.items.map(() => 1), 0.12).forEach((c, j) => {
        const it = typeof r.items[j] === 'object' ? r.items[j] : { t: r.items[j] };
        this.s.addText([{ text: it.t, options: { fontSize: fit(it.t, c.w - 0.16, 0.6, 14, 11, true), bold: true, color: 'tx1', breakLine: !!it.d } }, ...(it.d ? [{ text: it.d, options: { fontSize: 11, bold: false, color: this.d.t.sub } }] : [])], { shape: 'rect', x: c.x, y: c.y, w: c.w, h: c.h, fill: { color: 'bg1' }, line: { type: 'none' }, fontFace: this.d.font, align: 'center', valign: 'middle', margin: 0.05 });
      });
    });
    if (side) {
      const b = new Area(a.x + a.w - 2.36, a.y, 2.36, a.h); this.rect(b, 'deep');
      this.text(new Area(b.x + 0.22, b.y + 0.2, b.w - 0.44, 0.35), side.t, { size: 15, bold: true, color: 'FFFFFF' });
      const h2 = (b.h - 0.75) / side.items.length;
      side.items.forEach((q, i) => { this.hline(b.x + 0.22, b.y + 0.72 + i * h2, b.w - 0.44, this.d.t.onDeepLine); this.text(new Area(b.x + 0.22, b.y + 0.72 + i * h2, b.w - 0.44, h2), q, { size: 13, color: 'FFFFFF', valign: 'middle' }); });
    }
  }
  /** Decisions asked for: items [{ t, d?, amount?, owner?, due? }]. Columns nobody filled in are left out. Works best on a dark slide. */
  decision(a, items) {
    const h = a.h / items.length, cols = [['amount', '금액·규모'], ['owner', '담당'], ['due', '시점']].filter(([k]) => items.some((i) => !blank(i[k]))), cw = 1.75;
    const hh = cols.length ? 0.36 : 0, rh = (a.h - hh) / items.length;
    cols.forEach(([, l], j) => this.text(new Area(a.x + a.w - (cols.length - j) * cw, a.y, cw - 0.15, 0.28), l, { size: 12, color: 'sub' }));
    items.forEach((it, i) => {
      const y = a.y + hh + i * rh, tw = a.w - 1.0 - cols.length * cw - 0.2;
      this.hline(a.x, y, a.w, i ? 'line' : 'ink', i ? 0.75 : 1.25);
      this.text(new Area(a.x, y, 0.8, rh), String(i + 1), { size: 36, bold: true, color: 'accentText', valign: 'middle' });
      this.text(new Area(a.x + 1.0, y, tw, rh), [{ t: it.t, size: 20, bold: true, br: !!it.d }, ...(it.d ? [{ t: it.d, size: 13, color: 'sub', bold: false }] : [])], { valign: 'middle', after: 3 });
      cols.forEach(([k], j) => { const q = blank(it[k]) ? '' : it[k]; if (!q) return; this.text(new Area(a.x + a.w - (cols.length - j) * cw, y, cw - 0.15, rh), q, { size: fit(q, cw - 0.15, 0.7, 17, 10, true), bold: true, valign: 'middle' }); });
    });
    this.hline(a.x, a.y + a.h, a.w);
  }
  /** Picture cropped to fill the area. No picture yet: draws the theme's geometric art so the layout is complete. */
  image(a, file, alt = '') {
    if (file && !require('fs').existsSync(file)) { console.warn(`그림 파일이 없습니다: ${file}`); file = null; }
    if (!file) return this.art(a);
    const { width, height } = require(require.resolve('image-size', { paths: [path.dirname(lib)] }))(file), r = width / height, ar = a.w / a.h;
    const w = r > ar ? a.h * r : a.w, h = r > ar ? a.h : a.w / r;
    this.s.addImage({ path: file, x: a.x, y: a.y, w, h, sizing: { type: 'crop', x: (w - a.w) / 2, y: (h - a.h) / 2, w: a.w, h: a.h }, altText: alt });
  }
  /** Geometric composition from native shapes, in theme colours. kind: 'tiles' | 'arcs' | 'steps'. */
  art(a, { kind = this.d.t.art || 'tiles', cols = Math.max(2, Math.round(a.w / 1.25)), seed = 3, on = 'deep' } = {}) {
    if (kind !== 'tiles') {
      const T = this.d.t, hue = T.artHue || 'accent1', spark = T.spark || 'accent2', tones = on === 'deep' ? [T.deep2, hue, T.deep2, 'tx2', spark] : ['tx2', 'FFFFFF', 'accent1', 'tx2', 'FFFFFF'];
      this.rect(a, on === 'deep' ? 'tx2' : 'accent2');
      const R = Math.min(a.w, a.h), K = 0.4477, ring = (r, x, y, q, fill) => { const m = (px, py) => (q ? { x: r - px, y: r - py } : { x: px, y: py }), p = [m(r, 0), m(0, r), m(r * K, 0), m(0, r * K), m(r, r)]; this.s.addShape('custGeom', { x, y, w: r, h: r, fill: { color: fill }, line: { type: 'none' }, objectName: '장식', points: [{ ...p[0], moveTo: true }, { ...p[1], curve: { type: 'cubic', x1: p[2].x, y1: p[2].y, x2: p[3].x, y2: p[3].y } }, p[4], { close: true }] }); };
      if (kind === 'arcs') { // quarter rings from the lower right corner, answered from the upper left
        const R2 = a.h - R; if (R2 > 0.8) [1, 0.66, 0.33].forEach((k, i) => ring(R2 * k, a.x, a.y, 1, [T.deep2, 'tx2', hue][on === 'deep' ? i : 2 - i]));
        [1, 0.8, 0.6, 0.4, 0.2].forEach((k, i) => ring(R * k, a.x + a.w - R * k, a.y + a.h - R * k, 0, tones[i]));
      }
      else { const n = 6, w = a.w / n; [0.18, 0.3, 0.27, 0.46, 0.62, 0.84].forEach((k, i) => this.rect(new Area(a.x + i * w, a.y + a.h * (1 - k), w + 0.005, a.h * k), [T.deep2, hue, T.deep2, hue, T.deep2, spark][i], { name: '장식' })); }
      return;
    }
    const u = a.w / cols, rows = Math.ceil(a.h / u - 0.02), uy = a.h / rows, t = this.d.t;
    const pal = on === 'accent' ? [t.deep, t.pop, 'FFFFFF', t.deep2] : on === 'pop' ? [t.deep, 'FFFFFF', t.accent, t.deep] : ['accent1', t.deep2, 'accent2', t.deep2, t.mute, 'accent1'];
    this.rect(a, on === 'deep' ? 'tx2' : on === 'accent' ? 'accent1' : 'accent2');
    let k = seed * 7919; const rnd = (n) => { k = (k * 1103515245 + 12345) % 2147483648; return Math.floor(k / 65536) % n; };
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const x = a.x + c * u, y = a.y + r * uy, fill = { color: pal[rnd(pal.length)] }, kind = rnd(6), base = { x, y, w: u, h: uy, fill, line: { type: 'none' }, objectName: '장식' };
      if (kind === 0) continue;
      if (kind === 1) { this.s.addShape('ellipse', { ...base, x: x + u * 0.2, y: y + uy * 0.2, w: u * 0.6, h: uy * 0.6 }); continue; }
      if (kind === 2) { this.s.addShape('rtTriangle', { ...base, flipH: !!rnd(2), flipV: !!rnd(2) }); continue; }
      const K = 0.5523, q = rnd(4), m = (px, py) => ({ x: q & 1 ? u - px : px, y: q & 2 ? uy - py : py }); // quarter disc in one of four corners
      const p1 = m(0, 0), p2 = m(u, 0), e = m(0, uy), c1 = m(u, uy * K), c2 = m(u * K, uy);
      this.s.addShape('custGeom', { ...base, points: [{ ...p1, moveTo: true }, p2, { x: e.x, y: e.y, curve: { type: 'cubic', x1: c1.x, y1: c1.y, x2: c2.x, y2: c2.y } }, { close: true }] });
    }
  }
}

// A chart and the numbers drawn on it become one group, so they move together.
const STAND_IN = /<p:sp>(?:(?!<\/p:sp>)[\s\S])*?name="미리: [^"]*"[\s\S]*?<\/p:sp>/g; // preview-only copies of native labels
const GROUP = /<p:graphicFrame>(?:(?!<\/p:graphicFrame>)[\s\S])*?name="차트: ([^"]*)"[\s\S]*?<\/p:graphicFrame>((?:<p:(sp|cxnSp)>(?:(?!<\/p:\3>)[\s\S])*?name="(?:주석|미리): [^"]*"[\s\S]*?<\/p:\3>)+)/g;
const group = (all, name) => { const [, x, y] = all.match(/<a:off x="(-?\d+)" y="(-?\d+)"\/>/), [, w, h] = all.match(/<a:ext cx="(\d+)" cy="(\d+)"\/>/), id = 1000 + Number(all.match(/ id="(\d+)"/)[1]); return `<p:grpSp><p:nvGrpSpPr><p:cNvPr id="${id}" name="차트 묶음: ${name}"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="${x}" y="${y}"/><a:ext cx="${w}" cy="${h}"/><a:chOff x="${x}" y="${y}"/><a:chExt cx="${w}" cy="${h}"/></a:xfrm></p:grpSpPr>${all}</p:grpSp>`; };

// ---------------------------------------------------------------- deck
function createDeck({ theme = 'board', colors, title = '', org = '', date = '', font = 'Malgun Gothic', lang = 'ko-KR', footer } = {}) {
  if (!THEMES[theme]) throw new Error(`theme: ${Object.keys(THEMES).join(', ')}`);
  const brand = {}; for (const [k, v] of Object.entries(colors || {})) { if (hex(v)) brand[k] = hex(v); else console.warn(`색 '${k}: ${v}'을 읽을 수 없어 테마 색을 씁니다. 예: 'E4002B'`); }
  if (brand.accent) { const light = contrast(brand.accent, 'FFFFFF') < 4.5, ink = THEMES[theme].ink; brand.accentText ??= light ? ink : brand.accent; brand.onAccent ??= light ? ink : undefined; } // a light brand colour carries dark text
  const t = { ...THEMES[theme], ...brand }, pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE'; pres.title = title; pres.company = esc(org); pres.author = org; pres.theme = { headFontFace: font, bodyFontFace: font };
  const made = new Set(); let foot = String(footer ?? title).replace(/\n/g, ' ');
  if (widthIn(foot, 10) > 2.85) { while (widthIn(foot + '…', 10) > 2.85) foot = foot.slice(0, -1); foot += '…'; }
  const told = new Set(), crowded = (what) => told.has(what) || (told.add(what), console.warn(`'${String(what).slice(0, 24)}' 쪽의 내용이 자리보다 많습니다. 두 쪽으로 나누세요.`));
  const d = { crowded, t, font, pres, theme, _charts: {}, _sheets: {} };
  const ph = (name, type, a, o, prompt) => ({ placeholder: { options: { name, type, x: a.x, y: a.y, w: a.w, h: a.h, margin: 0, fontFace: font, align: 'left', valign: 'top', ...o }, text: prompt } });
  const master = (name, bg, objects, number) => { if (!made.has(name)) { made.add(name); pres.defineSlideMaster({ title: name, background: { color: bg }, objects, ...(number ? { slideNumber: { x: W - MX - 0.6, y: 6.99, w: 0.6, h: 0.25, margin: 0, fontFace: font, fontSize: 10, align: 'right', color: number } } : {}) }); } return pres.addSlide({ masterName: name }); };
  const notes = (s, n) => { if (n) s.addNotes([].concat(n).join('\n')); };
  const setTitle = (s, text, size, name = 'title') => s.addText([{ text, options: { fontSize: size } }], { placeholder: name, objectName: name === 'title' ? '제목' : '부제' });
  d.fmtNum = (v, f) => { const dg = (String(f).match(/\.(0+)/) || ['', ''])[1].length, suf = (String(f).match(/"([^"]*)"\s*$/) || ['', ''])[1]; return num(v, dg) + suf; };

  /**
   * style: 'type' (white, art or photo strip) | 'plain' (white, type only) | 'band' (colour block above, facts below) | 'split' (dark, photo or art) |
   * 'figures' (dark, key numbers) | 'poster' (full colour). art: 'tiles' | 'arcs' | 'steps'. Defaults come from the theme.
   */
  d.cover = ({ style = t.cover, title: tt = title, subtitle = '', meta = [org, date].filter(Boolean).join('  |  '), tag = '', image, art = t.art, figures = [], notes: n, seed } = {}) => {
    const split = style === 'split', poster = style === 'poster', fig = style === 'figures', band = style === 'band', plain = style === 'plain', dark = split || fig, tw = split ? 6.5 : poster ? 7.4 : fig || band || plain ? 11.2 : 8.2;
    const pt = fit(tt, tw, fig ? 1.7 : band ? 2.1 : 2.9, poster || plain ? 60 : fig ? 44 : 50, 16, true, 1, 34), th = textH(tt, tw, pt, true, 1), y0 = fig ? 1.25 : band ? 1.3 : plain ? 1.75 : 1.5, onBand = band;
    const bg = poster ? 'accent2' : dark ? 'tx2' : 'bg1', inkC = dark || onBand ? 'bg1' : 'tx1', subC = dark || onBand ? t.onDeepSub : poster ? 'tx1' : t.sub;
    const s = master(`표지 (${style})`, bg, [...(band ? [{ rect: { x: 0, y: 0, w: W, h: 4.75, fill: { color: 'tx2' } } }] : []), ph('title', 'title', new Area(MX, y0, tw, th + 0.1), { fontSize: pt, bold: true, color: inkC }, '문서 제목'), ph('sub', 'body', new Area(MX, y0 + th + 0.3, tw, fig ? 0.7 : 0.9), { fontSize: 20, color: subC }, '부제')]);
    const p = new Page(d, s, new Area(MX, 1.85, CW, 4.85), dark);
    if (split) image ? p.image(new Area(W - 5.6, 0, 5.6, H), image, '표지 이미지') : p.art(new Area(W - 5.6, 0, 5.6, H), { kind: art, cols: 4, seed: seed || 3 }); else if (poster) image ? p.image(new Area(W - 4.8, 0, 4.8, H), image, '표지 이미지') : p.art(new Area(W - 4.5, 0, 4.5, H), { kind: art, cols: 3, seed: seed || 5, on: 'pop' });
    else if (style === 'type') image ? p.image(new Area(W - 3.75, 0, 3.75, H), image, '표지 이미지') : p.art(new Area(W - 3.75, 0, 3.75, H), { kind: art, cols: 3, seed: seed || 11 });
    setTitle(s, tt, pt); if (subtitle) setTitle(s, subtitle, fit(subtitle, tw, fig ? 0.7 : 0.9, 20, 10), 'sub');
    if (tag) p.text(new Area(MX, 0.62, tw, 0.35), tag, { size: fit(tag, tw, 0.35, 14, 8, true), bold: true, color: dark || onBand ? t.onDeepAccent : poster ? 'tx1' : 'accentText' });
    if (plain) { p.hline(MX, 1.2, CW, 'ink', 2); p.rect(new Area(W - MX - 0.3, 0.6, 0.3, 0.3), t.spark ? 'accent' : 'pop', { name: '장식' }); }
    if (band && figures.length) figures.slice(0, 4).forEach((f, i, all) => { const w = CW / all.length; p.text(new Area(MX + i * w, 5.05, w - 0.3, 1.35), [{ t: f.label, size: 13, color: 'sub', br: true }, { t: show(f.value), size: fit(show(f.value), w - 0.3, 0.55, 32, 12, true), bold: true, color: i ? 'ink' : 'accentText', br: !!f.note }, ...(f.note ? [{ t: f.note, size: 13, color: 'sub' }] : [])], { after: 3 }); });
    if (style === 'figures') figures.slice(0, 4).forEach((f, i, all) => { const w = CW / all.length, x = MX + i * w; p.hline(x, 4.15, w - 0.3, t.onDeepLine); p.text(new Area(x, 4.35, w - 0.3, 1.6), [{ t: f.label, size: 13, color: t.onDeepSub, br: true }, { t: show(f.value), size: fit(show(f.value), w - 0.3, 0.6, 38, 12, true), bold: true, color: i ? 'FFFFFF' : t.onDeepAccent, br: !!f.note }, ...(f.note ? [{ t: f.note, size: 13, color: t.onDeepSub }] : [])], { after: 4 }); });
    if (plain) p.hline(MX, 6.45, CW); p.text(new Area(MX, 6.6, tw, 0.35), meta, { size: fit(meta, tw, 0.35, 14, 8), color: band ? t.sub : subC }); notes(s, n); return p;
  };
  /** Section divider with the whole agenda; current: index. */
  d.section = ({ title: tt, desc = '', items = [], current = 0, notes: n }) => {
    const s = master('간지', 'tx2', [ph('title', 'title', new Area(MX, 2.4, 5.6, 1.7), { fontSize: 38, bold: true, color: 'bg1', valign: 'top' }, '장 제목')], t.onDeepSub);
    const p = new Page(d, s, new Area(MX, 1.85, CW, 4.85), true);
    setTitle(s, tt, fit(tt, 5.6, 1.7, 38, 26, true, 1)); p.text(new Area(MX, 1.35, 3, 0.9), String(current + 1).padStart(2, '0'), { size: 48, bold: true, color: 'accent' });
    if (desc) p.text(new Area(MX, 2.65 + textH(tt, 5.6, fit(tt, 5.6, 1.7, 38, 26, true, 1), true, 1), 5.4, 1.8), desc, { size: 16, color: 'sub', lh: 1.15 });
    const h = Math.min(1.45, 4.9 / Math.max(1, items.length)), y0 = 1.5;
    items.forEach((q, i) => { const on = i === current, y = y0 + i * h; p.hline(7.4, y, W - MX - 7.4, on ? 'accent' : 'line', on ? 1.5 : 0.75); p.text(new Area(7.4, y, 0.8, h), String(i + 1), { size: Math.min(16, h * 38), bold: on, color: on ? 'accent' : 'sub', valign: 'middle' }); p.text(new Area(8.2, y, W - MX - 8.2, h), q, { size: fit(q, W - MX - 8.2, h * 0.9, Math.min(18, h * 42), 9, on), bold: on, color: on ? 'ink' : 'sub', valign: 'middle' }); });
    notes(s, n); return p;
  };
  /**
   * Content slide. title: one assertion, up to two lines. lead: optional one-sentence support. section: small running label. source: 출처·기준 기간.
   * dark: true for a focus slide. picture: { file, alt, side: 'right'|'left', w } = half-bleed picture; body shrinks to the rest.
   * No photo? { value: '80%', label: '…' } fills the panel with one number instead.
   */
  d.slide = ({ title: tt, lead = '', section = '', source = '', notes: n, dark = false, picture } = {}) => {
    const pw = picture ? picture.w || 4.9 : 0, leftPic = picture && picture.side === 'left', x = leftPic ? pw + 0.55 : MX, w = picture ? W - pw - 0.55 - MX : CW, name = `본문${dark ? ' 강조' : ''}${picture ? ` (그림 ${leftPic ? '왼쪽' : '오른쪽'} ${pw})` : ''}`;
    let pt = 26; if (lineCount(tt, w, 26, true) === 2 && lineCount(tt, w, 24, true) === 1) pt = 24; else pt = fit(tt, w, picture ? 1.75 : 1.08, 26, 20, true, 1);
    const n1 = lineCount(tt, w, pt, true), base = 0.72 + n1 * pt * LH / 72, titleH = picture ? 1.75 : 1.08;
    const s = master(name, dark ? 'tx2' : 'bg1', [ph('title', 'title', new Area(x, 0.72, w, titleH), { fontSize: 26, bold: true, color: dark ? 'bg1' : 'tx1' }, '결론을 한 문장으로')], picture && !leftPic ? null : dark ? t.onDeepSub : t.sub);
    const top = Math.max(1.75, base + (lead ? 0.1 + textH(lead, w, 15) : 0) + 0.32), p = new Page(d, s, new Area(x, top, w, 6.72 - top), dark);
    if (picture) {
      const b = new Area(leftPic ? 0 : W - pw, 0, pw, H), q = b.inset(0.55, 0.6);
      if (picture.value) { const vs = fit(picture.value, q.w * 0.94, 2.5, 110, 20, true); p.rect(b, 'accent', { name: '강조 패널' }); p.text(new Area(q.x, q.y, q.w, 3.6), picture.value, { nowrap: true, size: vs, bold: true, color: 'onAccent', valign: 'bottom', lh: 0.95 }); p.text(new Area(q.x, q.y + 3.85, q.w, 2.2), picture.label || '', { size: 20, bold: true, color: 'onAccent' }); }
      else p.image(b, picture.file, picture.alt || '');
    }
    setTitle(s, tt, pt);
    if (section) p.text(new Area(x, 0.36, w, 0.26), section, { size: 12, bold: true, color: 'accentText' });
    if (lead) p.text(new Area(x, base + 0.08, w, textH(lead, w, 15)), lead, { size: 15, color: 'sub' });
    const fw = picture ? w : 8.6;
    if (source) p.text(new Area(x, 6.92, fw, 0.31), source, { size: fit(source, fw, 0.4, 10, 8), color: 'sub', valign: 'middle', name: '출처' });
    if (!picture && foot) p.text(new Area(W - MX - 3.5, 6.95, 2.85, 0.25), foot, { size: 10, color: 'sub', align: 'right', valign: 'middle', name: '바닥글' });
    notes(s, n); return p;
  };

  /**
   * Writes the file: theme colours and fonts, Korean word wrap, chart drawings and formulas.
   * preview: path of a second copy for looking and PDF only. It uses a font this machine has and draws the data labels DeckCraft cannot place.
   */
  d.save = async (file, { preview, previewFont = 'Noto Sans CJK KR' } = {}) => {
    const raw = await pres.write({ outputType: 'nodebuffer' });
    const c = { dk1: t.ink, lt1: 'FFFFFF', dk2: t.deep, lt2: t.tint, accent1: t.accent, accent2: t.pop, accent3: t.mute, accent4: t.pos, accent5: t.neg, accent6: t.warn, hlink: t.accentText || t.accent, folHlink: t.sub };
    const build = async (out, look) => {
      const zip = await JSZip.loadAsync(raw), swap = (x) => (look ? x.split(`typeface="${font}"`).join(`typeface="${previewFont}"`) : x);
      const edit = async (re, fn) => { for (const f of Object.keys(zip.files).filter((k) => re.test(k))) zip.file(f, swap(fn(await zip.file(f).async('string'), f))); };
      await edit(/^ppt\/theme\/theme\d+\.xml$/, (x) => x.replace(/<a:clrScheme[\s\S]*?<\/a:clrScheme>/, `<a:clrScheme name="${theme}">${Object.entries(c).map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join('')}</a:clrScheme>`).replace(/<a:ea typeface=""\/>/g, `<a:ea typeface="${font}"/>`));
      await edit(/^ppt\/(slides|slideLayouts|slideMasters|notesSlides)\/[^/]+\.xml$/, (x) => { let id = 0; return (look ? x : x.replace(STAND_IN, ''))
        .replace(/ lang="en-US"(?: altLang="en-US")?/g, ` lang="${lang}" altLang="en-US"`) // ko-KR runs wrap between words in PowerPoint
        .replace(/(<\/a:r>|<a:br\/>)<a:pPr\b(?:[^>]*\/>|[\s\S]*?<\/a:pPr>)/g, '$1') // pptxgenjs repeats pPr before every run
        .replace(/<p:cNvPr id="\d+"/g, () => `<p:cNvPr id="${++id}"`) // and reuses shape ids
        .replace(/<p:ph\s+idx="\d+"\s+type="title"/g, '<p:ph type="title"') // a slide title is placeholder 0
        .replace(/<a:tblPr\/>/g, '<a:tblPr firstRow="1"/>')
        .replace(GROUP, group); });
      await edit(/^ppt\/charts\/chart\d+\.xml$/, (x, f) => { const k = d._charts[path.basename(f)]; return k ? (look ? k.preview : k.xml) : x; });
      for (const [id, xml] of Object.entries(d._sheets)) { // our sheet replaces the generated one, and its malformed table part goes
        const f = `ppt/embeddings/Microsoft_Excel_Worksheet${id}.xlsx`, x = await JSZip.loadAsync(await zip.file(f).async('nodebuffer'));
        x.file('xl/worksheets/sheet1.xml', xml); x.remove('xl/tables'); x.remove('xl/worksheets/_rels');
        x.file('[Content_Types].xml', (await x.file('[Content_Types].xml').async('string')).replace(/\s*<Override PartName="\/xl\/tables[^>]*\/>/, ''));
        zip.file(f, await x.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
      }
      require('fs').writeFileSync(out, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
      console.log(`${out}: ${pres.slides.length} slides${look ? ' (preview)' : ''}`);
    };
    await build(file, false); if (preview) await build(preview, true);
  };
  return d;
}

module.exports = { createDeck, THEMES, Area, num, pct, fit, textH, widthIn };
