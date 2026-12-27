// Data in: outlines and link lists written by hand, tables, SQL, Mermaid, PlantUML, draw.io, Excalidraw, colours of a logo or template.
const fs = require('fs');

/** A formula such as "매출 = 가격 x 수량" stays whole.
 *  One entry: "id = Name | second | third {icon:truck, focus}" . (Name) start/end, <Name> decision, *Name focus. */
function entry(line) {
  let s = line.trim(); const o = {}; const m = /\s*\{([^{}]*)\}\s*$/.exec(s);
  if (m) { s = s.slice(0, m.index); for (const part of m[1].split(/[,;]\s*|\s+(?=[\w가-힣]+:)/)) { const p = part.trim(); if (!p) continue; const k = p.indexOf(':'); if (k < 0) o[p] = true; else { const v = p.slice(k + 1).trim(); o[p.slice(0, k).trim()] = /^-?\d+(\.\d+)?$/.test(v) ? +v : v; } } }
  const cells = s.split(/\s*\|\s*/); let head = cells.shift().trim(), id; const e = /^([^=<(]+?)\s=\s(.+)$/.exec(head); if (e && !/\S\s+[x×*÷+/%]\s+\S/.test(e[2])) { id = e[1].trim(); head = e[2].trim(); }
  if (/^\*(?!\*)/.test(head)) { o.focus = true; head = head.slice(1).trim(); }
  let shape; if (/^\([^()]*\)$/.test(head)) { shape = 'end'; head = head.slice(1, -1); } else if (/^<[^<>]*>$/.test(head)) { shape = 'decision'; head = head.slice(1, -1); } else if (/^\[[^[\]]*\]$/.test(head)) head = head.slice(1, -1);
  return { id: id || head.replace(/\\n/g, ' '), label: head.replace(/\\n/g, '\n'), cells: cells.map((c) => c.trim()), shape, ...o };
}
/** A line that is a remark: '// …' or '# …' with a space; '#1 공장' is a name. */
const COMMENT = /^\s*(\/\/|#\s)/;
/** Indented text -> tree [{ id, label, cells, …, children }]. Also takes ready arrays of { label, children }. */
function outline(text) {
  if (Array.isArray(text) && typeof text[0] !== 'string') { const fix = (n) => (typeof n === 'string' ? { ...entry(n), children: [] } : { id: n.id || n.label, ...n, cells: n.cells || [], children: (n.children || []).map(fix) }); return text.map(fix); }
  const lines = (Array.isArray(text) ? text : String(text).split('\n')).filter((l) => l.trim() && !COMMENT.test(l)), root = { children: [] }, stack = [[-1, root]], ids = new Map();
  for (const l of lines) {
    const ind = l.replace(/\t/g, '  ').search(/\S/), n = { ...entry(l), children: [] }; while (stack[stack.length - 1][0] >= ind) stack.pop(); const up = stack[stack.length - 1][1];
    if (ids.has(n.id)) { const k = up.label ? `${up.id}/${n.id}` : `${n.id} ${ids.get(n.id) + 1}`; ids.set(n.id, ids.get(n.id) + 1); n.id = k; } else ids.set(n.id, 1);
    n.up = up.id; up.children.push(n); stack.push([ind, n]);
  }
  return root.children;
}
/** Links whose ends are the boxes of a source. id: Map name -> value. An end that isn't written quite alike is found all the same; a line to nothing is left out and named. */
function join(S, edges, id, where) {
  const tight = (t) => String(t).replace(/[\s()<>[\]·,.]/g, '').toLowerCase(), keys = [...id.keys()], find = (t) => { if (id.has(t)) return t; const k = tight(t), same = keys.filter((q) => tight(q) === k); if (same.length) return same[0]; const part = k.length > 1 ? keys.filter((q) => tight(q).includes(k)) : []; return new Set(part.map((q) => id.get(q))).size === 1 ? part[0] : undefined; };
  return edges.flatMap((e) => { const r = { ...e }; for (const k of ['a', 'b']) { const f = find(e[k]); if (f === undefined) { S.say(`'${e[k]}'이(가) ${where}에 없어 '${e.a} → ${e.b}' 선을 그리지 못했습니다. 있는 이름: ${keys.slice(0, 30).join(', ')}`); return []; } r[k] = id.get(f); } return [r]; });
}
const flat = (tree) => tree.flatMap((n) => [n, ...flat(n.children || [])]);
/** "a > b > c: label" lines. > side line, => main line, ..> dashed, <> both ways, -- plain; the operators need spaces around them. */
function links(text) {
  if (!text) return []; if (Array.isArray(text) && typeof text[0] === 'object') return text;
  const out = [], OP = /\s+(=>|\.\.>|-->|->|<=>|<->|<>|>|--|\.\.|→|⇒|↔)\s+/;
  for (let l of (Array.isArray(text) ? text : String(text).split('\n'))) {
    l = l.trim(); if (!l || COMMENT.test(l)) continue; let label; const m = /:\s+(.+)$/.exec(l) || /:([^:\s>][^>]*)$/.exec(l); if (m) { label = m[1].trim(); l = l.slice(0, m.index).trim(); }
    let color; if (label) { const c = /\s*\{([\w#]+)\}$/.exec(label); if (c) { color = c[1]; label = label.slice(0, c.index); } }
    const p = l.split(OP); for (let i = 0; i + 2 < p.length; i += 2) for (const a of p[i].split(/\s*,\s*/)) for (const b of p[i + 2].split(/\s*,\s*/)) { const op = p[i + 1]; out.push({ a: a.trim(), b: b.trim(), label: i + 4 > p.length ? label : undefined, color, main: /^(=>|⇒|<=>)$/.test(op), dash: /\.\./.test(op) || undefined, both: /^(<>|<->|<=>|↔)$/.test(op) || undefined, plain: /^(--|\.\.)$/.test(op) || undefined }); }
  }
  return out;
}
/** The number in a cell that says how many: '12', '약 10명', '8~10', '3.5', '정원 10 / 현원 8' -> { v: first number, pure, text }; null when the cell says something else. */
function headcount(cell) {
  const c = String(cell ?? '').trim(); if (!/\d/.test(c) || /^\d{2,4}-\d{3,4}-\d{4}$/.test(c) || /^(19|20)\d\d\s*[.\-/]\s*\d{1,2}/.test(c)) return null;
  if (c.replace(/약|총|정원|현원|현재|예정|최대|최소|내외|이상|이하|미만|여|명|인|석|계|T\.?O\.?|FTE|[\d,.\s~∼\-–+/()]/gi, '')) return null;
  const v = parseFloat(/-?\d[\d,]*(\.\d+)?/.exec(c)[0].replace(/,/g, '')); return { v: v < 0 ? null : v, pure: /^\d[\d,]*\s*(명|인)?$/.test(c), text: c };
}
/** Text of a file in UTF-8, UTF-16 or CP949 (Korean Excel). */
function text(file) {
  const b = fs.readFileSync(file); if ((b[0] === 0xff && b[1] === 0xfe) || (b[0] === 0xfe && b[1] === 0xff)) return new TextDecoder(b[0] === 0xff ? 'utf-16le' : 'utf-16be').decode(b).replace(/^\ufeff/, '');
  try { return new TextDecoder('utf-8', { fatal: true }).decode(b).replace(/^\ufeff/, ''); } catch { /* CP949; Node's own euc-kr lacks some 8,800 syllables such as 똠 or 뷁 */ }
  for (const [c, a] of [['iconv', ['-f', 'CP949', '-t', 'UTF-8']], ['python3', ['-I', '-c', "import sys;sys.stdout.buffer.write(sys.stdin.buffer.read().decode('cp949','replace').encode())"]]]) try { return require('./files.js').run(c, a, { input: b }); } catch { /* the next one */ }
  return new TextDecoder('euc-kr').decode(b);
}
const KNOWN = /^(회사|부문|본부|실|센터|담당|부서|부|팀|파트|그룹|소속|조직|상위|이름|성명|책임자|직책|직위|직급|인원|사번|전화|연락처|name|title|team|division)/i;
/** Rows of a csv, tsv or xlsx file as objects by the names in the heading row. sheet: name or number; without it the first visible sheet. */
function table(file, sheet) {
  let rows, down = false;
  if (/\.xls[xm]$/i.test(file)) {
    // merged cells give their value to every row they cover; whole numbers and dates are written as people read them
    rows = JSON.parse(require('./files.js').run('python3', ['-I', '-c', `import sys,json,datetime,openpyxl
b=openpyxl.load_workbook(sys.argv[1],data_only=True);s=sys.argv[2]
v=[w for w in b.worksheets if w.sheet_state=='visible'] or b.worksheets
w=b[s] if s in b.sheetnames else v[int(s) if s.isdigit() and int(s)<len(v) else 0]
m={}
for r in w.merged_cells.ranges:
  for y in range(r.min_row,r.max_row+1): m[(y,r.min_col)]=w.cell(r.min_row,r.min_col).value
def t(v):
  if v is None: return ""
  if isinstance(v,datetime.datetime): return v.strftime('%Y-%m-%d' if v.time()==datetime.time(0) else '%Y-%m-%d %H:%M')
  if isinstance(v,float) and v.is_integer(): return str(int(v))
  return str(v)
print(json.dumps([[t(m.get((c.row,c.column),c.value)) for c in r] for r in w.iter_rows()],ensure_ascii=False))`, file, String(sheet ?? '')]));
  } else { const t = text(file), first = t.split('\n').slice(0, 5).join('\n'), d = /\.tsv$/i.test(file) || (first.match(/\t/g) || []).length > (first.match(/,/g) || []).length ? '\t' : (first.match(/;/g) || []).length > (first.match(/,/g) || []).length ? ';' : ','; rows = [[]]; let c = '', q = false; for (let i = 0; i < t.length; i++) { const ch = t[i]; if (q) { if (ch === '"') { if (t[i + 1] === '"') { c += '"'; i++; } else q = false; } else c += ch; } else if (ch === '"') q = true; else if (ch === d) { rows[rows.length - 1].push(c); c = ''; } else if (ch === '\n') { rows[rows.length - 1].push(c); rows.push([]); c = ''; } else if (ch !== '\r') c += ch; } rows[rows.length - 1].push(c); down = true; }
  rows = rows.filter((r) => r.some((c) => String(c).trim())); const tight = (h) => String(h).replace(/\s+/g, '');
  // a title above the heading is passed over
  const at = Math.max(0, rows.slice(0, 10).findIndex((r) => r.filter((c) => KNOWN.test(tight(c))).length > 1)), used = {}, head = rows[at].map((h) => { const k = String(h).replace(/\s+/g, ' ').trim(); used[k] = (used[k] || 0) + 1; return used[k] > 1 ? `${k} ${used[k]}` : k; });
  const out = rows.slice(at + 1).map((r) => Object.fromEntries(head.map((h, i) => [h, String(r[i] ?? '').trim()]))); Object.defineProperty(out, 'down', { value: down }); return out;
}
const HEAD = /(팀장|본부장|실장|센터장|소장|원장|부문장|그룹장|파트장|지점장|점장|공장장|단장|국장|처장|관장|교장|대표|대표이사|사장|책임자|반장|리더|head|lead|manager)$/i, BOSS = /대표|회장|사장|이사장|원장|총장|CEO/i;
/** A list of people -> the source of an org chart. Two forms are understood by their columns:
 *  one row per person with units from large to small (본부, 팀, 이름, 직책), counted by the kit; or one row per unit with its upper unit (조직, 상위조직, 책임자, 인원).
 *  o: { levels: ['본부','팀'], name: '이름', title: '직책', unit: '조직', up: '상위조직', count: '인원', top: '대표이사 | 김도현' } for other column names. What was not clear stands in .notes and is printed by draw(). */
function people(rows, o = {}) {
  if (typeof rows === 'string') rows = table(rows, o.sheet); const cols = Object.keys(rows[0] || {}), find = (re) => cols.find((c) => re.test(c.replace(/\s+/g, ''))), up = o.up || find(/^(상위|소속상위|보고|manager)/i), unit = o.unit || find(/^(조직|부서|조직명|부서명|팀명|unit)$/i), name = o.name || find(/^(이름|성명|책임자|부서장|담당자|name)/i), title = o.title || find(/^(직책|직위|직급|title|role)/i), count = o.count || find(/(인원|명수|현원|headcount)/i), notes = [];
  const give = (tree) => { Object.defineProperty(tree, 'notes', { value: notes }); return tree; }, twice = new Set();
  if (up && unit) {
    const nodes = rows.map((r) => ({ label: r[unit], cells: [r[name], r[count]].filter(Boolean), children: [], up: r[up] })).filter((n) => n.label), by = new Map(); nodes.forEach((n, i) => { n.i = i; if (!by.has(n.label)) by.set(n.label, []); by.get(n.label).push(n); }); for (const [k, l] of by) if (l.length > 1) twice.add(k);
    const roots = []; for (const n of nodes) { const l = by.get(n.up) || [], p = [...l].reverse().find((q) => q.i < n.i) || l[0]; if (p && p !== n) { p.children.push(n); n.parent = p; } else { roots.push(n); if (n.up && !p) n.lost = true; } }
    const seen = new Set(), walk = (n) => { if (seen.has(n)) return; seen.add(n); n.children.forEach(walk); }; roots.forEach(walk);
    for (const n of nodes) if (!seen.has(n)) { notes.push(`'${n.label}'과(와) '${n.up}'이(가) 서로를 상위로 가리켜 맨 위에 두었습니다.`); if (n.parent) n.parent.children = n.parent.children.filter((q) => q !== n); roots.push(n); walk(n); }
    const lost = roots.filter((n) => n.lost), names = [...new Set(lost.map((n) => n.up))]; if (lost.length) notes.push(`목록에 없는 상위 조직: ${names.join(', ')}${names.length === 1 && lost.length === roots.length ? ' (맨 위 칸으로 넣었습니다)' : ''}`);
    const tree = names.length === 1 && lost.length === roots.length ? [{ label: names[0], cells: [], children: roots }] : roots; if (twice.size) notes.push(`같은 이름의 조직이 여럿입니다: ${[...twice].join(', ')}. 바로 위에 적힌 것의 아래로 보았습니다.`);
    for (const n of nodes) for (const q of ['parent', 'up', 'i', 'lost']) delete n[q];
    notes.push(`명단 ${rows.length}행에서 조직 ${nodes.length}개를 그렸습니다.`); return give(tree);
  }
  const levels = o.levels || cols.filter((c) => /^(회사|부문|본부|실|센터|담당|부서|부|팀|파트|그룹|소속|division|team)/i.test(c.replace(/\s+/g, '')) && ![name, title, count].includes(c)); if (!levels.length) throw new Error(`조직 단계 열을 찾지 못했습니다. 열: ${cols.join(', ')}. levels: ['본부', '팀'] 처럼 알려 주세요.`);
  // a file saved from merged cells names the upper unit only once: more gaps than names mean the same as above
  if (rows.down) levels.slice(0, -1).forEach((l, i) => { const deep = rows.filter((r) => levels.slice(i + 1).some((k) => r[k])), gaps = deep.filter((r) => !r[l]); if (gaps.length > deep.length / 2 && deep[0]?.[l]) { let last = ''; for (const r of rows) { if (r[l]) last = r[l]; else if (levels.slice(i + 1).some((k) => r[k])) r[l] = last; } notes.push(`'${l}' 열이 빈 ${gaps.length}행은 바로 위 행의 ${l}로 보았습니다.`); } });
  const root = { children: [], map: new Map() }, single = []; let drawn = 0, odd = 0;
  for (const r of rows) {
    let at = root; const path = levels.map((l) => r[l]).filter(Boolean); if (!path.length) { if (r[name] || r[title]) single.push(r); continue; } drawn++;
    for (const p of path) { if (!at.map.has(p)) { const n = { label: p, children: [], map: new Map(), n: 0 }; at.map.set(p, n); at.children.push(n); } at = at.map.get(p); }
    if (count) { const c = headcount(r[count]); if (c && c.v != null && c.pure) at.n += c.v; else if (r[count]) { at.words = r[count]; if (!c || c.v == null) odd++; } } else at.n += 1;
    if (title ? HEAD.test(r[title]) && !at.lead : !at.lead && count) at.lead = [r[name], title && r[title]].filter(Boolean).join(' ');
  }
  const boss = single.find((r) => BOSS.test(r[title] || '')) || (o.top ? null : single[0]), aside = single.filter((r) => r !== boss), add = (n) => n.n + n.children.reduce((a, k) => a + add(k), 0), vague = (n) => n.words || n.children.some(vague);
  const done = (n) => ({ label: n.label, cells: [n.lead, n.words || (vague(n) ? '' : add(n) ? String(add(n)) : '')].filter(Boolean), children: n.children.map(done) });
  const [t] = outline(o.top || (boss ? [boss[title], boss[name]].filter(Boolean).join(' | ') : '대표이사')), beside = aside.length > 6 ? [{ label: '대표 직속', cells: [aside.map((r) => r[name]).filter(Boolean).join(', '), String(aside.length)], children: [], staff: true }] : aside.map((r) => ({ label: r[title] || r[name], cells: r[title] ? [r[name]].filter(Boolean) : [], children: [], staff: true }));
  if (odd) notes.push(`인원을 숫자로 읽을 수 없는 칸이 ${odd}개 있어 합계에 넣지 않았습니다.`);
  notes.push(count ? `명단 ${rows.length}행 중 ${drawn + single.length}행을 그렸습니다.` : `명단 ${rows.length}행 중 ${drawn + single.length}명을 그렸습니다${drawn + single.length < rows.length ? ' (나머지 행에는 소속도 이름도 없습니다)' : ''}.`);
  return give([{ ...t, plus: count ? 0 : single.length, children: [...t.children, ...beside, ...root.children.map(done)] }]);
}
/** Leading colours of a logo (svg, png, jpg) or of a PowerPoint file's theme, strongest first. */
function colours(file) {
  const { hex6, lab } = require('./theme.js'), files = require('./files.js'); let list = [];
  if (/\.(pptx|potx|thmx)$/i.test(file)) { const z = files.unzip(fs.readFileSync(file), /theme\/theme1\.xml$/), x = String(Object.values(z)[0] || ''); list = [1, 2, 3, 4, 5, 6].map((i) => (new RegExp(`<a:accent${i}>.*?(?:val|lastClr)="([0-9A-Fa-f]{6})"`, 's').exec(x) || [])[1]).filter(Boolean).map((c) => [hex6(c), 1]).slice(0, 1); }
  else if (/\.svg$/i.test(file)) { const n = {}; for (const m of fs.readFileSync(file, 'utf8').matchAll(/(?:fill|stroke|stop-color)\s*[:=]\s*["']?(#[0-9a-fA-F]{3,6})\b/g)) { const c = hex6(m[1]); if (c) n[c] = (n[c] || 0) + 1; } list = Object.entries(n); }
  else { const out = files.run('convert', [`${file}[0]`, '-resize', '200x200', '-background', 'white', '-alpha', 'remove', '-colors', '12', '-depth', '8', '-format', '%c', 'histogram:info:-']); for (const m of out.matchAll(/(\d+):.*?#([0-9A-F]{6})/g)) list.push(['#' + m[2], +m[1]]); }
  const vivid = (c) => { const [, a, b] = lab(c); return Math.hypot(a, b); }; const good = list.filter(([c]) => vivid(c) > 0.05).sort((p, q) => q[1] * vivid(q[0]) - p[1] * vivid(p[0])); return good.length ? [good[0][0]] : list.length ? ['#1B1B1B'] : [];
}
module.exports = { table, people, colours, headcount, entry, outline, flat, links, join, COMMENT };
