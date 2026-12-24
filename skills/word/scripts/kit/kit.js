// Word document kit for docx-js: themes, real Word styles and ready-made components.
//   const k = require('<skill>/scripts/kit/kit.js')({ theme: 'pine', title: '문서 제목', org: '작성 조직' });
//   k.save('out.docx', [k.cover.editorial({...}), k.toc(), k.h1('...'), k.p('...'), k.table({...})]);
// Needs `docx` (npm install -g docx). Every text argument takes **bold**, [^1] (footnote id) and \n (line break).
// Anything docx-js makes (Paragraph, Table) can be mixed into the body; k.docx is the library.
const fs = require('fs');
const d = require('docx');
const { ChartRun } = require('docx/charts');
const { ShapeRun } = require('docx/shapes');
const { estimatePageNumbersWith } = require('docx/layout');
const zip = require('module').createRequire(require.resolve('docx'))('fflate'); // docx's own zip library

// ---------------------------------------------------------------- themes
// ink: text and strong rules; accent: the one emphasis colour; mid/mute: secondary and background chart series;
// pale: tinted fill; rule: hairlines; sub: captions and labels; bad: the only warning colour.
// h1: 'rule' | 'plain' | 'under' | 'compact'   head (tables): 'rule' | 'fill' | 'tint' | 'grid'
const themes = {
  // 경영진·이사회 보고서, 분석 보고서
  pine: { ink: '17231D', accent: '14553F', mid: '6E9C87', mute: 'C5CEC9', pale: 'EEF4F0', rule: 'CBD5CF', sub: '56625B', bad: 'B0431B', h1: 'rule', head: 'rule', body: 10.5, lead: 18.5 },
  // 제안서, 사업계획서, 소개 자료
  ember: { ink: '2A201B', accent: 'B63A12', mid: 'DDA089', mute: 'D5CBC4', pale: 'FAF3EE', rule: 'DFD3CB', sub: '6A5C54', bad: '8E1B3A', h1: 'plain', head: 'fill', body: 10.5, lead: 18.5 },
  // 재무·감사·인사 보고서
  wine: { ink: '211A1D', accent: '6E1F3A', mid: 'BC8C9B', mute: 'D1C8CB', pale: 'F8F2F4', rule: 'DCD2D5', sub: '64585C', bad: 'B04A00', h1: 'under', head: 'tint', body: 10.5, lead: 18.5 },
  // 교육·조직문화·사회공헌·지역 사업
  ochre: { ink: '231F17', accent: '855400', mid: 'CDAE77', mute: 'D3CCBE', pale: 'FAF6EC', rule: 'DDD5C5', sub: '645C4D', bad: 'A3301F', h1: 'plain', head: 'tint', body: 10.5, lead: 18.5 },
  // 공공기관 보고서, 공문, 기안
  navy: { ink: '14181F', accent: '1F3B63', mid: '7F95B5', mute: 'C6CDD7', pale: 'EFF2F6', rule: 'BCC4CF', sub: '535C69', bad: 'A8322A', h1: 'under', head: 'grid', body: 11, lead: 19.5 },
  // 회의록, 메모, 실무 문서
  cobalt: { ink: '1A1D21', accent: '1F54C4', mid: '8FA9E0', mute: 'CBD0D8', pale: 'F1F4FB', rule: 'D3D7DE', sub: '5A6069', bad: 'B93815', h1: 'compact', head: 'tint', body: 10, lead: 17.5 },
  // 계약서, 규정
  mono: { ink: '161616', accent: '161616', mid: '8A8A8A', mute: 'CCCCCC', pale: 'F3F3F3', rule: 'BDBDBD', sub: '565656', bad: '9B1C1C', h1: 'under', head: 'grid', body: 10.5, lead: 18.5 },
};

const FONT = 'Malgun Gothic';
const PAGE = { w: 11906, h: 16838 };                                  // A4 in DXA (1 pt = 20, 1 mm = 56.7)
const BASE_MARGIN = { top: 1560, bottom: 1360, left: 1361, right: 1361, header: 720, footer: 640 };
const { AlignmentType: AL, BorderStyle: BS, WidthType: WT, LevelFormat: LF, VerticalAlignTable: VA } = d;
const NONE = { style: BS.NONE, size: 0, color: 'auto' };
const NOBORDER = { top: NONE, bottom: NONE, left: NONE, right: NONE, insideHorizontal: NONE, insideVertical: NONE };
const line = (color, size = 4) => ({ style: BS.SINGLE, size, color });  // size in 1/8 pt
const mm = (v) => Math.round(v * 56.693);

