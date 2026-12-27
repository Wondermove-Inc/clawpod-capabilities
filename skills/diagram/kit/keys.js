// The keys of a source: which ones a kind cannot do without, which ones it reads, and what a mistyped one was meant to be.
const fs = require('fs'), path = require('path');
const NEED = Object.fromEntries(Object.entries({
  items: 'treemap funnel pyramid cycle flywheel venn before compare roadmap stages guide notice swot matrix risk canvas strata classify setup issue mindmap goals fishbone forces drivers',
  people: 'org contacts stakeholders people family', tasks: 'gantt pert', parts: 'wbs dfd arch infra topology volcano', tables: 'erd tabledef seating', links: 'state depend', steps: 'process approval recipe scenery',
  flows: 'sankey', classes: 'classes', sections: 'poster', stages: 'journey supply', main: 'valuechain', process: 'sipoc', events: 'timeline', stones: 'milestones', cards: 'kanban', do: 'safety', floors: 'floors', tracks: 'runofshow', days: 'trip', nodes: 'network', layers: 'tiers', racks: 'rack', signals: 'timing', ideas: 'concept', tree: 'decision',
}).flatMap(([k, v]) => v.split(' ').map((n) => [n, [k]])));
Object.assign(NEED, { sequence: ['actors', 'steps'], matrixorg: ['across', 'down', 'people'], raci: ['roles', 'tasks'], ecosystem: ['center', 'groups'], usecase: ['actors', 'cases'], git: ['branches', 'steps'] });
const OTHER = { process: 'phases' }; // a key that may stand for the main one
const COMMON = 'kind title subtitle theme page note source stats legend legendAt brand logo ending conclusion px formats extra draw margin fill font colors connectors crop id pages part left keep fresh startNo'.split(' ');
const SIDE = new Set([...COMMON, 'links', 'relations', 'words', 'unit', 'lines', 'marks']);

let files; const read = (kind) => { // every spec.x in the file of a kind and in the engine
  if (!files) { const own = path.join(__dirname, 'kinds'), scan = (t) => { return new Set([...[...t.matchAll(/\bspec\??\.(\w+)/g)].map((m) => m[1]), ...[...t.matchAll(/\{([^{}=]*)\}\s*=\s*(?:S\.)?spec\b/g)].flatMap((m) => m[1].split(',').map((q) => q.split(/[:=]/)[0].trim()))].filter(Boolean)); }; files = { of: {}, own: {}, engine: new Set(fs.readdirSync(__dirname).filter((f) => f.endsWith('.js') && f !== 'keys.js').flatMap((f) => [...scan(fs.readFileSync(path.join(__dirname, f), 'utf8'))])) }; for (const f of fs.readdirSync(own).filter((n) => n.endsWith('.js'))) { const k = scan(fs.readFileSync(path.join(own, f), 'utf8')); for (const [n, fn] of Object.entries(require(path.join(own, f)))) { files.of[n] = k; const mine = scan(fn.toString()); files.own[n] = (NEED[n] || []).some((q) => mine.has(q)) ? mine : k; } } }
  return files.of[kind] || new Set();
};
const far = (a, b) => { a = a.toLowerCase(); b = b.toLowerCase(); const d = [...Array(b.length + 1).keys()]; for (let i = 1; i <= a.length; i++) { let p = d[0]; d[0] = i; for (let j = 1; j <= b.length; j++) { const q = d[j]; d[j] = Math.min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] === b[j - 1] ? 0 : 1)); p = q; } } return d[b.length]; };
const near = (k, list) => { const [b] = list.filter((q) => q !== k).map((q) => [far(k, q), q]).sort((x, y) => x[0] - y[0]); return b && b[0] <= Math.max(1, Math.floor(Math.min(k.length, b[1].length) / 3)) ? b[1] : null; };
const text = (v) => (Array.isArray(v) && v.length > 0) || (typeof v === 'string' && /\S/.test(v) && v.includes('\n'));

/** The source as the kind understands it: a misspelt key is read as the one it is nearest to, a lone outline under a strange key as the main one. -> { spec, notes, missing, takes } */
function keys(spec) {
  const need = NEED[spec.kind]; if (spec.draw || !spec.kind || !need) return { spec, notes: [], missing: [], takes: '' };
  const given = Object.keys(spec).filter((k) => spec[k] !== undefined), has = (k) => spec[k] !== undefined, odd = given.filter((k) => !need.includes(k) && !COMMON.includes(k)), notes = [], out = { ...spec }; if (!odd.length && need.every(has)) return { spec, notes, missing: [], takes: '' };
  const known = read(spec.kind), strange = odd.filter((k) => !known.has(k) && !files.engine.has(k)), names = [...new Set([...need, ...known])].filter((k) => !COMMON.includes(k)), takes = [...need, ...names.filter((k) => !need.includes(k) && files.own[spec.kind].has(k)).sort()].join(', '), used = (from, to) => { out[to] = out[from]; delete out[from]; notes.push(`'${from}' 키를 '${to}'(으)로 읽었습니다(kind '${spec.kind}').`); };
  let missing = need.filter((k) => !has(k) && !(OTHER[spec.kind] && has(OTHER[spec.kind])));
  for (const k of [...strange]) { const n = near(k, missing.length ? [...missing, ...names, ...COMMON] : [...names, ...COMMON]); if (n && n !== 'colors' && out[n] === undefined) { used(k, n); strange.splice(strange.indexOf(k), 1); missing = missing.filter((q) => q !== n); } else if (!text(spec[k])) notes.push(`'${k}' 키는 kind '${spec.kind}'이(가) 읽지 않습니다${n ? `(가까운 이름: ${n})` : ''}. 받는 키: ${takes}`); }
  if (missing.length) { const lone = Object.keys(out).filter((k) => !need.includes(k) && !SIDE.has(k) && text(out[k])); if (missing.length === 1 && lone.length === 1) { used(lone[0], missing[0]); strange.splice(0, strange.length, ...strange.filter((k) => k !== lone[0])); missing = []; } }
  for (const k of strange) if (text(spec[k])) notes.push(`'${k}' 키는 kind '${spec.kind}'이(가) 읽지 않아 그 글이 그림에 없습니다. 받는 키: ${takes}`);
  return { spec: out, notes, missing, takes, bare: !given.some((k) => !COMMON.includes(k) && (typeof spec[k] === 'object' || text(spec[k]))) };
}
module.exports = { keys, NEED };
