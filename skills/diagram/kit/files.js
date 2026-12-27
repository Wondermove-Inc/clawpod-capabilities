// Zip files, pictures, and Chromium for PDF and PNG.
const fs = require('fs'), path = require('path'), zlib = require('zlib'), os = require('os'), { spawnSync } = require('child_process');

let CRC;
const crc = zlib.crc32 || ((b) => { CRC = CRC || Array.from({ length: 256 }, (_, i) => { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; }); let c = -1; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; });
/** { 'path': string | Buffer } -> zip Buffer */
function zip(files) {
  const parts = [], dir = []; let at = 0;
  for (const [name, data] of Object.entries(files)) {
    const nm = Buffer.from(name), raw = Buffer.isBuffer(data) ? data : Buffer.from(data), z = zlib.deflateRawSync(raw), h = Buffer.alloc(30);
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(20, 4); h.writeUInt16LE(0x800, 6); h.writeUInt16LE(8, 8); h.writeUInt16LE(0x21, 12); h.writeUInt32LE(crc(raw) >>> 0, 14); h.writeUInt32LE(z.length, 18); h.writeUInt32LE(raw.length, 22); h.writeUInt16LE(nm.length, 26);
    const c = Buffer.alloc(46); c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(20, 4); h.copy(c, 6, 4, 30); c.writeUInt32LE(at, 42);
    parts.push(h, nm, z); dir.push(c, nm); at += 30 + nm.length + z.length;
  }
  const d = Buffer.concat(dir), e = Buffer.alloc(22), k = Object.keys(files).length; e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(k, 8); e.writeUInt16LE(k, 10); e.writeUInt32LE(d.length, 12); e.writeUInt32LE(at, 16);
  return Buffer.concat([...parts, d, e]);
}
/** zip Buffer -> { path: Buffer } (names matching `want` only) */
function unzip(b, want = /./) {
  let e = b.length - 22; while (e >= 0 && b.readUInt32LE(e) !== 0x06054b50) e--; if (e < 0) throw new Error('zip 파일이 아닙니다');
  const out = {}; let p = b.readUInt32LE(e + 16);
  for (let i = b.readUInt16LE(e + 10); i > 0; i--) {
    const nl = b.readUInt16LE(p + 28), name = b.toString('utf8', p + 46, p + 46 + nl), at = b.readUInt32LE(p + 42), size = b.readUInt32LE(p + 20), m = b.readUInt16LE(p + 10);
    if (want.test(name)) { const s = at + 30 + b.readUInt16LE(at + 26) + b.readUInt16LE(at + 28), z = b.subarray(s, s + size); out[name] = m ? zlib.inflateRawSync(z) : z; }
    p += 46 + nl + b.readUInt16LE(p + 30) + b.readUInt16LE(p + 32);
  }
  return out;
}

const seen = new Map();
/** Reads png, jpg, gif, webp or svg: { data, mime, ext, w, h, uri } */
function picture(file) {
  const f = path.resolve(file); if (seen.has(f)) return seen.get(f);
  const d = fs.readFileSync(f); let w = 0, h = 0, mime = 'image/png', ext = 'png';
  if (d.readUInt32BE(0) === 0x89504e47) { w = d.readUInt32BE(16); h = d.readUInt32BE(20); } else if (d[0] === 0xff && d[1] === 0xd8) {
    mime = 'image/jpeg'; ext = 'jpeg'; let p = 2, turn = 1;
    while (p < d.length) { const m = d[p + 1], l = d.readUInt16BE(p + 2); if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) { h = d.readUInt16BE(p + 5); w = d.readUInt16BE(p + 7); break; } p += 2 + l; } void turn;
  } else if (d.toString('latin1', 0, 3) === 'GIF') { mime = 'image/gif'; ext = 'gif'; w = d.readUInt16LE(6); h = d.readUInt16LE(8); } else if (d.toString('latin1', 8, 12) === 'WEBP') { // Office reads no webp
    const t = path.join(os.tmpdir(), `dg-${process.pid}-${seen.size}.png`); run('convert', [f, t]); const r = picture(t); fs.unlinkSync(t); seen.set(f, r); return r;
  } else { const s = d.toString('utf8'); if (!/<svg/i.test(s)) throw new Error(`그림을 읽을 수 없습니다: ${file}`); mime = 'image/svg+xml'; ext = 'svg'; const vb = /viewBox="([^"]+)"/.exec(s), a = (k) => parseFloat((new RegExp(`<svg[^>]*\\s${k}="([\\d.]+)(?:px|pt|mm)?"`).exec(s) || [])[1]); const v = vb ? vb[1].trim().split(/[\s,]+/).map(Number) : [0, 0, 100, 100]; w = a('width') || v[2]; h = a('height') || v[3]; }
  const r = { data: d, mime, ext, w, h, file: f, uri: `data:${mime};base64,${d.toString('base64')}` }; seen.set(f, r); return r;
}
function run(cmd, args, o = {}) { const r = spawnSync(cmd, args, { encoding: 'utf8', maxBuffer: 1 << 28, ...o }); if (r.error) throw r.error; if (r.status) throw new Error(`${cmd}: ${(r.stderr || r.stdout || '').slice(-600)}`); return r.stdout; }
const chrome = () => { if (process.env.CHROMIUM) return process.env.CHROMIUM; for (const c of ['chromium', 'google-chrome', 'chromium-browser', 'chrome']) if (!spawnSync(c, ['--version']).error) return c; throw new Error('chromium이 없습니다. 있는 곳을 CHROMIUM=/경로 로 알려 주세요'); };

