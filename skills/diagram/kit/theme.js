// Colours and style. A theme gives paper, ink and eight hues; every hue has the same five roles in every theme:
//   base (strong fill), on (text on it), soft (quiet fill), mid (borders, lines), text (dark enough to read on paper and soft).
const hex6 = (c) => { const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(c || '').trim()); return m ? '#' + (m[1].length === 3 ? [...m[1]].map((x) => x + x).join('') : m[1]).toUpperCase() : null; };
const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4), gam = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255);
function lab(c) {
  const [r, g, b] = rgb(c).map(lin);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
function unlab([L, a, b]) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return '#' + [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]
    .map((v) => Math.round(255 * gam(Math.min(1, Math.max(0, v)))).toString(16).padStart(2, '0')).join('').toUpperCase();
}
/** k = 0 gives a, 1 gives b, mixed as the eye sees it. */
const mix = (a, b, k) => { const p = lab(a), q = lab(b); return unlab(p.map((v, i) => v + (q[i] - v) * k)); };
const lum = (c) => rgb(c).map(lin).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
const contrast = (a, b) => { const [p, q] = [lum(a), lum(b)].sort((x, y) => y - x); return (p + 0.05) / (q + 0.05); };
/** Moves c towards `to` until it stands out from `bg` by `min`. */
const readable = (c, bg, to, min = 4.5) => { let k = 0; while (k < 1 && contrast(mix(c, to, k), bg) < min) k += 0.05; return mix(c, to, Math.min(k, 1)); };

