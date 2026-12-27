// Outlines shared by every output, SVG path arithmetic, icons.
const ICONS = require('./icons.json');
const n = (v) => (Math.round(v * 100) / 100).toString();
const K = 0.5522847498;

/** Outline of a shape in its own box (0,0,w,h). */
const OUT = {
  rect: (w, h) => `M0 0H${n(w)}V${n(h)}H0Z`,
  round: (w, h, o) => { const r = Math.min(o.r ?? 6, w / 2, h / 2), k = r * (1 - K); return r < 0.05 ? OUT.rect(w, h) : `M${n(r)} 0L${n(w - r)} 0C${n(w - k)} 0 ${n(w)} ${n(k)} ${n(w)} ${n(r)}L${n(w)} ${n(h - r)}C${n(w)} ${n(h - k)} ${n(w - k)} ${n(h)} ${n(w - r)} ${n(h)}L${n(r)} ${n(h)}C${n(k)} ${n(h)} 0 ${n(h - k)} 0 ${n(h - r)}L0 ${n(r)}C0 ${n(k)} ${n(k)} 0 ${n(r)} 0Z`; },
  pill: (w, h) => OUT.round(w, h, { r: Math.min(w, h) / 2 }),
  circle: (w, h) => { const a = w / 2, b = h / 2, p = a * K, q = b * K; return `M${n(a)} 0C${n(a + p)} 0 ${n(w)} ${n(b - q)} ${n(w)} ${n(b)}C${n(w)} ${n(b + q)} ${n(a + p)} ${n(h)} ${n(a)} ${n(h)}C${n(a - p)} ${n(h)} 0 ${n(b + q)} 0 ${n(b)}C0 ${n(b - q)} ${n(a - p)} 0 ${n(a)} 0Z`; },
  diamond: (w, h) => `M${n(w / 2)} 0L${n(w)} ${n(h / 2)}L${n(w / 2)} ${n(h)}L0 ${n(h / 2)}Z`,
  cylinder: (w, h, o) => { const e = rim(w, h, o), k = e * K, a = w / 2, p = a * K; return `M0 ${n(e)}C0 ${n(e - k)} ${n(a - p)} 0 ${n(a)} 0C${n(a + p)} 0 ${n(w)} ${n(e - k)} ${n(w)} ${n(e)}L${n(w)} ${n(h - e)}C${n(w)} ${n(h - e + k)} ${n(a + p)} ${n(h)} ${n(a)} ${n(h)}C${n(a - p)} ${n(h)} 0 ${n(h - e + k)} 0 ${n(h - e)}Z`; },
  hex: (w, h, o) => { const c = o.cut ?? Math.min(h * 0.28, w / 4); return `M${n(c)} 0H${n(w - c)}L${n(w)} ${n(h / 2)}L${n(w - c)} ${n(h)}H${n(c)}L0 ${n(h / 2)}Z`; },
  para: (w, h, o) => { const c = o.cut ?? Math.min(h * 0.3, w / 4); return `M${n(c)} 0H${n(w)}L${n(w - c)} ${n(h)}H0Z`; },
  chevron: (w, h, o) => { const c = o.cut ?? h * 0.3; return `M0 0H${n(w - c)}L${n(w)} ${n(h / 2)}L${n(w - c)} ${n(h)}H0L${n(c)} ${n(h / 2)}Z`; },
  pentagon: (w, h, o) => { const c = o.cut ?? h * 0.3; return `M0 0H${n(w - c)}L${n(w)} ${n(h / 2)}L${n(w - c)} ${n(h)}H0Z`; },
  triangle: (w, h) => `M${n(w / 2)} 0L${n(w)} ${n(h)}H0Z`,
  trapezoid: (w, h, o) => { const c = o.cut ?? w * 0.15; return `M${n(c)} 0H${n(w - c)}L${n(w)} ${n(h)}H0Z`; },
  doc: (w, h) => { const d = Math.min(h * 0.14, 9); return `M0 0H${n(w)}V${n(h - d)}C${n(w * 0.72)} ${n(h - 2.6 * d)} ${n(w * 0.42)} ${n(h + 1.6 * d)} 0 ${n(h - d * 0.4)}Z`; },
  note: (w, h, o) => { const c = o.cut ?? Math.min(w, h) * 0.18; return `M0 0H${n(w - c)}L${n(w)} ${n(c)}V${n(h)}H0Z`; },
  cloud: (w, h) => { const X = (v) => n(v * w), Y = (v) => n(v * h), c = (...a) => 'C' + a.map((v, i) => (i % 2 ? Y(v) : X(v))).join(' '); return `M${X(0.2)} ${Y(0.98)}` + c(0.06, 0.98, 0, 0.84, 0, 0.72) + c(0, 0.57, 0.07, 0.47, 0.16, 0.45) + c(0.14, 0.24, 0.27, 0.1, 0.4, 0.14) + c(0.47, -0.02, 0.72, -0.04, 0.77, 0.25) + c(0.9, 0.24, 1, 0.4, 0.97, 0.56) + c(1.03, 0.76, 0.93, 0.98, 0.79, 0.98) + 'Z'; },
};
const rim = (w, h, o) => (o && o.cut) ?? Math.min(h * 0.12, w * 0.12, 8);
/** Where text goes inside a shape: [left, top, right, bottom] taken off the box. */
function inner(s, w, h, o = {}) {
  if (s === 'diamond') return [w * 0.14, h * 0.14, w * 0.14, h * 0.14];
  if (s === 'circle') return [w * 0.1, h * 0.1, w * 0.1, h * 0.1];
  if (s === 'cylinder') return [0, rim(w, h, o) * 1.6, 0, rim(w, h, o) * 0.4];
  if (s === 'hex' || s === 'para') { const c = (o.cut ?? Math.min(h * 0.28, w / 4)) * 0.7; return [c, 0, c, 0]; }
  if (s === 'chevron') { const c = o.cut ?? h * 0.3; return [c, 0, c * 0.6, 0]; }
  if (s === 'pentagon') return [0, 0, (o.cut ?? h * 0.3) * 0.6, 0];
  if (s === 'triangle') return [w * 0.2, h * 0.4, w * 0.2, 0];
  if (s === 'trapezoid') { const c = (o.cut ?? w * 0.15) * 0.6; return [c, 0, c, 0]; }
  if (s === 'cloud') return [w * 0.12, h * 0.2, w * 0.1, h * 0.08];
  if (s === 'doc') return [0, 0, 0, Math.min(h * 0.14, 9)];
  return [0, 0, 0, 0];
}

