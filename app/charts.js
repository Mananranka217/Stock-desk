/* CHARTS. Small SVG charts with a shared tooltip. No library. */
const $ = s => document.querySelector(s), tip = $('#tip');
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const inr = (v, d = 0) => v == null ? '–' : (+v).toLocaleString('en-IN', { maximumFractionDigits: d, minimumFractionDigits: d });
function showTip(e, t) { tip.textContent = t; tip.hidden = false; const r = tip.getBoundingClientRect(); tip.style.left = Math.max(6, Math.min(innerWidth - r.width - 6, e.clientX + 14)) + 'px'; tip.style.top = Math.max(6, e.clientY - r.height - 12) + 'px'; }
const hideTip = () => tip.hidden = true;
const nice = (lo, hi, n) => { const raw = (hi - lo) / n || 1, p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 2.5, 5, 10].find(k => k * p >= raw) * p, out = []; for (let v = Math.ceil(lo / s) * s; v <= hi + 1e-9; v += s) out.push(+v.toFixed(6)); return out; };

/* series: [{name,color,data,width,dash}] sharing labels[] */
function lineChart(el, { labels, series, h = 260, fmt = v => inr(v), bars, candles, zero, guides, xfmt = v => v, area, tag }) {
  const W = el.clientWidth || 600, L = 4, R = 58, T = 10, Bm = 24, iw = W - L - R, ih = h - T - Bm, n = labels.length;
  const all = [...series.flatMap(s => s.data), ...(candles ? candles.flatMap(c => [c.h, c.l]) : []), ...(guides || [])].filter(v => v != null);
  let lo = Math.min(...all), hi = Math.max(...all); if (zero) lo = Math.min(0, lo); const pad = (hi - lo) * .05 || 1; hi += pad; if (!zero || lo < 0) lo -= pad;
  const x = i => L + (n < 2 ? iw / 2 : i / (n - 1) * iw), y = v => T + (hi - v) / (hi - lo) * ih;
  let g = nice(lo, hi, 4).map(v => `<line x1="${L}" x2="${L + iw}" y1="${y(v)}" y2="${y(v)}" stroke="var(--rule)" stroke-width=".7"/><text x="${L + iw + 8}" y="${y(v) + 4}">${fmt(v)}</text>`).join('');
  (guides || []).forEach(v => g += `<line x1="${L}" x2="${L + iw}" y1="${y(v)}" y2="${y(v)}" stroke="var(--mute)" stroke-dasharray="4 4"/>`);
  const k = Math.min(n, Math.max(2, Math.floor(iw / 95)));
  for (let j = 0; j < k; j++) { const i = Math.round(j * (n - 1) / (k - 1)); g += `<text x="${x(i)}" y="${h - 5}" text-anchor="${j === 0 ? 'start' : j === k - 1 ? 'end' : 'middle'}">${esc(xfmt(labels[i]))}</text>`; }
  if (candles) { const cw = Math.max(1.5, iw / n * .62); candles.forEach((c, i) => { const col = c.c >= c.o ? 'var(--up)' : 'var(--red)'; g += `<line x1="${x(i)}" x2="${x(i)}" y1="${y(c.h)}" y2="${y(c.l)}" stroke="${col}"/><rect x="${x(i) - cw / 2}" width="${cw}" y="${y(Math.max(c.o, c.c))}" height="${Math.max(1, Math.abs(y(c.o) - y(c.c)))}" fill="${col}"/>`; }); }
  series.forEach(s => { let d = '', pen = false; s.data.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1); pen = true; }); g += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2}" stroke-linejoin="round" ${s.dash ? `stroke-dasharray="${s.dash}"` : ''}/>`; if (n <= 14) s.data.forEach((v, i) => { if (v != null) g += `<circle cx="${x(i)}" cy="${y(v)}" r="4" fill="${s.color}" stroke="var(--bg)" stroke-width="2"/>`; }); });
  if (area && series[0]) { const a = series[0].data, f = a.findIndex(v => v != null); let d = `M${x(f)} ${T + ih}`; a.forEach((v, i) => { if (v != null) d += `L${x(i).toFixed(1)} ${y(v).toFixed(1)}`; }); g = `<defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${series[0].color}" stop-opacity=".28"/><stop offset="1" stop-color="${series[0].color}" stop-opacity="0"/></linearGradient></defs><path d="${d}L${x(n - 1)} ${T + ih}Z" fill="url(#fill)"/>` + g; }
  if (tag) series.forEach(s => { const v = s.data[n - 1]; if (v != null) g += `<rect x="${L + iw + 2}" y="${y(v) - 11}" width="${R - 2}" height="22" rx="3" fill="${s.color}"/><text x="${L + iw + 7}" y="${y(v) + 4.5}" style="fill:light-dark(#fff,#10191e);font-weight:600">${fmt(v)}</text>`; });
  el.innerHTML = `<svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="${esc(series.map(s => s.name).join(', ') || 'Price')}">${g}<line class="x" y1="${T}" y2="${T + ih}" stroke="var(--mute)" visibility="hidden"/></svg>`;
  const sv = el.firstChild, cx = sv.querySelector('.x');
  sv.onpointermove = e => { const b = sv.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - b.left - L) / iw * (n - 1)))); cx.setAttribute('x1', x(i)); cx.setAttribute('x2', x(i)); cx.setAttribute('visibility', 'visible'); const c = candles && candles[i]; showTip(e, [labels[i], c && `Open ${inr(c.o, 2)}  High ${inr(c.h, 2)}\nLow ${inr(c.l, 2)}  Close ${inr(c.c, 2)}`, ...series.filter(s => s.data[i] != null).map(s => `${s.name}: ${fmt(s.data[i], true)}`)].filter(Boolean).join('\n')); };
  sv.onpointerleave = () => { hideTip(); cx.setAttribute('visibility', 'hidden'); };
}
function colChart(el, { labels, data, h = 200, fmt = v => inr(v), color: col = 'var(--up)', xfmt = v => v, axis = true }) {
  const W = el.clientWidth || 600, R = axis ? 66 : 58, L = 4, T = 10, Bm = axis ? 24 : 4, iw = W - L - R, ih = h - T - Bm, n = labels.length, hi = Math.max(0, ...data) * 1.05 || 1, lo = Math.min(0, ...data) * 1.05, y = v => T + (hi - v) / (hi - lo) * ih, s = iw / n, bw = Math.max(1, Math.min(34, s - (s > 5 ? 2 : .4)));
  let g = axis ? nice(lo, hi, 3).map(v => `<line x1="${L}" x2="${L + iw}" y1="${y(v)}" y2="${y(v)}" stroke="var(--rule)" stroke-width=".7"/><text x="${L + iw + 8}" y="${y(v) + 4}">${fmt(v)}</text>`).join('') : `<text x="${L + iw + 8}" y="${T + 10}">Volume</text>`;
  data.forEach((v, i) => g += `<rect x="${L + s * i + (s - bw) / 2}" width="${bw}" y="${Math.min(y(0), y(v))}" height="${Math.max(1, Math.abs(y(v) - y(0)))}" rx="${bw > 8 ? 3 : 0}" fill="${v < 0 ? 'var(--red)' : col}" ${axis ? '' : 'opacity=".55"'}/>`);
  if (axis) { const st = Math.ceil(n / (iw / 62)); labels.forEach((t, i) => { if ((n - 1 - i) % st === 0) g += `<text x="${L + s * (i + .5)}" y="${h - 5}" text-anchor="middle">${esc(xfmt(t))}</text>`; }); }
  el.innerHTML = `<svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="Bar chart">${g}</svg>`;
  const sv = el.firstChild; sv.onpointermove = e => { const i = Math.floor((e.clientX - sv.getBoundingClientRect().left - L) / s); if (i >= 0 && i < n) showTip(e, `${labels[i]}\n${fmt(data[i], true)}`); else hideTip(); }; sv.onpointerleave = hideTip;
}
