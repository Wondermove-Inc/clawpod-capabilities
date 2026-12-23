#!/usr/bin/env node
// Render .hwp/.hwpx without a window: PDF, one PNG per page, a contact sheet and text (@rhwp/core + Chromium).
// The PNGs are made from the PDF, so what you look at is what you deliver. The input is never changed.
//   node render.mjs in.hwpx out/          -> out/in.pdf, out/in-1.png ..., out/in-pages.png, out/in.txt
// For the kit and edit.py:
//   node render.mjs in.hwpx --pages 0:3 1:0   -> JSON page numbers of section:paragraph (contents table)
//   node render.mjs in.hwpx --rows 0:3        -> JSON: how many rows of that paragraph's table stand on its first page
//   node render.mjs a.hwp --compare b.hwpx    -> JSON: text lines lost and added, page counts, pages that break differently
//   node render.mjs in.hwp --convert out.hwp  -> opens what python-hwpx cannot (read-only copies, HWP 3) and saves it as an ordinary file
import { execFileSync, execSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { basename, dirname, extname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [src, out, ...rest] = process.argv.slice(2);
if (!src || !out) { console.error('usage: node render.mjs in.hwpx out/'); process.exit(2); }
const need = createRequire(import.meta.url);
const find = () => { try { return need.resolve('@rhwp/core'); } catch { return need(join(execSync('npm root -g').toString().trim(), '@rhwp/core/package.json')) && join(execSync('npm root -g').toString().trim(), '@rhwp/core/rhwp.js'); } };
let lib;
try { lib = find(); } catch { execSync('npm install -g @rhwp/core', { stdio: ['ignore', 'ignore', 'inherit'] }); lib = find(); }
const { default: init, HwpDocument } = await import(pathToFileURL(lib));
// Only asked for fonts rhwp has no built-in widths for: full width for Hangul, half for the rest.
globalThis.measureTextWidth = (font, text) => {
  const size = parseFloat(/([\d.]+)px/.exec(font)?.[1] ?? 10);
  return [...text].reduce((w, c) => w + (c.codePointAt(0) > 0x2e7f ? size : size * 0.52), 0);
};
await init({ module_or_path: readFileSync(join(dirname(lib), 'rhwp_bg.wasm')) });
const open = (file) => new HwpDocument(new Uint8Array(readFileSync(file)));
const doc = open(src);
const show = (value) => { console.log(JSON.stringify(value)); process.exit(0); };
const pageOf = (at) => JSON.parse(doc.getPageOfPosition(...at)).page ?? null;

if (out === '--pages') show(rest.map((p) => pageOf(p.split(':').map(Number))));
if (out === '--rows') {
  show(rest.map((p) => {
    const at = p.split(':').map(Number);
    const box = JSON.parse(doc.getPageControlLayout(pageOf(at))).controls.find((c) => c.type === 'table' && c.secIdx === at[0] && c.paraIdx === at[1]);
    return new Set(box?.cells.map((c) => c.row)).size;
  }));
}
if (out === '--convert') {
  doc.convertToEditable();
  writeFileSync(rest[0], rest[0].endsWith('.hwp') ? doc.exportHwp() : doc.exportHwpx());
  process.exit(0);
}
if (out === '--compare') {
  const other = open(rest[0]);
  const count = (d) => d.getTextFileText().split('\n').reduce((m, l) => { const k = l.replace(/\s+/g, ' ').trim(); return k ? m.set(k, (m.get(k) ?? 0) + 1) : m; }, new Map());
  const minus = (a, b) => [...a].filter(([k, n]) => n > (b.get(k) ?? 0)).map(([k]) => k);
  const drawn = (d, i) => i < d.pageCount() ? [...d.renderPageSvg(i).matchAll(/<text[^>]*>([^<]*)/g)].map((m) => m[1]).join('').replace(/\s/g, '') : null;
  const [a, b] = [count(doc), count(other)];
  const breaks = [];
  for (let i = 0; i < Math.max(doc.pageCount(), other.pageCount()); i++) if (drawn(doc, i) !== drawn(other, i)) breaks.push(i + 1);
  show({ lost: minus(a, b), added: minus(b, a), pages: [doc.pageCount(), other.pageCount()], breaks });
}

// Fonts this machine lacks are drawn with Noto CJK KR of the same kind (serif or sans); the document keeps its own.
const installed = new Set(execSync('fc-list : family').toString().split(/[,\n]/).map((s) => s.trim()));
const fontList = (list) => {
  const first = /&apos;(.*?)&apos;/.exec(list)?.[1] ?? list.split(',')[0];
  if (installed.has(first)) return list;
  return /(^|,)\s*serif$/.test(list) ? "'Noto Serif CJK KR',serif" : /monospace$/.test(list) ? "'Noto Sans Mono CJK KR',monospace" : "'Noto Sans CJK KR',sans-serif";
};
// Every letter is placed where the document's own font puts it. Where the stand-in font's letter does not fit that place
// (a narrower hyphen leaves a gap, condensed Hangul overlaps), the letter is drawn as wide as the place.
const fit = (svg) => {
  const all = [...svg.matchAll(/<text x="([\d.]+)" y="([\d.]+)"([^>]*?)font-size="([\d.]+)"([^>]*)>([^<]*)<\/text>/g)];
  let done = 0, result = '', before = null;
  all.forEach((m, i) => {
    const [whole, x, y, , size, tail, char] = m, next = all[i + 1], em = Number(size);
    let place = next && next[2] === y && next[4] === size ? (next[1] - x) / em : 0;
    const hangul = /^[\u3131-\ud7a3]$/.test(char);
    if (hangul && !(place > 0 && place < 2) && before?.y === y) place = before.place; // last letter of a condensed run
    before = null;
    if (/textLength/.test(tail) || !((hangul && place > 0.3 && place < 0.9) || (/^[-\u2212\u2013]$/.test(char) && place > 0.3 && place < 0.62))) return;
    if (hangul) before = { y, place };
    result += svg.slice(done, m.index) + whole.replace(/>([^<]*)<\/text>$/, ` textLength="${(place * em).toFixed(3)}" lengthAdjust="spacingAndGlyphs">$1</text>`);
    done = m.index + whole.length;
  });
  return result + svg.slice(done);
};
const sizes = new Map(); let body = '';
for (let i = 0; i < doc.pageCount(); i++) {
  // ids repeat from page to page, so one HTML with every page needs them made unique (else clip paths hide text)
  const svg = fit(doc.renderPageSvg(i)).replace(/\bid="/g, `id="p${i}-`).replace(/url\(#/g, `url(#p${i}-`).replace(/href="#/g, `href="#p${i}-`)
    .replace(/font-family="([^"]*)"/g, (_, f) => `font-family="${fontList(f)}"`);
  const [w, h] = [/width="([\d.]+)"/, /height="([\d.]+)"/].map((r) => Math.round(parseFloat(r.exec(svg)[1]) * 100) / 100);
  const key = `s${String(w).replace('.', '_')}x${String(h).replace('.', '_')}`; sizes.set(key, [w, h]);
  body += `<div class="${key}">${svg}</div>\n`;
}
const css = [...sizes].map(([k, [w, h]]) => `@page ${k}{size:${w}px ${h}px;margin:0}.${k}{page:${k};width:${w}px;height:${h}px}`).join('');
mkdirSync(out, { recursive: true });
const name = join(resolve(out), basename(src, extname(src))), tmp = mkdtempSync(join(tmpdir(), 'hwp-'));
writeFileSync(join(tmp, 'd.html'), `<!doctype html><html lang="ko"><meta charset="utf-8"><title>${basename(name).replace(/[&<]/g, ' ')}</title><style>${css}body{margin:0}div{overflow:hidden;break-after:page}div:last-child{break-after:auto}svg{display:block}</style>${body}`);
execFileSync('chromium', ['--headless', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', `--print-to-pdf=${name}.pdf`, pathToFileURL(join(tmp, 'd.html')).href], { stdio: 'ignore' });
rmSync(tmp, { recursive: true });
execSync('rm -f "$N"-[0-9]*.png', { env: { ...process.env, N: name } }); // pages of an earlier run
execFileSync('pdftoppm', ['-r', '110', '-png', `${name}.pdf`, name]);
execFileSync('pdftotext', ['-layout', `${name}.pdf`, `${name}.txt`]);
execSync(`montage "$N"-[0-9]*.png -tile ${Math.min(4, doc.pageCount())}x -geometry 620x+10+10 -background '#8a8f98' "$N"-pages.png`, { env: { ...process.env, N: name } });
console.log(`${doc.pageCount()} page(s): ${name}.pdf, ${name}-pages.png (all pages), ${name}-N.png, ${name}.txt`);