/** Any SVG path -> absolute M, L, C, Z commands: [['M',x,y],['C',x1,y1,x2,y2,x,y],…]. */
function parse(d) {
  const tok = String(d).match(/[a-zA-Z]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?/g) || [], out = [];
  let i = 0, cmd = '', x = 0, y = 0, sx = 0, sy = 0, px = null, py = null;
  // arc flags may be written without separators ("a3 3 0 013 3"), so digits are taken one by one there
  const num = () => parseFloat(tok[i++]);
  const flag = () => { const t = tok[i]; if (t.length > 1) { tok[i] = t.slice(1); return +t[0]; } i++; return +t; };
  while (i < tok.length) {
    if (/[a-zA-Z]/.test(tok[i])) cmd = tok[i++];
    const C = cmd.toUpperCase(), rel = cmd !== C, bx = rel ? x : 0, by = rel ? y : 0;
    if (C === 'Z') { out.push(['Z']); x = sx; y = sy; px = py = null; continue; }
    if (C === 'M') { x = bx + num(); y = by + num(); sx = x; sy = y; out.push(['M', x, y]); cmd = rel ? 'l' : 'L'; px = null; }
    else if (C === 'L') { x = bx + num(); y = by + num(); out.push(['L', x, y]); px = null; }
    else if (C === 'H') { x = bx + num(); out.push(['L', x, y]); px = null; }
    else if (C === 'V') { y = by + num(); out.push(['L', x, y]); px = null; }
    else if (C === 'C' || C === 'S') {
      let a, b; if (C === 'C') { a = bx + num(); b = by + num(); } else { a = px == null ? x : 2 * x - px; b = px == null ? y : 2 * y - py; }
      const c = bx + num(), e = by + num(); x = bx + num(); y = by + num(); out.push(['C', a, b, c, e, x, y]); px = c; py = e;
    } else if (C === 'Q' || C === 'T') {
      let a, b; if (C === 'Q') { a = bx + num(); b = by + num(); } else { a = px == null ? x : 2 * x - px; b = px == null ? y : 2 * y - py; }
      const ox = x, oy = y; x = bx + num(); y = by + num();
      out.push(['C', ox + (a - ox) * 2 / 3, oy + (b - oy) * 2 / 3, x + (a - x) * 2 / 3, y + (b - y) * 2 / 3, x, y]); px = a; py = b;
    } else if (C === 'A') {
      const rx = num(), ry = num(), rot = num(), la = flag(), sw = flag(), nx = bx + num(), ny = by + num();
      for (const c of arc(x, y, rx, ry, rot, la, sw, nx, ny)) out.push(c); x = nx; y = ny; px = null;
    } else throw new Error(`path command '${cmd}'`);
  }
  return out;
}
function arc(x1, y1, rx, ry, rot, la, sw, x2, y2) {
  if (!rx || !ry || (x1 === x2 && y1 === y2)) return [['L', x2, y2]];
  const f = rot * Math.PI / 180, c = Math.cos(f), s = Math.sin(f), dx = (x1 - x2) / 2, dy = (y1 - y2) / 2, xp = c * dx + s * dy, yp = -s * dx + c * dy;
  rx = Math.abs(rx); ry = Math.abs(ry); const L = xp * xp / (rx * rx) + yp * yp / (ry * ry); if (L > 1) { rx *= Math.sqrt(L); ry *= Math.sqrt(L); }
  const q = Math.max(0, (rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp) / (rx * rx * yp * yp + ry * ry * xp * xp)), k = (la === sw ? -1 : 1) * Math.sqrt(q);
  const cxp = k * rx * yp / ry, cyp = -k * ry * xp / rx, cx = c * cxp - s * cyp + (x1 + x2) / 2, cy = s * cxp + c * cyp + (y1 + y2) / 2;
  const ang = (a, b) => Math.atan2(b, a), t1 = ang((xp - cxp) / rx, (yp - cyp) / ry); let dt = ang((-xp - cxp) / rx, (-yp - cyp) / ry) - t1;
  if (sw && dt < 0) dt += 2 * Math.PI; if (!sw && dt > 0) dt -= 2 * Math.PI;
  const m = Math.max(1, Math.ceil(Math.abs(dt) / (Math.PI / 2) - 1e-6)), d = dt / m, h = 4 / 3 * Math.tan(d / 4), out = [];
  const P = (a, b) => [c * a * rx - s * b * ry + cx, s * a * rx + c * b * ry + cy];
  for (let i = 0; i < m; i++) { const a = t1 + i * d, b = a + d; out.push(['C', ...P(Math.cos(a) - h * Math.sin(a), Math.sin(a) + h * Math.cos(a)), ...P(Math.cos(b) + h * Math.sin(b), Math.sin(b) - h * Math.cos(b)), ...P(Math.cos(b), Math.sin(b))]); }
  return out;
}
const move = (cmds, x, y, k = 1) => cmds.map((c) => [c[0], ...c.slice(1).map((v, i) => v * k + (i % 2 ? y : x))]);
const str = (cmds) => cmds.map((c) => c[0] + c.slice(1).map(n).join(' ')).join('');
function bounds(cmds) {
  let a = 1e9, b = 1e9, c = -1e9, d = -1e9;
  for (const k of cmds) for (let i = 1; i < k.length; i += 2) { a = Math.min(a, k[i]); c = Math.max(c, k[i]); b = Math.min(b, k[i + 1]); d = Math.max(d, k[i + 1]); }
  return [a, b, c, d];
}

