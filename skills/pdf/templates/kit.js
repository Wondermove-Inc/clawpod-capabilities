/* ClawPod PDF print kit: draws SVG charts from JSON, fills contents page numbers and footers. No dependencies.
   <figure><figcaption>제목</figcaption><script type="application/json" data-chart="column">{"x":[…],"v":[…]}</script><p class="src">자료: …</p></figure>
   Load last: <script src="kit.js"></script> before </body>. Options for every type: references/kit.md */
(() => {
  // The probe requests every weight now; the load event then waits for the fonts, so all measuring below is exact.
  document.body.insertAdjacentHTML('beforeend', ['400 9px Kit', '700 9px Kit', '800 9px Kit', '700 9px KitSerif'].map(f => `<i class="probe" style="position:absolute;visibility:hidden;font:${f}">가힣0</i>`).join(''));
  document.body.offsetHeight;
  const run = () => {
  document.querySelectorAll('.probe').forEach(e => e.remove());
  const MM = 96 / 25.4, LH = 14.5;                       // LH: line height of 8.5pt chart text, px
  document.documentElement.style.setProperty('--foot', JSON.stringify(document.title));

  document.querySelectorAll('h1 br, h2 br, h3 br').forEach(b => b.before('\u00a0'));   // keeps the words apart in the PDF bookmarks

  // Korean breaks only at spaces: Chromium would also break inside "하반기)에" or "2.을"
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), hit = [], tok = /\S*[^\s가-힣A-Za-z0-9]\S*/g;
  while (w.nextNode()) if (!w.currentNode.parentElement.closest('script,style,svg,k-nb') && /[가-힣]/.test(w.currentNode.data) && !/flex|grid/.test(getComputedStyle(w.currentNode.parentElement).display)) hit.push(w.currentNode);
  hit.forEach(n => {
    n.data = n.data.replace(/(\d[만억조]?) (?=(원|명|건|곳|개|대|년)(?![가-힣]{3}))|(\d(?:년|회|개월)) (?=차|째)/g, '$1$3\u00a0');   // number and unit stay together
    const f = document.createDocumentFragment(); let at = 0;
    for (const m of n.data.matchAll(tok)) if (m[0].length < 17 && /[가-힣]/.test(m[0]) && !/^[^가-힣]?[가-힣]+[^가-힣]?$/.test(m[0])) {
      const s = document.createElement('k-nb'); s.textContent = m[0]; f.append(n.data.slice(at, m.index), s); at = m.index + m[0].length;
    }
    if (at) { f.append(n.data.slice(at)); n.replaceWith(f); }
  });

  // helpers
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const pen = document.createElement('canvas').getContext('2d'); pen.font = '700 100px Kit, "Noto Sans CJK KR", sans-serif';
  const tw = (s, px = 11.4) => Math.max(...String(s).split('\n').map(l => pen.measureText(l.replace(/\d/g, '0')).width)) * px / 100;   // width in bold; aligned digits are all as wide as 0
  const fit = (list, room, px = 11.4, least = 6.2) => Math.max(least, Math.min(px, ...list.map(t => room / tw(t, 1))));       // largest size at which every text fits
  const wrap = (t, room) => String(t).split(' ').reduce((ls, w) => { const l = ls[ls.length - 1]; if (l && tw(l + ' ' + w) > room) ls.push(w); else ls[ls.length - 1] = l ? l + ' ' + w : w; return ls; }, ['']).join('\n');
  const T = (x, y, s, cls = '', a = 'start', px) => (cls.includes('halo') ? `<rect x="${a === 'middle' ? x - tw(s, px) / 2 - 1 : a === 'end' ? x - tw(s, px) - 1 : x - 2}" y="${y - (px || 11.4) * .86}" width="${tw(s, px) + 3}" height="${(px || 11.4) * 1.08}" class="halo"/>` : '') + `<text x="${x}" y="${y}" text-anchor="${a}" class="${cls.replace('halo', '')}"${px ? ` style="font-size:${px}px"` : ''}>` +
    String(s).split('\n').map((l, i) => `<tspan x="${x}" dy="${i ? (px ? px * 1.3 : LH) : 0}">${esc(l)}</tspan>`).join('') + '</text>';
  const L = (x1, y1, x2, y2, cls, extra = '') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${cls}" ${extra}/>`;
  const R = (x, y, w, h, fill, extra = '') => `<rect x="${x}" y="${y}" width="${Math.max(0, w)}" height="${Math.max(0, h)}" fill="${fill}" ${extra}/>`;
  const has = v => v != null && !Number.isNaN(+v), add = a => a.reduce((x, y) => x + (has(y) ? y : 0), 0);
  const dec = d => d.digits ?? Math.min(2, Math.max(0, ...vals(d).map(v => (String(v).split('.')[1] || '').length)));
  const vals = d => (d.v || (d.series || []).flatMap(s => s.v)).filter(has);
  const F = (d, v) => !has(v) ? '–' : (v < 0 ? '−' : '') + Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: dec(d), maximumFractionDigits: dec(d) });
  const U = (d, v) => F(d, v) + (has(v) ? d.unit || '' : '');
  const span = (vs, min) => { let lo = Math.min(0, ...vs), hi = Math.max(0, ...vs); if (min != null) lo = min > 0 ? Math.min(min, ...vs) : Math.min(min, lo); return [lo, hi === lo ? lo + 1 : hi]; };   // axis range: holds zero and every value
  const pct = (d, v, sum) => d.unit && d.unit !== '%' ? F(d, v) : Math.abs(sum - 100) < .06 ? F(d, v) : (v / sum * 100).toFixed(d.digits ?? 0);   // part of a whole, in %
  const parts = d => { if (vals(d).some(v => v < 0)) throw Error('비중 그래프에는 음수를 쓸 수 없습니다. column이나 rank를 쓰세요'); };
  const nice = (lo, hi, n = 4) => { const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 2.5, 5, 10].find(k => k * p >= raw) * p; const o = []; for (let t = Math.ceil(lo / s) * s; t <= hi + s * 1e-6; t += s) o.push(+t.toPrecision(10)); return o; };
  const apart = (ys, gap, lo, hi) => {                   // move labels until they are `gap` apart, keep order
    const o = ys.map((y, i) => ({ y, i })).sort((a, b) => a.y - b.y);
    o.forEach((k, j) => { k.y = Math.max(k.y, lo, j ? o[j - 1].y + gap : lo); });
    for (let j = o.length - 1; j >= 0; j--) o[j].y = Math.min(o[j].y, j === o.length - 1 ? hi : o[j + 1].y - gap);
    return o.sort((a, b) => a.i - b.i).map(k => k.y);
  };
  let uid = 0;
  const hatch = c => { const id = 'h' + ++uid; return [`<pattern id="${id}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="var(--tint)"/><rect width="2" height="5" fill="${c}"/></pattern>`, `url(#${id})`]; };
  const noteRoom = d => d.note ? d.note.text.split('\n').length * LH + 10 : 0;
  const note = (d, x, yTo, W, y0 = 0) => {                     // text at the top of the plot, thin line down to the mark
    if (!d.note) return '';
    const n = d.note.text.split('\n').length, w = tw(d.note.text), end = x + w > W, tx = end ? x - 5 : x + 5;
    return L(x, y0 + 3, x, yTo, 'lead-line') + T(tx, y0 + 12, d.note.text, 'b', end ? 'end' : 'start');
  };
  const palette = (d, n) => {                            // hl: that series in the accent colour, the rest in greys
    if (d.hl == null) return ['var(--s1)', 'var(--s2)', 'var(--s4)', 'var(--s3)', 'var(--mute)'].slice(0, n);
    const g = ['var(--s3)', 'var(--mute)', 'var(--s4)']; let k = 0;
    return Array.from({ length: n }, (_, i) => [].concat(d.hl).includes(i) ? 'var(--accent)' : g[k++ % 3]);
  };
  const inkOn = c => /accent|s1|s3/.test(c) ? 'w b' : 'b';

  const draw = {
    // vertical bars; one series ("v") or grouped ("series")
    column(d, W, H) {
      const S = d.series || [{ v: d.v }], many = S.length > 1, hl = d.hl == null ? null : [].concat(d.hl);
      const col = many ? palette({ hl: d.hlSeries ?? S.length - 1 }, S.length) : null;
      const top = 18 + noteRoom(d) + (many ? 20 : 0), xl = Math.max(...d.x.map(s => String(s).split('\n').length)), bot = 8 + xl * LH;
      const rl = d.ref ? tw(d.ref.label) + 8 : 0, PW = W - rl;
      const [lo, hi] = span([...vals(d), d.ref?.v ?? 0]), ph = H - top - bot - (lo < 0 ? 16 : 0), Y = v => top + (hi - v) / (hi - lo) * ph;
      const step = PW / d.x.length, bw = Math.min(many ? step * .74 / S.length : step * .58, many ? 40 : 62), gap = many ? 2 : 0;
      const all = S.flatMap(s => s.v).filter(has).map(v => F(d, v)), px = fit(all, many ? bw + gap + 3 : step - 5, many ? 10.5 : 11.4), pxOn = fit(all, step - 5, 14), pxx = fit(d.x, step - 4);
      let o = '', defs = '', lab = '', lx = 0, notePos = [0, 0];
      if (many) S.forEach((s, j) => { o += R(lx, 0, 9, 9, col[j]) + T(lx + 14, 9, s.name, 'b'); lx += tw(s.name) + 32; });
      S.forEach((s, j) => s.v.forEach((v, i) => {
        if (!has(v)) return;
        const cx = step * (i + .5) + (j - (S.length - 1) / 2) * (bw + gap), on = many ? col[j].includes('accent') : !hl || hl.includes(i);
        let c = many ? col[j] : on ? 'var(--accent)' : 'var(--mute)';
        if ((d.est || []).includes(i)) { const [p, u] = hatch(c); defs += p; c = u; }
        o += R(cx - bw / 2, Math.min(Y(v), Y(0)), bw, Math.abs(Y(v) - Y(0)), c);
        lab += T(cx, v < 0 ? Y(v) + 13 : Y(v) - 5, F(d, v), 'halo ' + (on ? 'b' + (many ? '' : ' a') : many ? 'q' : 'b'), 'middle', !many && on && hl ? pxOn : px);
        if (d.note && d.note.i === i && on) notePos = [cx, Y(Math.max(v, 0)) - (v < 0 ? 4 : 20)];
      }));
      o += L(0, Y(0), PW, Y(0), 'axis');
      d.x.forEach((s, i) => { o += T(step * (i + .5), H - bot + 6 + LH - 4, s, !many && hl && hl.includes(i) ? 'b' : 'q', 'middle', pxx); });
      if (d.ref) o += L(0, Y(d.ref.v), PW, Y(d.ref.v), 'ref') + T(PW + 6, Y(d.ref.v) + 4, d.ref.label, 'b');
      o += lab;
      if (d.note) o += note(d, notePos[0], notePos[1], W, many ? 20 : 0);
      return `<defs>${defs}</defs>` + o;
    },
    // time series; the highlighted series is bold, the others grey, all named at the right end
    line(d, W, H) {
      const S = d.series || [{ v: d.v }], hi1 = d.hl ?? 0, one = S.length === 1, n = d.x.length;
      const at = S.map(s => s.v.reduce((k, v, i) => has(v) ? i : k, -1));          // last month that has a value
      const lab = S.map((s, j) => (s.name ? s.name + ' ' : '') + U(d, s.v[at[j]]));
      const all = [...vals(d), ...(d.ref ? [d.ref.v] : []), ...(d.band ? [d.band.from, d.band.to] : []), ...(d.max != null ? [d.max] : [])];
      const [lo, top0] = span(all, d.min), tk = nice(lo, top0), hi = Math.max(top0, tk[tk.length - 1]);
      const under = i => i > 0 && S[hi1].v[i - 1] > S[hi1].v[i], low = (d.mark || []).some(i => under(i) && S[hi1].v[i] - lo < (hi - lo) * .16);
      const left = Math.max(...tk.map(t => tw(t.toLocaleString('en-US')))) + 10, right = Math.max(...lab.map(s => tw(s, 12))) + 12, top = 14 + noteRoom(d), bot = low ? 38 : 24;
      const X = i => n > 1 ? left + (W - left - right) * i / (n - 1) : (left + W - right) / 2, Y = v => top + (hi - v) / (hi - lo) * (H - top - bot);
      let o = '';
      if (d.band) o += R(left, Y(d.band.to), W - left - right, Y(d.band.from) - Y(d.band.to), 'var(--tint)') + T(left + 6, Y(d.band.to) + 13, d.band.label, 'q');
      tk.forEach(t => { o += L(left, Y(t), W - right, Y(t), t === 0 ? 'axis' : 'grid') + T(left - 7, Y(t) + 4, t.toLocaleString('en-US'), 'q', 'end'); });
      if (d.ref) o += L(left, Y(d.ref.v), W - right, Y(d.ref.v), 'ref') ;
      if (d.ref) {                                       // label goes where the lines leave most room
        const y0 = Y(d.ref.v), lw = tw(d.ref.label), room = (x, y) => Math.min(...S.flatMap(s => s.v.map((v, i) => !has(v) || X(i) < x - 40 || X(i) > x + lw + 40 ? 99 : Math.abs(Y(v) - y))));
        const spot = [[left + 4, y0 - 5], [left + 4, y0 + 13], [W - right - lw - 4, y0 - 5], [W - right - lw - 4, y0 + 13]].sort((a, b) => room(b[0], b[1] - 4) - room(a[0], a[1] - 4))[0];
        o += T(spot[0], spot[1], d.ref.label, 'b');
      }
      const every = Math.max(1, Math.ceil(Math.max(...d.x.map(s => tw(s))) * 1.25 / ((W - left - right) / (n - 1 || 1))));
      d.x.forEach((s, i) => { if ((n - 1 - i) % every === 0) o += T(X(i), H - 6, s, 'q', 'middle'); });
      const ends = apart(S.map((s, j) => at[j] < 0 ? H - bot : Y(s.v[at[j]]) + 4), LH, top, H - bot + 4);
      S.map((s, j) => j).sort((a, b) => (a === hi1) - (b === hi1)).forEach(j => {
        const s = S[j], on = j === hi1, c = on ? 'var(--accent)' : one ? 'var(--accent)' : 'var(--mute)', g = ['var(--s3)', 'var(--mute)'][j % 2];
        if (at[j] < 0) return;
        const seg = s.v.reduce((a, v, i) => { has(v) ? a[a.length - 1].push([X(i), Y(v)]) : a.push([]); return a; }, [[]]).filter(a => a.length), last = [X(at[j]), Y(s.v[at[j]])];   // a gap in the data stays a gap
        seg.forEach(a => { o += a.length > 1 ? `<polyline points="${a.map(p => p.join()).join(' ')}" fill="none" stroke="${on ? c : g}" stroke-width="${on ? 2.8 : 1.7}" stroke-linejoin="round"/>` : `<circle cx="${a[0][0]}" cy="${a[0][1]}" r="2.6" fill="${on ? c : g}"/>`; });
        if (at[j] < n - 1 || n === 1) o += L(last[0] + 5, last[1], W - right + 6, ends[j] - 4, 'lead-line', 'stroke-dasharray="1 3"');
        o += `<circle cx="${last[0]}" cy="${last[1]}" r="${on ? 4 : 2.8}" fill="${on ? c : g}"/>`;
        o += T(W - right + 10, ends[j], lab[j], on ? 'b a' : 'q', 'start', on ? 12 : 0);
        if (on) (d.mark || []).filter(i => has(s.v[i])).forEach(i => { o += `<circle cx="${X(i)}" cy="${Y(s.v[i])}" r="3.4" fill="#fff" stroke="${c}" stroke-width="2"/>` + T(X(i), Y(s.v[i]) + (under(i) ? 18 : -9), F(d, s.v[i]), 'b halo', i === 0 ? 'start' : 'middle'); });
      });
      if (d.note) o += note(d, X(d.note.i), Y(S[d.note.s ?? hi1].v[d.note.i]) - 7, W);
      return o;
    },
    // stacked columns with totals
    stack(d, W, H) {
      const S = d.series, n = d.x.length, tot = d.x.map((_, i) => add(S.map(s => s.v[i]))), c = palette(d, S.length);
      const side = f => d.x.map((_, i) => add(S.map(s => f(s.v[i] ?? 0) ? s.v[i] : 0))), [lo, hi] = span([...side(v => v > 0), ...side(v => v < 0)]);
      const right = Math.max(...S.map(s => tw(s.name))) + 20, top = 20 + noteRoom(d), bot = 24, step = (W - right) / n, bw = Math.min(step * .6, 70), Y = v => top + (hi - v) / (hi - lo) * (H - top - bot);
      const inside = fit(S.flatMap(s => s.v.filter(has).map(v => F(d, v))), bw - 4);
      let o = ''; const mid = [], up = side(v => v > 0);
      d.x.forEach((x, i) => {
        let p = 0, m = 0; const cx = step * (i + .5);
        S.forEach((s, j) => {
          const v = has(s.v[i]) ? s.v[i] : 0, a = v < 0 ? m : p, b = a + v, y = Y(Math.max(a, b)), hh = Math.abs(Y(a) - Y(b)); v < 0 ? m = b : p = b;
          if (v) o += R(cx - bw / 2, y, bw, Math.max(hh - 1, .6), c[j]); if (hh > 14) o += T(cx, y + hh / 2 + 4, F(d, v), inkOn(c[j]), 'middle', inside);
          if (i === n - 1) mid[j] = y + hh / 2 + 4;
        });
        o += T(cx, Y(up[i]) - 6, F(d, tot[i]), 'b', 'middle', fit([F(d, tot[i])], step - 4, 13.3)) + T(cx, H - 6, x, 'q', 'middle', fit(d.x, step - 4));
      });
      const ly = apart(mid, LH, top, H - bot), ex = step * (n - .5) + bw / 2;
      S.forEach((s, j) => { o += L(ex + 3, mid[j] - 4, ex + 12, ly[j] - 4, 'lead-line') + T(ex + 16, ly[j], s.name, c[j].includes('accent') ? 'b a' : ''); });
      if (d.note) o += note(d, step * (d.note.i + .5), Y(up[d.note.i]) - 20, W);
      return o + L(0, Y(0), W - right, Y(0), 'axis');
    },
    // 100% horizontal rows
    share(d, W, H) {
      parts(d);
      const S = d.series, rows = d.x.length, c = palette(d, S.length), left = Math.max(0, ...d.x.map(s => tw(s))) + (d.x.some(s => s) ? 12 : 0), top = 22, rh = (H - top) / rows, bh = Math.min(rh * .7, 34), PW = W - left;
      let o = '', x0 = left, prev = -99;
      const tot = d.x.map((_, i) => add(S.map(s => s.v[i]))), first = Math.max(0, tot.findIndex(t => t > 0));
      S.forEach((s, j) => { const x = Math.max(x0, prev); o += T(x, 11, s.name, c[j].includes('accent') ? 'b a' : 'q'); prev = x + tw(s.name) + 10; x0 += (s.v[first] || 0) / (tot[first] || 1) * PW; });
      d.x.forEach((r, i) => {
        let x = left; const y = top + rh * i + (rh - bh) / 2; if (r) o += T(0, y + bh / 2 + 4, r, 'b');
        if (!tot[i]) { o += T(left + 6, y + bh / 2 + 4, '합계 0', 'q'); return; }
        S.forEach((s, j) => { const w = (s.v[i] || 0) / tot[i] * PW, t = pct(d, s.v[i], tot[i]) + (j || i !== first ? '' : d.unit || '%'); o += R(x, y, w - 1.5, bh, c[j]); if (w > tw(t) + 9) o += T(x + 6, y + bh / 2 + 4, t, inkOn(c[j])); x += w; });
      });
      return o;
    },
    // horizontal ranking; "prev" draws a tick for last year or the target
    rank(d, W, H) {
      let k = d.x.map((_, i) => i); if (d.sort !== false) k.sort((a, b) => (has(d.v[b]) ? d.v[b] : -Infinity) - (has(d.v[a]) ? d.v[a] : -Infinity) || 0);
      const hl = d.hl == null ? null : [].concat(d.hl), top = (d.ref || d.prev) ? 20 : 0, rh = (H - top) / k.length, bh = Math.min(rh * .62, 24);
      const names = d.x.map(s => wrap(s, W * .32)), npx = names.map(s => s.includes('\n') ? Math.min(11.4, rh * .92 / (s.split('\n').length * 1.3)) : 11.4), left = Math.max(...names.map((s, i) => tw(s, npx[i]))) + 12;
      const [lo, hi] = span([...vals(d), ...(d.ref ? [d.ref.v] : []), ...(d.prev || []).filter(has)]), side = f => Math.max(0, ...d.v.filter(v => has(v) && f(v)).map(v => tw(U(d, v)))) + 9;
      const x0 = left + (lo < 0 ? side(v => v < 0) : 0), X = v => x0 + (v - lo) / (hi - lo) * (W - x0 - side(v => v >= 0)), Z = X(0);
      let o = '', lab = '';
      k.forEach((i, r) => {
        const v = d.v[i], y = top + rh * r + (rh - bh) / 2, on = !hl || hl.includes(i), m = y + bh / 2 + 4, rows = names[i].split('\n').length;
        o += T(left - 10, m - (rows - 1) * npx[i] * .65, names[i], on ? 'b' : '', 'end', npx[i]);
        if (!has(v)) { lab += T(Z + 7, m, '–', 'q'); return; }
        o += R(Math.min(Z, X(v)), y, Math.abs(X(v) - Z), bh, on ? 'var(--accent)' : 'var(--mute)');
        const p = d.prev && has(d.prev[i]) ? d.prev[i] : v, end = v < 0 ? Math.min(v, p) : Math.max(v, p);
        if (d.prev && has(d.prev[i])) o += R(X(p) - 1, y - 3, 2.2, bh + 6, 'var(--ink)');
        lab += T(X(end) + (v < 0 ? -7 : 7), m, U(d, v), on ? 'b a halo' : 'b halo', v < 0 ? 'end' : 'start');
      });
      if (d.ref) { const w = tw(d.ref.label) / 2, x = X(d.ref.v); o += L(x, top - 4, x, H, 'ref') + T(Math.min(Math.max(x, w), W - w), 11, d.ref.label, 'b', 'middle'); }
      if (d.prev) { const s = d.prevLabel || '이전'; o += R(W - tw(s) - 10, 2, 2.2, 11, 'var(--ink)') + T(W, 11, s, 'q', 'end'); }
      return o + lab + L(Z, top, Z, H, 'axis');
    },
    // one share out of a whole, value in the middle, parts listed beside it
    donut(d, W, H) {
      parts(d);
      const c = palette({ hl: d.hl ?? 0 }, d.v.length), sum = add(d.v) || 1, say = v => pct(d, v, sum) + (d.unit || '%'), r = H / 2 - 2, w = r * .3, i0 = d.hl ?? 0; let a = -Math.PI / 2, o = '';
      const P = (ang, rr) => `${r + 2 + rr * Math.cos(ang)} ${H / 2 + rr * Math.sin(ang)}`;
      d.v.forEach((v, i) => { if (!(v > 0)) return; const b = a + v / sum * Math.PI * 2 - .02, big = b - a > Math.PI ? 1 : 0; o += `<path d="M${P(a, r)}A${r} ${r} 0 ${big} 1 ${P(b, r)}L${P(b, r - w)}A${r - w} ${r - w} 0 ${big} 0 ${P(a, r - w)}Z" fill="${c[i]}"/>`; a = b + .02; });
      o += T(r + 2, H / 2 + r * .14, say(d.v[i0]), 'b a', 'middle', fit([say(d.v[i0])], (r - w) * 1.7, r * .42));
      const x = 2 * r + 24, lh = Math.min(22, H / d.v.length), px = Math.min(11.4, lh * .86), y0 = H / 2 - (d.v.length - 1) * lh / 2 + px * .35;
      d.v.forEach((v, i) => { const y = y0 + i * lh; o += R(x, y - px * .8, px * .8, px * .8, c[i]) + T(x + 16, y, d.x[i], i === i0 ? 'b' : '', 'start', px) + T(W, y, say(v), 'b', 'end', px); });
      return o;
    },
    // two points in time, many items
    slope(d, W, H) {
      const S = d.series, hl = [].concat(d.hl ?? 0), LL = S.map(s => s.name + ' ' + F(d, s.v[0])), RL = S.map(s => U(d, s.v[1]) + (s.end ? ' ' + s.end : '')), left = Math.max(...LL.map(s => tw(s))) * 1.05 + 12, right = Math.max(...RL.map(s => tw(s))) * 1.05 + 12;
      const lo = Math.min(d.min ?? Infinity, ...vals(d)), hi = Math.max(...vals(d)), Y = v => has(v) ? 30 + (hi === lo ? .5 : (hi - v) / (hi - lo)) * (H - 40) : H, a = apart(S.map(s => Y(s.v[0]) + 4), LH, 30, H), b = apart(S.map(s => Y(s.v[1]) + 4), LH, 30, H);
      let o = T(left, 11, d.x[0], 'b', 'middle') + T(W - right, 11, d.x[1], 'b', 'middle') + L(left, 20, left, H, 'grid') + L(W - right, 20, W - right, H, 'grid');
      S.forEach((s, j) => { const on = hl.includes(j), c = on ? 'var(--accent)' : 'var(--mute)', y1 = Y(s.v[0]), y2 = Y(s.v[1]);
        if (has(s.v[0]) && has(s.v[1])) o += `<line x1="${left}" y1="${y1}" x2="${W - right}" y2="${y2}" stroke="${c}" stroke-width="${on ? 2.8 : 1.6}"/><circle cx="${left}" cy="${y1}" r="3.4" fill="${c}"/><circle cx="${W - right}" cy="${y2}" r="3.4" fill="${c}"/>`;
        o += T(left - 9, a[j], LL[j], on ? 'b' : 'q', 'end') + T(W - right + 9, b[j], RL[j], on ? 'b a' : 'q'); });
      return o;
    },
    // waterfall: first and last values are totals, the ones between are changes
    bridge(d, W, H) {
      const n = d.v.length, xl = Math.max(...d.x.map(s => String(s).split('\n').length)), bot = 8 + xl * LH, top = 20 + noteRoom(d), step = W / n, bw = Math.min(step * .66, 64); let run = 0;
      const seg = d.v.map((v, i) => {
        if (i === 0 || i === n - 1) { run = i && !has(v) ? run : v || 0; return [0, run, 1]; }        // a closing null is computed
        const a = run; run = +(run + (has(v) ? v : 0)).toPrecision(12); return [a, run, 0, has(v)]; });
      const ends = seg.flatMap(s => s[2] ? [s[1]] : [s[0], s[1]]), [lo, hi] = span(ends, d.min > 0 && Math.min(...ends) > 0 ? d.min : null), low = Math.min(0, ...seg.filter(s => s[2]).map(s => s[1])) < 0;
      const Y = v => top + (hi - Math.max(v, lo)) / (hi - lo) * (H - top - bot - (low ? 16 : 0)), say = ([a, b, t], i) => t ? F(d, b) : (b > a ? '+' : '') + F(d, d.v[i]);
      const px = fit(seg.map(say), step - 4, 14); let o = '';
      seg.forEach((s, i) => { const [a, b, t, given] = s, cx = step * (i + .5), y = Y(Math.max(a, b)), hh = Math.abs(Y(a) - Y(b)), up = b >= a, below = t && b < 0;
        if (t || given) o += R(cx - bw / 2, y, bw, Math.max(hh, 1), t ? 'var(--s3)' : up ? 'var(--accent)' : 'var(--mute)');
        o += T(cx, below ? y + hh + 14 : y - 6, say(s, i), t ? 'b' : up ? 'b a' : 'b', 'middle', t ? px : Math.min(px, 12.5)) + T(cx, H - bot + LH + 2, d.x[i], t ? 'b' : 'q', 'middle', fit(d.x, step - 4));
        if (i < n - 1) o += L(cx + bw / 2, Y(b), cx + step - bw / 2, Y(b), 'grid', 'style="stroke:var(--sub)"');
        if (d.note?.i === i) o += note(d, cx, y - 20, W); });
      return o + L(0, Y(0), W, Y(0), 'axis');
    },
    // one before/after pair: two short bars and the change as a big number
    pair(d, W, H) {
      const [a, b] = d.v, both = has(a) && has(b), pp = d.unit === '%', rate = both && !pp && a > 0 && b >= 0, diff = !both ? 0 : rate ? (b - a) / a * 100 : b - a, n = Math.abs(diff);
      // from zero or from a loss a rate means nothing: show the difference in the unit instead
      const big = d.change || (!both ? '–' : !diff ? '변화 없음' : (diff < 0 ? '−' : '+') + (rate ? n.toFixed(n < 10 ? 1 : 0) + '%' : F(d, n) + (pp ? '%p' : d.unit || '')));
      const px = fit([big], W * .42, Math.min(38, H * .42), 10), right = tw(big, px) + 30, left = Math.max(...d.x.map(s => tw(s))) + 12, [lo, hi] = span(vals(d)), val = Math.max(tw(U(d, a), 12.5), tw(U(d, b), 12.5)) + 9, bh = Math.min(16, H * .22);
      const x0 = left + (lo < 0 ? val : 0), X = v => x0 + (v - lo) / (hi - lo) * Math.max(20, W - x0 - right - (hi > 0 && vals(d).some(v => v >= 0) ? val : 0)), Z = X(0);
      return [a, b].map((v, i) => { const y = H * (i ? .56 : .16), m = y + bh / 2 + 4; return T(0, m, d.x[i], i ? 'b' : 'q') + (has(v) ? R(Math.min(Z, X(v)), y, Math.abs(X(v) - Z), bh, i ? 'var(--accent)' : 'var(--mute)') : '') + T((has(v) ? X(v) : Z) + (v < 0 ? -7 : 7), m, U(d, v), i ? 'b a' : 'b', v < 0 ? 'end' : 'start', 12.5); }).join('') +
        (lo < 0 ? L(Z, H * .1, Z, H * .56 + bh + 6, 'axis') : '') + L(W - right + 14, H * .12, W - right + 14, H * .56 + bh + H * .04, 'grid') + T(W, H * .47 + px * .36, big, 'b a', 'end', px);
    },
    // v out of 100 squares
    waffle(d, W, H) {
      const s = Math.min(W, H) / 10; let o = '';
      for (let i = 0; i < 100; i++) { const x = i % 10 * s, y = Math.floor(i / 10) * s; o += R(x, y, s - 2, s - 2, 'var(--mute)') + R(x, y, (s - 2) * Math.min(1, Math.max(0, d.v[0] - i)), s - 2, 'var(--accent)'); }
      return o;
    },
  };

  // cover art from the document's own data: <script type="application/json" data-cover="dots|bars|line|field|number"> as first child of a .full
  const cover = {
    dots(d, W, H) {
      const y = H * .66, root = v => Math.sqrt(Math.max(0, v || 0)), sum = add(d.v.map(root)) || 1, k = Math.min((W - 40) * .44 / sum, H * .075 / (root(Math.max(...vals(d))) || 1)), gap = (W - 40 - 2 * k * sum) / (d.v.length - 1 || 1);
      let x = 20, o = R(0, y, W, H - y, 'var(--art)');
      d.v.forEach((v, i) => { const q = root(v) * k; o += `<circle cx="${x + q}" cy="${y}" r="${q}" fill="var(--spark)"/>` + T(x + q, y + H * .075 + 8, d.x[i], '', 'middle', 3.1); x += 2 * q + gap; });
      return o;
    },
    bars(d, W, H) {
      const n = d.v.length, y = H * .83, top = H * .42, w = (W + 1.2) / n, [lo, hi] = span(vals(d)), hl = d.hl ?? n - 1, Y = v => top + (hi - v) / (hi - lo) * (y - top);
      return d.v.map((v, i) => { const a = Y(Math.max(v || 0, 0)), h = Math.abs(Y(v || 0) - Y(0)); return R(i * w, a, w - 1.2, h, i === hl ? 'var(--spark)' : 'var(--art)') + T(i * w + (i ? 3 : 20), a - 3, F(d, v) + (i === hl ? d.unit || '' : ''), '', 'start', i === hl ? 6 : 3.6) + T(i * w + (i ? 3 : 20), y + 6, d.x[i], '', 'start', 3.1); }).join('');
    },
    line(d, W, H) {
      const v0 = d.v.filter(has); if (v0.length < 2) throw Error('값이 두 개 이상 필요합니다'); d = { ...d, v: d.v.map((v, i) => has(v) ? v : d.v.slice(0, i).reverse().find(has) ?? v0[0]) };
      const n = d.v.length, m0 = Math.max(...v0), lo0 = Math.min(...v0), lo = Math.min(d.min ?? Infinity, lo0 - (m0 - lo0 || 1) * .3), m = m0 === lo0 ? m0 + 1 : m0, Y = v => H * .78 - (v - lo) / (m - lo) * H * .3, X = i => i * W / (n - 1), pts = d.v.map((v, i) => `${X(i)},${Y(v)}`), i = d.hl ?? n - 1, x = Math.min(Math.max(X(i), 4), W - 20), left = x > W * .6;
      return `<path d="M0,${H}L${pts.join('L')}L${W},${H}Z" fill="var(--art)"/><polyline points="${pts.join(' ')}" fill="none" stroke="var(--spark)" stroke-width="1.3" stroke-linejoin="round"/><circle cx="${x}" cy="${i === n - 1 ? Y(d.v[n - 2] + (d.v[n - 1] - d.v[n - 2]) * (x - X(n - 2)) / (W - X(n - 2))) : Y(d.v[i])}" r="2.4" fill="#fff"/>` +
        T(x + (left ? -1 : 0), Math.min(...d.v.filter((_, j) => Math.abs(X(j) - (left ? x - 20 : x + 20)) < 26 + W / n).map(Y)) - 5, (d.x?.[i] ? d.x[i] + '  ' : '') + F(d, d.v[i]) + (d.unit || ''), '', left ? 'end' : 'start', 4.2);
    },
    field(d, W, H) {                                     // v: share in % of all squares
      const c = 25, s = (W - 40) / c, rows = Math.floor(H * .34 / s), n = Math.round(c * rows * Math.min(100, Math.max(0, d.v[0])) / 100);
      return Array.from({ length: c * rows }, (_, i) => R(20 + i % c * s, H * .82 - (Math.floor(i / c) + 1) * s, s - 1.1, s - 1.1, i < n ? 'var(--spark)' : 'var(--art)')).join('');
    },
    number(d, W, H) {                                    // one figure, huge, running off the page
      const px = Math.min(H * .5, W * 1.12 / tw(d.text, 1));
      return `<text x="${W * .06}" y="${H * .8}" style="font-size:${px}px;font-weight:800;letter-spacing:-.06em;fill:var(--art)">${esc(d.text)}</text>`;
    },
  };
  document.querySelectorAll('script[data-cover]').forEach(el => {
    const b = el.parentElement.getBoundingClientRect(), W = b.width / MM, H = b.height / MM;
    try { el.insertAdjacentHTML('beforebegin', `<svg class="art" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">${cover[el.dataset.cover](JSON.parse(el.textContent), W, H)}</svg>`); }
    catch (e) { el.insertAdjacentHTML('beforebegin', `<p style="color:#f66;font-weight:700">표지 그림 오류: ${esc(e.message)}</p>`); }
  });

  // big numbers never wrap or push the page wider: one row of KPIs shrinks together, a table shrinks until its longest number fits
  document.querySelectorAll('.kpis').forEach(k => {
    const b = [...k.querySelectorAll(':scope > div > b')], r = Math.min(1, ...b.map(e => e.clientWidth / e.scrollWidth));
    if (r < 1) b.forEach(e => { e.style.fontSize = parseFloat(getComputedStyle(e).fontSize) * r * .99 + 'px'; });
  });
  document.querySelectorAll('.big, .sumline b').forEach(e => { const w = Math.min(e.clientWidth || Infinity, e.parentElement.clientWidth); if (e.scrollWidth > w) e.style.fontSize = parseFloat(getComputedStyle(e).fontSize) * w / e.scrollWidth * .99 + 'px'; });
  document.querySelectorAll('table').forEach(t => {
    for (let i = 0; i < 4; i++) {
      const r = Math.min(1, ...[...t.querySelectorAll('td, th')].flatMap(c => {
        const st = getComputedStyle(c), room = c.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight);
        return (c.innerText.match(/[^\s가-힣]*\d[^\s가-힣]*/g) || []).map(w => room / tw(w, parseFloat(st.fontSize)));
      }));
      if (r >= 1) break;
      if (!t.matches('.dense')) { t.classList.add('dense'); continue; }      // narrower padding first, smaller type second
      t.style.fontSize = Math.max(8, parseFloat(getComputedStyle(t).fontSize) * Math.max(r, .7)) + 'px';
    }
    if (t.matches('.dense')) t.querySelectorAll('td, th').forEach(c => {          // still too narrow: break after a comma, never inside a group of digits
      const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT), ns = []; while (w.nextNode()) ns.push(w.currentNode);
      ns.forEach(n => { const p = n.data.split(/(?<=\d,)(?=\d{3})/); if (p.length > 1) n.replaceWith(...p.flatMap((x, i) => i ? [document.createElement('wbr'), x] : [x])); });
    });
  });

  const charts = [...document.querySelectorAll('script[data-chart]')].map(el => {
    const type = el.dataset.chart, host = el.parentElement, title = host.querySelector('figcaption')?.textContent.trim().replace(/\s+/g, ' ') || type;
    const c = { el, type, host, node: null, h: 0, max: 0 };
    c.render = () => {
      try {
        const d = JSON.parse(el.textContent), k = parseFloat(getComputedStyle(host).getPropertyValue('--chart-zoom')) || 1, n = d.x?.length;
        const W = (host.getBoundingClientRect().width || 600) / k;
        c.h ||= d.h || (type === 'rank' ? n * 7.5 + (d.ref || d.prev ? 6 : 0) : type === 'share' ? n * 12 + 6 : type === 'pair' ? 24 : 58);
        const wide = W * k / MM, cap = { rank: n * 10.5 + 6, share: n * 15 + 6, line: Math.min(c.h * 1.5, wide * .55, 95), slope: Math.min(c.h * 1.4, 85) }[type]
          ?? (/column|stack|bridge/.test(type) ? Math.min(c.h * 1.4, 40 + 8 * n, wide * .6) : 0);
        c.max ||= Math.max(c.h, d.max_h ?? cap);         // how far a chart may grow on a light page depends on what it shows
        const H = c.h * MM / k;
        const sum = d.alt || title + '. ' + (d.series ? d.series.map(s => `${s.name || ''} ${s.v.map((v, i) => `${d.x?.[i] ?? ''} ${v}`).join(', ')}`).join('; ') : (d.v || []).map((v, i) => `${d.x?.[i] ?? ''} ${v}`).join(', ')) + (d.unit ? ` (${d.unit})` : '');
        c.node?.remove();
        el.insertAdjacentHTML('beforebegin', `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(sum.replace(/\n/g, ' '))}">${draw[type](d, W, H)}</svg>`);
      } catch (e) { c.max = 0; el.insertAdjacentHTML('beforebegin', `<p style="color:#b00020;font-weight:700">차트 오류 (${esc(type)}): ${esc(e.message)}</p>`); }
      c.node = el.previousElementSibling;
    };
    c.render(); return c;
  });

  // a page with little on it: charts grow first, then table rows, then the gaps (up to 16 mm more); the rest stays at the foot
  document.querySelectorAll('.sheet:not(.top)').forEach(p => {
    const kids = [...p.children].filter(k => !/^(SCRIPT|STYLE)$/.test(k.tagName)), st = getComputedStyle(p), room = parseFloat(st.minHeight), gap = parseFloat(st.rowGap);
    const spare = () => room - kids.reduce((a, k) => a + k.getBoundingClientRect().height, 0) - gap * (kids.length - 1);
    kids.forEach(k => { const g = charts.filter(c => k.contains(c.el) && c.max > c.h), m = Math.min(...g.map(c => c.max)); g.forEach(c => { c.max = Math.max(c.h, m); }); });   // neighbours end at the same height
    for (let i = 0; i < 4 && spare() > 8 * MM; i++) {
      const open = kids.map(k => charts.filter(c => k.contains(c.el) && c.h < c.max - .5)).filter(g => g.length);
      if (!open.length) break;
      const add = spare() / MM * .8 / open.length;
      open.flat().forEach(c => { c.h = Math.min(c.max, c.h + add); c.render(); });
    }
    const tables = kids.flatMap(k => [...k.querySelectorAll('table:not(.tight)'), ...(k.matches('table:not(.tight)') ? [k] : [])]), rows = tables.reduce((a, t) => a + t.rows.length, 0);
    if (rows && spare() > 8 * MM) tables.forEach(t => t.style.setProperty('--cell', Math.min(1.4, spare() / MM * .5 / rows / 2) + 'mm'));
    const from = kids[1]?.matches('.lead') ? 3 : 2, between = kids.slice(from).filter((k, i, all) => !(i === all.length - 1 && k.matches('.src,.notes')));
    if (between.length && spare() / kids.slice(from).length > 16 * MM) between.forEach(k => { k.style.marginTop = '16mm'; });
  });

  // page numbers of contents and edge-to-edge pages, counted last: a page that is too full takes two
  const pages = [...document.querySelectorAll('.sheet, .full, .flow')], flow = document.querySelector('.flow'); let no = 1; const first = new Map();
  pages.forEach(p => {
    const st = getComputedStyle(p), one = p.matches('.full') ? parseFloat(st.minHeight) : parseFloat(getComputedStyle(document.body).getPropertyValue('--ph')) * MM - ['--mt', '--mb'].reduce((a, v) => a + parseFloat(st.getPropertyValue(v)) * MM, 0);
    first.set(p, [no, one]); no += Math.max(1, Math.ceil((p.getBoundingClientRect().height - 3) / one));
  });
  const pageOf = el => { const p = el.closest('.sheet, .full, .flow'), [n, one] = first.get(p) || [1, 1e9]; return n + Math.max(0, Math.floor((el.getBoundingClientRect().top - p.getBoundingClientRect().top + 3) / one)); };
  const after = el => flow && el !== flow && flow.compareDocumentPosition(el) & 4;
  document.querySelectorAll('.toc a[href^="#"]').forEach(a => {      // text in and after a .flow breaks where it likes: write data-page yourself
    const t = document.getElementById(a.getAttribute('href').slice(1));
    if (t && !a.dataset.page && !(after(t) && t !== flow.querySelector('h1,h2'))) a.dataset.page = pageOf(t);
  });
  document.querySelectorAll('.full[data-foot]').forEach(p => {
    const f = document.createElement('div'); f.className = 'foot';
    f.innerHTML = '<span></span><b></b>'; f.firstChild.textContent = p.dataset.foot || document.title; f.lastChild.textContent = pageOf(p);
    p.append(f);
  });
  };
  if (document.readyState === 'complete') run(); else addEventListener('load', run);
})();