module.exports = function kit(opt = {}) {
  const T = typeof opt.theme === 'object' ? { ...themes.pine, ...opt.theme } : themes[opt.theme || 'pine'];
  const MARGIN = { ...BASE_MARGIN, ...(T.h1 === 'compact' ? { top: 1300, bottom: 1150 } : {}), ...opt.margin };
  const org = opt.org || '';
  const sz = T.body * 2;                                              // half-points
  // Word gives Malgun Gothic lines 1.73 times the text size unless told otherwise; other renderers give less. Exact leading keeps pages the same everywhere.
  const lh = (pt) => ({ line: Math.round(pt * 20), lineRule: 'exact' });
  const lhMin = (pt) => ({ line: Math.round(pt * 20), lineRule: 'atLeast' }); // text a user may put a picture into; pt is at least 1.75 times the size
  let W = PAGE.w - MARGIN.left - MARGIN.right;                        // current text width; layout helpers narrow it
  const within = (w, fn) => { const keep = W; W = w; try { return typeof fn === 'function' ? fn() : fn; } finally { W = keep; } };
  let instance = 0;

  // ---------------------------------------------------------------- styles
  const pstyle = (id, name, run, paragraph, extra = {}) => ({ id, name, basedOn: 'Normal', next: 'BodyText', quickFormat: true, run, paragraph, ...extra });
  const H1 = {
    rule: { run: { size: 34, bold: true, color: T.ink }, paragraph: { border: { top: { ...line(T.ink, 12), space: 10 } }, spacing: { before: 480, after: 200, ...lh(24) } } },
    plain: { run: { size: 40, bold: true, color: T.accent }, paragraph: { spacing: { before: 480, after: 200, ...lh(28) } } },
    under: { run: { size: 30, bold: true, color: T.accent }, paragraph: { border: { bottom: { ...line(T.accent, 8), space: 5 } }, spacing: { before: 420, after: 200, ...lh(21) } } },
    compact: { run: { size: 25, bold: true, color: T.ink }, paragraph: { spacing: { before: 240, after: 90, ...lh(18) } } },
  }[T.h1];
  const styles = {
    default: { document: {
      run: { font: FONT, size: sz, color: T.ink, language: { value: 'en-US', eastAsia: 'ko-KR' } },
      paragraph: { spacing: { after: 0, ...lhMin(T.lead) }, autoSpaceEastAsianText: false, autoSpaceLatinAndEastAsianText: false },
    } },
    paragraphStyles: [
      pstyle('BodyText', 'Body Text', {}, { spacing: { after: 140, ...lhMin(T.lead) }, widowControl: true }),
      pstyle('Lead', 'Lead', { size: sz + 4, color: T.ink }, { keepNext: true, keepLines: true, spacing: { after: 220, ...lh(T.lead + 3) } }),
      pstyle('Title', 'Title', { size: 60, bold: true, color: T.ink }, { spacing: { ...lh(41) } }),
      pstyle('Subtitle', 'Subtitle', { size: 26, color: T.sub }, { spacing: { ...lh(20) } }),
      pstyle('Heading1', 'Heading 1', H1.run, { ...H1.paragraph, keepNext: true, keepLines: true, outlineLevel: 0 }),
      pstyle('Heading2', 'Heading 2', { size: T.h1 === 'compact' ? 22 : 26, bold: true, color: T.ink }, { keepNext: true, keepLines: true, outlineLevel: 1, spacing: { before: 300, after: 100, ...lh(19) } }),
      pstyle('Heading3', 'Heading 3', { size: 22, bold: true, color: T.accent }, { keepNext: true, keepLines: true, outlineLevel: 2, spacing: { before: 200, after: 60, ...lh(17) } }),
      pstyle('ContentsTitle', 'Contents Title', { size: 34, bold: true, color: T.ink }, { spacing: { after: 240, ...lh(24) } }),
      pstyle('Caption', 'Caption', { size: 20, bold: true, color: T.ink }, { keepNext: true, keepLines: true, spacing: { before: 220, after: 90, ...lh(15) } }),
      pstyle('Figure', 'Figure', {}, { keepNext: true, spacing: { line: 240, lineRule: 'auto' } }),
      pstyle('Source', 'Source', { size: 17, color: T.sub }, { spacing: { before: 80, after: 260, ...lh(13) } }),
      pstyle('TableText', 'Table Text', { size: 19 }, { spacing: { ...lh(14) } }),
      pstyle('TableHead', 'Table Head', { size: 18, bold: true, color: T.ink }, { keepNext: true, spacing: { ...lh(14) } }),
      pstyle('Callout', 'Callout', { size: sz }, { spacing: { after: 50, ...lh(T.lead) } }),
      pstyle('CalloutLabel', 'Callout Label', { size: 19, bold: true, color: T.accent }, { spacing: { ...lh(T.lead) } }),
      pstyle('KpiValue', 'KPI Value', { size: 48, bold: true, color: T.accent }, { keepNext: true, spacing: { before: 20, after: 20, ...lh(33) } }),
      pstyle('Small', 'Small', { size: 17, color: T.sub }, { spacing: { ...lh(13) } }),
      pstyle('ListParagraph', 'List Paragraph', {}, { spacing: { after: 70, ...lhMin(T.lead) } }),
      pstyle('Chapter', 'Chapter', { size: 26, bold: true }, { alignment: AL.CENTER, keepNext: true, outlineLevel: 0, spacing: { before: 420, after: 160, ...lh(19) } }),
      pstyle('Article', 'Article', { bold: true }, { keepNext: true, outlineLevel: 1, spacing: { before: 220, after: 50, ...lh(T.lead) } }),
      pstyle('Header', 'header', { size: 16, color: T.sub }, { spacing: { ...lh(12) } }),
      pstyle('Footer', 'footer', { size: 16, color: T.sub }, { spacing: { ...lh(12) } }),
      pstyle('FootnoteText', 'footnote text', { size: 17, color: T.sub }, { spacing: { ...lh(13) } }),
      pstyle('TOC1', 'toc 1', { bold: true }, { tabStops: [{ type: 'right', position: W, leader: 'dot' }], indent: { right: 500 }, spacing: { before: 130, after: 30, ...lh(T.lead) } }),
      pstyle('TOC2', 'toc 2', { size: 19, color: T.sub }, { tabStops: [{ type: 'right', position: W, leader: 'dot' }], indent: { left: 440, right: 500 }, spacing: { after: 20, ...lh(16) } }),
    ],
    characterStyles: [{ id: 'Strong', name: 'Strong', basedOn: 'DefaultParagraphFont', run: { bold: true } }],
    tableStyles: [{ id: 'KitTable', name: 'Kit Table', basedOn: 'TableNormal', table: { borders: { top: line(T.ink, 10), bottom: line(T.ink, 6), insideHorizontal: line(T.rule) }, margins: { top: 70, bottom: 80, left: 100, right: 100 } } }],
  };
  const level = (l, format, text, left, hanging, run, extra) => ({ level: l, format, text, alignment: AL.LEFT, style: { run, paragraph: { indent: { left, hanging } } }, ...extra });
  const steps = (defs, first, step, hang) => defs.map(([format, text, run], l) => level(l, format, text, first + l * step, hang, run));
  const numbering = { config: [
    { reference: 'headings', levels: [level(0, LF.DECIMAL, '%1', T.h1 === 'plain' ? 560 : 480, T.h1 === 'plain' ? 560 : 480), level(1, LF.DECIMAL, '%1.%2', 620, 620, { color: T.accent })] },
    { reference: 'appendix', levels: [level(0, LF.UPPER_LETTER, '부록 %1', 1060, 1060), level(1, LF.DECIMAL, '%1.%2', 620, 620, { color: T.accent })] },
    { reference: 'bullet', levels: steps([[LF.BULLET, '•', { color: T.accent }], [LF.BULLET, '–', { color: T.sub }], [LF.BULLET, '·', { color: T.sub }], [LF.BULLET, '·', { color: T.sub }]], 300, 280, 240) },
    { reference: 'number', levels: steps([[LF.DECIMAL, '%1.', { bold: true, color: T.accent }], [LF.DECIMAL, '%2)'], [LF.LOWER_LETTER, '%3.'], [LF.LOWER_LETTER, '%4)']], 420, 380, 420) },
    { reference: 'gaejo', levels: steps([[LF.BULLET, '□'], [LF.BULLET, '○'], [LF.BULLET, '-'], [LF.BULLET, '·']], 360, 340, 320) },
    { reference: 'official', levels: steps([[LF.DECIMAL, '%1.'], [LF.GANADA, '%2.'], [LF.DECIMAL, '%3)'], [LF.GANADA, '%4)'], [LF.DECIMAL, '(%5)'], [LF.GANADA, '(%6)'], [LF.DECIMAL_ENCLOSED_CIRCLE, '%7']], 410, 400, 410) },
    { reference: 'articles', levels: [level(0, LF.DECIMAL, '제%1조', 0, 0, { bold: true }, { suffix: 'nothing' }), level(1, LF.DECIMAL_ENCLOSED_CIRCLE, '%2', 360, 360), level(2, LF.DECIMAL, '%3.', 720, 340), level(3, LF.GANADA, '%4.', 1060, 340)] },
    { reference: 'chapters', levels: [level(0, LF.DECIMAL, '제%1장', 0, 0, {}, { suffix: 'space' })] },
  ] };

  // ---------------------------------------------------------------- text
  const notesUsed = new Set();
  // **bold** opens after a space or an opening mark, or inside a word when it holds no space (총**3건**). Masked values such as 1111-****-**11 and 김**, 이** stay text.
  const runs = (text, o = {}) => String(text).split(/((?<![^\s([{<"'“‘「『:])\*\*(?![\s,.)])[^*]*[^*\s]\*\*(?!\*)|(?<=[^\s*-])\*\*[\p{L}\p{N}](?:[^*\s]*[^*\s(])?\*\*(?!\*)|\[\^\d+\]|\n)/u).filter(Boolean).map((s) => {
    const note = s.match(/^\[\^(\d+)\]$/);
    if (note) { notesUsed.add(note[1]); return new d.FootnoteReferenceRun(+note[1]); }
    if (s === '\n') return new d.TextRun({ ...o, break: 1 });
    return /^\*\*(?!\s)[^*]*[^*\s]\*\*$/.test(s) ? new d.TextRun({ ...o, text: s.slice(2, -2), bold: true }) : new d.TextRun({ ...o, text: s });
  });
  const styleLine = Object.fromEntries(styles.paragraphStyles.map((x) => [x.id, x.paragraph.spacing.line]));
  const roomy = (style, o, size) => { // exact leading under 1.3 times the text would clip it in Word
    const least = Math.ceil((size || 0) * 13), now = o.spacing?.line ?? styleLine[style];
    return least > now && o.spacing?.lineRule !== 'auto' ? { ...o, spacing: { ...o.spacing, line: least, lineRule: 'exact' } } : o; };
  const para = (style, text, o = {}, run) => text instanceof d.Paragraph ? text : new d.Paragraph({ style, ...roomy(style, o, run?.size), children: Array.isArray(text) ? text : runs(text ?? '', run) });
  const p = (text, o) => para('BodyText', text, o);
  const lead = (text) => para('Lead', text);
  const small = (text, o) => para('Small', text, o);
  // An h2 is numbered after its own chapter: 1.1, A.1 in an appendix, none under an unnumbered h1.
  let under = 'headings', articles = 1;
  const heading = (n) => (text, { newPage = false, number = opt.numbered ?? (n < 3 && T.h1 !== 'compact') } = {}) => {
    if (n === 1) { under = number ? 'headings' : null; if (/^부\s*칙/.test(text)) articles++; }
    const ref = number && (n === 1 ? 'headings' : under);
    return Object.assign(new d.Paragraph({ heading: `Heading${n}`, pageBreakBefore: newPage, spacing: newPage ? { before: 0 } : undefined, numbering: ref ? { reference: ref, level: n - 1 } : undefined, children: runs(text) }), { newPage });
  };
  const [h1, h2, h3] = [1, 2, 3].map(heading);
  const appendix = (text) => { under = opt.numbered === false ? null : 'appendix'; return Object.assign(new d.Paragraph({ heading: 'Heading1', pageBreakBefore: true, spacing: { before: 0 }, numbering: { reference: 'appendix', level: 0 }, children: runs(text) }), { newPage: true }); };
  const gap = (pt = 8, keepNext) => Object.assign(new d.Paragraph({ keepNext, spacing: { before: 0, after: 0, line: Math.round(pt * 20), lineRule: 'exact' }, children: [new d.TextRun({ text: '', size: 2 })] }), { spacer: true });
  const after = (pt) => gap(T.h1 === 'compact' ? pt * 0.55 : pt);      // space under a table or box
  const pageBreak = () => new d.Paragraph({ spacing: { line: 20, lineRule: 'exact' }, children: [new d.PageBreak()] });

  // list(['항목', ['하위 항목', ['그 아래']], '다음'], 'bullet' | 'number' | 'gaejo' | 'official'): a nested array is one level down.
  // { continue: true } carries on the numbering of the list before (after a table, for example).
  const list = (items, kind = 'bullet', { continue: carry, keepLast, ...o } = {}) => {
    const id = carry ? instance : ++instance;
    const flat = (xs, l) => xs.flatMap((x) => Array.isArray(x) ? flat(x, l + 1) : [[x, l]]);
    return flat(items, 0).map(([x, l], i, all) => new d.Paragraph({ style: 'ListParagraph', spacing: { after: i === all.length - 1 ? 200 : 70, ...lhMin(T.lead) }, keepNext: all[i + 1]?.[1] > l || (keepLast && i === all.length - 1), ...o, numbering: { reference: kind, level: Math.min(l, kind === 'official' ? 6 : 3), instance: id }, children: runs(x) }));
  };

  // ---------------------------------------------------------------- tables
  const isNum = (v) => typeof v === 'number' || /^[(<≈약~]*\s*[-+−±△▲▼]?\s*\d[\d,.]*\s*(%p?|[가-힣]{1,3}|[A-Za-z]{1,3})?\)?$/.test(v) || /^[-–—]$/.test(v);
  const mostlyNum = (ts) => { const some = ts.filter((t) => t !== ''); return some.length > 0 && some.filter(isNum).length >= some.length * 0.6; };
  const show = (v, year) => typeof v === 'number' ? (year ? String(v) : (Number(v.toPrecision(14)) || 0).toLocaleString('en-US', { maximumFractionDigits: 12 })).replace('-', '−') : String(v ?? '');
  const isYear = (label, values) => /연도|년도|^년$|year/i.test(label) && values.every((v) => typeof v !== 'number' || (Number.isInteger(v) && v > 1900 && v < 2101)); // 2026, not 2,026
  const em = (s) => [...s.replace(/\*\*|\[\^\d+\]/g, '')].reduce((n, c) => n + (/[ᄀ-ᇿ⺀-鿿가-힯＀-￯○●■□△▲◆]/.test(c) ? 0.94 : c === ' ' ? 0.32 : /[A-Z@%&mw]/.test(c) ? 0.72 : /[().,:;'"!|\[\]·]/.test(c) ? 0.36 : 0.58), 0);
  const textOf = (c, year) => c && typeof c === 'object' && !Array.isArray(c) ? show(c.text, year) : Array.isArray(c) ? c.map((x) => show(x, year)).join('\n') : show(c, year);
  // Column widths and text size (half-points) from the content: no number and no word is broken; long text columns share what is left.
  function autoWidths(rows, total) {
    const wide = (t, size) => em(t) * size * 10 * 1.04 + 215, gapAt = (r, i) => i && isNum(textOf(r[i - 1])) && !isNum(textOf(r[i])) ? 170 : 0;
    const most = (i, size, parts) => Math.max(620, ...rows.map((r) => Math.max(0, ...parts(textOf(r[i])).map((t) => wide(t, size))) + gapAt(r, i)));
    for (let size = 19; ; size--) {
      const full = rows[0].map((_, i) => most(i, size, (t) => t.split('\n'))), least = rows[0].map((_, i) => most(i, size, (t) => isNum(t) ? [t] : t.split(/\s/)));
      const sum = (a) => a.reduce((x, y) => x + y, 0);
      if (sum(full) <= total) return { size, w: full.map((x) => x + (total - sum(full)) / full.length) };
      if (sum(least) > total && size > 14) continue;
      const want = full.map((x, i) => Math.sqrt(x - least[i])), spare = Math.max(0, total - sum(least));
      return { size, w: least.map((x, i) => x + spare * want[i] / (sum(want) || 1)) };
    }
  }
  const fit = (ws, total) => { const s = ws.reduce((a, b) => a + b, 0); const r = ws.map((x) => Math.round(x * total / s)); r[r.length - 1] += total - r.reduce((a, b) => a + b, 0); return r; };
  const cell = (children, w, o = {}) => new d.TableCell({ width: { size: w, type: WT.DXA }, verticalAlign: VA.CENTER, ...o,
    shading: o.fill ? { type: 'clear', color: 'auto', fill: o.fill } : undefined, children: [].concat(children).flat(Infinity) });
  const grid = (widths, rows, o = {}) => new d.Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WT.DXA }, columnWidths: widths, layout: 'fixed', borders: NOBORDER, margins: { top: 0, bottom: 0, left: 0, right: 0, marginUnitType: WT.DXA }, rows, ...o });

  // table({ head, rows, title, unit, source, widths, align: 'lrrc', total: true, emphasis: rowIndex, pick: columnIndex, zebra, groups: [rowIndexes], size })
  // A cell is a string, a number (gets thousands separators) or { text, bold, color, fill, align, span }.
  // Numbers align right by themselves; widths are ratios and are worked out from the content when left out.
  function table({ head, rows, title, unit, source, widths, align, total, emphasis, pick, zebra, groups = [], height, valign = VA.CENTER }) {
    const cols = head.length;
    const spans = (r) => r.reduce((a, c) => a + (c?.span || 1), 0);
    const full = rows.map((r) => r.length === 1 && cols > 1 ? [{ ...(typeof r[0] === 'object' ? r[0] : { text: r[0] }), span: cols }] : [...r, ...Array(Math.max(0, cols - spans(r))).fill('')]);
    const years = head.map((h, i) => isYear(textOf(h), full.filter((r) => r.length === cols).map((r) => r[i])));
    const plain = full.filter((r) => r.length === cols);
    const auto = widths ? { w: widths, size: 19 } : autoWidths([head, ...plain], W), cw = fit(auto.w, W), smaller = auto.size < 19 ? auto.size : undefined;
    const al = head.map((_, i) => ({ l: AL.LEFT, r: AL.RIGHT, c: AL.CENTER })[align?.[i]] || (i && plain.length && mostlyNum(plain.map((r) => textOf(r[i]))) ? AL.RIGHT : AL.LEFT));
    const wordy = pick !== undefined && plain.some((r) => em(textOf(r[pick])) > 16); // sentences stay regular weight in a picked column
    const em_ = [].concat(emphasis ?? []);
    const G = T.head === 'grid';
    const side = G ? line(T.rule) : NONE;
    const inset = G || T.head === 'fill' || T.head === 'tint' || zebra || pick === 0 || em_.length || groups.length || full.some((r) => r.length < cols || r[0]?.fill);
    // Up to five rows stay whole. A longer table may break after its third row and before its last two, with the head repeated: whole tables leave big holes.
    const keep = (ri) => rows.length <= 5 || ri < 2 || ri === rows.length - 2;
    const mk = (r, ri) => {
      const isHead = ri < 0, last = ri === rows.length - 1, isTotal = total && last, on = em_.includes(ri), group = groups.includes(ri) || (r.length === 1 && cols > 1);
      let ci = 0;
      return new d.TableRow({ tableHeader: isHead, cantSplit: true, height: height ? { value: mm(height), rule: 'atLeast' } : undefined, children: r.map((c) => {
        const o = c && typeof c === 'object' && !Array.isArray(c) ? c : {};
        const i = ci, span = o.span || 1; ci += span;
        const w = cw.slice(i, i + span).reduce((a, b) => a + b, 0), picked = pick === i;
        const solidHead = isHead && (T.head === 'fill' || picked);
        const fill = o.fill || (isHead ? (solidHead ? (picked || pick === undefined ? T.accent : T.ink) : T.head === 'rule' ? undefined : T.pale)
          : on || picked || group ? T.pale : isTotal && G ? T.pale : zebra && ri % 2 ? T.pale : undefined);
        const run = { size: smaller, bold: o.bold ?? (isHead || isTotal || on || group || (picked && !isHead && !wordy) || undefined), color: o.color || (solidHead ? 'FFFFFF' : on || (picked && !isHead && !wordy) ? T.accent : undefined) };
        return cell(textOf(c, years[i]).split('\n').map((s) => para(isHead ? 'TableHead' : 'TableText', s, { alignment: ({ l: AL.LEFT, r: AL.RIGHT, c: AL.CENTER })[o.align] || (isHead && G ? AL.CENTER : al[i]), keepNext: isHead || (last ? !!source : keep(ri)) }, run)), w, {
          fill, columnSpan: span > 1 ? span : undefined, verticalAlign: isHead ? VA.CENTER : valign, margins: { top: T.h1 === 'compact' ? 50 : 70, bottom: T.h1 === 'compact' ? 60 : 80, left: al[i - 1] === AL.RIGHT && al[i] === AL.LEFT ? 260 : i || inset ? 100 : 30, right: 100, marginUnitType: WT.DXA },
          borders: { top: isHead ? line(T.head === 'fill' ? T.accent : T.ink, 10) : isTotal ? line(T.ink, 8) : line(T.rule), bottom: isHead ? line(T.head === 'fill' ? T.accent : T.ink, 6) : last ? line(T.ink, 6) : line(T.rule), left: i ? side : NONE, right: i + span < cols ? side : NONE },
        });
      }) });
    };
    return [title && caption('표', title, unit), new d.Table({ style: 'KitTable', width: { size: W, type: WT.DXA }, columnWidths: cw, layout: 'fixed', rows: [mk(head, -1), ...full.map(mk)] }), source ? para('Source', source) : after(13)].filter(Boolean);
  }

  const caption = (kind, title, unit) => new d.Paragraph({ style: 'Caption', tabStops: [{ type: 'right', position: W }], children: [
    new d.TextRun(`${kind} `), new d.SequentialIdentifier(kind), new d.TextRun('  '), ...runs(title),
    ...(unit ? [new d.TextRun({ children: [new d.Tab(), `(단위: ${unit})`], bold: false, size: 17, color: T.sub })] : [])] });

  // ---------------------------------------------------------------- layout blocks
  // split([2, 1], () => [...], () => [...]): side by side; charts and tables inside take the column's width
  function split(ratio, ...parts) {
    const g = 340, cw = fit(ratio, W - g * (parts.length - 1)), ws = [], cells = [];
    parts.forEach((fn, i) => { if (i) { ws.push(g); cells.push(cell(gap(2), g)); } ws.push(cw[i]); cells.push(cell(closed(within(cw[i], fn)), cw[i], { verticalAlign: opt.splitAlign || VA.TOP })); });
    return [grid(ws, [new d.TableRow({ cantSplit: true, children: cells })]), gap(10)];
  }
  const closed = (xs) => { const a = [].concat(xs).flat(Infinity).filter(Boolean); return a.at(-1) instanceof d.Table ? [...a, gap(2)] : a; }; // a cell must end with a paragraph

  // summary({ label, message, points: [['소제목', '내용'], ...], ask }): conclusion first; ask is the decision wanted
  function summary({ label = '핵심 요약', message, points = [], ask, askLabel = '결정 요청' }) {
    const ws = fit([19, 81], W), rows = [];
    const row = (l, body, o = {}) => rows.push(new d.TableRow({ cantSplit: true, children: [
      cell(para('CalloutLabel', l, {}, o.dark ? { color: 'FFFFFF' } : undefined), ws[0], { fill: o.dark ? T.accent : T.pale, verticalAlign: VA.TOP, margins: { top: o.top ?? 90, bottom: o.bottom ?? 90, left: 240, right: 80, marginUnitType: WT.DXA } }),
      cell(body, ws[1], { fill: o.dark ? T.accent : T.pale, verticalAlign: VA.TOP, margins: { top: o.top ?? 90, bottom: o.bottom ?? 90, left: 80, right: 280, marginUnitType: WT.DXA } })] }));
    row(label, new d.Paragraph({ style: 'Lead', spacing: { after: 0, ...lh(T.lead + 3.5) }, children: runs(message, { bold: true, size: sz + 5 }) }), { top: 240, bottom: points.length ? 120 : 220 });
    points.forEach(([t, s], i) => row(t, para('Callout', s, { spacing: { after: 0, ...lh(T.lead) } }), { bottom: i === points.length - 1 ? 220 : 60, top: 60 }));
    if (ask) row(askLabel, para('Callout', ask, { spacing: { after: 0, ...lh(T.lead) } }, { color: 'FFFFFF', bold: true }), { dark: true, top: 150, bottom: 170 });
    return [grid(ws, rows), after(14)];
  }

  // kpis([{ label, value: '4.2', unit: '%', note: '목표 3.0% 대비 +1.2%p', tone: 'bad' }, ...]): three or four numbers
  const shrink = (text, base, w, min = 22) => { let s = base; while (s > min && em(text) * s / 2 * 1.08 > w / 20) s -= 2; return s; }; // largest size (half-points) that keeps text on one line
  function kpis(items) {
    const ws = fit(items.map(() => 1), W), of = (k) => show(k.value, isYear(k.label, [k.value]));
    const own = items.map((k) => shrink(of(k), 48, ws[0] - 270 - (k.unit ? em(` ${k.unit}`) * 230 : 0), 16)), size = Math.max(36, Math.min(...own)); // one size for all, except a value too long for it
    return [gap(4), grid(ws, [new d.TableRow({ cantSplit: true, children: items.map((k, i) => cell([
      para('TableText', k.label, { keepNext: true }, { bold: true, size: 18 }),
      new d.Paragraph({ style: 'KpiValue', children: [new d.TextRun({ text: of(k), size: Math.min(size, own[i]), color: k.tone === 'bad' ? T.bad : undefined }), ...(k.unit ? [new d.TextRun({ text: ` ${k.unit}`, size: 22, color: k.tone === 'bad' ? T.bad : undefined })] : [])] }),
      para('Small', k.note || '')], ws[i], { verticalAlign: VA.TOP, borders: { top: line(T.ink, 12), bottom: line(T.rule), left: i ? line(T.rule) : NONE, right: NONE }, margins: { top: 130, bottom: 150, left: i ? 180 : 0, right: 80, marginUnitType: WT.DXA } })) })]), after(16)];
  }

  // change({ title, labels: ['도입 전', '도입 후'], items: [{ label, note, before, after, unit, delta, tone: 'bad' }], source }): before → after pairs, instead of two-bar charts
  function change({ title, labels = ['이전', '이후'], items, source }) {
    const has = items.some((x) => x.delta), ws = fit(has ? [43, 17, 7, 17, 16] : [54, 18, 8, 20], W);
    const m = { top: 60, bottom: 70, left: 0, right: 60, marginUnitType: WT.DXA };
    const u = (x) => x.unit || '', big = Math.min(...items.map((x) => shrink(show(x.after) + u(x), 32, ws[3] - 80))), was = Math.min(big, 24, ...items.map((x) => shrink(show(x.before) + u(x), 24, ws[1] - 80, 16)));
    const row = (cs, b, keepNext) => new d.TableRow({ cantSplit: true, children: cs.map(([style, text, run, al], i) => cell([].concat(text).filter(Boolean).map((t, j) => para(j ? 'Small' : style, t, { alignment: al, keepNext }, j ? undefined : run)), ws[i], { borders: b, margins: m })) });
    const head = row([['Small', ' '], ['Small', labels[0], {}, AL.RIGHT], ['Small', ' '], ['Small', labels[1], { bold: true, color: T.ink }, AL.RIGHT], ...(has ? [['Small', '변화', {}, AL.RIGHT]] : [])], { top: line(T.ink, 10), bottom: line(T.rule), left: NONE, right: NONE }, true);
    const body = items.map((x, i) => { const tone = x.tone === 'bad' ? T.bad : T.accent; return row([
      ['TableText', [x.label, x.note], { bold: true, size: 21 }], ['TableText', show(x.before) + u(x), { size: was, color: T.sub }, AL.RIGHT], ['TableText', '→', { size: 24, color: T.sub }, AL.CENTER], ['TableText', show(x.after) + u(x), { size: big, bold: true, color: tone }, AL.RIGHT],
      ...(has ? [['TableText', x.delta || ' ', { bold: true, size: 21, color: tone }, AL.RIGHT]] : [])], { top: NONE, bottom: i === items.length - 1 ? line(T.ink, 6) : line(T.rule), left: NONE, right: NONE }, i < items.length - 1 || !!source); });
    return [title ? caption('표', title) : gap(4), grid(ws, [head, ...body]), source ? para('Source', source) : after(14)];
  }

  // callout('시사점', '...'): the "so what"; text may be an array of paragraphs
  function callout(label, text) {
    const ws = fit([17, 83], W), b = { top: line(T.accent, 8), bottom: line(T.accent, 8), left: NONE, right: NONE }, m = { top: 130, bottom: 110, left: 0, right: 100, marginUnitType: WT.DXA };
    return [gap(4), grid(ws, [new d.TableRow({ cantSplit: true, children: [cell(para('CalloutLabel', label), ws[0], { borders: b, margins: m, verticalAlign: VA.TOP }), cell([].concat(text).map((t) => para('Callout', t)), ws[1], { borders: b, margins: m, verticalAlign: VA.TOP })] })]), after(14)];
  }
  // note('...'): quiet tinted box for assumptions, definitions, conditions
  const note = (text) => [grid([W], [new d.TableRow({ cantSplit: true, children: [cell([].concat(text).map((t) => para('TableText', t, { spacing: { after: 30, ...lh(15) } })), W, { fill: T.pale, margins: { top: 150, bottom: 130, left: 220, right: 220, marginUnitType: WT.DXA } })] })]), after(14)];

  // figure({ title, unit, chart: () => k.column({...}), source, aside: { big: '−1.9%p', text: '...' } }): caption, chart, source
  function figure({ title, unit, chart, source, aside, image }) {
    const body = image ? () => picture(image) : chart;
    const main = aside ? split([70, 30], body, () => [gap(14), aside.big && new d.Paragraph({ style: 'KpiValue', children: runs(aside.big, { size: 40 }) }), ...[].concat(aside.text).map((t) => para('TableText', t, { spacing: { after: 80, ...lh(16) } }))].filter(Boolean)).slice(0, 1) : within(W, body);
    return [title && caption('그림', title, unit), main, source ? para('Source', source) : gap(12)].flat().filter(Boolean);
  }
  // picture({ file, width: mm, alt }): PNG or JPG, scaled by its own proportions
  function picture({ file, width, alt }) {
    const b = fs.readFileSync(file), png = b[0] === 0x89;
    let w, h;
    if (png) { w = b.readUInt32BE(16); h = b.readUInt32BE(20); }
    else for (let i = 2; i < b.length; i += 2 + b.readUInt16BE(i + 2)) if (b[i + 1] >= 0xc0 && b[i + 1] <= 0xc3) { h = b.readUInt16BE(i + 5); w = b.readUInt16BE(i + 7); break; }
    const pw = Math.min(width ? mm(width) : W, W) / 15;
    return new d.Paragraph({ style: 'Figure', children: [new d.ImageRun({ type: png ? 'png' : 'jpg', data: b, transformation: { width: Math.round(pw), height: Math.round(pw * h / w) }, altText: alt ? { name: alt, description: alt } : undefined })] });
  }

  // ---------------------------------------------------------------- charts: native Word charts (right-click → 데이터 편집)
  // Common options: cats, fmt (Excel format: '#,##0', '0.0"%"'), height (mm), alt. One highlighted series or bar; the rest muted.
  const cfont = (o = {}) => ({ name: FONT, size: 9, color: T.sub, ...o });
  // `sheet` replaces the rows of the chart's workbook, so that cells the kit derives are formulas and follow the user's edits.
  const sheets = {}; let chartNo = 0;
  const chart = (o, height, alt, sheet) => { const name = `차트 ${++chartNo}`; if (sheet) sheets[name] = sheet; return new d.Paragraph({ style: 'Figure', children: [new ChartRun({ legend: false, font: { name: FONT, color: T.sub }, chartArea: { fill: 'none', border: 'none' },
    transformation: { width: Math.round(W / 15) - 2, height: Math.round(height * 3.7795) }, altText: { name, description: alt }, ...o })] }); };
  const legend = { position: 'top', font: cfont({ size: 9.5 }) };
  const hidden = { visible: false, gridlines: false, minimum: 0 };
  const has = (vs) => vs.some((v) => v < 0), withZero = (fmt) => ({ numberFormat: fmt, font: cfont({ size: 8 }) }); // with negatives, a light grid and its numbers show where zero is
  // A number in an Excel format such as '#,##0', '0.0"억"' or '+0.0;-0.0;0', as TEXT() writes it
  const sections = (fmt) => fmt.match(/(?:"[^"]*"|\\.|[^;"])+/g) || ['0'];
  const signed = (fmt, plus = '') => sections(fmt).length > 1 ? fmt : `${plus}${fmt};"−"${fmt}`;
  const asText = (v, fmt) => {
    const all = sections(fmt), one = v < 0 && all[1] ? all[1] : v === 0 && all[2] ? all[2] : all[0], tokens = one.match(/"[^"]*"|\\.|[#0][#0,.]*|[^]/g), core = tokens.find((t) => /^[#0]/.test(t)) || '', dec = (core.split('.')[1] || '').length;
    const n = Math.abs(tokens.includes('%') ? v * 100 : v).toLocaleString('en-US', { useGrouping: core.includes(','), minimumFractionDigits: (core.split('.')[1] || '').replace(/#/g, '').length, maximumFractionDigits: dec });
    return (v < 0 && !all[1] ? '−' : '') + tokens.map((t) => t === core ? n : t.replace(/^"|"$/g, '').replace(/^\\/, '')).join('');
  };
  const F = (f, v) => ({ f, v }), q2 = (t) => t.replace(/"/g, '""'), named = (cell, fmt, ref) => `${cell}&CHAR(10)&TEXT(${ref},"${q2(signed(fmt))}")`;
  const slotSize = (labels, base) => { const w = (W / 20 - 12) / labels.length; let z = base; while (z > 7 && Math.max(...labels.map((l) => em(l.replace('\n', ' ')))) * z * 1.05 > w) z -= 0.5; return z; }; // category names that do not run into each other
  // Negative bars: the value goes under the name of its bar, where no renderer can print it on top of the bar.
  const underName = (cats, values, fmt, name) => ({ cats: cats.map((c, i) => values[i] == null ? c : `${c}\n${asText(values[i], fmt)}`),
    sheet: [['', name, '이름(고치는 칸)'], ...cats.map((c, i) => [values[i] == null ? c : F(named(`C${i + 2}`, fmt, `B${i + 2}`), `${c}\n${asText(values[i], fmt)}`), values[i], c])] });
  const mix = (a, b, t) => a.match(/../g).map((x, i) => Math.round(parseInt(x, 16) * (1 - t) + parseInt(b.substr(i * 2, 2), 16) * t).toString(16).padStart(2, '0')).join('').toUpperCase();
  const soft = mix(T.sub, 'FFFFFF', 0.25), dark = mix(T.sub, T.ink, 0.6);
  const gapFor = (n, usual) => Math.max(usual, [0, 320, 190, 120][n] || 0); // one to three columns stay columns, not slabs
  const list1 = (v) => new Set([].concat(v ?? []).map(Number));
  // column({ cats, values, name, highlight: [index], fmt }) or column({ cats, series: [{ name, values }, ...] }) (first series is the strong one)
  const column = ({ cats, values, series, name = '값', highlight, fmt = '#,##0', height = 58, min, max, alt }) => {
    const hi = list1(highlight), many = series && series.length > 1;
    const ss = series || [{ name, values }], neg = ss.some((s) => has(s.values)), below_ = neg && !many ? underName(cats, ss[0].values, fmt, ss[0].name) : { cats };
    return chart({ type: 'column', categories: below_.cats, gapWidth: gapFor(cats.length, many ? 60 : cats.length < 6 ? 75 : 45), overlap: many ? -5 : 0, legend: many ? legend : false,
      valueAxis: neg ? { ...withZero(fmt), minimum: min, maximum: max } : { ...hidden, minimum: min ?? 0, maximum: max }, categoryAxis: { font: cfont({ size: slotSize(below_.cats, 9.5) }) }, dataLabels: neg ? undefined : { value: true, position: 'outsideEnd', numberFormat: fmt, font: cfont({ size: many ? 9 : 10, color: T.ink, bold: true }) },
      series: ss.map((s, i) => ({ name: s.name, values: s.values, color: many ? [T.accent, T.mute, T.mid, T.sub][i % 4] : hi.size ? T.mute : T.accent, colors: many ? undefined : s.values.map((_, j) => hi.has(j) ? T.accent : undefined) })) }, height, alt, below_.sheet);
  };
  // bar({ cats, values, highlight, fmt }): ranking, given largest first; it is drawn top to bottom in that order
  const bar = ({ cats, values, name = '값', highlight, fmt = '#,##0', height, max, alt }) => {
    const hi = list1(highlight), rev = (a) => [...a].reverse(), neg = has(values), below_ = neg ? underName(rev(cats), rev(values), fmt, name) : { cats: rev(cats) };
    return chart({ type: 'bar', categories: below_.cats, gapWidth: 45, valueAxis: neg ? { ...withZero(fmt), maximum: max } : { ...hidden, maximum: max }, categoryAxis: { font: cfont({ size: 9.5, color: T.ink }) },
      dataLabels: neg ? undefined : { value: true, position: 'outsideEnd', numberFormat: fmt, font: cfont({ size: 10, color: T.ink, bold: true }) },
      series: [{ name, values: rev(values), color: hi.size ? T.mute : T.accent, colors: rev(values.map((_, j) => hi.has(j) ? T.accent : undefined)) }] }, height || 14 + cats.length * 8.5, alt, below_.sheet);
  };
  // line({ cats, series: [{ name, values, strong }], target: { name, value }, min, max, interval, fmt })
  // Every line is named and valued at its last point, so no legend is needed; labels that would touch are set side by side. label: false leaves one out.
  const lineChart = ({ cats, series, target, min, max, interval, fmt = '#,##0', height = 62, alt }) => {
    const strong = Math.max(0, series.findIndex((s) => s.strong)), plot = W / 20 - 45, colName = (i) => String.fromCharCode(66 + i);
    const all = [...series, ...(target ? [{ name: target.name, values: cats.map(() => target.value), target: true, label: target.label }] : [])].map((s, i) => ({ ...s, i, last: s.values.findLastIndex((v) => v != null), tone: s.target ? T.bad : i === strong ? T.accent : [soft, T.mid, T.sub][i % 3], width: s.target ? 1.25 : i === strong ? 3 : 1.75, dark: i === strong }));
    const vs = all.flatMap((s) => s.values).filter((v) => v != null), hiV = max ?? Math.max(...vs), loV = min ?? (Math.min(...vs) > hiV * 5 / 6 ? Math.min(...vs) : Math.min(0, ...vs));
    const near = (hiV - loV || 1) * 15 / (height * 2.835 - 40);                                              // 15 pt of plot, in values
    const labelled = all.filter((s) => s.label !== false && s.last >= 0).sort((a, b) => b.dark - a.dark || b.values[b.last] - a.values[a.last]);
    labelled.forEach((s) => { s.pt = em(`${s.name} ${asText(s.values[s.last], fmt)}`) * (s.dark ? 11 : 9.5) + 16; });
    let room = Math.max(1, Math.ceil(cats.length * 0.16)), slot;
    for (let k = 0; k < 12; k++) { // widen the empty categories on the right until every label fits
      slot = plot / (cats.length + room);
      labelled.forEach((s, i) => { s.at = s.last; for (const o of labelled.slice(0, i)) if (o.last <= s.last + 1 && Math.abs(o.values[o.last] - s.values[s.last]) < near) s.at = Math.max(s.at, o.at + Math.ceil(o.pt / slot)); });
      const need = Math.max(0, ...labelled.map((s) => s.at + 0.5 + s.pt / slot)) - cats.length;
      if (need <= room) break; room = Math.min(Math.ceil(need), cats.length * 2);
    }
    const pad = (v) => [...v, ...Array(room).fill(null)], names = pad(cats).map((c) => c ?? ' '), lit = (t) => `"${t.replace(/["%]/g, '')} "`; // a % in a label format would turn the value into a percentage
    const single = (at, v) => names.map((_, i) => i === at ? v : null);
    // One-point series carry the marker and the label: Word and WordCraft both draw them; labels of single points only Word does.
    const helpers = labelled.flatMap((s) => { const v = s.values[s.last], lab = { dataLabels: { value: true, position: 'right', numberFormat: sections(v < 0 ? signed(fmt) : fmt).map((x) => lit(s.name) + x).join(';'), font: cfont({ size: s.dark ? 10.5 : 9, bold: s.dark, color: s.dark || s.target ? s.tone : T.sub }) } };
      const mark = { at: s.last, v, s, name: `${s.name} (끝 표시)`, o: { color: s.tone, markers: { size: s.dark ? 8 : 4 } } };
      return s.at === s.last ? [{ ...mark, o: { ...mark.o, ...lab } }] : [{ ...mark, o: { ...mark.o, dataLabels: false } }, { at: s.at, v, s, name: `${s.name} (이름 표시)`, o: { color: s.tone, markers: false, ...lab } }]; });
    const sheet = [['', ...all.map((s) => s.name), ...helpers.map((x) => x.name)], ...names.map((c, r) => [c, ...all.map((s) => s.values[r] ?? null), ...helpers.map((x) => r === x.at ? F(`${colName(x.s.i)}${x.s.last + 2}`, x.v) : null)])];
    return chart({ type: 'line', categories: names, valueAxis: { minimum: min, maximum: max, interval, numberFormat: fmt, font: cfont() }, categoryAxis: { font: cfont({ size: 9.5 }) }, series: [
      ...all.map((s) => ({ name: s.name, values: pad(s.values), color: s.tone, line: { width: s.width, ...(s.target ? { dash: 'dash' } : {}) }, dataLabels: false })),
      ...helpers.map((x) => ({ name: x.name, values: single(x.at, x.v), ...x.o }))] }, height, alt, sheet);
  };
  // stack({ cats, series, horizontal, percent, fmt }): composition, best with two or three series; white labels inside, so every fill is dark enough
  const stack = ({ cats, series, horizontal = false, percent = false, fmt = '#,##0', height, colors, alt }) => {
    const rev = (a) => horizontal ? [...a].reverse() : a, tones = colors || [T.accent, soft, dark, mix(T.accent, 'FFFFFF', 0.28), mix(T.sub, T.ink, 0.25)];
    return chart({ type: horizontal ? 'bar' : 'column', stacking: percent ? 'percent' : 'stacked', categories: rev(cats), gapWidth: horizontal ? 40 : gapFor(cats.length, 55), legend, valueAxis: { visible: false, gridlines: false }, categoryAxis: { font: cfont({ size: 9.5, color: T.ink }) },
      series: series.map((s, i) => ({ name: s.name, values: rev(s.values), color: tones[i % tones.length], dataLabels: { value: true, position: 'center', numberFormat: fmt, font: cfont({ bold: true, color: 'FFFFFF' }) } })) }, height || (horizontal ? 16 + cats.length * 11 : 62), alt);
  };
  // waterfall({ cats, values, fmt }): values are the start, the changes (+/−) and null for each subtotal/total; it may cross zero.
  // Each value stands under the name of its bar. The workbook works everything out from its last two columns (이름, 변화).
  const waterfall = ({ cats, values, fmt = '#,##0', height = 62, alt }) => {
    const plus = signed(fmt, '+'), out = [], sheet = [['', '받침(숨김)', '합계', '증가', '증가(0 아래)', '감소', '감소(0 아래)', '누계', '이름', '변화(고치는 칸)']];
    let run = 0;
    values.forEach((v, i) => {
      const r = i + 2, total = i === 0 || v === null, from = total ? 0 : run, to = v === null ? run : from + v, lo = Math.min(from, to), hi = Math.max(from, to);
      const L = `MIN(H${r - 1},H${r})`, H = `MAX(H${r - 1},H${r})`, up = `MAX(${H},0)-MAX(${L},0)`, dn = `MIN(${L},0)-MIN(${H},0)`, part = (sign, f, x) => F(`IF(J${r}${sign}0,${f},0)`, x);
      const label = `${cats[i]}\n${total ? asText(to, signed(fmt)) : asText(v, plus)}`;
      const above = Math.max(hi, 0) - Math.max(lo, 0), below = Math.min(lo, 0) - Math.min(hi, 0);
      const cells = total ? [0, to, 0, 0, 0, 0] : [lo >= 0 ? lo : hi <= 0 ? hi : 0, 0, ...(v >= 0 ? [above, below, 0, 0] : [0, 0, above, below])];
      out.push({ label, cells });
      sheet.push([F(total ? named(`I${r}`, fmt, `H${r}`) : `I${r}&CHAR(10)&TEXT(J${r},"${q2(plus)}")`, label),
        ...(total ? [0, F(`H${r}`, to), 0, 0, 0, 0] : [F(`IF(${L}>=0,${L},IF(${H}<=0,${H},0))`, cells[0]), 0, part('>=', up, cells[2]), part('>=', dn, cells[3]), part('<', up, cells[4]), part('<', dn, cells[5])]),
        F(i === 0 ? `J${r}` : total ? `H${r - 1}` : `H${r - 1}+J${r}`, to), cats[i], v]);
      run = to;
    });
    const tone = ['FFFFFF', T.sub, T.accent, T.accent, T.mid, T.mid];
    return chart({ type: 'column', stacking: 'stacked', categories: out.map((x) => x.label), gapWidth: gapFor(cats.length, 35), valueAxis: out.some((x) => has(x.cells)) ? withZero(fmt) : { visible: false, gridlines: false }, categoryAxis: { font: cfont({ size: slotSize(out.map((x) => x.label), 9.5), color: T.ink }) },
      series: tone.map((color, j) => ({ name: sheet[0][j + 1], values: out.map((x) => x.cells[j]), color, dataLabels: false })) }, height, alt, sheet);
  };

  // ---------------------------------------------------------------- work tables
  // schedule({ periods: ['1월', ...], tasks: [{ name, owner, bars: [[from, to, 'label', strong?]], }], title, source }): 1-based periods
  function schedule({ periods, tasks, title, source, nameWidth = 30, ownerWidth = 14 }) {
    const fixed = tasks.some((t) => t.owner) ? 2 : 1;                 // no owner anywhere: no owner column
    const rest = 100 - nameWidth - (fixed - 1) * ownerWidth, ws = fit([nameWidth, ...(fixed > 1 ? [ownerWidth] : []), ...periods.map(() => rest / periods.length)], W);
    const m = { top: 70, bottom: 80, left: 60, right: 60, marginUnitType: WT.DXA };
    const headRow = new d.TableRow({ tableHeader: true, cantSplit: true, children: ['과제', ...(fixed > 1 ? ['담당'] : []), ...periods].map((t, i) => cell(para('TableHead', t, { alignment: i >= fixed ? AL.CENTER : AL.LEFT }), ws[i], { margins: { ...m, left: i >= fixed ? 0 : 60, right: 0 }, borders: { top: line(T.ink, 10), bottom: line(T.ink, 6), left: NONE, right: NONE } })) });
    const rows = tasks.flatMap((t, ri) => {
      const lanes = []; // bars that overlap go on lines of their own; what lies outside the periods is cut off
      for (const x of [...(t.bars || [])].sort((a, b) => a[0] - b[0])) {
        const bar = [Math.max(1, x[0]), Math.min(periods.length, x[1]), x[2], x[3]];
        if (x[0] < 1 || x[1] > periods.length) console.warn(`schedule: '${t.name}' ${x[0]}~${x[1]}: 기간 1~${periods.length}을 벗어난 부분은 그리지 않음`);
        if (bar[1] < bar[0]) continue;
        const free = lanes.find((l) => l.at(-1)[1] < bar[0]); if (free) free.push(bar); else lanes.push([bar]);
      }
      if (!lanes.length) lanes.push([]);
      return lanes.map((lane, li) => {
        const lastRow = ri === tasks.length - 1 && li === lanes.length - 1, keepNext = !lastRow || !!source, cells = [];
        const b = { top: li ? NONE : ri ? line(T.rule) : line(T.ink, 6), bottom: li < lanes.length - 1 ? NONE : lastRow ? line(T.ink, 6) : line(T.rule), left: NONE, right: NONE };
        if (!li) [[t.name, { bold: true }], ...(fixed > 1 ? [[t.owner || '', { color: T.sub }]] : [])].forEach(([text, run], c) => cells.push(cell(para('TableText', text, { keepNext }, run), ws[c], { margins: m, rowSpan: lanes.length > 1 ? lanes.length : undefined, borders: { ...b, bottom: ri === tasks.length - 1 ? line(T.ink, 6) : line(T.rule) } })));
        for (let i = 1; i <= periods.length;) {
          const x = lane.find((v) => v[0] === i);
          if (!x) { cells.push(cell(para('TableText', '', { keepNext }), ws[i + fixed - 1], { borders: b })); i++; continue; }
          const span = x[1] - x[0] + 1, w = ws.slice(i + fixed - 1, i + fixed - 1 + span).reduce((a, c) => a + c, 0), strong = x[3];
          // The bar is a small shaded table cell inside the row, so rows keep their hairlines and the bar stays editable text.
          cells.push(cell([grid([w - 40], [new d.TableRow({ children: [cell(new d.Paragraph({ style: 'TableText', keepNext, alignment: AL.CENTER, children: runs(x[2] || '', { size: 16, bold: true, color: strong ? 'FFFFFF' : T.ink }) }), w - 40, { fill: strong ? T.accent : T.mute, margins: { top: 10, bottom: 20, left: 0, right: 0, marginUnitType: WT.DXA } })] })], { indent: { size: 20, type: WT.DXA } }), gap(1, keepNext)], w, { columnSpan: span > 1 ? span : undefined, borders: b }));
          i += span;
        }
        return new d.TableRow({ cantSplit: true, height: { value: lanes.length > 1 ? 420 : 560, rule: 'atLeast' }, children: cells });
      });
    });
    return [title && caption('표', title), grid(ws, [headRow, ...rows], { style: 'KitTable' }), source ? para('Source', source) : after(13)].filter(Boolean);
  }
  // risks([{ risk, likelihood: '높음', impact: '중간', response, owner }], { title, source })
  const risks = (items, o = {}) => {
    const lv = (v) => ({ text: v, align: 'c', bold: v === '높음', color: v === '높음' ? T.bad : v === '낮음' ? T.sub : undefined });
    const all = [['위험', 30, 'l', (r) => ({ text: r.risk, bold: true })], ['가능성', 10, 'c', (r) => lv(r.likelihood), 'likelihood'], ['영향', 10, 'c', (r) => lv(r.impact), 'impact'], ['대응', 37, 'l', (r) => r.response, 'response'], ['책임', 13, 'l', (r) => r.owner, 'owner']];
    const cols = all.filter((c) => !c[4] || items.some((r) => r[c[4]]));
    return table({ widths: cols.map((c) => c[1]), align: cols.map((c) => c[2]).join(''), ...o, head: cols.map((c) => c[0]), rows: items.map((r) => cols.map((c) => c[3](r))) });
  };
  // approval(['담당', '팀장', '본부장', '대표이사'], { label: '결재', names: ['김도윤'] }): right-aligned sign-off box
  function approval(roles, { label = '결재', names = [], cell: cwid = 1080, align = AL.RIGHT, date = '' } = {}) {
    const b = { top: line(T.ink), bottom: line(T.ink), left: line(T.ink), right: line(T.ink) }, c = (t, { auto, ...o } = {}) => cell([].concat(t).map((x) => para('TableText', x, { alignment: AL.CENTER, spacing: auto ? { line: 240, lineRule: 'auto' } : lh(12) }, { size: 17, ...o.run })), cwid, { borders: b, ...o });
    const g = grid([400, ...roles.map(() => cwid)], [
      new d.TableRow({ height: { value: 330, rule: 'atLeast' }, cantSplit: true, children: [cell([...label].map((x) => para('TableText', x, { alignment: AL.CENTER, spacing: { ...lh(14) } }, { size: 17, bold: true })), 400, { rowSpan: 2, borders: b, fill: T.pale }), ...roles.map((r) => c(r, { fill: T.pale }))] }),
      new d.TableRow({ height: { value: 820, rule: 'atLeast' }, cantSplit: true, children: roles.map((_, i) => c([names[i] || '', names[i] ? date : ''].filter((x, j) => x || !j), { run: { color: T.sub }, auto: true })) }),
    ], { alignment: align });
    return g;
  }
  // signatures([{ role: '발주자(갑)', lines: [['상호', '...'], ['주소', '...'], ['대표자', '홍길동']] }, ...], { date })
  function signatures(parties, { date } = {}) {
    const one = (x) => () => [para('Heading3', x.role, { keepNext: true, border: { bottom: { ...line(T.ink, 8), space: 6 } }, outlineLevel: 9 }, { color: T.ink }), gap(4), grid(fit([24, 76], W), x.lines.map(([a, b], i) => new d.TableRow({ cantSplit: true, height: { value: i === x.lines.length - 1 ? 620 : 420, rule: 'atLeast' }, children: [
      cell(para('TableText', a, {}, { color: T.sub }), fit([24, 76], W)[0]), cell(new d.Paragraph({ style: 'TableText', spacing: { line: 240, lineRule: 'auto' }, tabStops: [{ type: 'right', position: fit([24, 76], W)[1] - 60 }], children: [...runs(b, { bold: i === x.lines.length - 1 || undefined }), ...(i === x.lines.length - 1 ? [new d.TextRun({ children: [new d.Tab(), '(인)'], color: T.sub })] : [])] }), fit([24, 76], W)[1])] })))];
    return [date && para('BodyText', date, { alignment: AL.CENTER, keepNext: true, spacing: { before: 360, after: 300, ...lh(T.lead) } }, { size: sz + 2 }), ...split(parties.map(() => 1), ...parties.map(one))].filter(Boolean);
  }

  // ---------------------------------------------------------------- 계약서·규정: automatic 제n장 / 제n조 / ① / 1. / 가.
  // chapter('부칙') has no number and starts its articles again at 제1조, as an h1 of that name does.
  const chapter = (t) => { const extra = /^부\s*칙/.test(t); if (extra) articles++; return new d.Paragraph({ style: 'Chapter', numbering: extra ? undefined : { reference: 'chapters', level: 0 }, children: runs(t) }); };
  // article('목적', '한 문장') or article('정의', ['첫째 항', ['1호', '2호'], '둘째 항']); start with a string ending in ':' to put 호 directly under it
  const article = (title, body) => {
    let sub = articles, extra = 1e6 * articles;
    const walk = (xs, l) => { let n = 0; return xs.flatMap((x, i) => {
      if (Array.isArray(x)) return walk(x, l + 1);
      const o = { style: 'ListParagraph', keepNext: Array.isArray(xs[i + 1]) };
      if (l === 1 && ++n > 20) { // Word's circled numbers end at ⑳: ㉑ to ㊿ are typed, and the 호 below them start again
        sub = ++extra; return new d.Paragraph({ ...o, indent: { left: 360, hanging: 360 }, tabStops: [{ type: 'left', position: 360 }], children: [new d.TextRun({ children: [n > 50 ? `(${n})` : String.fromCodePoint(n < 36 ? 0x3251 + n - 21 : 0x32b1 + n - 36), new d.Tab()] }), ...runs(x)] });
      }
      return new d.Paragraph({ ...o, numbering: { reference: 'articles', level: Math.min(l, 3), instance: l > 1 ? sub : articles }, children: runs(x) });
    }); };
    return [new d.Paragraph({ style: 'Article', numbering: { reference: 'articles', level: 0, instance: articles }, children: runs(`(${title})`) }), ...(typeof body === 'string' ? [para('ListParagraph', body)] : typeof body[0] === 'string' && body.length === 2 && Array.isArray(body[1]) ? [para('ListParagraph', body[0], { keepNext: true }), ...walk(body[1], 2)] : walk(body, 1))];
  };

  // ---------------------------------------------------------------- 공문
  // letter({ agency, slogan, to, via, subject, body: [nested official list], attachments: ['...'], sender, recipients: ['...'] (수신자 참조), sign: [['기안자','주임','김도윤'],...], cooperation, docNo, date, address, contact, disclosure })
  const labelled = (a, b, x = {}) => new d.Paragraph({ style: 'BodyText', indent: { left: 900, hanging: 900 }, tabStops: [{ type: 'left', position: 900 }], spacing: { after: 40, ...lh(T.lead) }, ...x, children: [new d.TextRun({ children: [a, new d.Tab()], bold: x.bold }), ...runs(b, { bold: x.bold })] });
  // attachments(['계획서 1부', ...]): 붙임 ... 끝.   Without attachments, end the last sentence of the text with two spaces and 끝.
  const attachments = (att, keepLast) => att.map((a, i) => labelled(i ? '' : '붙임', `${att.length > 1 ? `${i + 1}. ` : ''}${a}${i === att.length - 1 ? '.  끝.' : '.'}`, { keepNext: keepLast && i === att.length - 1, spacing: { before: i ? 0 : 200, after: 30, ...lh(T.lead) } }));
  const closing = (xs) => xs.map((x, i) => i < xs.length - 1 ? x : Array.isArray(x) ? closing(x) : `${x}  끝.`);
  function letter(o) {
    const kv = labelled;
    const tail = attachments(o.attachments || [], true), items = tail.length ? o.body : closing(o.body), space = { spacing: { after: 90, ...lh(T.lead + 1) } }, listed = { ...space, keepLast: !tail.length };
    const only = items.filter((x) => !Array.isArray(x)).length === 1; // a single item takes no number
    const body = only ? [para('ListParagraph', items[0], { ...space, keepNext: items.length > 1 || !tail.length }), ...(items.length > 1 ? list(items.slice(1), 'official', listed) : [])] : list(items, 'official', listed);
    const text = [...body, ...tail], to = o.to || (o.recipients ? '수신자 참조' : '');
    const sg = o.sign || [], sw = fit(sg.map(() => 1), W);
    const foot = [
      para('Title', o.sender, { alignment: AL.CENTER, spacing: { after: o.recipients ? 200 : 360, ...lh(32) } }, { size: shrink(o.sender, 40, W * 0.85), characterSpacing: 60 }),
      o.recipients && labelled('수신자', [].concat(o.recipients).join(', '), { spacing: { after: 160, ...lh(T.lead) } }),
      sg.length ? grid(sw, [new d.TableRow({ children: sg.map(([r, pos, n], i) => cell(new d.Paragraph({ style: 'TableText', children: [new d.TextRun({ text: `${r}  `, color: T.sub, size: 17 }), new d.TextRun({ text: `${pos}  `, size: 18 }), new d.TextRun({ text: n, bold: true })] }), sw[i], { margins: { top: 110, bottom: 60, left: 0, right: 0, marginUnitType: WT.DXA }, borders: { top: line(T.ink, 12), bottom: NONE, left: NONE, right: NONE } })) })]) : null,
      ...[o.cooperation && `협조자  ${o.cooperation}`, (o.docNo || o.date) && `시행  ${[o.docNo, o.date && `(${o.date})`].filter(Boolean).join(' ')}          접수                    (          )`, o.address && `우 ${o.address}`, [o.contact, o.disclosure].filter(Boolean).join('  /  ')].filter(Boolean).map((t) => para('Small', t, { spacing: { before: 30, ...lh(14) } }, { color: T.ink })),
    ].filter(Boolean);
    return { section: { margin: { ...MARGIN, top: 1100, bottom: 760, footer: 400 }, plain: true }, children: [
      o.slogan && para('Small', o.slogan, { alignment: AL.CENTER, spacing: { after: 80, ...lh(13) } }),
      para('Title', o.agency, { alignment: AL.CENTER, spacing: { after: 420, ...lh(34) } }, { size: 44, characterSpacing: 80 }),
      kv('수신', to), kv('(경유)', o.via || ''), kv('제목', o.subject, { bold: true, border: { bottom: { ...line(T.ink, 8), space: 10 } }, spacing: { after: 260, ...lh(T.lead) } }),
      ...text,
      // The sender's block floats at the foot of the page the letter ends on, anchored to a 1 pt line that the last paragraph is kept with.
      grid([W], [new d.TableRow({ cantSplit: true, children: [cell(foot, W, { margins: { top: 240, bottom: 0, left: 0, right: 0, marginUnitType: WT.DXA } })] })], { float: { horizontalAnchor: 'margin', verticalAnchor: 'margin', relativeHorizontalPosition: 'left', relativeVerticalPosition: 'bottom', topFromText: 0, overlap: 'never' } }), gap(1)].filter(Boolean) };
  }

  // ---------------------------------------------------------------- first pages
  // masthead({ kind: '회의록', title, meta: [['일시','...'], ...], sign: ['작성','검토','승인'] }): top of a memo, minutes or 기안
  const filled = (meta) => (meta || []).filter((x) => x[1]);
  function masthead({ kind, title, meta: given, sign, columns = 2, size = 40 }) {
    const meta = filled(given);
    const left = () => [para('CalloutLabel', kind || '', {}, { size: 22 }), para('Title', title, { spacing: { before: 20, after: 0, ...lh(size * 0.7) } }, { size })];
    const top = sign ? split([W - 400 - sign.length * 1000 - 340, 400 + sign.length * 1000], left, () => approval(sign, { cell: 1000 }))[0] : left();
    const cols = Math.min(columns, meta.length || 1), one = W / cols, ws = fit(Array.from({ length: cols }, () => [900, one - 900]).flat(), W), rows = [];
    for (let i = 0; i < meta.length; i += cols) {
      const r = meta.slice(i, i + cols), edge = { top: i ? line(T.rule) : line(T.ink, 12), bottom: i + cols >= meta.length ? line(T.ink, 6) : line(T.rule), left: NONE, right: NONE }, m = { top: 80, bottom: 90, left: 0, right: 120, marginUnitType: WT.DXA };
      rows.push(new d.TableRow({ cantSplit: true, children: r.flatMap(([a, b], j) => { const span = j === r.length - 1 ? 2 * (cols - r.length) + 1 : 1, w = ws.slice(j * 2 + 1, j * 2 + 1 + span).reduce((x, y) => x + y, 0);
        return [cell(para('TableText', a, {}, { bold: true, color: T.accent }), ws[j * 2], { borders: edge, margins: m, verticalAlign: VA.TOP }), cell(textOf(b).split('\n').map((t) => para('TableText', t)), w, { borders: edge, margins: m, verticalAlign: VA.TOP, columnSpan: span > 1 ? span : undefined })]; }) }));
    }
    return [top, gap(12), rows.length && grid(ws, rows), gap(12)].flat().filter(Boolean);
  }

  const rect = (x, y, w, h, fill, type = 'rectangle', extra = {}) => new ShapeRun({ type, transformation: { width: Math.round(w * 3.7795), height: Math.round(h * 3.7795) }, fill, line: 'none', decorative: true, ...extra,
    floating: { horizontalPosition: { relative: 'page', offset: Math.round(x * 36000) }, verticalPosition: { relative: 'page', offset: Math.round(y * 36000) }, behindDocument: true, allowOverlap: true, wrap: { type: d.TextWrappingType.NONE } } });
  // A cover is a page of its own: shapes behind, and a layout table whose fixed row heights (mm) place the text.
  function page(shapes, rows, { left = 24, right = 24, top = 22 } = {}) {
    const w = mm(210 - left - right);
    return { section: { margin: { top: mm(top), bottom: mm(10), left: mm(left), right: mm(right), header: 0, footer: 0 }, plain: true }, children: [
      new d.Paragraph({ spacing: { line: 20, lineRule: 'exact' }, children: shapes }),
      ...[].concat(within(w, () => grid([w], rows.map(([h, body, valign = VA.TOP]) => new d.TableRow({ height: { value: mm(h), rule: 'exact' }, children: [cell(closed(body()), w, { verticalAlign: valign })] }))))), gap(1)] };
  }
  const metaRow = (given, o = {}) => { const meta = filled(given); if (!meta.length) return gap(2); const ws = fit(meta.map(() => 1), W); return grid(ws, [new d.TableRow({ children: meta.map(([a, b], i) => cell([para('Small', a, {}, { color: o.sub }), para('TableText', b, {}, { bold: true, size: 21, color: o.ink })], ws[i], { verticalAlign: VA.TOP, margins: { top: 120, bottom: 0, left: 0, right: 100, marginUnitType: WT.DXA }, borders: { ...NOBORDER, top: line(o.rule || T.ink, 8) } })) })]); };
  const lines = (t, size) => String(t || '').split('\n').reduce((n, l) => n + Math.max(1, Math.ceil(em(l) * size / 2 * 1.1 / (W / 20))), 0);
  // The title takes the largest size at which its longest line fits the width and all lines fit the room (mm) left by the text under it.
  const title = (t, base, color, room, o = {}) => {
    const high = (s) => lines(t, s) * s * 0.68 <= room * 2.835, whole = (s) => lines(t, s) === t.split('\n').length;
    let size = base; while (size > 42 && !(whole(size) && high(size))) size -= 2;
    if (!(whole(size) && high(size))) { size = Math.min(base, 64); while (size > 32 && !high(size)) size -= 2; }
    return para('Title', t, { spacing: { ...lh(size * 0.68) }, ...o }, { size, color });
  };
  const sub = (t, size = 26) => lines(t, size) * 20 / 2.835; // height of a subtitle, mm
  const topRow = (kind, color) => grid(fit([1, 1], W), [new d.TableRow({ children: [cell(para('Small', org, {}, { bold: true, color: color || T.ink, size: 20 }), W / 2, { verticalAlign: VA.TOP, margins: { top: 0, bottom: 0, left: 0, right: 200, marginUnitType: WT.DXA } }), cell(para('Small', kind || '', { alignment: AL.RIGHT }, { size: 20, color }), W / 2, { verticalAlign: VA.TOP })] })]);
  const cover = {
    // white page, very large title, the conclusion and three numbers: board and analysis reports
    editorial: ({ kind, title: t, message, numbers = [], meta = [] }) => page([rect(0, 0, 211, 7, T.accent)], [
      [18, () => topRow(kind)],
      [96, () => title(t, 72, undefined, 94), VA.BOTTOM],
      [48, () => [gap(14), para('Lead', message || '', {}, { size: 27, color: T.sub })]],
      [54, () => numbers.length ? kpis(numbers) : gap(2), VA.BOTTOM],
      [34, () => metaRow(meta), VA.BOTTOM]]),
    // dark block over the upper two thirds: proposals, plans
    block: ({ kind, title: t, subtitle, meta = [] }) => page([rect(0, 0, 211, 196, T.ink), rect(0, 196, 211, 5, T.accent)], [
      [20, () => topRow(kind, 'FFFFFF')],
      [142, () => [title(t, 76, 'FFFFFF', 130 - sub(subtitle, 27)), gap(16), para('Subtitle', subtitle || '', {}, { color: 'FFFFFF', size: 27 }), gap(4)], VA.BOTTOM],
      [26, () => gap(2)], [60, () => metaRow(meta), VA.BOTTOM]]),
    // colour band down the left third: internal plans, guides, research
    side: ({ kind, title: t, subtitle, meta = [] }) => page([rect(0, 0, 40, 297, T.accent), rect(40, 0, 171, 297, T.pale)], [
      [20, () => para('Small', kind || '', {}, { bold: true, color: T.accent, size: 24 })],
      [120, () => [title(t, 64, undefined, 112 - sub(subtitle)), gap(14), para('Subtitle', subtitle || '')]],
      [112, () => [['', org], ...filled(meta)].filter((x) => x[1]).flatMap(([a, b]) => [a && para('Small', a), para('TableText', b, { spacing: { after: 160, ...lh(17) } }, { bold: true, size: 22 })]), VA.BOTTOM]], { left: 62, right: 20, top: 30 }),
    // squares cropped by the page edge: brochures, introductions, creative proposals
    tiles: ({ kind, title: t, subtitle, meta = [] }) => {
      const s = 42, map = ['..am', '.ipa', 'mapi'], c = { a: T.accent, m: T.mid, p: T.pale, i: T.ink };
      return page(map.flatMap((r, y) => [...r].map((ch, x) => c[ch] && rect(42 + x * s, 171 + y * s, x === 3 ? s + 1 : s, s, c[ch]))).filter(Boolean), [
        [18, () => topRow(kind)],
        [82, () => [title(t, 72, undefined, 76 - sub(subtitle)), gap(12), para('Subtitle', subtitle || '')], VA.BOTTOM], [44, () => metaRow(meta), VA.BOTTOM]]);
    },
    // centred, ruled title and the organisation at the foot: public bodies, regulations, contracts
    official: ({ kind, title: t, subtitle, date }) => page([], [
      [36, () => para('TableText', kind || '', { alignment: AL.CENTER }, { size: 24, color: T.sub })],
      [84, () => grid([W], [new d.TableRow({ children: [cell(title(t, 60, T.accent, 62, { alignment: AL.CENTER }), W, { margins: { top: 420, bottom: 460, left: 100, right: 100, marginUnitType: WT.DXA }, borders: { top: { style: BS.THICK_THIN_SMALL_GAP, size: 24, color: T.accent }, bottom: { style: BS.THIN_THICK_SMALL_GAP, size: 24, color: T.accent }, left: NONE, right: NONE } })] })])],
      [66, () => para('Subtitle', subtitle || '', { alignment: AL.CENTER })],
      [30, () => para('TableText', date || '', { alignment: AL.CENTER }, { size: 28 })],
      [32, () => title(org, 40, undefined, 28, { alignment: AL.CENTER }), VA.BOTTOM]]),
  };
  const toc = ({ levels = '1-2', title: t = '목차' } = {}) => [para('ContentsTitle', t), new d.TableOfContents('목차', { hyperlink: true, headingStyleRange: levels, useAppliedParagraphOutlineLevel: true }), gap(16)];

  // Sections: wrap content that needs another page layout
  const columns = (fn, { gap: g = 420, line: separate = false } = {}) => ({ section: { columns: { count: 2, space: g, separate }, continuous: true }, children: within((W - g) / 2, fn) });
  const landscape = (fn) => ({ section: { landscape: true }, children: within(PAGE.h - MARGIN.left - MARGIN.right, fn) });

  // ---------------------------------------------------------------- save
  // What docx-js has no option for: category names below the plot (not on negative bars), and formulas in the charts' workbooks.
  function finish(buffer) {
    const files = zip.unzipSync(new Uint8Array(buffer)), read = (n) => zip.strFromU8(files[n]), esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    const target = (rels, id) => read(rels).match(new RegExp(`<Relationship [^>]*Id="${id}"[^>]*>`))[0].match(/Target="([^"]+)"/)[1];
    for (const [, name, id] of read('word/document.xml').matchAll(/<wp:docPr [^>]*?name="(차트 \d+)"(?:(?!<wp:docPr ).)*?<c:chart [^>]*r:id="([^"]+)"/gs)) {
      const part = target('word/_rels/document.xml.rels', id).replace(/^\/?(word\/)?/, 'word/'), rels = part.replace('charts/', 'charts/_rels/') + '.rels', xml = read(part);
      files[part] = zip.strToU8(xml.replace('<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>', '<c:spPr><a:noFill/>').replace(/<c:catAx>.*?<\/c:catAx>/gs, (a) => a.replace('<c:tickLblPos val="nextTo"/>', '<c:tickLblPos val="low"/>')
        .replace(/(<a:ln w="9525"[^>]*><a:solidFill>)<a:schemeClr val="tx1">.*?<\/a:schemeClr>/, `$1<a:srgbClr val="${soft}"/>`))); // the zero line, dark enough to see
      if (!sheets[name]) continue;
      const book = 'word/' + target(rels, xml.match(/<c:externalData r:id="([^"]+)"/)[1]).replace('../', ''), wb = zip.unzipSync(files[book]);
      const c = (v, ref) => v == null || v === '' ? '' : typeof v === 'number' ? `<c r="${ref}"><v>${v}</v></c>` : typeof v === 'string' ? `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${esc(v)}</t></is></c>` : `<c r="${ref}"${typeof v.v === 'string' ? ' t="str"' : ''}><f>${esc(v.f)}</f><v>${esc(v.v)}</v></c>`;
      const data = sheets[name].map((row, r) => `<row r="${r + 1}">${row.map((v, i) => c(v, String.fromCharCode(65 + i) + (r + 1))).join('')}</row>`).join('');
      wb['xl/worksheets/sheet1.xml'] = zip.strToU8(`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>${data}</sheetData></worksheet>`);
      files[book] = zip.zipSync(wb);
    }
    return Buffer.from(zip.zipSync(files));
  }
  // save('out.docx', [...body], { footnotes: { 1: '...' }, header: '...', footer: '대외비' })
  async function save(file, body, { footnotes = {}, header = opt.title || '', footer = '' } = {}) {
    const parts = []; let open;
    for (const x of [].concat(body).flat(Infinity).filter(Boolean)) {
      if (x.section) { const before = parts.at(-1)?.section; parts.push({ section: { ...x.section, continuous: x.section.continuous && before && !before.landscape && !before.plain }, children: [].concat(x.children).flat(Infinity).filter(Boolean) }); open = null; } else {
        if (!open) parts.push(open = { section: { continuous: !!parts.at(-1)?.section.columns }, children: [] });
        open.children.push(x);
      }
    }
    const running = (tabAt) => ({
      headers: { default: new d.Header({ children: [new d.Paragraph({ style: 'Header', tabStops: [{ type: 'right', position: tabAt }], children: [new d.TextRun({ text: header }), new d.TextRun({ children: [new d.Tab(), org] })] })] }) },
      footers: { default: new d.Footer({ children: [new d.Paragraph({ style: 'Footer', tabStops: [{ type: 'right', position: tabAt }], children: [new d.TextRun({ text: footer }), new d.TextRun({ children: [new d.Tab(), d.PageNumber.CURRENT], bold: true, size: 18, color: T.ink })] })] }) },
    });
    const empty = () => new d.Paragraph({ style: 'Small', children: [] });
    const sections = parts.map(({ section: s, children }) => ({
      properties: { type: s.continuous ? 'continuous' : 'nextPage', column: s.columns, page: { size: { width: PAGE.w, height: PAGE.h, orientation: s.landscape ? 'landscape' : 'portrait' }, margin: s.margin || MARGIN } },
      ...(s.plain ? { headers: { default: new d.Header({ children: [empty()] }) }, footers: { default: new d.Footer({ children: s.footer || [empty()] }) } } : running(s.landscape ? PAGE.h - MARGIN.left - MARGIN.right : PAGE.w - MARGIN.left - MARGIN.right)),
      // A spacer that no longer fits above a page break would make a blank page, so it is dropped there.
      children: children.filter((x, i) => !(x.spacer && (children[i + 1]?.newPage || (i === children.length - 1 && !(children[i - 1] instanceof d.Table) && i)))),
    }));
    for (const id of notesUsed) if (!(id in footnotes)) { console.warn(`각주 [^${id}]의 내용이 없음: save()의 footnotes에 넣거나 표시를 지울 것`); footnotes = { ...footnotes, [id]: '' }; }
    const notes = Object.fromEntries(Object.entries(footnotes).map(([i, t]) => [i, { children: [para('FootnoteText', ` ${t}`)] }]));
    // Measured with Noto Sans CJK, whose Hangul is as wide as Malgun Gothic's, so the contents page is filled in without another program.
    const noto = ['Regular', 'Bold'].map((x) => `/usr/share/fonts/opentype/noto/NotoSansCJK-${x}.ttc`).filter(fs.existsSync);
    const doc = new d.Document({ title: opt.title, creator: opt.author || org || 'ClawPod', styles, numbering, footnotes: notes, sections, pageNumbers: estimatePageNumbersWith({ guess: true, fonts: noto.map((f) => ({ data: fs.readFileSync(f), name: FONT })) }),
      theme: { name: 'Kit', fonts: { headings: { latin: FONT, eastAsia: FONT }, body: { latin: FONT, eastAsia: FONT } }, colors: { dark2: T.ink, light2: T.pale, accent1: T.accent, accent2: T.mid, accent3: T.mute, accent4: T.bad, accent5: T.sub, accent6: T.rule } } });
    fs.writeFileSync(file, finish(await d.Packer.toBuffer(doc)));
    console.log('wrote', file);
  }

  return { T, docx: d, get W() { return W; }, themes, p, lead, small, h1, h2, h3, appendix, list, table, compare: table, kpis, summary, change, callout, note, split, figure, picture, column, bar, line: lineChart, stack, waterfall, schedule, risks, approval, signatures, chapter, article, letter, attachments, masthead, cover, toc, columns, landscape, gap, pageBreak, save };
};
module.exports.themes = themes;