// Korean and technical words -> icon, for labels without an explicit icon
const GUESS = [[/redis|캐시|cache|memcached/i, 'bolt'], [/rabbit|kafka|큐|queue|sqs|브로커|이벤트 ?버스/i, 'stack-3'], [/s3|오브젝트|스토리지|storage|nas|백업|파일 ?서버/i, 'database-export'], [/db|rds|sql|oracle|데이터베이스|디비|mongo|tibero|웨어하우스|dw$|벡터/i, 'database'],
  [/모바일|앱(?!리)|ios|android|휴대폰/i, 'device-mobile'], [/웹 ?방화벽|waf|방화벽|firewall|utm/i, 'wall'], [/ips|ids|보안|security/i, 'shield-lock'], [/vpn/i, 'lock'], [/로드 ?밸런서|alb|nlb|l4|l7|load/i, 'arrows-split-2'], [/게이트웨이|gateway/i, 'api'], [/api/i, 'api'], [/cdn|cloudfront/i, 'broadcast'], [/dns|route ?53/i, 'route'],
  [/인증|로그인|sso|iam|auth/i, 'key'], [/결제|pg사|pay/i, 'credit-card'], [/배송|물류|택배/i, 'truck'], [/알림톡|카카오|채팅|챗봇|메신저/i, 'message-2'], [/알림|push|푸시/i, 'bell'], [/메일|mail|smtp/i, 'mail'], [/sms|문자/i, 'message'], [/llm|gpt|claude|모델|ai|에이전트|agent/i, 'robot'], [/검색|search|elastic/i, 'search'], [/모니터|monitor|grafana|cloudwatch|로그|log/i, 'activity'],
  [/라우터|router/i, 'router'], [/스위치|switch/i, 'switch-3'], [/무선|wifi|ap$/i, 'wifi'], [/인터넷|internet|wan/i, 'world'], [/웹|web|브라우저|포털|홈페이지/i, 'browser'], [/k8s|쿠버|eks|컨테이너|docker|pod/i, 'container'], [/서버|server|was|ec2|vm/i, 'server'], [/관리자|admin/i, 'user-shield'], [/사용자|고객|회원|user|client/i, 'users'], [/pc|노트북|단말/i, 'device-desktop'], [/프린터|복합기/i, 'printer'], [/cctv|카메라/i, 'camera'], [/공장|설비|plc|mes/i, 'building-factory-2'], [/erp|crm|그룹웨어|시스템/i, 'layout-dashboard'], [/배치|스케줄/i, 'clock'], [/함수|lambda|function/i, 'code'], [/서비스|service/i, 'box']];
