// Dates, periods and amounts as people write them in Korean. Whatever had to be assumed is told: kinds() prints it as 참고.
const told = [], tell = (t) => { if (!told.includes(t)) told.push(t); };

// ── dates ── a day is a number; a period is [first day, day after the last], with .bare when its year was filled in
const DAY = 864e5, day = (y, m, d) => { const t = new Date(0); t.setUTCFullYear(y, m - 1, d); return Math.round(t.getTime() / DAY); }, ymd = (n) => { const d = new Date(n * DAY); return [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), d.getUTCDay()]; };
const md = (n) => { const [, m, d] = ymd(n); return `${m}/${d}`; };
/** One date or a stretch with a name: '2027-03-02', '3/2(화)', '27.3.2', '2027.3', '3월', '3월 말', '2027년 1분기', '하반기', '2027'. year fills what is missing; o.years: 1 to 4 digits, 기원전, 세기 and 년대 are years.
 *  A day that the month does not have becomes its last day, and that is told; a thirteenth month is no date. */
function when(source, year, o = {}) {
  const raw = String(source ?? '').trim(); let s = raw.replace(/\s*\((?:월|화|수|목|금|토|일)(?:요일)?\)/g, '').replace(/^(?:서기|AD)\s*/i, '').trim(), bce = false, m;
  if (/^(?:기원전|B\.?C\.?E?\.?|[-−](?=\d))/i.test(s)) { bce = true; s = s.replace(/^(?:기원전|B\.?C\.?E?\.?|[-−])\s*/i, ''); }
  let bare = false; const Y = (v) => { if (v == null || v === '') { bare = true; return year; } return bce ? 1 - +v : v.length === 2 && !o.years ? 2000 + +v : +v; }, out = (a, b) => (Number.isFinite(a) && Number.isFinite(b) ? Object.assign([a, b], bare ? { bare: true } : {}) : null);
  const month = (y, mo) => (y == null || mo < 1 || mo > 12 ? null : out(day(y, mo, 1), day(y, mo + 1, 1))), date = (y, mo, d) => { if (y == null || mo < 1 || mo > 12 || d < 1 || d > 31) return null; const last = ymd(day(y, mo + 1, 1) - 1)[2]; if (d > last) tell(`'${raw}': ${y}년 ${mo}월에는 ${d}일이 없어 ${ro(`${mo}/${last}`)} 그렸습니다.`); return out(day(y, mo, Math.min(d, last)), day(y, mo, Math.min(d, last)) + 1); };
  const YY = o.years ? '\\d{1,4}' : '\\d{4}', R = (t) => new RegExp(`^${t}$`, 'i');
  if ((m = R(`(?:(${YY})\\s*년?\\s*[-.\\s]?\\s*)?(?:Q([1-4])|([1-4])\\s*분기)`).exec(s))) { const q = +(m[2] || m[3]), y = Y(m[1]); return y == null ? null : out(day(y, q * 3 - 2, 1), day(y, q * 3 + 1, 1)); }
  if ((m = R(`(?:(${YY})\\s*년?\\s*)?(상|하)반기`).exec(s))) { const y = Y(m[1]), a = m[2] === '상' ? 1 : 7; return y == null ? null : out(day(y, a, 1), day(y, a + 6, 1)); }
  if ((m = R(`(\\d{4}|\\d{2}(?=\\s*[.'’])|${YY}(?=\\s*년))\\s*[-./년'’]\\s*(\\d{1,2})\\s*[-./월]\\s*(\\d{1,2})\\s*[일.]?`).exec(s))) return date(Y(m[1]), +m[2], +m[3]);
  if ((m = R(`(?:(\\d{4}|${YY}(?=\\s*년))\\s*[-./년]\\s*)?(\\d{1,2})\\s*월\\s*(초|중순?|말)`).exec(s))) { const y = Y(m[1]), all = month(y, +m[2]); return all && out(m[3] === '초' ? all[0] : m[3] === '말' ? all[0] + 20 : all[0] + 10, m[3] === '초' ? all[0] + 10 : m[3] === '말' ? all[1] : all[0] + 20); }
  if ((m = R(`(\\d{4}|${YY}(?=\\s*년))\\s*[-./년]\\s*(\\d{1,2})\\s*[월.]?`).exec(s))) return month(Y(m[1]), +m[2]);
  if ((m = /^(\d{1,2})\s*[-./월]\s*(\d{1,2})\s*일?$/.exec(s))) return date(Y(), +m[1], +m[2]);
  if ((m = /^(\d{1,2})\s*월$/.exec(s))) return month(Y(), +m[1]);
  if (o.years && (m = /^(\d{1,2})\s*세기$/.exec(s))) { const c = +m[1]; return bce ? out(day(1 - c * 100, 1, 1), day(1 - (c - 1) * 100, 1, 1)) : out(day(c * 100 - 99, 1, 1), day(c * 100 + 1, 1, 1)); }
  if ((m = R(`(${YY})\\s*년대`).exec(s))) { const y = Y(m[1]); return out(day(y, 1, 1), day(y + 10, 1, 1)); }
  if ((m = R(`(${YY})\\s*년?`).exec(s))) { const y = Y(m[1]); return out(day(y, 1, 1), day(y + 1, 1, 1)); }
  return null;
}
/** '3/2 ~ 3/13', '12/21 ~ 1/8', '2027년 3월 ~ 5월': the second half takes over year and month of the first and never lies before it. */
function period(s, year, o) {
  const p = String(s || '').split(/\s*(?:~|–|—|부터)\s*|\s+-\s+|(?<=\d\/\d{1,2})-(?=\d{1,2}\/)/).filter(Boolean), a = p[0] && when(p[0], year, o); if (!a || !p[1]) return a || null;
  const [y, m] = ymd(a[0]), text = p[1].replace(/까지$/, '').trim(), read = (yy) => when(text, yy, o) || (/^\d{1,2}\s*일?$/.test(text) && !(o && o.years) ? when(`${m}/${parseInt(text, 10)}`, yy, o) : null), n = told.length; let b = read(y); if (!b) return a;
  if (b[1] <= a[0]) { if (b.bare) { told.length = n; b = read(y + 1); } else { tell(`'${s}': 끝이 시작보다 앞입니다. 시작한 날만 그렸습니다.`); return a; } }
  return Object.assign([a[0], b[1]], a.bare ? { bare: true } : {});
}
/** A period beside another date: when its year is missing and it would lie more than half a year before `ref`, it belongs to a later year. */
function follow(s, year, ref, o) {
  const n = told.length; let y = year, p = period(s, y, o); if (!p || !p.bare || ref == null) return p; while (p[0] < ref - 183 && y < year + 20) { told.length = n; p = period(s, ++y, o); } if (y !== year) { const head = '연도가 바뀐 것으로 보고 그렸습니다: ', one = `'${s}' = ${y}년`, i = told.findIndex((t) => t.startsWith(head)); if (i < 0) told.push(head + one); else if (!told[i].includes(one)) told[i] += `, ${one}`; } return p;
}
/** The same, nearest to `ref` in either direction (a real date beside its planned one). */
function near(s, year, ref, o) {
  const n = told.length, p = period(s, year, o); if (!p || !p.bare || ref == null) return p; const [ry] = ymd(ref); let best = ry; for (const y of [ry - 1, ry, ry + 1]) { const q = period(s, y, o), b = period(s, best, o); if (Math.abs(q[0] - ref) < Math.abs(b[0] - ref)) best = y; } told.length = n; return period(s, best, o);
}
/** The year for dates written without one: year:, then a full date or '2027년' in the source, then a bare year in the title, then this year. Everything but the first two is told, by yearSaid() after dates without a year were met. */
function yearOf(spec) {
  if (spec.year) return +spec.year; const texts = Object.values(spec).filter((v) => typeof v === 'string'), dated = (t) => /(?<!\d)((?:19|20)\d\d)\s*(?:년(?!\s*만)|[-./]\s*\d{1,2}(?!\d))/.exec(t), first = [spec.today, spec.title, spec.subtitle, ...texts].map((t) => t && dated(String(t))).find(Boolean); if (first) return +first[1];
  const loose = /(?<![\d,.])((?:19|20)\d\d)(?![\d,]|\s*(?:만|억|천|명|개|건|원|대|비전|vision))/i.exec(`${spec.title || ''} ${spec.subtitle || ''}`), y = loose ? +loose[1] : new Date().getFullYear(); yearOf.guess = loose ? `제목의 ${y}년` : `올해(${y}년)`; return y;
}
const yearSaid = (used) => { if (used && yearOf.guess) tell(`연도 없는 날짜는 ${yearOf.guess.endsWith('년') ? `${yearOf.guess}으로` : `${yearOf.guess}로`} 보았습니다. 다르면 year: 2028처럼 적으세요.`); yearOf.guess = null; };

