// Notes about videos: one script in, DOCX + PDF (+ XLSX) out. Details, lengths and links come from the folders that yt.py made.
//   const v = require('<skill>/kit/video.js')({ video: 'yt/RaskWhy5pYE', theme: 'pine', title: '문서 이름', org: '작성 조직' });
//   v.save('out/이름', [v.brief({...}), v.outline([...]), v.h1('...'), v.p('문장 [12:30]'), v.scene({ at: '15:06', caption: '...' }), v.quote({...}), v.about()], { clips: [...] });
// Several videos: video: { jul: 'yt/ID1', nov: 'yt/ID2' }, tag: { jul: '7월', nov: '11월' }, and [jul 12:30] in the text.
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process');
const kit = require('./doc.js');

const sec = (t) => typeof t === 'number' ? t : String(t).split(':').reduce((a, b) => a * 60 + Number(b), 0);
const clock = (t) => { t = Math.floor(t); const h = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), s = String(t % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`; };
const span = (t) => { const m = Math.round(t / 60); return m < 1 ? `${Math.round(t)}초` : m < 60 ? `${m}분` : `${Math.floor(m / 60)}시간${m % 60 ? ` ${m % 60}분` : ''}`; };
const dots = (t) => String(t || '').replace(/(\d{4})-(\d{1,2})(?:-(\d{1,2}))?/g, (_, y, m, d) => `${y}.\u00a0${+m}.${d ? `\u00a0${+d}.` : ''}`); // 2026-12-01 → 2026. 12. 1.
const shortUrl = (u, max = 78) => { let t = u.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, ''); try { t = decodeURI(t); } catch { /* keep as is */ } return t.length > max ? `${t.slice(0, max)}…` : t; };
const num = (v, d = 0) => (Object.is(v, -0) ? 0 : v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }).replace('-', '−');
const LANG = { ko: '한국어', en: '영어', ja: '일본어', zh: '중국어', de: '독일어', fr: '프랑스어', es: '스페인어' };

// Outside sources, for fact checks and articles: the notes.md of verified-research, or { id: { org, title, date, url, grade } }
const KEYS = { 기관: 'org', 제목: 'title', 날짜: 'date', 링크: 'url', 열람: 'seen', 등급: 'grade', 위치: 'where' };
function readSources(given) {
  if (given && typeof given === 'object' && !Array.isArray(given)) return Object.fromEntries(Object.entries(given).map(([id, s]) => [id, { id, ...s }]));
  const out = {};
  for (const f of [].concat(given || []).flatMap((p) => fs.statSync(p).isDirectory() ? fs.readdirSync(p).filter((x) => x.endsWith('.md')).map((x) => path.join(p, x)) : [p])) {
    let on = false, cur = null;
    for (const line of fs.readFileSync(f, 'utf8').split(/\r?\n/)) {
      const h2 = line.match(/^##\s+(.+)/), h3 = line.match(/^###\s+(\S+)/), kv = line.match(/^-\s*([^:：]+?)\s*[:：]\s*(.*)$/);
      if (h2) { on = h2[1].startsWith('출처'); cur = null; } else if (on && h3) cur = out[h3[1]] ||= { id: h3[1] }; else if (cur && kv && KEYS[kv[1]]) cur[KEYS[kv[1]]] = kv[2].trim();
    }
  }
  return out;
}

module.exports = function notes(opt = {}) {
  const say = [], many = opt.video && typeof opt.video === 'object', given = many ? opt.video : { '': opt.video };
  const videos = Object.fromEntries(Object.entries(given).filter(([, f]) => f).map(([key, folder]) => {
    const v = JSON.parse(fs.readFileSync(path.join(folder, 'video.json'), 'utf8'));
    return [key, { ...v, key, folder: path.resolve(folder), tag: opt.tag?.[key] ?? key }];
  }));
  const first = Object.values(videos)[0], of = (key) => videos[key || ''] || (many && !key ? null : undefined);
  const known = (key, t) => { const v = many ? of(key) : first; if (!v) { say.push(`[${key || ''} ${clock(t)}]: 어느 영상인지 알 수 없음. 영상이 여럿이면 [${Object.keys(videos)[0]} ${clock(t)}]처럼 쓴다`); return null; }
    if (v.length && t > v.length) say.push(`${clock(t)}은 영상 길이 ${clock(v.length)}를 넘음`); return v; };
  const link = (v, t) => v?.link ? `${v.link}${Math.floor(t)}` : undefined;
  const time = (key, a, b) => { const v = known(key, sec(a)); return { label: `${many && v ? `${v.tag} ` : ''}${clock(sec(a))}${b ? `–${clock(sec(b))}` : ''}`, url: link(v, sec(a)) }; };

  const sources = readSources(opt.sources), order = [], lost = new Set();
  const cite = (id) => { if (!sources[id]) { lost.add(id); return 0; } if (!order.includes(id)) order.push(id); return order.indexOf(id) + 1; };
  const k = kit({ ...opt, cite, time }), { T, docx: d } = k, _ = k._, { para, cell, grid, fit, lh, runs, NONE, VA, AL, WT } = _;
  const L = _.line, pad = (top, bottom, left = 0, right = 100) => ({ top, bottom, left, right, marginUnitType: WT.DXA }), only = (o) => ({ top: NONE, bottom: NONE, left: NONE, right: NONE, ...o });
  const row = (children, o = {}) => new d.TableRow({ cantSplit: true, children, ...o }), mark = (key, at, to) => `[${key ? `${key} ` : ''}${clock(sec(at))}${to ? `-${clock(sec(to))}` : ''}]`;

  // ---------------------------------------------------------------- pictures: yt/ID/frames/15m06s.jpg, fetched when missing
  function frameFile({ at, of: key, file }) {
    if (file) return file;
    const v = known(key, sec(at)); if (!v) return null;
    const t = clock(sec(at)), name = path.join(v.folder, 'frames', `${sec(at) >= 3600 ? t.replace(':', 'h').replace(':', 'm') : t.replace(':', 'm')}s.jpg`);
    if (!fs.existsSync(name)) cp.spawnSync('python3', [path.join(__dirname, 'yt.py'), 'frames', v.folder, t], { stdio: ['ignore', 'ignore', 'inherit'], timeout: 180000 });
    if (!fs.existsSync(name)) { say.push(`${t} 화면을 얻지 못해 그림 없이 만듦`); return null; }
    return name;
  }
  const credit = (x) => `${mark(x.of, x.at)} 화면${x.credit ? `. ${x.credit}` : ''}`;
  // scene({ at, caption, text, wide: 58, credit }): what was on the screen; with text beside it when given
  function scene(x) {
    const file = frameFile(x), text = [].concat(x.text || []).map((t) => para(x.big ? 'BodyText' : 'TableText', t, { spacing: { after: 90, ...lh(16.5) } }));
    if (!file) return [x.caption && k.p(`**${x.caption}** ${mark(x.of, x.at)}`), ...text].filter(Boolean);
    const alt = `${x.at ? `영상 ${clock(sec(x.at))} 화면. ` : ''}${(x.alt || x.caption || '').replace(/\*\*/g, '')}`;
    if (!text.length) return k.figure({ title: x.caption, image: { file, width: x.width, alt }, source: x.at ? credit(x) : x.credit });
    const w = x.wide || 58;
    return [k.gap(4), k.split([w, 100 - w], () => [k.picture({ file, alt }), para('Small', x.at ? credit(x) : x.credit || '', { spacing: { before: 60, ...lh(13) } })], () => [x.caption && para('Callout', x.caption, { spacing: { after: 60, ...lh(T.lead) } }, { bold: true }), ...text].filter(Boolean)), k.gap(6)].flat();
  }
  // scenes([{ at, caption }, …], { title }): two to four pictures side by side
  function scenes(items, { title } = {}) {
    const all = items.map((x) => ({ ...x, src: frameFile(x) })).filter((x) => x.src); if (!all.length) return items.map((x) => k.p(`**${x.caption}** ${mark(x.of, x.at)}`));
    return [title && _.caption('그림', title), k.split(all.map(() => 1), ...all.map((x) => () => [k.picture({ file: x.src, alt: `영상 ${x.at ? clock(sec(x.at)) : ''} 화면. ${x.caption}` }), para('Small', `${x.caption} ${x.at ? mark(x.of, x.at) : ''}`, { spacing: { before: 60, ...lh(13.5) } }, { color: T.ink })])), k.gap(4)].flat().filter(Boolean);
  }

  // ---------------------------------------------------------------- first page
  const facts = (v) => [v.channel, dots(v.date), v.length && span(v.length)].filter(Boolean).join('  ·  ');
  // brief({ kind, question, answer, date, image: { at }, band }): the head of a note; the answer is the largest thing on it
  function brief({ kind = '영상 정리', question, answer, lead, date, band }) {
    const w = k.W, ink = band ? 'FFFFFF' : undefined, size = _.shrink(answer.split('\n').sort((a, b) => _.em(b) - _.em(a))[0], 46, w * (answer.includes('\n') ? 1 : 1.95), 34);
    const n = _.lines(answer, size), high = 46 + n * size * 0.7 / 2.835 + (question ? 9 : 0), two = fit([2, 1], w);
    return [band && new d.Paragraph({ spacing: { line: 20, lineRule: 'exact' }, children: [_.rect(0, 0, 211, high, T.ink)] }),
      grid(two, [row([cell(para('Small', [opt.org, kind].filter(Boolean).join('  |  '), {}, { bold: true, size: 19, color: ink || T.accent }), two[0]), cell(para('Small', dots(date), { alignment: AL.RIGHT }, { size: 19, color: ink }), two[1])])]),
      k.gap(band ? 16 : 12), question && para('TableText', question, { spacing: { after: 60, ...lh(17) } }, { size: 23, color: ink || T.sub }),
      para('Title', answer, { spacing: { before: 0, after: band ? 0 : 60, ...lh(size * 0.7) } }, { size, color: ink }),
      band ? k.gap(40) : grid([w], [row([cell(k.gap(4), w, { borders: only({ bottom: L(T.ink, 12) }) })])]), k.gap(band ? 2 : 9), lead && k.lead(lead)].filter(Boolean).flat();
  }
  // the photograph fills the top of the page and the title stands under it
  const cover = { ...k.cover,
    frame: ({ kind = '영상 노트', title: t, message, meta = [], high = 142, color, ...x }) => {
      const file = frameFile(x), color_ = color || T.ink;
      return _.page([file ? new d.ImageRun({ type: fs.readFileSync(file)[0] === 0x89 ? 'png' : 'jpg', data: fs.readFileSync(cropped(file, 210 / high)), transformation: { width: Math.round(211 * 3.7795), height: Math.round(high * 3.7795) }, altText: { name: '표지', description: x.alt || '영상 화면' },
        floating: { horizontalPosition: { relative: 'page', offset: 0 }, verticalPosition: { relative: 'page', offset: 0 }, behindDocument: true, allowOverlap: true, wrap: { type: d.TextWrappingType.NONE } } }) : _.rect(0, 0, 211, high, color_), _.rect(0, high, 211, 3, T.accent)], [
        [high - 22 + 12, () => k.gap(2)],
        [12, () => _.topRow(kind)],
        [224 - high, () => [_.title(t, 60, undefined, 170 - high * 0.8), k.gap(12), para('Lead', message || '', { spacing: { ...lh(T.lead + 4) } }, { size: 25, color: T.sub })]],
        [28, () => _.metaRow(meta), VA.BOTTOM]]); },
  };
  function cropped(file, ratio) {
    const out = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'cover-')), 'c.jpg');
    const r = cp.spawnSync('python3', ['-c', 'import sys\nsys.path.insert(0,sys.argv[4])\nimport yt\nyt.need("PIL","Pillow")\nfrom PIL import Image\nim=Image.open(sys.argv[1]).convert("RGB");r=float(sys.argv[3]);w,h=im.size\nW,H=(w,round(w/r)) if w/h<r else (round(h*r),h)\nim.crop(((w-W)//2,(h-H)//2,(w-W)//2+W,(h-H)//2+H)).save(sys.argv[2],quality=90)', file, out, String(ratio), __dirname]);
    return r.status ? file : out;
  }
  // card({ image: { at } }): which video this is about
  function card({ image, of: key, note } = {}) {
    const list = key ? [of(key)] : Object.values(videos), pic = image && frameFile(image), w = pic ? fit([30, 70], k.W) : [k.W];
    const lines = (v) => [para('TableText', [v.url ? new d.ExternalHyperlink({ link: v.url, children: [new d.TextRun({ text: v.title, bold: true, size: 21, color: T.ink })] }) : new d.TextRun({ text: v.title, bold: true, size: 21 })], { spacing: { after: 20, ...lh(16) } }), para('Small', facts(v), { spacing: { after: 40, ...lh(14) } })];
    const body = [...list.flatMap(lines), note && para('TableText', note, { spacing: { before: 40, ...lh(15) } })].filter(Boolean), b = only({ top: L(T.rule), bottom: L(T.rule) });
    return [grid(w, [row([...(pic ? [cell(within(w[0] - 220, () => k.picture({ file: pic, alt: '영상 화면' })), w[0], { borders: b, margins: pad(110, 110, 0, 200) })] : []), cell(body, w.at(-1), { borders: b, margins: pad(120, 100, 0, 0) })])]), k.gap(14)];
  }
  const within = _.within;

  // outline([{ at, title, text, key }], { end }): the whole video as a bar in true proportion, and under it what each part says
  function outline(items, { of: key, end, title = '한눈에 보는 흐름', bar = true, table = true } = {}) {
    const v = many ? of(key) : first, total = sec(end || v?.length || items.at(-1).at), at = items.map((x) => sec(x.at)), long = items.map((x, i) => Math.max(1, (at[i + 1] ?? total) - at[i]));
    // a part of a few seconds still has to hold its number
    const lead = at[0] > total * 0.01 ? at[0] : 0, raw = [...(lead ? [lead] : []), ...long], small = raw.map((x) => Math.max(x, raw.reduce((a, b) => a + b, 0) * (items.length > 12 ? 0.028 : 0.034))), ws = fit(small, k.W);
    const box = (i) => { const x = items[i - (lead ? 1 : 0)], n = i - (lead ? 1 : 0) + 1; if (lead && !i) return cell(para('Small', ''), ws[0], { fill: T.pale });
      return cell(para('TableText', String(n), { alignment: AL.CENTER, keepNext: true }, { bold: true, size: 17, color: x.key ? 'FFFFFF' : T.ink }), ws[i], { fill: x.key ? T.accent : T.mute, margins: pad(60, 70, 0, 0), borders: { top: NONE, bottom: NONE, left: i ? L('FFFFFF', 12) : NONE, right: NONE } }); };
    const ends = fit([1, 1], k.W), tw = fit(items.some((x) => x.text) ? [6, many ? 20 : 13, 30, many ? 44 : 51] : [6, many ? 20 : 13, many ? 74 : 81], k.W), keep = (i) => ({ keepNext: items.length <= 8 || i < 2 || i === items.length - 2 });
    return [title && _.caption('그림', title), bar && grid(ws, [row(ws.map((_w, i) => box(i)))]), bar && grid(ends, [row([cell(para('Small', '0:00', { keepNext: true, spacing: { before: 40, ...lh(12) } }), ends[0]), cell(para('Small', clock(total), { keepNext: true, alignment: AL.RIGHT, spacing: { before: 40, ...lh(12) } }), ends[1])])]),
      bar && table && k.gap(6, true),
      table && grid(tw, items.map((x, i) => { const last = i === items.length - 1, b = only({ top: i ? L(T.rule) : L(T.ink, 8), bottom: last ? L(T.ink, 6) : NONE }), m = pad(48, 58, 0, 100), o = last ? {} : keep(i);
        return row([cell(para('TableText', String(i + 1), o, { bold: true, color: x.key ? T.accent : T.sub }), tw[0], { borders: b, margins: m, verticalAlign: VA.TOP }), cell(para('TableText', mark(key, x.at), o), tw[1], { borders: b, margins: m, verticalAlign: VA.TOP }),
          cell(para('TableText', x.title, o, { bold: true, color: x.key ? T.accent : undefined }), tw[2], { borders: b, margins: m, verticalAlign: VA.TOP }), ...(tw.length > 3 ? [cell(para('TableText', x.text || '', o), tw[3], { borders: b, margins: m, verticalAlign: VA.TOP })] : [])]); })), k.gap(14)].filter(Boolean);
  }
  // part('9:27', '10:52'): small line under a heading, where this is in the video
  const part = (a, b, key) => para('Small', `${mark(key, a, b)}${b ? `  ${span(sec(b) - sec(a))}` : ''}`, { keepNext: true, spacing: { after: 110, ...lh(13) } });

  // ---------------------------------------------------------------- what was said
  // {들린 말→바른 말} in a quote: a caption mistake; the note prints [바른 말]
  const mended = (t) => String(t).replace(/\{([^{}→]*)→([^{}]*)\}/g, '[$2]');
  let anyMended = false;
  const heard = (t) => { if (/\{[^{}→]*→[^{}]*\}/.test(t)) anyMended = true; return mended(t); };
  // quote({ at, text, ko, by }): word for word from the transcript, a translation under it
  function quote({ at, of: key, text, ko, by }) {
    const w = fit([3, 97], k.W), size = 23, body = [para('Callout', `“${heard(text)}”`, { keepNext: true, spacing: { after: ko ? 60 : 30, ...lh(ko ? 15.5 : T.lead + 1) } }, { size: ko ? 19 : size, bold: !ko }), ko && para('Callout', ko, { keepNext: true, spacing: { after: 30, ...lh(T.lead + 1.5) } }, { size, bold: true }), para('Small', `${by ? `${by}  ` : ''}${mark(key, at)}`)].filter(Boolean);
    return [k.gap(2), grid(w, [row([cell(para('Title', '“', { spacing: { ...lh(26) } }, { size: 48, color: T.accent }), w[0], { verticalAlign: VA.TOP }), cell(ko ? [body[1], body[0], body[2]] : body, w[1], { margins: pad(40, 60, 200, 0) })])]), k.gap(12)];
  }
  // numbered([{ title, text, at }]): three to five points, the core of a summary
  const points = (items) => { const w = fit([7, 93], k.W); return [grid(w, items.map((x, i) => { const b = only({ top: i ? L(T.rule) : NONE }); return row([cell(para('KpiValue', String(i + 1), { spacing: { before: 0, after: 0, ...lh(22) } }, { size: 32 }), w[0], { borders: b, margins: pad(110, 110), verticalAlign: VA.TOP }),
    cell([para('Callout', x.title, { keepNext: true, spacing: { after: 30, ...lh(T.lead + 1) } }, { bold: true, size: 22 }), para('Callout', `${x.text}${x.at ? ` ${[].concat(x.at).map((t) => /\s/.test(t) ? `[${t}]` : mark(x.of, t)).join(' ')}` : ''}`, { spacing: { after: 0, ...lh(T.lead - 0.5) } })], w[1], { borders: b, margins: pad(110, 120, 0, 0), verticalAlign: VA.TOP })]); })), k.gap(12)]; };
  const at_ = (x) => x.at ? [].concat(x.at).map((t) => /\s/.test(t) ? `[${t}]` : mark(x.of, t)).join('\n') : '';
  const terms = (items, o = {}) => k.table({ title: '나온 용어', widths: [18, 67, 15], align: 'lll', valign: VA.TOP, ...o, head: ['용어', '뜻', '처음 나온 곳'], rows: items.map((x) => [{ text: x.term, bold: true }, x.text, at_(x)]) });
  // qa([{ at, q, a, by }]): questions from the floor and what was answered
  const qa = (items) => [grid([k.W], items.map((x, i) => row([cell([para('Callout', `**${x.q}**  ${mark(x.of, x.at)}`, { keepNext: true, spacing: { after: 30, ...lh(T.lead) } }), para('Callout', `${x.by ? `${x.by}: ` : ''}${x.a}`, { spacing: { after: 0, ...lh(T.lead - 0.5) } })], k.W, { borders: only({ top: L(i ? T.rule : T.ink, i ? 4 : 8), bottom: i === items.length - 1 ? L(T.rule) : NONE }), margins: pad(110, 120, 0, 0) })]))), k.gap(14)];

  // ---------------------------------------------------------------- what is true
  // claims([{ said, at, verdict: '맞음', why }]): what the video says, and what other sources say about it
  const TONE = { 맞음: 'accent', '대체로 맞음': 'accent', 틀림: 'bad', '대체로 틀림': 'bad' };
  const claims = (items, o = {}) => k.table({ widths: [34, 13, 53], align: 'lll', valign: VA.TOP, ...o, head: ['영상에서 한 말', '판정', '확인한 것'], rows: items.map((x) => [`${x.said} ${mark(x.of, x.at)}`, { text: x.verdict, bold: true, color: T[TONE[x.verdict]] || T.ink }, x.why]) });
  function verdict({ claim, by, at, scale = ['맞음', '대체로 맞음', '절반만 맞음', '대체로 틀림', '틀림'] }) {
    if (!scale.includes(at)) say.push(`verdict: '${at}'이 척도에 없음(${scale.join(' / ')})`);
    const w = k.W, ws = fit(scale.map(() => 1), w), said = [para('CalloutLabel', '영상에서 한 말'), para('Lead', `“${heard(claim)}”`, { spacing: { before: 20, after: by ? 40 : 0, ...lh(T.lead + 5) } }, { bold: true, size: 26 }), by && para('Small', by)].filter(Boolean);
    return [grid([w], [row([cell(said, w, { fill: T.pale, margins: pad(200, 180, 260, 260) })])]), k.gap(1),
      grid(ws, [row(scale.map((s, i) => cell(para('TableText', s, { alignment: AL.CENTER, spacing: { ...lh(16) } }, s === at ? { bold: true, size: 23, color: 'FFFFFF' } : { size: 18, color: T.sub }), ws[i], { fill: s === at ? T.accent : undefined, margins: pad(130, 140, 20, 20), borders: only({ top: L(T.accent, 12), bottom: L(T.accent, 12) }) })))]), k.gap(16)];
  }
  // certainty({ sure, split, unknown }): items are strings or [소제목, 설명]
  function certainty({ sure = [], split = [], unknown: open = [], notes = ['밖의 자료로 확인', '자료마다 다름', '찾지 못했거나 미정'] }) {
    const ws = fit([20, 80], k.W), parts = [['확실한 것', notes[0], sure, T.accent], ['엇갈리는 것', notes[1], split, T.ink], ['모르는 것', notes[2], open, T.sub]].filter((x) => x[2].length);
    return [k.gap(8), grid(ws, parts.flatMap(([name, small, items, color], i) => items.map((x, j) => {
      const [h, t] = Array.isArray(x) ? x : ['', x], last = j === items.length - 1, b = only({ top: j ? NONE : L(color, 14), bottom: last && i === parts.length - 1 ? L(T.rule) : NONE });
      return row([...(j ? [] : [cell([para('CalloutLabel', name, { keepNext: true }, { size: 23, color }), para('Small', small)], ws[0], { rowSpan: items.length > 1 ? items.length : undefined, verticalAlign: VA.TOP, borders: only({ top: L(color, 14), bottom: i === parts.length - 1 ? L(T.rule) : NONE }), margins: pad(110, 150, 0, 60) })]),
        cell(para('Callout', `${h ? `**${h}**  ` : ''}${t}`, { keepNext: !last, spacing: { after: 0, ...lh(T.lead - 0.5) } }), ws[1], { verticalAlign: VA.TOP, borders: b, margins: pad(j ? 20 : 110, last ? 160 : 20, 0, 60) })]); }))), k.gap(14)];
  }
  // steps([{ what, who, when, at }]): what to do after watching
  const steps = (items, o = {}) => { const has = (f) => items.some((x) => x[f]), cols = [['who', '누가', 15], ['when', '언제', 17], ['at', '영상에서', 14]].filter((c) => has(c[0]));
    return k.table({ align: `cl${'l'.repeat(cols.length)}`, widths: [6, 94 - cols.reduce((a, c) => a + c[2], 0), ...cols.map((c) => c[2])], ...o, head: ['', '할 일', ...cols.map((c) => c[1])], rows: items.map((x, i) => [{ text: String(i + 1), bold: true, color: T.accent, align: 'c' }, x.what, ...cols.map((c) => c[0] === 'at' ? at_(x) : x[c[0]] || '')]) }); };

  // checklist([{ what, who, by, at, basis }]): boxes to tick (in Word they can be clicked); by is a date or '바로', at a time in the video, basis a source or a law
  function checklist(items, { title = '체크리스트' } = {}) {
    const has = (f) => items.some((x) => x[f]), cols = [['', 6], ['할 일', 0], has('who') && ['누가', 14], has('by') && ['언제까지', 15], (has('at') || has('basis')) && ['근거', 16]].filter(Boolean), w = fit(cols.map((c) => c[1] || 100 - cols.reduce((a, x) => a + x[1], 0)), k.W);
    const box = () => new d.Paragraph({ style: 'TableText', alignment: AL.CENTER, children: [new d.CheckBox({ checked: false, checkedState: { value: '2611', font: 'Malgun Gothic' }, uncheckedState: { value: '2610', font: 'Malgun Gothic' } })] }), m = pad(70, 80, 60, 90);
    return [title && _.caption('표', title), grid(w, [
      row(cols.map((c, i) => cell(para('TableHead', c[0]), w[i], { margins: m, borders: only({ top: L(T.ink, 10), bottom: L(T.ink, 6) }) })), { tableHeader: true }),
      ...items.map((x, n) => { const b = only({ top: n ? L(T.rule) : NONE, bottom: n === items.length - 1 ? L(T.ink, 6) : NONE }), cells = { 할: x.what, 누: x.who || '', 언: x.by || '', 근: [at_(x), x.basis].filter(Boolean).join('\n') };
        return row(cols.map((c, i) => cell(c[0] ? cells[c[0][0]].split('\n').map((t) => para('TableText', t, n === 0 && items.length > 1 ? { keepNext: true } : {})) : box(), w[i], { margins: m, verticalAlign: VA.TOP, borders: b }))); })]), k.gap(14)].filter(Boolean);
  }

  // from('omb', '비중은 계산값'): the line under a chart or table
  const from = (...xs) => { const ids = xs.filter((x) => sources[x]), rest = xs.filter((x) => !sources[x]), names = [...new Set(ids.map((i) => sources[i].org))].map((o) => `${o}${ids.filter((i) => sources[i].org === o).map((i) => `[@${i}]`).join('')}`);
    return [names.length && `자료: ${names.join(', ')}`, ...rest].filter(Boolean).join('. '); };
  // about({ notes }): which videos, what the text was made from, and the outside sources. Place it once, at the end.
  let tail = '', mode = ''; // 'tight': smaller, with the outside sources in two columns; 'whole': the list starts a page
  function about({ title = '영상과 출처', notes: extra = [], credit: right } = {}) {
    tail = title;
    return () => { const tight = mode === 'tight', list = Object.values(videos), kinds = [...new Set(list.map((v) => v.caption && `${v.caption.kind}(${LANG[(v.caption.lang || '').slice(0, 2)] || v.caption.lang})`).filter(Boolean))], auto = list.some((v) => /자동|인식/.test(v.caption?.kind || ''));
      const hang = Math.max(520, ...(many ? list.map((v) => Math.round(_.em(v.tag) * 190 + 130)) : []));
      const entry = (n, id, main, url, tail, brief_) => new d.Paragraph({ style: 'Small', keepLines: true, indent: { left: hang, hanging: hang }, tabStops: [{ type: 'left', position: hang }], spacing: { after: tight ? 40 : 100, ...lh(tight ? 12.5 : 13.5) }, children: [id ? new d.Bookmark({ id: `src_${id}`, children: [new d.TextRun({ text: n, bold: true, color: T.accent, size: 18 })] }) : new d.TextRun({ text: n, bold: true, color: T.accent, size: 18 }), new d.TextRun({ children: [new d.Tab()] }), url && brief_ ? new d.ExternalHyperlink({ link: url, children: [new d.TextRun({ text: main, color: T.accent, size: 17 })] }) : new d.TextRun({ text: main, color: T.ink, size: 18 }),
        ...(url && !brief_ ? [new d.TextRun({ text: '', break: 1 }), new d.ExternalHyperlink({ link: url, children: [new d.TextRun({ text: shortUrl(url), color: T.accent, size: 16 })] })] : []), ...(tail ? [new d.TextRun({ text: `  ·  ${tail}`, size: 16 })] : [])] });
      const made = [kinds.length && `인용은 ${kinds.join(', ')}에서 그대로 옮겼습니다.`, anyMended && '[ ] 안은 자막이 잘못 적은 말을 바로잡은 것입니다.', auto && '자동으로 적힌 글이라 이름과 숫자는 영상을 한 번 들어 보고 쓰십시오.', ...[].concat(extra)].filter(Boolean).join(' ');
      const outside = (brief_) => order.map((id, i) => { const s = sources[id]; return entry(String(i + 1), id, `${s.org || ''}, ${/[「」]/.test(s.title) ? s.title : `「${s.title || id}」`}${/^\d{4}/.test(s.date || '') ? `, ${dots(s.date.match(/^\d{4}(?:-\d{1,2}){0,2}/)[0])}` : ''}`, s.url, brief_ ? '' : [s.where?.length < 30 && s.where, s.seen && `${dots(s.seen)} 열람`].filter(Boolean).join('  ·  '), brief_); });
      return [k.h1(title, { number: false, newPage: mode === 'whole', before: tight ? 160 : undefined }), ...list.map((v) => entry(many ? v.tag : '영상', null, `${v.channel ? `${v.channel}, ` : ''}「${v.title}」${v.date ? `, ${dots(v.date)}` : ''}${v.length ? ` (${clock(v.length)})` : ''}`, v.url)), tight ? k.small([made, right].filter(Boolean).join(' '), { spacing: { before: 40, after: 100, ...lh(12.5) } }) : made && k.small(made, { spacing: { before: 60, after: order.length ? 180 : 60, ...lh(13.5) } }), !tight && right && k.small(right, { spacing: { after: order.length ? 180 : 60, ...lh(13.5) } }),
        ...(tight && order.length > 2 ? [k.columns(() => outside(true)), k.gap(2)] : outside())].filter(Boolean); };
  }

  // ---------------------------------------------------------------- the list of quotations and clips, as a workbook
  // clips([{ from, to, text, ko, by, use, care, frame: true }]): times are real time values, the length is a formula, every start opens the video
  function clips(items, { name = '클립', title = '인용·클립 목록', note = '시작 시각을 누르면 영상의 그 자리가 열립니다' } = {}) {
    const has = (f) => items.some((x) => x[f]), pics = items.map((x) => x.frame ? frameFile({ at: x.frame === true ? x.from : x.frame, of: x.of }) : null), show = pics.some(Boolean);
    const cols = [['번호', 7, (x, i) => i + 1], many && ['영상', 12, (x) => of(x.of).tag], show && ['화면', 24, (x, i) => pics[i] ? { image: pics[i] } : ''], ['시작', 10, (x) => ({ time: sec(x.from), url: link(known(x.of, sec(x.from)), sec(x.from)) })], ['끝', 9, (x) => ({ time: sec(x.to) })], ['길이', 8, null],
      ['말한 그대로', has('ko') ? 46 : 60, (x) => `“${heard(x.text)}”`], has('ko') && ['우리말', 40, (x) => x.ko || ''], has('by') && ['말한 사람', 22, (x) => x.by || ''], has('use') && ['쓰임새', 26, (x) => x.use || ''], has('care') && ['쓸 때 주의', 32, (x) => x.care || '']].filter(Boolean);
    items.forEach((x, i) => { if (sec(x.to) <= sec(x.from)) say.push(`클립 ${i + 1}: 끝(${clock(sec(x.to))})이 시작(${clock(sec(x.from))})보다 빠름`); });
    const col = (h) => String.fromCharCode(66 + cols.findIndex((c) => c[0] === h));
    return { name, title, note, head: cols.map((c) => c[0]), widths: cols.map((c) => c[1]), formats: cols.map((c) => c[0] === '길이' ? 'm:ss' : ''), rows: items.map((x, i) => cols.map((c) => c[2] ? c[2](x, i) : `=${col('끝')}{r}-${col('시작')}{r}`)), wrap: true };
  }

  // ---------------------------------------------------------------- save
  // save('out/이름', body, { xlsx: [v.clips([…])], footer, footnotes, pdf: false }) → 이름.docx, 이름.pdf, 이름-pages.png, 이름.xlsx; body null makes the workbook only
  async function save(name, body, { xlsx, pdf = true, ...o } = {}) {
    fs.mkdirSync(path.dirname(path.resolve(name)), { recursive: true });
    const py = (f, ...a) => { const r = cp.spawnSync('python3', [path.join(__dirname, f), ...a], { encoding: 'utf8', maxBuffer: 1e8 }); process.stdout.write(r.stdout || ''); return r.status ? (r.stderr || '').trim().split('\n').pop() : ''; };
    if (body) await k.save(`${name}.docx`, body, o);
    if (xlsx) { const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'xl-')), 's.json');
      fs.writeFileSync(tmp, JSON.stringify({ title: opt.title, theme: T, sheets: xlsx, videos: Object.values(videos).map((v) => ({ tag: many ? v.tag : '1', title: v.title, channel: v.channel, date: v.date, length: v.length, caption: v.caption && `${v.caption.kind}(${LANG[(v.caption.lang || '').slice(0, 2)] || v.caption.lang})`, url: v.url })), sources: order.map((id, i) => ({ n: i + 1, ...sources[id] })), mended: anyMended }));
      const bad = py('xlsx.py', tmp, `${name}.xlsx`); if (bad) say.push(`엑셀을 만들지 못함: ${bad}`); }
    if (body && pdf) {
      const make = () => { const r = cp.spawnSync('python3', [path.join(__dirname, 'pdf.py'), `${name}.docx`, `${name}.pdf`, tail], { encoding: 'utf8', maxBuffer: 1e8 }), m = (r.stdout || '').match(/#끝목록 (\d+) (\d+) (\d)/); return { bad: r.status ? (r.stderr || '').trim().split('\n').pop() : '', out: (r.stdout || '').replace(/#끝목록.*\n/, ''), over: m && +m[2] > 1 && (+m[1] < +m[2] ? 'cut' : m[3] === '1' && 'alone'), pages: m ? +m[2] : 0 }; };
      let r = make();
const over = r.over, again = async (how) => { mode = how; await k.save(`${name}.docx`, body, o); return make(); };
      if (over) { const small = await again('tight'); // a closing list that runs over: smaller, else whole on a page of its own
        if (small.pages < r.pages) r = small; else { r = await again(over === 'cut' ? 'whole' : ''); say.push('마지막 쪽에 영상과 출처 목록만 있음. 앞 쪽의 글이나 그림을 조금 줄이면 들어감'); } }
      process.stdout.write(r.out); if (r.bad) say.push(`PDF를 만들지 못함: ${r.bad}`); }
    if (lost.size) say.push(`출처 목록에 없는 표시: ${[...lost].join(', ')} (문서에서는 빠짐)`);
    [...new Set(say)].forEach((t) => console.log(`참고: ${t}`));
    const folders = Object.values(videos).filter((v) => fs.existsSync(path.join(v.folder, 'transcript.json'))).map((v) => v.folder);
    if (folders.length) for (const f of [body && `${name}.docx`, xlsx && `${name}.xlsx`].filter((x) => x && fs.existsSync(x))) py('yt.py', 'check', f, ...folders);
  }
  return { ...k, videos, cover, brief, card, outline, part, scene, scenes, quote, points, terms, qa, claims, verdict, certainty, steps, checklist, from, about, clips, save, num, clock, sec, span, dots };
};
module.exports.themes = kit.themes;
module.exports.readSources = readSources;