/** Ordinary colour words, English and Korean -> #hex. */
const WORDS = { red: '#D8322A', 빨강: '#D8322A', 빨간: '#D8322A', orange: '#E0701F', 주황: '#E0701F', yellow: '#E8B400', 노랑: '#E8B400', 노란: '#E8B400', green: '#2E8B4F', 초록: '#2E8B4F', 녹색: '#2E8B4F', blue: '#2563EB', 파랑: '#2563EB', 파란: '#2563EB', navy: '#1B3A6B', 남색: '#1B3A6B', 곤색: '#1B3A6B', purple: '#7C4DC4', violet: '#7C4DC4', 보라: '#7C4DC4', pink: '#D6457F', 분홍: '#D6457F', 핑크: '#D6457F', brown: '#8A5A2B', 갈색: '#8A5A2B', black: '#1B1B1B', 검정: '#1B1B1B', 검은: '#1B1B1B', gold: '#B98A1E', 금색: '#B98A1E', mint: '#1F9E8A', 민트: '#1F9E8A', skyblue: '#3A9BD9', 하늘: '#3A9BD9' };
const named = (c) => { const k = String(c).toLowerCase().replace(/[\s-]|색$/g, ''); return WORDS[k] || WORDS[`${k}색`] || null; };
const NAMES = ['blue', 'teal', 'orange', 'violet', 'rose', 'green', 'sky', 'brown'];
// Each theme is a look of its own. r, R: corners of cards and panels; bend: corners of lines; s: the surfaces kinds draw with
// (panel, card, end, decision, focus, tile) as box options; way: the three ranks of lines; big: title size; thin: light numerals.
const THEMES = {
  // white page, soft cool surfaces without outlines, one blue: product and strategy decks. The default.
  clean: { paper: '#FFFFFF', ink: '#17202B', sub: '#5C6978', line: '#E3E8EE', tint: '#F3F6FA', accent: '#2563EB', deep: '#22324A', hues: ['#3F6FD8', '#2B8C84', '#C9762B', '#7C68C4', '#C55A78', '#5B8F45', '#3A8DB5', '#977150'], r: 9, R: 16, lw: 0.9, bend: 11, big: 2.05,
    s: { panel: { fill: '#F3F6FA', line: null }, card: { fill: '#FFFFFF', line: '#E1E7EE' }, end: { fill: '#E8EDF4', line: null }, decision: { fill: '#E3ECFD', line: null, color: '#1D4AA8' }, focus: { fill: '#2563EB', line: null, color: '#FFFFFF' }, tile: { fill: '#E9F0FD', color: '#2F62D0' } },
    way: { main: ['#435267', 1.5], side: ['#95A3B5', 1.1], back: ['#95A3B5', 1.1, 'dash'] } },
  // printed report of a design studio: warm paper, black type, hairlines, square, one vermilion
  editorial: { paper: '#F8F4EC', ink: '#1B1815', sub: '#6B6155', line: '#D9CFBF', tint: '#EFE8DB', accent: '#D9401C', deep: '#1B1815', hues: ['#8C4A34', '#5F6F52', '#B3843B', '#6B5B73', '#A3503F', '#4F6B6A', '#7A6A52', '#3F4A54'], r: 0, R: 0, lw: 0.75, bend: 7, big: 2.7, rule: true, rows: true,
    s: { panel: { fill: null, line: null }, card: { fill: '#FFFDF8', line: '#D9CFBF' }, end: { fill: '#E9E0CF', line: null }, decision: { fill: '#EADFC9', line: null, color: '#1B1815' }, focus: { fill: '#D9401C', line: null, color: '#FFFFFF' }, tile: { fill: null, color: '#1B1815' } },
    way: { main: ['#1B1815', 1.35], side: ['#978A78', 0.95], back: ['#978A78', 0.95, 'dash'] } },
  // near-black screen, raised surfaces, lime light: technology, keynotes
  night: { paper: '#0C0F14', ink: '#F1F4F8', sub: '#98A4B5', line: '#29313D', tint: '#141922', accent: '#B9F04C', deep: '#1C2430', hues: ['#8FB4FF', '#6FD9C4', '#FFB26B', '#B9A5FF', '#FF92A8', '#A5DE7A', '#7FD3F2', '#D8BC95'], r: 8, R: 14, lw: 0.9, bend: 11, big: 2.05, dark: true,
    s: { panel: { fill: '#131821', line: '#1F2733' }, card: { fill: '#1C232E', line: '#303A48' }, end: { fill: '#252E3B', line: null }, decision: { fill: '#2B3626', line: '#4B6130', color: '#D5F79A' }, focus: { fill: '#B9F04C', line: null, color: '#12180A' }, tile: { fill: '#262F3C', color: '#C9D4E4' } },
    way: { main: ['#C4CEDB', 1.45], side: ['#66748A', 1.05], back: ['#66748A', 1.05, 'dash'] } },
  // schools, visitors, public notices: warm white, round and soft, larger type, several gentle colours
  warm: { paper: '#FFFBF4', ink: '#33271D', sub: '#74614F', line: '#EADFCD', tint: '#F9F1E3', accent: '#C6501C', deep: '#4A342A', hues: ['#C6501C', '#3B857C', '#C08A1E', '#7F68AE', '#C1566F', '#6F8F3A', '#4585AC', '#97704A'], r: 14, R: 22, lw: 1, bend: 13, big: 2.3,
    s: { panel: { fill: '#F9F1E3', line: null }, card: { fill: '#FFFFFF', line: '#EADFCD' }, end: { fill: '#F2E4CC', line: null }, decision: { fill: '#FCE3CF', line: null, color: '#93400F' }, focus: { fill: '#C6501C', line: null, color: '#FFFFFF' }, tile: { fill: '#FCE9DA', color: '#B24D1C' } },
    way: { main: ['#6B5442', 1.7], side: ['#B59F87', 1.2], back: ['#B59F87', 1.2, 'dash'] } },
  // engineering sheet: fine light lines on deep blue, a grid behind, square corners, arcs where lines cross
  blueprint: { paper: '#0F3057', ink: '#F0F7FF', sub: '#A9C6E3', line: '#3B658F', tint: '#143A66', accent: '#FFD166', deep: '#0A2442', hues: ['#8CC9FF', '#7FE0CC', '#FFC98A', '#C9B9FF', '#FFAFC2', '#BDE695', '#A8E3F5', '#E3CDA8'], r: 0, R: 0, lw: 0.9, bend: 4, big: 1.95, dark: true, grid: true, bridge: 'arc',
    s: { panel: { fill: '#13396A', line: '#3B658F', alpha: 0.75 }, card: { fill: '#0F3057', line: '#8FB9DF' }, end: { fill: '#1B4676', line: '#8FB9DF' }, decision: { fill: '#1B4676', line: '#FFD166', color: '#FFE3A3' }, focus: { fill: '#FFD166', line: null, color: '#0A2442' }, tile: { fill: null, color: '#BFE0FF' } },
    way: { main: ['#E3F1FF', 1.4], side: ['#86AFD6', 1], back: ['#86AFD6', 1, 'dash'] } },
  // ministries, local government, hospitals: navy and sky, orderly, small corners
  public: { paper: '#FFFFFF', ink: '#16222F', sub: '#516072', line: '#D3DDE8', tint: '#EDF3F9', accent: '#0B5CAD', deep: '#12355B', hues: ['#2A6DB0', '#2B8580', '#B9762A', '#5C69B2', '#B24E5B', '#5A8640', '#3C8FC0', '#7D6D53'], r: 4, R: 6, lw: 0.9, bend: 6, big: 2.05, bar: true,
    s: { panel: { fill: '#EDF3F9', line: null }, card: { fill: '#FFFFFF', line: '#C5D3E2' }, end: { fill: '#D8E5F2', line: null }, decision: { fill: '#D6E6F6', line: null, color: '#0B437F' }, focus: { fill: '#0B4F96', line: null, color: '#FFFFFF' }, tile: { fill: '#E1ECF7', color: '#0B5CAD' } },
    way: { main: ['#2D4B6B', 1.5], side: ['#8BA0B7', 1.05], back: ['#8BA0B7', 1.05, 'dash'] } },
  // for black and white printers and photocopies: no tints that turn to mud, meaning by weight, dash and black
  print: { paper: '#FFFFFF', ink: '#000000', sub: '#3D3D3D', line: '#9A9A9A', tint: '#F4F4F4', accent: '#000000', deep: '#000000', hues: ['#1F1F1F', '#5A5A5A', '#7A7A7A', '#3A3A3A', '#686868', '#2B2B2B', '#4B4B4B', '#707070'], r: 3, R: 4, lw: 0.9, bend: 6, big: 2.05, print: true,
    s: { panel: { fill: '#FFFFFF', line: '#9A9A9A' }, card: { fill: '#FFFFFF', line: '#2B2B2B' }, end: { fill: '#EDEDED', line: '#2B2B2B' }, decision: { fill: '#FFFFFF', line: '#000000', color: '#000000' }, focus: { fill: '#111111', line: null, color: '#FFFFFF' }, tile: { fill: null, color: '#000000' } },
    way: { main: ['#000000', 1.6], side: ['#4A4A4A', 0.9], back: ['#4A4A4A', 0.9, 'dash'] } },
};