/** SVG strings -> one PDF, a page each in its own size. */
function pdf(svgs, sizes, out) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dg-'));
  const css = sizes.map(([w, h], i) => `@page p${i}{size:${w}pt ${h}pt;margin:0}.p${i}{page:p${i};width:${w}pt;height:${h - 0.5}pt}`).join('');
  fs.writeFileSync(`${tmp}/a.html`, `<!doctype html><html lang="ko"><meta charset="utf-8"><style>html,body{margin:0}div{overflow:hidden;break-after:page}div:last-child{break-after:auto}svg{display:block}${css}</style>${svgs.map((s, i) => `<div class="p${i}">${s.replace(/id="c(\d+)"/g, `id="c${i}_$1"`).replace(/url\(#c(\d+)\)/g, `url(#c${i}_$1)`)}</div>`).join('')}</html>`);
  try { run(chrome(), ['--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', `--user-data-dir=${tmp}/u`, `--print-to-pdf=${tmp}/a.pdf`, `file://${tmp}/a.html`]); fs.copyFileSync(`${tmp}/a.pdf`, out); } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}
/** PDF pages -> PNG files, across[i] pixels wide; drawn twice as large and scaled down, so that equal lines stay equally wide. */
function png(pdfFile, names, across) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dg-'));
  try { names.forEach((f, i) => { const w = Math.round(across[i]), big = w <= 4000 ? 2 : 1; run('pdftoppm', ['-png', '-singlefile', '-f', String(i + 1), '-l', String(i + 1), '-scale-to-x', String(w * big), '-scale-to-y', '-1', pdfFile, `${tmp}/${i}`]); if (big === 2) run('convert', [`${tmp}/${i}.png`, '-filter', 'Box', '-resize', '50%', '-define', 'png:compression-level=9', f]); else fs.copyFileSync(`${tmp}/${i}.png`, f); }); } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}

// ---- whose file is it: every file carries a mark made from its own content and the name it was written for. Any change by another program breaks the mark.
const sha = (...p) => { const h = require('crypto').createHash('sha1'); for (const q of p) h.update(q); return h.digest('hex'); }, CORE = 'docProps/core.xml', parts = (z) => sha(...Object.keys(z).filter((n) => n !== CORE).sort().flatMap((n) => [n, z[n]]));
const TAIL = { svg: /\n<!-- kit (\w{8}) (\w{40}) -->\n?$/, drawio: /\n<!-- kit (\w{8}) (\w{40}) -->\n?$/, html: /\n<!-- kit (\w{8}) (\w{40}) -->\n?$/, pdf: /\n%kit (\w{8}) (\w{40})\n?$/ };
const chunk = (b) => { for (let p = 8; p + 12 <= b.length;) { const n = b.readUInt32BE(p); if (b.toString('latin1', p + 4, p + 12) === 'tEXtkit\0') return [p, p + 12 + n]; p += 12 + n; } return null; };
/** Writes the mark into a finished file. */
function sign(file, base) {
  const ext = path.extname(file).slice(1), tag = sha(base).slice(0, 8), b = fs.readFileSync(file);
  if (ext === 'pptx') { const z = unzip(b), m = `kit ${tag} ${parts(z)}`; z[CORE] = Buffer.from(String(z[CORE]).replace('</cp:coreProperties>', `<dc:identifier>${m}</dc:identifier></cp:coreProperties>`)); fs.writeFileSync(file, zip(z)); } else if (ext === 'png') { const t = Buffer.from(`tEXtkit\0${tag} ${sha(b)}`, 'latin1'), c = Buffer.alloc(t.length + 8); c.writeUInt32BE(t.length - 4, 0); t.copy(c, 4); c.writeUInt32BE(crc(t) >>> 0, t.length + 4); fs.writeFileSync(file, Buffer.concat([b.subarray(0, b.length - 12), c, b.subarray(b.length - 12)])); } else if (TAIL[ext]) fs.appendFileSync(file, ext === 'pdf' ? `\n%kit ${tag} ${sha(b)}\n` : `\n<!-- kit ${tag} ${sha(b)} -->\n`);
}
/** Is this file as the kit wrote it for this name? */
function ours(file, base) {
  const ext = path.extname(file).slice(1), tag = sha(base).slice(0, 8), b = fs.readFileSync(file);
  try {
    if (ext === 'pptx') { const z = unzip(b), m = /<dc:identifier>kit (\w{8}) (\w{40})</.exec(String(z[CORE])); return !!m && m[1] === tag && m[2] === parts(z); }
    if (ext === 'png') { const c = chunk(b); if (!c) return false; const [t, h] = b.toString('latin1', c[0] + 12, c[1] - 4).split(' '); return t === tag && h === sha(Buffer.concat([b.subarray(0, c[0]), b.subarray(c[1])])); }
    const t = b.toString('latin1'), m = TAIL[ext] && TAIL[ext].exec(t); return !!m && m[1] === tag && m[2] === sha(b.subarray(0, m.index));
  } catch { return false; }
}
module.exports = { zip, unzip, picture, pdf, png, run, sign, ours };
