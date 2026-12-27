// People and what is between them: a relationship chart for four to about twenty persons with a word on every line.
const { outline, links, join } = require('../read.js');
const { flowchart } = require('../flow.js');
const tx = require('../text.js');

/** Sorts of relation: colour, weight, dash, sign. Recognised by their words, or set with {love} … behind the label. */
const SORT = {
  love: { label: '사랑', color: '#D6456B', dark: '#FF86A6', lw: 1.35, sign: 'heart', re: /사랑|연인|애인|약혼|부부|남편|아내|호감|썸|첫사랑|love/i },
  past: { label: '지난 사이', color: '#B0788A', dark: '#C99AAB', lw: 1.1, dash: 'dash', sign: 'heart-off', re: /^전\s|전남편|전처|이혼|헤어|옛/ },
  conflict: { label: '갈등', color: '#D9601F', dark: '#FF9F5E', lw: 1.35, sign: 'bolt', re: /라이벌|경쟁|대립|갈등|원수|적대|복수|배신|미워|숙적|협박|내쫓|쫓아내|때리|때림|때린|괴롭|빼앗|부러뜨|독차지|혼내|속이|속임|모함|질투/ },
  kind: { label: '은혜·도움', color: '#1F8A70', dark: '#6FD9C4', lw: 1.25, sign: 'heart-handshake', re: /은혜|은인|보은|도와|도움|돕|구해|구함|살려|고쳐|지켜|보호|후원|선물/ },
  secret: { label: '비밀·의혹', color: '#7A5CC0', dark: '#BBA4FF', lw: 1.2, dash: 'dash', sign: 'lock', re: /비밀|의혹|의심|관련|죽음|사건|추적|쫓|숨기|조사|수사/ },
  family: { label: '가족', color: null, lw: 1.6, sign: null, re: /아버지|어머니|엄마|아빠|부모|아들|딸|남매|형제|자매|동생|누나|오빠|언니|형$|가족|조부|할머니|할아버지|손자|손녀|부자|모녀|부녀|모자|사촌|삼촌|이모|고모/ },
  work: { label: '일', color: '', lw: 1.1, sign: null, re: /비서|상사|부하|동료|직원|회사|사수|후배|선배|고용|의뢰|파트너|제자|스승/ },
  other: { label: '그 밖의 사이', color: '', lw: 1.1, sign: null, re: /./ },
};
const FRIEND = /친구|지인|이웃|동창/, ORDER = ['past', 'love', 'conflict', 'kind', 'secret', 'family', 'work', 'other'];
const guess = (t) => FRIEND.test(t || '') ? 'other' : ORDER.find((k) => SORT[k].re.test(t || ''));

/** people: outline "무리 > 이름 | 역할 | 한 줄 {focus, photo:파일, icon:…, 고인}"; one {focus} stands large in the middle; a person only spoken of is a person too: {고인} or {언급}.
 *  links: "a > b: 짝사랑", "a -- b: 남매", "a <> b: 라이벌"; the sort follows from the words or "{love|past|conflict|kind|secret|family|work}". Two lines a > b and b > a carry both views. "a > b: 1. 글" numbers the events of a story. ending: how it ends, in a band below. */