function theme(name = 'clean', o = {}) {
  const base = typeof name === 'object' ? { ...THEMES.clean, ...name } : THEMES[name];
  if (!base) { const T = theme('clean', o); T.notes.push(`테마 '${name}'은(는) 없어 'clean'으로 그렸습니다. 있는 테마: ${Object.keys(THEMES).join(', ')}`); return T; }
  const T = { name: typeof name === 'string' ? name : 'own', font: 'Malgun Gothic', ...base, ...o.colors, hues: [...((o.colors || {}).hues || base.hues)] };
  T.s = Object.fromEntries(Object.entries({ ...THEMES.clean.s, ...base.s }).map(([k, v]) => [k, { ...v }])); T.way = Object.fromEntries(Object.entries({ ...THEMES.clean.way, ...base.way }).map(([k, v]) => [k, [...v]]));
  T.notes = []; let brand = [].concat(o.brand || []).map((b) => { const c = hex6(b) || named(b); if (!c) T.notes.push(`회사 색 '${b}'을(를) 읽지 못했습니다. '#E4002B'처럼 적으세요.`); return c; }).filter(Boolean);
  // a colour that can't be seen on this paper leads nowhere
  if (brand.length && contrast(brand[0], T.paper) < 1.35) { T.notes.push(`회사 색 ${brand[0]}은(는) 바탕과 거의 같아 강조에 쓰지 않았습니다.`); brand = brand.slice(1); }
  if (brand.length) {
    // the brand colour is the focus; quiet surfaces take a breath of it; the hue nearest to it makes room, so that two groups never look alike
    const [b] = brand, p = lab(b), q = (h) => lab(h), d = (h) => Math.hypot(p[1] - q(h)[1], p[2] - q(h)[2]); T.accent = T.dark ? readable(b, T.paper, '#FFFFFF', 4) : b;
    const near = T.hues.reduce((m, h, i) => (d(h) < d(T.hues[m]) ? i : m), 0), on = contrast('#FFFFFF', T.accent) >= 3.9 ? '#FFFFFF' : contrast('#FFFFFF', T.accent) >= contrast('#14181F', T.accent) ? '#FFFFFF' : '#14181F';
    T.hues.splice(near, 1); T.hues.unshift(...brand); T.hues = T.hues.slice(0, 8);
    Object.assign(T.s.focus, { fill: T.accent, color: on }); const breath = (c, k) => mix(T.paper, c, k);
    if (!T.print && !T.dark) { const text = readable(b, breath(b, 0.12), T.ink, 5); Object.assign(T.s.decision, { fill: breath(b, 0.12), color: text }); if (T.s.tile.fill) Object.assign(T.s.tile, { fill: breath(b, 0.09), color: text }); if (!T.rule) { const [, x, y] = lab(b), k = 0.012 / (Math.hypot(x, y) || 1), soft = (c) => { const [L] = lab(c); return unlab([L, x * k, y * k]); }; for (const n of ['panel', 'end']) if (T.s[n].fill) T.s[n].fill = soft(T.s[n].fill); T.tint = soft(T.tint); } }
    if (T.dark) { T.s.decision = { fill: mix(T.accent, T.paper, 0.82), line: mix(T.accent, T.paper, 0.55), color: mix(T.accent, '#FFFFFF', 0.45) }; }
  }
  if (o.font) T.font = o.font;
  const cache = new Map();
  const build = (c) => {
    const on = contrast('#FFFFFF', c) >= 3.9 ? '#FFFFFF' : contrast('#FFFFFF', c) > contrast('#10151D', c) ? '#FFFFFF' : T.dark ? '#0E131B' : '#1B1B1B';
    const soft = T.print ? '#FFFFFF' : mix(c, T.paper, T.dark ? 0.83 : 0.91);
    return { base: c, on, soft, softer: T.print ? '#FFFFFF' : mix(c, T.paper, T.dark ? 0.91 : 0.955), mid: mix(c, T.paper, T.dark ? 0.35 : 0.45), text: readable(c, soft, T.ink, 4.6) };
  };
  /** 0…7, 'blue' … 'brown', 'accent', 'deep', 'gray' or '#hex' -> { base, on, soft, softer, mid, text } */
  T.hue = (c = 0) => {
    if (cache.has(c)) return cache.get(c);
    const v = c === 'accent' ? T.accent : c === 'deep' ? T.deep : c === 'gray' || c === 'grey' ? mix(T.sub, T.paper, 0.1)
      : typeof c === 'number' ? T.hues[((c % 8) + 8) % 8 % T.hues.length] : hex6(c) || T.hues[NAMES.indexOf(c)] || THEMES.clean.hues[NAMES.indexOf(c)];
    if (!v && named(c)) return T.hue(named(c)); if (!v) { T.notes.push(`색 이름 '${c}'을(를) 몰라 테마 색으로 그렸습니다. 쓸 수 있는 이름: ${NAMES.join(', ')}, accent, gray 또는 '#1F5FD0'`); const h = T.hue(String(c).length % 8); cache.set(c, h); return h; }
    const h = build(v); cache.set(c, h); return h;
  };
  // states of work: colours far from the accent, lightness steps that survive grey print
  const far = (list) => list.reduce((m, c) => { const d = (h) => { const x = lab(h), y = lab(T.accent); return Math.min(0.16, Math.hypot(x[1] - y[1], x[2] - y[2])); }; return d(c) > d(m) + 0.02 ? c : m; }), paint = (c) => ({ fill: c, line: null, color: contrast('#FFFFFF', c) >= 4 ? '#FFFFFF' : '#14181F' });
  T.state = T.print ? { done: { fill: '#D0D0D0', line: '#6A6A6A', color: '#000000' }, running: { fill: '#6A6A6A', line: null, color: '#FFFFFF' }, late: { fill: '#000000', line: null, color: '#FFFFFF' }, planned: { fill: '#FFFFFF', line: '#555555', dash: 'dash', color: '#000000' }, hold: { fill: '#FFFFFF', line: '#000000', color: '#000000' } }
    : { done: { fill: T.dark ? mix('#5C6B80', T.paper, 0.25) : mix('#8FA0B3', T.paper, 0.45), line: null, color: T.dark ? '#E6ECF4' : '#22303F' }, running: paint(far(T.dark ? ['#3FBF9B', '#6AA8FF', '#C9A2FF'] : ['#15806A', '#3470CC', '#7458C0'])), late: paint(far(T.dark ? ['#F0605C', '#E55FA6', '#FFB347'] : ['#C93A3A', '#A8326E', '#8A2F12'])), planned: { fill: T.paper, line: mix(T.sub, T.paper, 0.35), dash: 'dash', color: T.ink }, hold: paint(far(T.dark ? ['#F2C14E', '#C9A2FF'] : ['#E3A62B', '#B59BE0'])) };
  T.mix = mix; T.on = (c) => build(hex6(c)).on;
  return T;
}
module.exports = { theme, THEMES, NAMES, mix, hex6, contrast, lum, lab };