const guess = (label) => (GUESS.find(([re]) => re.test(label)) || [])[1];
let extra;
/** Path of an icon on a 24 x 24 grid. Any of the 5,000 Tabler icons works after `npm install -g @tabler/icons`. */
function icon(name) {
  if (ICONS[name]) return ICONS[name];
  if (extra === undefined) { try { extra = require('path').dirname(require.resolve('@tabler/icons/package.json', { paths: [process.cwd(), __dirname, ...(process.env.NODE_PATH || '').split(':')].filter(Boolean) })); } catch { extra = null; } }
  try { const s = require('fs').readFileSync(`${extra}/icons/outline/${name}.svg`, 'utf8'); return (ICONS[name] = [...s.matchAll(/<path (?!stroke="none")[^>]*?d="([^"]+)"/g)].map((m) => m[1]).join(' ')); } catch { return null; }
}
/** The nearest icon there is for a name there isn't. */
const NEUTRAL = 'circle-dot', COMMON = new Set('device building file brand circle square user off filled outline line dots icon plus minus check cog data app old new small big left right down'.split(' ')); // parts of names that say nothing by themselves
const ALSO = { cctv: 'camera', surveillance: 'camera', webcam: 'camera', gate: 'door', elevator: 'elevator', parking: 'parking', motorbike: 'bike', motorcycle: 'bike', scooter: 'bike', hospital: 'building-hospital', doctor: 'stethoscope', nurse: 'stethoscope', person: 'user', people: 'users', team: 'users', shop: 'building-store', store: 'building-store', factory: 'building-factory', bank: 'building-bank', car: 'truck', delivery: 'truck', payment: 'credit-card', money: 'cash', email: 'mail', laptop: 'device-laptop', pc: 'device-desktop', phone: 'device-mobile', mobile: 'device-mobile', monitor: 'device-desktop', web: 'world', globe: 'world', internet: 'world', firewall: 'wall', switch: 'switch-3', queue: 'stack-3', table: 'table', search: 'search', chart: 'chart-bar', ai: 'brain', warning: 'alert-triangle', storage: 'database', disk: 'database', sync: 'refresh', schedule: 'calendar-time', batch: 'calendar-time' };
function like(name) { const n = String(name).toLowerCase(), bits = n.split(/[^a-z0-9]+/).filter((b) => b.length > 2 && !COMMON.has(b)), all = Object.keys(ICONS); for (const b of [n, ...bits]) if (ALSO[b] && ICONS[ALSO[b]]) return ALSO[b]; const word = /[가-힣]/.test(n) && iconNames(n)[0]; if (word) return word; let best = [NEUTRAL, 1]; for (const k of all) { const parts = k.split('-'), hits = (b) => parts.includes(b) || parts.some((p) => p.length > 3 && b.length > 3 && (p.startsWith(b) || b.startsWith(p))), s = !bits.length || !hits(bits[0]) ? 0 : bits.reduce((a, b) => a + (parts.includes(b) ? 3 : parts.some((p) => p.length > 3 && (p.startsWith(b) || b.startsWith(p))) ? 1.5 : 0), 0) - parts.length * 0.1; if (s > best[1]) best = [k, s]; } return best[0]; }
/** Names of icons for a word, Korean or English: iconNames('병원'), iconNames('server'). Without a word all of them. */
const KO = { 병원: 'hospital', 의료: 'stethoscope hospital', 사람: 'user', 고객: 'user', 직원: 'user', 서버: 'server', 저장: 'database', 데이터: 'database', 창고: 'warehouse', 공장: 'factory', 설비: 'settings', 센서: 'antenna broadcast', 로봇: 'robot', 네트워크: 'network', 스위치: 'switch', 방화벽: 'wall shield', 보안: 'shield lock', 열쇠: 'key', 인증: 'fingerprint key', 결제: 'credit cash', 돈: 'cash coin currency', 은행: 'bank', 배송: 'truck', 차: 'car truck bus', 비행기: 'plane', 배: 'ship', 가게: 'store', 매장: 'store', 상품: 'package', 주문: 'shopping', 알림: 'bell', 메일: 'mail', 문자: 'message', 전화: 'phone', 휴대폰: 'mobile', 컴퓨터: 'desktop laptop', 인터넷: 'world', 구름: 'cloud', 클라우드: 'cloud', 문서: 'file', 책: 'book', 도서: 'book', 학교: 'school', 교육: 'school', 달력: 'calendar', 시간: 'clock', 차트: 'chart', 보고서: 'report', 검색: 'search', 설정: 'settings', 도구: 'tool', 건물: 'building', 집: 'home', 지도: 'map', 음식: 'soup bread', 불: 'flame fire', 물: 'droplet', 나무: 'tree', 전기: 'bolt plug', 온도: 'temperature thermometer', 카메라: 'camera', 인공지능: 'brain robot' };
const iconNames = (word = '') => { const w = Object.entries(KO).filter(([k]) => String(word).includes(k)).flatMap(([, v]) => v.split(' ')), q = w.length ? w : String(word).toLowerCase().split(/\s+/); return Object.keys(ICONS).filter((k) => q.some((b) => k.includes(b))); };
module.exports = { iconNames, like, NEUTRAL, OUT, inner, rim, parse, move, str, bounds, icon, guess, ICONS, n };