function people(S, spec) {
  const T = S.T, tree = outline(spec.people), grouped = tree.some((n) => n.children.length), list = grouped ? tree.flatMap((g) => (g.children.length ? g.children.map((n) => ({ ...n, camp: g.label })) : [g])) : tree, camps = [...new Set(list.map((n) => n.camp).filter(Boolean))], id = new Map(list.flatMap((n) => [[n.label, n.id], [n.id, n.id]]));
  const E = join(S, links(spec.links), id, 'people').map((e) => { const step = /^(\d{1,2})[.)]\s*(.+)$/.exec(e.label || ''); if (step) { e.no = +step[1]; e.label = step[2]; } const sort = SORT[e.color] ? e.color : guess(e.label); return { ...e, no: e.no, sort }; });
  const deg = (n) => E.filter((e) => e.a === n.id || e.b === n.id).length, star = list.find((n) => n.focus) || list.reduce((a, n) => (deg(n) > deg(a) ? n : a)), gone = (n) => n.고인 || n.언급 || n.mention;
  S.expect(list.map((n) => [n.label, ...n.cells]), E.map((e) => e.label), camps); const used = ORDER.filter((k) => E.some((e) => e.sort === k)), col = (k) => { const q = SORT[k]; return T.print ? T.ink : q.color === null ? S.way('main').color : q.color ? (T.dark ? q.dark : q.color) : S.way('side').color; };
  const both = used.includes('work') && used.includes('other'), words = { ...Object.fromEntries(ORDER.map((k) => [k, SORT[k].label])), ...spec.lines }; const sorts = used.filter((k) => !(both && k === 'other')), short = E.every((e) => e.label) && camps.length + sorts.length > 5; // every line says itself what it is: then the legend names the camps only
  S.legend([...camps.map((c, i) => ({ label: c, shape: 'circle', fill: T.hue(i).mid })), ...(short ? [] : sorts).map((k) => ({ label: both && k === 'work' ? `${words.work}·${words.other}` : words[k], line: true, stroke: col(k), lw: SORT[k].lw * 1.4 * S.u / 12, dash: SORT[k].dash }))]);
  const hue = (n) => (n.camp ? T.hue(camps.indexOf(n.camp)) : T.hue('gray')), big = (n) => (n === star ? 1.28 : 1);
  const width = (n, u) => Math.max(u * 11, tx.width(n.label, u * 1.2, true) + u * 5.4, ...n.cells.map((c) => tx.balance(c, 2, u * 0.9) + u * 5.4)), W = (f) => Math.min(S.u * f * 16, Math.max(...list.map((n) => width(n, S.u * f)))), body = (n, u, w) => tx.layout(tx.paras([{ t: n.label, size: u * 1.2, bold: true }, ...n.cells.map((t) => ({ t, size: u * 0.9, gap: u * 0.08 }))], { size: u }), w - u * 5).h, H = (f) => Math.max(S.u * f * 4.4, ...list.map((n) => body(n, S.u * f, W(f)) + S.u * f * 1.3));
  // the middle of the grid belongs to the leading person; with four or five others in a row it stays free
  const N = list.length, wide = S.area.w > S.area.h * 1.1, few = wide && N <= 6, cols = wide ? (N <= 4 ? 3 : N <= 9 ? 3 : N <= 14 ? 5 : 5) : N <= 6 ? 2 : 3;
  flowchart(S, {
    nodes: list.map((n) => ({ id: n.id, group: undefined, col: n === star && !n.col ? Math.floor(cols / 2) : n.col, row: n === star && n.row == null && !few ? 1 : n.row, size: (f) => [W(f) * big(n), H(f) * big(n)], draw: (P, x, y, w, h, f) => {
      const u = P.u * f * big(n), c = hue(n), dead = gone(n), main = n === star, card = P.look('card'), a = u * 3.1, ax = x + u * 0.85, ay = y + (h - a) / 2, initial = [...n.label.replace(/\s/g, '')][0];
      P.group(n.label, () => {
        P.box(n.id, x, y, w, h, { ...card, fill: main ? (T.print ? T.paper : c.soft) : dead ? T.paper : card.fill, line: main ? c.base : dead ? T.mix(T.sub, T.paper, 0.35) : c.mid, dash: dead ? 'dash' : undefined, lw: (main ? 2 : 1.1) * P.u / 12, r: (T.R || 0) * u / 14, align: 'left', pad: [u * 4.7, 0, u * 0.5, 0], text: [{ t: n.label, size: u * 1.2, bold: true, color: dead ? T.sub : T.ink }, ...n.cells.map((t) => ({ t, size: u * 0.9, gap: u * 0.08, color: T.sub }))], name: n.label });
        if (n.photo && P.picture(n.photo)) { P.box(null, ax - 1.5, ay - 1.5, a + 3, a + 3, { shape: 'circle', fill: c.mid, line: null, name: '사진 테' }); P.image(n.photo, ax, ay, a, a, { round: true, name: `${n.label} 사진` }); }
        else { P.box(null, ax, ay, a, a, { shape: 'circle', fill: dead ? T.mix(T.sub, T.paper, 0.75) : main ? c.base : T.print ? T.paper : c.soft, line: dead || main ? null : c.mid, lw: 1 * P.u / 12, pad: 0, text: n.icon ? undefined : [{ t: initial, size: u * 1.4, bold: true, color: dead ? T.ink : main ? c.on : c.text, nowrap: true }], name: `${n.label} 얼굴` }); if (n.icon) P.icon(n.icon, ax + a * 0.22, ay + a * 0.22, a * 0.56, main ? c.on : c.text); }
      });
    } })),
    edges: E.map((e) => { const q = SORT[e.sort], c = col(e.sort); return { a: e.a, b: e.b, label: e.label, color: c, lw: q.lw * S.u / 12 * (e.main ? 1.9 : 1.4), dash: e.dash ? 'dash' : q.dash, head: e.plain ? 'none' : 'arrow', both: e.both, sign: q.sign || undefined, no: e.no, signColor: c, w: e.a === star.id || e.b === star.id ? 1.5 : 1 }; }),
    order: false, sub: wide ? (few ? 2 : N > 7 ? 4 : 3) : 6, gap: (f) => [S.u * f * 4.6, S.u * f * 3], sizes: [1.75, 1.55, 1.4, 1.25, 1.12, 1, 0.9, 0.8, 0.7], loose: true, even: true, clear: 1.2,
  });
}
module.exports = { people };
