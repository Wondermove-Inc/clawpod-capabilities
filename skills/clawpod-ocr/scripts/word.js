// Word files from the reading result, with the word skill's kit. Called by ocr.py: node word.js job.json
// mode word: editable document (장·조·항, tables, signature lines) · side: original | text · report: result report
const fs = require('fs'), path = require('path');
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const kit = require(path.join(__dirname, '../../word/scripts/kit/kit.js'));
const notes = {}; // footnotes of all pages, numbered through
const won = n => Number(n).toLocaleString('ko-KR');

// ── text of the pages → pieces ──────────────────────────────────────────────────────────────────────────
function pieces(pages) {
  const out = [];
  let prevFull;
  for (const p of pages) {
    let table = null;
    const own = {};
    let text = p.text.replace(/^\[\^(\w+)\]: (.*)$/gm, (_, n, t) => { own[n] = t; return ''; });
    text = text.replace(/\[\^(\w+)\]/g, (m, n) => { if (!own[n]) return m; const k = Object.keys(notes).length + 1; notes[k] = own[n]; delete own[n]; return `[^${k}]`; });
    for (const n in own) text += `\n[각주] ${n}) ${own[n]}`; // no mark found in the text: keep it at the foot of its page
    const lines = text.split('\n');
    if (out.length && prevFull === false) out.push({ kind: 'break' }); // the page before ended early: a new page on purpose
    prevFull = p.full;
    lines.forEach((raw, i) => {
      const t = raw.trim();
      if (/^\|.*\|$/.test(t)) {
        if (!table) { out.push(table = { kind: 'table', rows: [] }); const at = (p.tables || []).find(x => x.merged && x.text.split('\n')[0].trim() === t && p.text.includes(x.text)); if (at) table.merged = at.merged; }
        if (!/^\|(\s*:?-+:?\s*\|)+$/.test(t)) table.rows.push(t.slice(1, -1).split(/(?<!\\)\|/).map(c => c.trim()));
        return;
      }
      table = null;
      if (!t) return;
      if (/^[-–—\s]*\d{1,4}(\s*\/\s*\d{1,4})?[-–—\s]*$/.test(t) && (i < 2 || i > lines.length - 4) && pages.length > 1) return; // printed page number
      out.push({ kind: 'line', text: t, page: p.no, center: (p.center || []).includes(t) });
    });
  }
  // a paragraph that runs over the page break
  const joined = [];
  for (const x of out) {
    const last = joined[joined.length - 1];
    if (last && last.kind === 'line' && x.kind === 'line' && x.page === last.page + 1 && last.text.length > 24 && !/[.!?:”"』」)\]]$/.test(last.text) && !/^(제\s?\d|[①-⑳]|\d+[.)]|[가-하][.)]|[-·•※□○#(])/.test(x.text)) {
      last.text += (/[은는이가을를의에로와과도만며고]$/.test(last.text) ? ' ' : '') + x.text; last.page = x.page;
    } else joined.push(x);
  }
  // the same line at the top of every page is a running head: keep the first
  const seen = {};
  joined.forEach(x => { if (x.kind === 'line') seen[x.text] = (seen[x.text] || new Set()).add(x.page); });
  const first = new Set();
  return joined.filter(x => x.kind !== 'line' || seen[x.text].size < 3 || seen[x.text].size < pages.length * .5 || (!first.has(x.text) && first.add(x.text)));
}

function number(c) { return /^[-△▲(]?[₩\\]?\d[\d,]*(\.\d+)?[%)원]?$/.test(c); }

function tableOf(k, x) {
  if (x.merged) return merged(k, x.merged);
  const n = Math.max(...x.rows.map(r => r.length)), rows = x.rows.map(r => [...r, ...Array(n - r.length).fill('')]);
  const head = rows[0], body = rows.slice(1);
  const pairs = head.some(c => /\d{3}/.test(c)) || n === 2 && rows.length > 1; // 항목 | 내용: a form, not a list
  const align = [...Array(n).keys()].map(i => { const v = body.map(r => r[i]).filter(Boolean); return v.length && v.filter(number).length >= .7 * v.length ? 'r' : 'l'; }).join('');
  if (pairs || !body.length) return plain(k, rows);
  return k.table({ head, rows: body.map(r => { const sum = /^(합\s*계|총\s*계|소\s*계|계|쪽\s*계)/.test(r.find(Boolean) || ''); return r.map(c => sum ? { text: c, bold: true } : { text: c }); }), align });
}

function merged(k, rows) { // joined cells as in the original; a head only when it is one
  const { Table, TableRow, TableCell, Paragraph, TextRun, WidthType, BorderStyle, ShadingType, VerticalAlign } = k.docx;
  const cells = rows.map(r => r.map(c => typeof c === 'string' ? { text: c, rowspan: 1, colspan: 1 } : c)), taken = {}, wide = {};
  let n = 0;
  cells.forEach((r, i) => { let c = 0; r.forEach(x => { while (taken[`${i},${c}`]) c++; x.c = c; for (let a = 0; a < x.rowspan; a++) for (let b = 0; b < x.colspan; b++) taken[`${i + a},${c + b}`] = 1; if (x.colspan === 1) wide[c] = Math.max(wide[c] || 4, Math.min(26, ...[Math.max(...x.text.split('\n').map(t => [...t].reduce((s, q) => s + (q > '\u2e80' ? 2 : 1), 0)))])); c += x.colspan; n = Math.max(n, c); }); });
  const u = [...Array(n).keys()].map(i => (wide[i] || 6) + 3), sum = u.reduce((a, c) => a + c), w = u.map(x => Math.round(k.W * x / sum));
  const deep = Math.max(...cells[0].map(x => x.rowspan)), isHead = !cells.slice(0, deep).some(r => r.some(x => /\d{3}/.test(x.text)));
  const b = { style: BorderStyle.SINGLE, size: 4, color: '7F7F7F' }, borders = { top: b, bottom: b, left: b, right: b };
  return [new Table({ width: { size: w.reduce((a, c) => a + c), type: WidthType.DXA }, columnWidths: w, rows: cells.map((r, i) => new TableRow({ cantSplit: true, tableHeader: isHead && i < deep, children: r.map(x => new TableCell({
    rowSpan: x.rowspan, columnSpan: x.colspan, width: { size: w.slice(x.c, x.c + x.colspan).reduce((a, c) => a + c, 0), type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER, margins: { top: 60, bottom: 60, left: 90, right: 90 },
    ...(isHead && i < deep ? { shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'EDEDED' } } : {}),
    children: x.text.split('\n').map(t => new Paragraph({ alignment: isHead && i < deep ? 'center' : number(t) ? 'right' : 'left', children: [new TextRun({ text: t, bold: isHead && i < deep || /^(합\s*계|총\s*계|소\s*계)/.test((r[0] || {}).text || '') })] })) })) })) }), k.gap(8)];
}

function plain(k, rows) { // label | value forms keep all borders
  const { Table, TableRow, TableCell, Paragraph, TextRun, WidthType, BorderStyle, ShadingType, VerticalAlign } = k.docx;
  const n = rows[0].length, W = k.W, even = n === 2 || n === 4, label = n === 2 ? .24 : .16;
  const wide = [...Array(n).keys()].map(i => Math.max(4, Math.min(24, ...[Math.max(...rows.map(r => [...r[i]].reduce((a, c) => a + (c > '\u2e80' ? 2 : 1), 0)))])) + 3), sum = wide.reduce((a, c) => a + c);
  const w = wide.map((x, i) => Math.round(even ? W * (i % 2 ? 2 / n - label : label) : W * x / sum));
  const b = { style: BorderStyle.SINGLE, size: 4, color: '7F7F7F' }, borders = { top: b, bottom: b, left: b, right: b };
  return [new Table({ width: { size: w.reduce((a, c) => a + c), type: WidthType.DXA }, columnWidths: w, rows: rows.map(r => new TableRow({ cantSplit: true, children: r.map((c, i) => new TableCell({ width: { size: w[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER, margins: { top: 70, bottom: 70, left: 110, right: 110 }, ...(!even || i % 2 ? {} : { shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'F2F2F2' } }), children: [new Paragraph({ children: [new TextRun({ text: c, bold: false })] })] })) })) }), k.gap(8)];
}

function document(k, job) {
  const { Paragraph, TextRun } = k.docx, X = pieces(job.pages), body = [];
  const P = (text, o = {}) => new Paragraph({ spacing: { after: 110, line: 330 }, ...o, children: rich(text, o.run) });
  const rich = (t, run = {}) => t.split(/(\*\*[^*]+\*\*|\[\^\d+\])/).filter(Boolean).map(s => /^\[\^/.test(s) ? new k.docx.FootnoteReferenceRun(+s.slice(2, -1)) : /^\*\*/.test(s) ? new TextRun({ ...run, text: s.slice(2, -2), bold: true }) : new TextRun({ ...run, text: s }));
  const names = X.filter(x => x.kind === 'line').map(x => x.text), articles = names.map(t => /^제\s?(\d+)\s?조(?!의)/.exec(t)).filter(Boolean).map(m => +m[1]);
  let i = 0, party = false;
  if (X[0] && X[0].kind === 'line' && X[0].text.replace(/^# /, '').length <= 34 && !/[.:|]$/.test(X[0].text)) {
    body.push(new Paragraph({ style: 'Title', alignment: 'center', spacing: { before: 120, after: 320 }, children: [new TextRun({ text: X[0].text.replace(/^# /, ''), size: 40 })] })); i = 1;
  }
  for (; i < X.length; i++) {
    const x = X[i];
    if (x.kind === 'break') { if (i < X.length - 1) body.push(k.pageBreak()); party = false; const y = X[i + 1];
      if (y && y.kind === 'line' && y.center && y.text.length <= 34) { body.push(new Paragraph({ style: 'Title', alignment: 'center', spacing: { before: 120, after: 280 }, children: [new TextRun({ text: y.text, size: 36 })] })); i++; } continue; }
    if (x.kind === 'table') { body.push(tableOf(k, x)); party = false; continue; }
    const t = x.text, next = X[i + 1];
    let m;
    if ((m = /^#{1,3} (.*)/.exec(t))) body.push((/^###/.test(t) ? k.h3 : /^##/.test(t) ? k.h2 : k.h1)(m[1], { number: false }));
    else if (/^제\s?\d+\s?[장절편]/.test(t) && t.length < 40) body.push(new Paragraph({ heading: 'Heading1', alignment: 'center', keepNext: true, spacing: { before: 360, after: 180 }, children: rich(t, { bold: true }) }));
    else if ((m = /^(제\s?\d+\s?조(?:의\s?\d+)?\s*(?:[(（\[][^)）\]]{1,40}[)）\]])?)\s*(.*)$/.exec(t))) { // typed numbers: they must stay the original's
      if (m[2] && !/^[①-⑳]/.test(m[2])) body.push(new Paragraph({ style: 'Article', spacing: { before: 220, after: 60 }, keepNext: true, children: rich(m[1]) }), P(m[2]));
      else { body.push(new Paragraph({ style: 'Article', spacing: { before: 220, after: 60 }, keepNext: true, children: rich(m[1]) })); if (m[2]) body.push(hang(m[2])); }
    } else if (/^\d{1,2}(\.\d{1,2})?\.?\s[^:.,다]{2,16}$/.test(t) && next && next.kind === 'line' && !/^\d{1,2}[.)]/.test(next.text)) body.push(k.h2(t, { number: false })); // 1. 서론
    else if (/^([①-⑳]|\d{1,2}[.)]\s|[가-하][.)]\s|[-·•※□○●☐☑]\s?)/.test(t)) body.push(hang(t));
    else if (/^\d{4}\s?[년.]\s?\d{1,2}\s?[월.]\s?\d{1,2}\s?[일.]?$/.test(t)) body.push(P(t, { alignment: 'center', spacing: { before: 360, after: 260 } }));
    else if (/\((인|서명|직인|날인|印)\)\s*$/.test(t) || /(대표|성명|이사).*\(.{0,2}\)\s*$/.test(t)) { body.push(sign(t)); party = true; continue; }
    else if (/^\[각주\] /.test(t)) body.push(P(t.slice(5), { run: { size: 16 }, spacing: { before: 60, after: 40 } }));
    else if (party && t.length < 60 && !/[.다]$/.test(t)) { body.push(P(t, { indent: { left: Math.round(k.W * .16) }, spacing: { after: 60, line: 300 } })); continue; }
    else body.push(P(t, { keepNext: !!next && next.kind === 'table', ...(x.center ? { alignment: 'center', spacing: { before: 160, after: 160, line: 330 } } : {}) }));
  }
  function hang(t) {
    const m = /^([①-⑳]|\d{1,2}[.)]|[가-하][.)]|[-·•※□○●☐☑])\s*(.*)$/.exec(t), deep = /^\d/.test(m[1]) ? 720 : /^[가-하]/.test(m[1]) ? 1080 : 360;
    return new Paragraph({ spacing: { after: 90, line: 330 }, indent: { left: deep, hanging: 360 }, tabStops: [{ type: 'left', position: deep }], children: [new TextRun(m[1] + '\t'), ...rich(m[2])] });
  }
  function sign(t) { // 갑  주식회사 …  대표이사 …        (인)
    const m = /^(.*?)\s*(\([^()]{0,2}\))\s*$/.exec(t);
    return new Paragraph({ keepLines: true, spacing: { before: 200, after: 200 }, indent: { left: Math.round(k.W * .12) }, tabStops: [{ type: 'right', position: Math.round(k.W * .92) }], children: [...rich(m[1]), new TextRun('\t' + m[2])] });
  }
  return body;
}

function sideBySide(k, job) {
  const { Table, TableRow, TableCell, Paragraph, TextRun, ImageRun, WidthType, BorderStyle } = k.docx;
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, rule = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF' };
  return [k.landscape(() => job.pages.flatMap((p, i) => {
    const w = [Math.round(k.W * .47), Math.round(k.W * .53)], maxW = w[0] / 15 - 14, maxH = 500, s = p.image ? Math.min(maxW / p.w, maxH / p.h) : 0;
    const left = p.image ? [new Paragraph({ children: [new ImageRun({ type: 'jpg', data: fs.readFileSync(p.image), transformation: { width: Math.round(p.w * s), height: Math.round(p.h * s) }, altText: { title: `원본 ${p.no}쪽`, name: `p${p.no}`, description: `원본 ${p.no}쪽` } })] })] : [new Paragraph('')];
    const long = p.text.length > 1500, size = p.text.length > 2600 ? 14 : long ? 16 : 18;
    const right = p.text.split('\n').filter(t => t.trim() && !/^\|(\s*-+\s*\|)+$/.test(t)).map(t => t.replace(/^\[\^(\w+)\]: /, '$1) ').replace(/\[\^(\w+)\]/g, ' $1)')).map(t => new Paragraph({ spacing: { after: 60, line: 280 }, children: [new TextRun({ text: t.replace(/^\|\s*|\s*\|$/g, '').replace(/\s*\|\s*/g, '   ').replace(/^#+ /, ''), size })] }));
    const cell = (c, n, b) => new TableCell({ width: { size: w[n], type: WidthType.DXA }, margins: { top: 60, bottom: 60, left: n ? 240 : 0, right: 60 }, borders: { top: none, bottom: none, right: none, left: b }, children: c });
    return [new Paragraph({ pageBreakBefore: i > 0, spacing: { after: 100 }, children: [new TextRun({ text: `${job.title}  ${p.no}쪽`, bold: true, size: 20 }), new TextRun({ text: '   왼쪽 원본, 오른쪽 읽은 글', size: 16, color: '666666' })] }),
      new Table({ width: { size: w[0] + w[1], type: WidthType.DXA }, columnWidths: w, borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none }, rows: [new TableRow({ children: [cell(left, 0, none), cell(right, 1, rule)] })] })];
  }))];
}

function report(k, job) {
  const r = job.report, c = r.count, all = Object.values(c).reduce((a, n) => a + n, 0), body = [];
  const bad = r.notes.filter(n => !/같음$/.test(n)), good = r.notes.length - bad.length, R = r.receipts;
  const told = R ? `영수증 ${R.used}장, 모두 ${won(R.total)}원` : r.tables.length ? `${r.pages}쪽에서 표 ${r.tables.length}개, ${won(r.tables.reduce((a, t) => a + t.rows, 0))}행을 읽었다` : `${r.pages}쪽을 읽었다`;
  const state = r.open ? `${r.open}군데는 원본을 보고 정해야 한다` : '남은 확인 사항은 없다';
  body.push(k.masthead({ kind: '읽기 결과 보고', title: job.title, meta: [['원본', r.files.length > 3 ? `${r.files.slice(0, 2).join(', ')} 외 ${r.files.length - 2}개` : r.files.join(', ')], ['분량', `${r.pages}쪽${r.empty.length ? ` (빈 쪽 ${r.empty.join(', ')})` : ''}`], ['작성', new Date().toLocaleDateString('ko-KR')]] }));
  body.push(k.summary({ label: '결과', message: `${told}. ${state}.`, points: [
    ...(good ? [['맞는 합계', `원본에 적힌 합계 ${good}개가 줄을 더한 값과 같다.`]] : []),
    ...(bad.length ? [['안 맞는 합계', bad.slice(0, 3).join(' ')]] : []),
    ...(r.receipt_notes.length ? [['영수증', `${r.receipt_notes.length}건에 살펴볼 점이 있다(아래 표).`]] : []),
    ['고친 곳', r.fixes.length ? `원본 그림을 보고 ${r.fixes.length}군데를 바로잡았다.` : '바로잡은 곳이 없다.']] }));
  if (R) {
    const part = (title, name, rows) => k.table({ title, unit: '원', head: [name, '장수', '금액', '비중'], align: 'lrrr', widths: [46, 14, 24, 16], total: true, rows: [...rows.map(([a, v, n]) => [String(a), n, v, R.total ? `${(100 * v / R.total).toFixed(0)}%` : '']), ['합계', rows.reduce((s, x) => s + x[2], 0), rows.reduce((s, x) => s + x[1], 0), '100%']] });
    const top = R.kinds[0];
    body.push(k.h1(top && R.total ? `${top[0]}가 ${(100 * top[1] / R.total).toFixed(0)}%를 차지한다`.replace(/([가-힣])가 /, (m, ch) => ch + ((ch.charCodeAt(0) - 0xac00) % 28 ? '이 ' : '가 ')) : '지출 내역', { number: false }));
    body.push(part('계정별', '계정', R.kinds));
    if (R.months.length > 1) body.push(part('월별', '월', R.months));
    if (R.shops.length > 2) body.push(k.table({ title: '많이 쓴 곳', unit: '원', head: ['가맹점', '장수', '금액'], align: 'lrr', widths: [60, 14, 26], rows: R.shops.map(([a, v, n]) => [a, n, v]) }));
    if (r.receipt_notes.length) body.push(k.table({ title: '살펴볼 영수증', head: ['내용'], rows: r.receipt_notes.slice(0, 25).map(n => [n]), align: 'l' }));
  }
  if (r.tables.length && !R) {
    body.push(k.h1('읽은 표', { number: false }));
    body.push(k.table({ head: ['표', '열', '행', '맞춰 본 계산'], align: 'llrl', widths: [8, 40, 10, 42], rows: r.tables.map((t, i) => [String(i + 1), t.head.join(', '), t.rows, t.formulas.join(', ') || '계산할 열이 없음']) }));
    if (bad.length) body.push(k.table({ title: '맞지 않는 합계', head: ['내용'], align: 'l', rows: bad.slice(0, 25).map(n => [n]) }));
  }
  if (r.spots.length) {
    const { Paragraph, ImageRun, TextRun } = k.docx;
    body.push(k.h1(`확인할 곳 ${r.open}군데`, { number: false }));
    r.spots.forEach(s => {
      const f = Math.min(k.W / 15 / s.w, 1);
      body.push(new Paragraph({ keepNext: true, spacing: { before: 200, after: 60 }, children: [new TextRun({ text: `${s.no}번  `, bold: true, color: 'B3261E' }), new TextRun({ text: s.text, bold: true }), new TextRun({ text: `   ${s.page}쪽`, color: '666666' })] }),
        new Paragraph({ keepNext: true, spacing: { after: 60 }, children: [new ImageRun({ type: 'jpg', data: fs.readFileSync(s.image), transformation: { width: Math.round(s.w * f), height: Math.round(s.h * f) }, altText: { title: `${s.no}번 자리`, name: `s${s.no}`, description: s.text } })] }),
        new Paragraph({ spacing: { after: 120 }, children: [new TextRun({ text: s.why + (s.other && s.other.replace(/\s/g, '') !== s.text.replace(/\s/g, '') ? `. 다른 후보: ${s.other}` : ''), size: 18 })] }));
    });
    if (r.open > r.spots.length) body.push(k.p(`나머지 ${r.open - r.spots.length}군데는 ‘확인할 곳’ 파일에 있다.`));
  }
  if (r.fixes.length) body.push(k.h1('바로잡은 곳', { number: false }), k.table({ head: ['자리', '처음 읽은 값', '고친 값'], widths: [20, 40, 40], align: 'lll', rows: r.fixes.map(f => [f.where.replace(/^(\d+)-(\d+)/, '$1쪽 $2번째'), f.old || '(없음)', f.new]) }));
  const pct = n => all ? `${won(n || 0)}칸(${(100 * (n || 0) / all).toFixed(0)}%)` : '0칸';
  body.push(k.h1('읽은 방법과 한계', { number: false }), k.p(`${r.layer === r.pages ? 'PDF에 들어 있는 글을 그대로 썼다.' : `서로 다른 프로그램이 각 줄을 두 번 이상(숫자와 코드는 세 번) 따로 읽고, 다르게 읽은 자리와 계산이 맞지 않는 자리만 원본을 확대해 다시 보았다. 따로 읽은 결과가 모두 같은 자리 ${pct(c.agree)}, 글자 하나쯤 달랐지만 그대로 둔 자리 ${pct(c.loose)}, ${c.single ? `한 프로그램만 읽어 견주지 못한 자리 ${pct(c.single)}, ` : ''}합계나 계산으로 확인한 자리 ${pct(c.sum)}, 그림을 열어 눈으로 확인한 자리 ${pct((c.eye || 0) + (c.same || 0))}, 아직 정하지 못한 자리 ${pct(c.open)}이다. 모든 프로그램이 똑같이 잘못 읽은 글자는 이 방법으로 드러나지 않으므로, 금액·계좌·이름처럼 틀리면 안 되는 값은 쓰기 전에 원본과 한 번 더 맞춰 본다.`}`));
  return body;
}

const law = job.pages.some(p => /^제\s?\d+\s?조/m.test(p.text));
const k = kit({ theme: job.mode === 'report' ? 'cobalt' : 'mono', title: job.mode === 'report' ? `${job.title} 읽기 결과` : job.title, numbered: false });
const body = job.mode === 'word' ? document(k, job) : job.mode === 'side' ? sideBySide(k, job) : report(k, job);
Promise.resolve(k.save(job.out, body, job.mode === 'word' ? { header: '', footnotes: notes } : {})).catch(e => { console.error(e); process.exit(1); });
