/* PRICE CHART. Candles, averages, volume, RSI, zoom, full screen and saved drawings.
   Uses TradingView Lightweight Charts (Apache 2.0), stored in lib/charts-lib.js. */
const priceChart = (() => {
  let lib, live = null;
  const load = () => lib ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'lib/charts-lib.js'; s.onload = ok; s.onerror = () => { lib = null; no(new Error('chart')); }; document.head.append(s); });
  const ink = (v, a = 1) => { const e = document.createElement('i'); e.style.color = v; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return a === 1 ? c : c.replace(/^rgb\(/, 'rgba(').replace(/\)$/, `, ${a})`); };
  function stop() { live?.forEach(c => c.remove()); live = null; }

  /* o: {box, rsiBox, legend, data:{day,early,week}, range, type, s50, s200, bb, drawings, save, wheel} */
  async function show(o) {
    await load(); if (!o.box.isConnected) return null; stop(); const LC = LightweightCharts, weekly = o.range === '3Y' || o.range === '5Y', rows = weekly ? o.data.week : o.data.day, pre = weekly ? [] : o.data.early, n = rows.length, cl = [...pre, ...rows.map(r => r.c)], cut = a => a.slice(pre.length);
    const col = { ink: ink('var(--ink)'), mute: ink('var(--mute)'), rule: ink('var(--rule)', .55), bg: ink('var(--bg)'), up: ink('var(--up)'), dn: ink('var(--red)'), c1: ink('var(--c1)'), c2: ink('var(--c2)'), c4: ink('var(--c4)') };
    const dp = Math.max(...rows.slice(-60).map(r => r.c)) < 10 ? 3 : 2, base = { autoSize: true, layout: { background: { color: col.bg }, textColor: col.mute, fontFamily: 'Inter, system-ui, sans-serif', fontSize: 12.5 }, grid: { vertLines: { visible: false }, horzLines: { color: col.rule } }, rightPriceScale: { borderVisible: false, minimumWidth: 74 }, timeScale: { borderColor: col.rule, rightOffset: 4, minBarSpacing: .5 }, crosshair: { mode: 0 }, localization: { locale: 'en-IN', priceFormatter: v => inr(v, v < 10 ? 3 : 2) }, handleScroll: { mouseWheel: !!o.wheel, vertTouchDrag: !!o.wheel }, handleScale: { mouseWheel: !!o.wheel } };
    const A = LC.createChart(o.box, base), candle = !weekly && o.type === 'candle', t = i => rows[i].d, line = (a, color, extra = {}) => { const s = A.addLineSeries({ color, lineWidth: 1.5, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false, ...extra }); s.setData(a.map((v, i) => v == null ? { time: t(i) } : { time: t(i), value: v })); return s; };
    const main = candle ? A.addCandlestickSeries({ upColor: col.up, downColor: col.dn, wickUpColor: col.up, wickDownColor: col.dn, borderVisible: false, priceFormat: { minMove: 10 ** -dp, precision: dp } }) : A.addLineSeries({ color: col.c1, lineWidth: 2, priceFormat: { minMove: 10 ** -dp, precision: dp } });
    main.setData(rows.map(r => candle ? { time: r.d, open: r.o, high: r.h, low: r.l, close: r.c } : { time: r.d, value: r.c }));
    const [a, b] = weekly ? [10, 40] : [50, 200], m50 = o.s50 && cut(sma(cl, a)), m200 = o.s200 && cut(sma(cl, b)); if (m50) line(m50, col.c2); if (m200) line(m200, col.c4);
    if (o.bb && !weekly) { const q = bollinger(cl); line(cut(q.up), col.mute, { lineWidth: 1, lineStyle: 2 }); line(cut(q.dn), col.mute, { lineWidth: 1, lineStyle: 2 }); }
    if (!weekly) { const v = A.addHistogramSeries({ priceScaleId: 'vol', priceFormat: { type: 'volume' }, priceLineVisible: false, lastValueVisible: false }); A.priceScale('vol').applyOptions({ scaleMargins: { top: .84, bottom: 0 } }); v.setData(rows.map(r => ({ time: r.d, value: r.v, color: ink(r.c >= r.o ? 'var(--up)' : 'var(--red)', .32) }))); }
    main.priceScale().applyOptions({ scaleMargins: { top: .08, bottom: weekly ? .06 : .2 } });

    /* RSI sits in its own chart and follows the main one */
    const R = cut(rsi(cl)); live = [A]; let B = null, sub = null;
    if (o.rsiBox) { B = LC.createChart(o.rsiBox, { ...base, layout: { ...base.layout, attributionLogo: false }, timeScale: { ...base.timeScale, visible: false }, localization: { priceFormatter: v => v.toFixed(0) } }); sub = B.addLineSeries({ color: col.c1, lineWidth: 1.5, priceLineVisible: false, autoscaleInfoProvider: () => ({ priceRange: { minValue: 10, maxValue: 90 } }) }); sub.setData(R.map((v, i) => v == null ? { time: t(i) } : { time: t(i), value: v })); [30, 70].forEach(p => sub.createPriceLine({ price: p, color: col.mute, lineWidth: 1, lineStyle: 2, axisLabelVisible: false })); live.push(B); let busy = false; const tie = (x, y) => x.timeScale().subscribeVisibleLogicalRangeChange(r => { if (r && !busy) { busy = true; y.timeScale().setVisibleLogicalRange(r); busy = false; } }); tie(A, B); tie(B, A); }

    /* Numbers under the pointer */
    const say = i => { const r = rows[i]; if (!r) return; const when = new Date(r.d + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }), k = (s, v, c) => v == null ? '' : `<span><i style="background:${c}"></i>${s} <b>${inr(v, 2)}</b></span>`; o.legend.innerHTML = `<span><b>${weekly ? 'Week of ' : ''}${when}</b></span>` + (r.o == null ? `<span>Close <b>${inr(r.c, 2)}</b></span>` : `<span>Open <b>${inr(r.o, 2)}</b></span><span>High <b>${inr(r.h, 2)}</b></span><span>Low <b>${inr(r.l, 2)}</b></span><span>Close <b>${inr(r.c, 2)}</b></span><span>Volume <b>${inr(r.v / 1e5, 2)} lakh</b></span>`) + (m50 ? k(weekly ? '10-week average' : '50-day average', m50[i], 'var(--c2)') : '') + (m200 ? k(weekly ? '40-week average' : '200-day average', m200[i], 'var(--c4)') : '') + (R[i] == null ? '' : `<span>RSI <b>${R[i].toFixed(1)}</b></span>`); };
    say(n - 1);

    /* Drawings are stored as dates and prices, so they hold their place in every range */
    let tool = null, from = null, hover = null, ask = () => {}, levels = [];
    const pos = d => { let lo = 0, hi = n - 1; if (d <= rows[0].d) return (Date.parse(d) - Date.parse(rows[0].d)) / 864e5 / (weekly ? 7 : 1.45); while (lo < hi) { const m = lo + hi + 1 >> 1; if (rows[m].d <= d) lo = m; else hi = m - 1; } return lo; };
    const xy = p => [A.timeScale().logicalToCoordinate(pos(p[0])), main.priceToCoordinate(p[1])];
    main.attachPrimitive({ attached: p => ask = p.requestUpdate, updateAllViews() {}, paneViews: () => [{ zOrder: () => 'top', renderer: () => ({ draw: g => g.useBitmapCoordinateSpace(s => { const c = s.context, h = s.horizontalPixelRatio, v = s.verticalPixelRatio; for (const [p, q] of [...o.drawings.filter(d => d.k === 't').map(d => [d.a, d.b]), ...(from ? [[from, hover || from]] : [])]) { const [x1, y1] = xy(p), [x2, y2] = xy(q); if ([x1, y1, x2, y2].some(z => z == null)) continue; c.strokeStyle = c.fillStyle = col.ink; c.lineWidth = 1.6 * h; c.beginPath(); c.moveTo(x1 * h, y1 * v); c.lineTo(x2 * h, y2 * v); c.stroke(); for (const [x, y] of [[x1, y1], [x2, y2]]) { c.beginPath(); c.arc(x * h, y * v, 3 * h, 0, 7); c.fill(); } } }) }) }] });
    const sync = () => { levels.forEach(l => main.removePriceLine(l)); levels = o.drawings.filter(d => d.k === 'l').map(d => main.createPriceLine({ price: d.p, color: col.ink, lineWidth: 1, lineStyle: 0, axisLabelVisible: true, title: '' })); ask(); };
    const at = e => { const p = e.point && main.coordinateToPrice(e.point.y); if (p == null || e.logical == null) return null; return [rows[Math.max(0, Math.min(n - 1, Math.round(e.logical)))].d, +p.toFixed(dp)]; };
    const finish = () => { tool = null; from = hover = null; o.box.style.cursor = ''; o.done?.(); };
    A.subscribeClick(e => { const p = tool && at(e); if (!p) return; if (tool === 'l') { o.drawings.push({ k: 'l', p: p[1] }); o.save(); sync(); finish(); } else if (!from) { from = p; ask(); o.step?.(); } else { if (p[0] !== from[0] || p[1] !== from[1]) { o.drawings.push({ k: 't', a: from, b: p }); o.save(); } from = null; sync(); finish(); } });
    A.subscribeCrosshairMove(e => { if (from) { hover = at(e) || hover; ask(); } say(e.logical == null || !e.point ? n - 1 : Math.max(0, Math.min(n - 1, Math.round(e.logical)))); });
    sync();
    const span = { '1M': 22, '6M': 126, '1Y': 250, '3Y': 157, '5Y': 262 }[o.range], fit = () => { const w = Math.min(span, n); A.timeScale().setVisibleLogicalRange({ from: n - w - .5, to: n + 2 }); }; fit();
    return { fit, zoom(f) { const r = A.timeScale().getVisibleLogicalRange(); if (!r) return; const w = Math.max(8, Math.min(n + 10, (r.to - r.from) * f)); A.timeScale().setVisibleLogicalRange({ from: r.to - w, to: r.to }); }, tool(k) { tool = k; from = hover = null; o.box.style.cursor = k ? 'crosshair' : ''; ask(); }, undo() { o.drawings.pop(); o.save(); sync(); }, clear() { o.drawings.length = 0; o.save(); sync(); }, wheel(on) { A.applyOptions({ handleScroll: { mouseWheel: on, vertTouchDrag: on }, handleScale: { mouseWheel: on } }); }, range: () => A.timeScale().getVisibleLogicalRange() };
  }
  return { show, stop };
})();
