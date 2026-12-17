#!/usr/bin/env bash
# export-pdf.sh — Export an HTML presentation to PDF
#   default:  Chromium print (vector PDF, selectable text, embedded fonts) using the
#             @page / @media print rules in viewport-base.css
#   --raster: one screenshot per slide combined into a PDF (for decks whose look
#             depends on canvas/WebGL or effects that do not print)
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m'

info()  { echo -e "${CYAN}ℹ${NC} $*"; }
ok()    { echo -e "${GREEN}✓${NC} $*"; }
warn()  { echo -e "${YELLOW}⚠${NC} $*"; }
err()   { echo -e "${RED}✗${NC} $*" >&2; }

VIEWPORT_W=1920
VIEWPORT_H=1080
COMPACT=false
RASTER=false

POSITIONAL=()
for arg in "$@"; do
    case $arg in
        --raster)
            RASTER=true
            ;;
        --compact)
            COMPACT=true
            VIEWPORT_W=1280
            VIEWPORT_H=720
            ;;
        *)
            POSITIONAL+=("$arg")
            ;;
    esac
done
set -- "${POSITIONAL[@]}"

if [[ $# -lt 1 ]]; then
    err "Usage: bash scripts/export-pdf.sh <path-to-html> [output.pdf] [--raster [--compact]]"
    exit 1
fi

INPUT_HTML="$1"
if [[ ! -f "$INPUT_HTML" ]]; then
    err "File not found: $INPUT_HTML"
    exit 1
fi

INPUT_HTML=$(cd "$(dirname "$INPUT_HTML")" && pwd)/$(basename "$INPUT_HTML")

if [[ $# -ge 2 ]]; then
    OUTPUT_PDF="$2"
else
    OUTPUT_PDF="$(dirname "$INPUT_HTML")/$(basename "$INPUT_HTML" .html).pdf"
fi

OUTPUT_DIR=$(dirname "$OUTPUT_PDF")
mkdir -p "$OUTPUT_DIR"
OUTPUT_PDF="$OUTPUT_DIR/$(basename "$OUTPUT_PDF")"

report_pdf() {
    # Page count and embedded fonts, so the caller can compare them with the slide count and the declared font.
    if command -v pdfinfo &>/dev/null; then pdfinfo "$1" | grep -E '^Pages:'; fi
    # One line per font family (web fonts arrive as many subsets; variable fonts are named after their default instance, e.g. -Thin).
    if command -v pdffonts &>/dev/null; then echo "Fonts (count, name, type, encoding, emb sub uni):"; pdffonts "$1" | tail -n +3 | awk '{n=$1; sub(/^[A-Z]{6}\+/, "", n); $1=""; $NF=""; $(NF-1)=""; print "  " n $0}' | sort | uniq -c; else warn "pdffonts not installed (apt-get install -y poppler-utils); fonts not listed"; fi
}

if [[ "$RASTER" == false ]]; then
    CHROME=$(command -v chromium || command -v chromium-browser || command -v google-chrome || true)
    if [[ -z "$CHROME" ]]; then
        err "Chromium not found. Install it, or run with --raster (downloads a Playwright Chromium)."
        exit 1
    fi
    SANDBOX=()
    [[ $(id -u) -eq 0 ]] && SANDBOX=(--no-sandbox)   # Chromium refuses to run as root without it
    rm -f "$OUTPUT_PDF"
    "$CHROME" --headless=new "${SANDBOX[@]}" --disable-gpu --hide-scrollbars --no-pdf-header-footer \
        --run-all-compositor-stages-before-draw --virtual-time-budget=10000 \
        --print-to-pdf="$OUTPUT_PDF" "file://$INPUT_HTML" 2>/dev/null || true
    if [[ ! -s "$OUTPUT_PDF" ]]; then
        err "Chromium did not write $OUTPUT_PDF"
        exit 1
    fi
    report_pdf "$OUTPUT_PDF"
    ok "Vector PDF exported: $OUTPUT_PDF ($(du -h "$OUTPUT_PDF" | cut -f1))"
    exit 0
fi

if ! command -v npx &>/dev/null; then
    err "Node.js is required but not installed."
    exit 1
fi

TEMP_DIR=$(mktemp -d)
TEMP_SCRIPT="$TEMP_DIR/export-slides.mjs"
SERVE_DIR=$(dirname "$INPUT_HTML")
HTML_FILENAME=$(basename "$INPUT_HTML")

cat > "$TEMP_SCRIPT" << 'EXPORT_SCRIPT'
import { chromium } from 'playwright';
import { createServer } from 'http';
import { readFileSync, mkdirSync, unlinkSync, existsSync } from 'fs';
import { join, extname } from 'path';

const SERVE_DIR = process.argv[2];
const HTML_FILE = process.argv[3];
const OUTPUT_PDF = process.argv[4];
const SCREENSHOT_DIR = process.argv[5];
const VP_WIDTH = parseInt(process.argv[6]) || 1920;
const VP_HEIGHT = parseInt(process.argv[7]) || 1080;
// Use the system Chromium when present instead of downloading one.
const SYSTEM_CHROMIUM = ['/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome'].find(existsSync);
const LAUNCH = SYSTEM_CHROMIUM ? { executablePath: SYSTEM_CHROMIUM } : {};

const MIME_TYPES = {
  '.html': 'text/html',
  '.css': 'text/css',
  '.js': 'application/javascript',
  '.json': 'application/json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.eot': 'application/vnd.ms-fontobject',
};

const server = createServer((req, res) => {
  const decodedUrl = decodeURIComponent(req.url);
  let filePath = join(SERVE_DIR, decodedUrl === '/' ? HTML_FILE : decodedUrl);
  try {
    const content = readFileSync(filePath);
    const ext = extname(filePath).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] || 'application/octet-stream' });
    res.end(content);
  } catch {
    res.writeHead(404);
    res.end('Not found');
  }
});

const port = await new Promise((resolve) => {
  server.listen(0, () => resolve(server.address().port));
});

const browser = await chromium.launch(LAUNCH);
const page = await browser.newPage({
  viewport: { width: VP_WIDTH, height: VP_HEIGHT },
});

await page.goto(`http://localhost:${port}/`, { waitUntil: 'networkidle' });
await page.evaluate(() => document.fonts.ready);
await page.waitForTimeout(1500);

const slideCount = await page.evaluate(() => document.querySelectorAll('.slide').length);
if (slideCount === 0) {
  console.error('ERROR: No .slide elements found in the presentation.');
  await browser.close();
  server.close();
  process.exit(1);
}

mkdirSync(SCREENSHOT_DIR, { recursive: true });
const screenshotPaths = [];

for (let i = 0; i < slideCount; i++) {
  await page.evaluate((index) => {
    const slides = document.querySelectorAll('.slide');
    slides.forEach((slide, idx) => {
      if (idx === index) {
        slide.style.display = '';
        slide.style.opacity = '1';
        slide.style.visibility = 'visible';
        slide.style.position = 'relative';
        slide.style.transform = 'none';
        slide.classList.add('active');
      } else {
        slide.style.display = 'none';
        slide.classList.remove('active');
      }
    });
    if (window.presentation && typeof window.presentation.goToSlide === 'function') {
      window.presentation.goToSlide(index);
    }
    slides[index]?.scrollIntoView({ behavior: 'instant' });
  }, i);

  await page.waitForTimeout(500);

  await page.evaluate((index) => {
    const slides = document.querySelectorAll('.slide');
    const currentSlide = slides[index];
    if (currentSlide) {
      currentSlide.querySelectorAll('.reveal').forEach(el => {
        el.style.opacity = '1';
        el.style.transform = 'none';
        el.style.visibility = 'visible';
      });
    }
  }, i);

  await page.waitForTimeout(100);
  const screenshotPath = join(SCREENSHOT_DIR, `slide-${String(i + 1).padStart(3, '0')}.png`);
  await page.screenshot({ path: screenshotPath, fullPage: false });
  screenshotPaths.push(screenshotPath);
}

await browser.close();
server.close();

const browser2 = await chromium.launch(LAUNCH);
const pdfPage = await browser2.newPage();

const imagesHtml = screenshotPaths.map((p) => {
  const imgData = readFileSync(p).toString('base64');
  return `<div class="page"><img src="data:image/png;base64,${imgData}" /></div>`;
}).join('\n');

const pdfHtml = `<!DOCTYPE html>
<html>
<head>
<style>
  * { margin: 0; padding: 0; }
  @page { size: ${VP_WIDTH}px ${VP_HEIGHT}px; margin: 0; }
  .page {
    width: ${VP_WIDTH}px;
    height: ${VP_HEIGHT}px;
    page-break-after: always;
    overflow: hidden;
  }
  .page:last-child { page-break-after: auto; }
  img {
    width: ${VP_WIDTH}px;
    height: ${VP_HEIGHT}px;
    display: block;
    object-fit: contain;
  }
</style>
</head>
<body>${imagesHtml}</body>
</html>`;

await pdfPage.setContent(pdfHtml, { waitUntil: 'load' });
await pdfPage.pdf({
  path: OUTPUT_PDF,
  width: `${VP_WIDTH}px`,
  height: `${VP_HEIGHT}px`,
  printBackground: true,
  margin: { top: 0, right: 0, bottom: 0, left: 0 },
});

await browser2.close();
screenshotPaths.forEach(p => unlinkSync(p));
console.log(`PDF saved to: ${OUTPUT_PDF}`);
EXPORT_SCRIPT

cd "$TEMP_DIR"
cat > "$TEMP_DIR/package.json" << 'PKG'
{ "name": "slide-export", "private": true, "type": "module" }
PKG

npm install playwright &>/dev/null
if ! [[ -x /usr/bin/chromium || -x /usr/bin/chromium-browser || -x /usr/bin/google-chrome ]]; then
    npx playwright install chromium 2>/dev/null
fi

SCREENSHOT_DIR="$TEMP_DIR/screenshots"
node "$TEMP_SCRIPT" "$SERVE_DIR" "$HTML_FILENAME" "$OUTPUT_PDF" "$SCREENSHOT_DIR" "$VIEWPORT_W" "$VIEWPORT_H"
rm -rf "$TEMP_DIR"
ok "Raster PDF exported: $OUTPUT_PDF (text is not selectable)"