// ── amounts ──
const BIG = { 조: 1e12, 억: 1e8, 만: 1e4 }, SMALL = { 천: 1e3, 백: 1e2, 십: 10 }, END = '(?![가-힣])|(?=[천백십조억만원명개건대톤주장권평회점세호인배달년월일시분초곳집통병팀석])';
/** Number in words of the source: '1,200만', '1억 2천만', '3천5백', '-5', '△3억', '(3억)', '42%'. NaN where there is none. */
function amount(s) {
  if (typeof s === 'number') return s; const t = String(s ?? '').replace(/(?<!\d)\d{4}\s*년(?=.*\d)/g, ' '), at = t.search(/\d/); if (at < 0) return NaN; const start = t[at - 1] === '.' ? at - 1 : at, minus = /(?:^|[\s(])[-−–▲△]\s*$/.test(t.slice(0, start)) || /^\s*\(\s*[\d,.]+[^()]*\)\s*$/.test(t);
  let rest = t.slice(start), total = 0, part = 0, cur = null, m; const N = /^\s*([\d,]*\.?\d+)/, U = new RegExp(`^\\s*([천백십조억만])(?:${END})`);
  for (;;) { if (cur == null && (m = N.exec(rest))) { cur = parseFloat(m[1].replace(/,/g, '')); rest = rest.slice(m[0].length); } else if ((m = U.exec(rest))) { const u = m[1]; if (SMALL[u]) part += (cur ?? 1) * SMALL[u]; else { total += (part + (cur ?? 0) || 1) * BIG[u]; part = 0; } cur = null; rest = rest.slice(m[0].length); } else break; if (total + part === 0 && cur == null) break; }
  if (total >= 1e8 && part && cur == null) { tell(`'${t.trim()}': 뒤의 ${part.toLocaleString('en-US')}은(는) 만 단위로 읽었습니다.`); part *= 1e4; } // 1억 5천
  return (minus ? -1 : 1) * (total + part + (cur ?? 0));
}
/** Is the whole text an amount ('−180', '1억 2천만 원', '약 40%')? */
const isAmount = (s) => /^\s*(?:약\s*)?[-−▲△+(]?\s*[\d,]*\.?\d+(?:\s*[\d,.천백십조억만]+)*\s*[가-힣A-Za-z%㎡]{0,4}\s*\)?\s*$/.test(String(s ?? ''));
const ownUnit = (s) => /[\d)]\s*[천백십조억만]/.test(String(s)), sizeOf = (unit) => { const m = /^\s*([천백십]?[조억만]|[천백십](?![가-힣]))/.exec(unit || ''); return m ? amount(`1${m[1]}`) : 1; };
/** Values of a picture in one unit: '60억' under the unit '억 원' is 60, not 60억억. Without a unit the source's own one is taken: the first simple one, or 억 and 만 by size. */
function inUnit(texts, unit) {
  const v = texts.map(amount), top = Math.max(...v.filter(Number.isFinite).map(Math.abs), 0); let u = unit;
  if (u == null || u === '') { const own = texts.map((t) => /^[^\d]*[\d,]*\.?\d+\s*([천백십조억만]*\s*[^\d\s)]*)\)?\s*$/.exec(String(t))), tail = own.map((m) => m && m[1].trim()), same = tail.length && tail.every((t) => t != null && t === tail[0]); if (same) u = tail[0]; else if (texts.some(ownUnit)) { const won = texts.some((t) => /원/.test(t)) ? ' 원' : ''; u = (top >= 1e12 ? '조' : top >= 1e8 ? '억' : top >= 1e4 ? '만' : '') + won; } else u = (tail.find(Boolean) || ''); }
  const k = sizeOf(u); return { unit: u, k, vals: v.map((x, i) => (ownUnit(texts[i]) || !k ? x / k : x)) };
}
/** Up to `d` decimals, thousands with a comma; small values keep two figures. */
const plain = (v, d = 1) => { const a = Math.abs(v), q = a > 0 && a < 1 ? Math.max(d, 1 - Math.floor(Math.log10(a))) : d; return (Math.round(v * 10 ** q) / 10 ** q).toLocaleString('en-US', { maximumFractionDigits: 6 }); };
/** Whole percents that add up to 100 where the values add up to the total; equal values keep equal percents (33, 33, 33). */
function shares(vals, total) {
  const p = vals.map((v) => v / total * 100), low = p.map(Math.floor); if (Math.abs(p.reduce((a, b) => a + b, 0) - 100) < 0.05) { const left = 100 - low.reduce((a, b) => a + b, 0), order = [...p.keys()].sort((a, b) => p[b] - low[b] - p[a] + low[a]), up = order.slice(0, left), cut = order[left]; up.forEach((i) => { if (cut == null || Math.abs(p[i] - p[cut]) > 1e-9) low[i]++; }); } else p.forEach((v, i) => { low[i] = Math.round(v); }); return p.map((v, i) => (v > 0 && low[i] === 0 ? '1% 미만' : `${low[i]}%`));
}
/** 억 원으로, 톤으로, 물로: the particle after a word or number. */
const ro = (t) => { const c = String(t).trim().slice(-1), n = { 0: 1, 3: 1, 6: 1 }[c], h = c.charCodeAt(0) - 0xac00, j = h >= 0 && h < 11172 ? h % 28 : null; return `${t}${j == null ? (n ? '으로' : '로') : j && j !== 8 ? '으로' : '로'}`; };
module.exports = { told, tell, day, ymd, md, when, period, follow, near, yearOf, yearSaid, amount, isAmount, ownUnit, inUnit, plain, shares, ro };
