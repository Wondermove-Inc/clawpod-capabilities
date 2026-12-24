// The transcript panel of a YouTube page, read with the machine's own Chromium; yt.py uses it when the caption services refuse.   node panel.js VIDEO_ID > panel.txt
const { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const id = process.argv[2], dir = fs.mkdtempSync(path.join(os.tmpdir(), 'panel-')), wait = (ms) => new Promise((r) => setTimeout(r, ms));
const bin = ['chromium', 'chromium-browser', 'google-chrome'].map((b) => (process.env.PATH || '').split(':').map((d) => path.join(d, b)).find((f) => fs.existsSync(f))).find(Boolean);
if (!bin) { console.error('크로미움이 없음'); process.exit(1); }
const chrome = spawn(bin, ['--headless=new', '--no-sandbox', '--mute-audio', '--window-size=1400,1000', '--remote-debugging-port=0', `--user-data-dir=${dir}`, `https://www.youtube.com/watch?v=${id}`], { stdio: 'ignore', detached: true });
const end = (code, message) => { if (message) console.error(message); try { process.kill(-chrome.pid, 'SIGKILL'); } catch { /* gone already */ } setTimeout(() => { try { fs.rmSync(dir, { recursive: true, force: true }); } catch { /* still closing */ } process.exit(code); }, 300); };
setTimeout(() => end(1, '브라우저가 답하지 않음'), 60000);

(async () => {
  const file = path.join(dir, 'DevToolsActivePort');
  for (let i = 0; i < 60 && !fs.existsSync(file); i++) await wait(250);
  const port = fs.readFileSync(file, 'utf8').split('\n')[0];
  let page; for (let i = 0; i < 40 && !page; i++) { page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page' && /youtube/.test(t.url)); if (!page) await wait(250); }
  const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; });
  let n = 0; const run = (expression) => new Promise((r) => { const k = ++n, on = (e) => { const m = JSON.parse(e.data); if (m.id === k) { ws.removeEventListener('message', on); r(m.result?.result?.value); } }; ws.addEventListener('message', on); ws.send(JSON.stringify({ id: k, method: 'Runtime.evaluate', params: { expression, returnByValue: true } })); });
  // open the description, press 스크립트 표시, and wait until lines with times are there
  const press = `(() => { const b = [...document.querySelectorAll('button')]; b.find((x) => /^(동의|모두 수락|Accept all)/i.test(x.innerText.trim()))?.click(); document.querySelector('#description #expand, tp-yt-paper-button#expand')?.click(); b.find((x) => /스크립트 표시|show transcript/i.test(x.innerText + (x.getAttribute('aria-label') || '')))?.click(); })()`;
  const read = `(() => { const rows = document.querySelectorAll('transcript-segment-view-model, ytd-transcript-segment-renderer'); return [...rows].map((x) => x.innerText.trim()).join('\\n'); })()`;
  let text = '', same = 0;
  for (let i = 0; i < 40 && same < 2; i++) { await wait(1000); const now = await run(read) || ''; if (!now) { if (i % 3 === 2) await run(press); } else if (now === text) same++; text = now; }
  if (!text) return end(1, /confirm you|봇이 아님/i.test(await run('document.body.innerText') || '') ? 'not a bot' : '스크립트 칸이 열리지 않음');
  process.stdout.write(`${text}\n`, () => end(0));
})().catch((e) => end(1, e.message));
