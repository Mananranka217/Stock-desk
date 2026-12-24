/* CALCULATIONS. Pure functions: indicators, automatic checks and the score. */
const last = a => a[a.length - 1];
const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
const median = a => { const s = a.filter(v => v != null).sort((x, y) => x - y), m = s.length >> 1; return !s.length ? null : s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const sma = (a, n) => { let s = 0; return a.map((v, i) => { s += v; if (i >= n) s -= a[i - n]; return i >= n - 1 ? s / n : null; }); };
const ema = (a, n) => { const k = 2 / (n + 1); let e = a[0]; return a.map((v, i) => e = i ? v * k + e * (1 - k) : v); };
function rsi(a, n = 14) { let g = 0, l = 0; const out = a.map(() => null); for (let i = 1; i < a.length; i++) { const d = a[i] - a[i - 1], u = Math.max(d, 0), w = Math.max(-d, 0); if (i <= n) { g += u / n; l += w / n; } else { g = (g * (n - 1) + u) / n; l = (l * (n - 1) + w) / n; } if (i >= n) out[i] = l === 0 ? 100 : 100 - 100 / (1 + g / l); } return out; }
function bollinger(a, n = 20, k = 2) { const m = sma(a, n), sd = a.map((_, i) => { if (i < n - 1) return null; let s = 0; for (let j = i - n + 1; j <= i; j++) s += (a[j] - m[i]) ** 2; return Math.sqrt(s / n); }); return { up: m.map((v, i) => v == null ? null : v + k * sd[i]), dn: m.map((v, i) => v == null ? null : v - k * sd[i]) }; }
function technicals(day, closed) {
  const x = day.map(p => p.c), pv = !closed && day[day.length - 2] || last(day), pp = (pv.h + pv.l + pv.c) / 3, m12 = ema(x, 12), m26 = ema(x, 26), macd = m12.map((v, i) => v - m26[i]);
  return { rsi: last(rsi(x)), macd: last(macd), sig: last(ema(macd, 9)), s20: last(sma(x, 20)), s50: last(sma(x, 50)), s200: last(sma(x, 200)), levels: [['Support 2', pp - (pv.h - pv.l)], ['Support 1', 2 * pp - pv.h], ['Pivot', pp], ['Resistance 1', 2 * pp - pv.l], ['Resistance 2', pp + (pv.h - pv.l)]] };
}

/* ---------- from filed figures and prices to ratios ----------
   Profit without one-offs (adj) removes exceptional items at an assumed 25% tax.
   Lease debt is estimated as four years of lease payments. */
const MIN_TRADE = 1; // Rs crore a day. Below this a stock is hard to buy or sell, so it is not scored
/* brk is the last day a price jumped by a split, bonus or demerger that the source did not adjust for.
   Anything that looks back past that day would mislead, so it is left out. */
const brkIso = o => { const b = String(o.brk || ''); return b.length === 8 ? `${b.slice(0, 4)}-${b.slice(4, 6)}-${b.slice(6)}` : null; }, brkOver = (o, from) => { const b = brkIso(o); return !!b && from < b; };
/* Demergers too small to show up as a jump of a third */
const BRK_ALSO = { KMSUGAR: 20261001 };
const BRK_LOOK = { chg: 1, r1m: 33, rsi: 45, v50: 75, r6m: 187, v200: 295, r1y: 370, offhi: 370, hi: 370, lo: 370, r3y: 1100, r5y: 9999 };
function derive(S) {
  for (const o of S) {
    o.brk ||= BRK_ALSO[o.s] || null;
    if (o.brk) { const d = ((typeof MK === 'undefined' || !MK ? Date.now() : Date.parse(MK.asOf.slice(0, 10))) - Date.parse(brkIso(o))) / 864e5; for (const k in BRK_LOOK) if (d < BRK_LOOK[k]) o[k] = null; }
    o.np = o.own; const ok = v => v != null && v > 0;
    o.mc = o.sh && o.px ? o.sh * (o.sf || 1) * o.px : null;
    o.pe = o.mc && ok(o.adj) ? o.mc / o.adj : null; o.per = o.mc && ok(o.own) ? o.mc / o.own : null; o.pb = o.mc && ok(o.eq) ? o.mc / o.eq : null; o.ps = o.mc && ok(o.rev) ? o.mc / o.rev : null;
    o.ev = o.mc && !o.fin && ok(o.op) ? (o.mc + (o.debt || 0) + (o.lease || 0) - (o.cash || 0)) / o.op : null;
    o.fy = o.mc && o.fcf != null ? o.fcf / o.mc * 100 : null; o.dy = o.px && o.dps != null ? o.dps / (o.sf || 1) / o.px * 100 : null;
    o.thin = !(o.tov >= MIN_TRADE); o.loss = o.adj != null && (o.adj < 0 || (!o.fin && o.op != null && o.op < 0));
  }
  S.sort((a, b) => (b.mc || 0) - (a.mc || 0)); S.forEach((o, i) => { if (!o.mc) { o.size = ''; return; } o.rk = i + 1; o.size = i < 100 ? 'Large' : i < 250 ? 'Mid' : i < 1000 ? 'Small' : 'Micro'; });
  rankAll(S); return S;
}
const PARTS = {
  quality: ['Quality', 25, 'Return on equity and capital, and how much profit turns into cash'], growth: ['Growth', 25, 'Sales and profit without one-offs over 3 and 5 years, and the latest quarter'],
  value: ['Valuation', 20, 'P/E without one-offs, price to book and EV to EBITDA, inside the same sector'], safety: ['Safety', 15, 'Debt with leases, interest cover and promoter shares pledged or tied up. Bad loans for lenders'],
  trend: ['Price trend', 10, 'Returns over 6 and 12 months, and distance from the 200-day average'], owners: ['Institutional buying', 5, 'Change in foreign and Indian institutional holding over a year']
};
const WEIGHTS = Object.fromEntries(Object.entries(PARTS).map(([k, v]) => [k, v[1]]));
const USES = { quality: ['roe', 'roce', 'roa', 'cc'], growth: ['s3', 's5', 'p3', 'p5', 'qs', 'qp'], value: ['pe', 'pb', 'ev'], safety: ['de', 'icr', 'gnpa', 'nnpa', 'pl'], trend: ['r6m', 'r1y', 'v200'], owners: ['dfi', 'ddi'] };
/* Growth that spans a merger, takeover or accounting change is left out of the score */
const skips = (o, k) => o.jump && (k === 's5' || k === 'p5' || (/^[sp]3$/.test(k) && o.jump >= 'FY24')) || (k === 'pl' && !o.pr);
/* RANKS keeps each stock's rank on every measure, and LADDER the sorted values behind it, so the Score tab can show what moves a score */
const RANKS = new Map(), LADDER = {}, BETTER_LOW = new Set(['de', 'gnpa', 'nnpa', 'pl', 'pe', 'pb', 'ev']);
const ladder = (o, k) => LADDER[k + '|' + o.sec] || LADDER[k];
function rankAll(S) {
  const pool = S.filter(o => !o.thin && o.mc); RANKS.clear(); for (const k in LADDER) delete LADDER[k]; pool.forEach(o => RANKS.set(o, {}));
  for (const k of new Set(Object.values(USES).flat())) {
    const all = pool.filter(o => o[k] != null && !skips(o, k)), sort = a => a.map(o => o[k]).sort((x, y) => x - y), groups = {}; LADDER[k] = sort(all);
    if (USES.value.includes(k)) all.forEach(o => (groups[o.sec] ||= []).push(o)); else groups.x = all;
    for (const [sec, g] of Object.entries(groups)) { const v = g.length >= 8 ? sort(g) : LADDER[k]; if (sec !== 'x' && g.length >= 8) LADDER[k + '|' + sec] = v; const lo = (t, up) => { let a = 0, b = v.length; while (a < b) { const m = a + b >> 1; if (up ? v[m] <= t : v[m] < t) a = m + 1; else b = m; } return a; }; for (const o of g) { const r = (lo(o[k]) + lo(o[k], true)) / 2 / v.length * 100; RANKS.get(o)[k] = BETTER_LOW.has(k) ? 100 - r : r; } }
  }
  for (const o of S) for (const p in PARTS) o['x_' + p] = null;
  for (const [o, r] of RANKS) { if (o.loss) r.pe = 0; for (const p in USES) o['x_' + p] = partOf(o, r, p); }
}
/* One part of the score: the plain average of the ranks that exist */
function partOf(o, r, p) {
  const h = USES[p].filter(k => r[k] != null); if (!h.length || (p === 'safety' && h.length === 1 && h[0] === 'pl')) return null;
  const v = Math.round(mean(h.map(k => r[k]))); return p === 'quality' && o.loss ? Math.min(v, 40) : v;
}
/* What the score would be if one measure moved to the middle of the market (rank 50). Everything else stays the same, and any limit on the score is ignored. */
function levers(o, w = WEIGHTS) {
  const r = RANKS.get(o), now = rawScore(o, w); if (!r || now == null) return [];
  return Object.entries(USES).flatMap(([p, ks]) => ks.filter(k => r[k] != null && o[k] != null && !(k === 'pe' && o.loss)).map(k => {
    const v = ladder(o, k), t = { ...o, ['x_' + p]: partOf(o, { ...r, [k]: 50 }, p) }; return { p, k, rank: r[k], mid: v[v.length >> 1], move: rawScore(t, w) - now };
  }));
}
/* How much of the score rests on real figures. Returns [label, share of weight with data, reasons in plain words] */
function sure(o, w = WEIGHTS) {
  const r = RANKS.get(o); if (!r || noScore(o)) return null;
  const want = { quality: o.fin ? ['roe', 'roa'] : ['roe', 'roce', 'cc'], growth: USES.growth, value: o.fin ? ['pe', 'pb'] : ['pe', 'pb', 'ev'], safety: o.lend ? ['gnpa', 'nnpa'] : o.fin ? [] : ['de'], trend: USES.trend, owners: USES.owners }, why = []; let got = 0, all = 0;
  for (const p in want) { if (!want[p].length) { all += w[p]; if (o['x_' + p] != null) got += w[p]; else if (w[p]) why.push('Safety cannot be measured for this kind of finance company'); continue; } const n = want[p].filter(k => r[k] != null || (k === 'ev' && o.loss)).length; got += w[p] * n / want[p].length; all += w[p]; if (n < want[p].length && w[p]) why.push(n ? `${PARTS[p][0]} uses ${n} of ${want[p].length} measures` : `No data for ${PARTS[p][0].toLowerCase()}`); }
  if (o.jump) why.push(`Growth across ${o.jump} is left out, because sales jumped as they do in a merger or accounting change`); if (o.lump) why.push('One quarter made most of the profit, so yearly figures say less'); if (o.one != null && Math.abs(o.one) > 15) why.push('One-time items were large. Removing them assumes 25% tax');
  const s = all ? got / all : 0, low = s < .7 || o.lump, mid = s < .9 || o.jump || Math.abs(o.one || 0) > 30; return [low ? 'Low' : mid ? 'Medium' : 'High', s, why];
}
/* Three separate questions. Each is a weighted average of the parts beside it, and none of them hides the others. */
const VIEWS = { business: ['The business', ['quality', 'growth', 'safety'], ['Strong', 'Average', 'Weak']], price: ['The price paid', ['value'], ['Cheap', 'Average', 'Expensive']], market: ['How the share is behaving', ['trend', 'owners'], ['Rising', 'Mixed', 'Falling']] };
function views(o, w = WEIGHTS) { return Object.fromEntries(Object.entries(VIEWS).map(([k, [, ps]]) => { let s = 0, t = 0; for (const p of ps) if (o['x_' + p] != null) { const q = w[p] || (ps.every(x => !w[x]) ? 1 : 0); s += o['x_' + p] * q; t += q; } return [k, t ? Math.round(s / t) : null]; })); }
/* Why a stock has no score, or the most it may score */
function noScore(o) { return !o.mc ? 'No market cap on file' : o.thin ? `Trades about Rs ${(o.tov || 0).toFixed(2)} crore a day, too little to rank` : o.x_quality == null || o.x_value == null ? 'Not enough filed results' : Object.keys(PARTS).filter(k => o['x_' + k] != null).length < 4 ? 'Not enough filed results' : null; }
function cap(o) {
  const miss = ['growth', 'safety'].filter(k => o['x_' + k] == null).map(k => PARTS[k][0].toLowerCase());
  return o.loss ? [40, 'its core business lost money over 12 months'] : o.lump ? [50, 'one quarter made most of the year\'s profit'] : o.lend && o.gnpa == null ? [60, 'it has not filed a bad-loan figure in this format'] : miss.length ? [60, `there is no data for ${miss.join(' or ')}`] : null;
}
/* The weighted average before any limit is applied */
function rawScore(o, w = WEIGHTS) { if (noScore(o)) return null; let s = 0, t = 0; for (const k in PARTS) if (o['x_' + k] != null) { s += o['x_' + k] * w[k]; t += w[k]; } return t ? s / t : null; }
function score(o, w = WEIGHTS) { const s = rawScore(o, w), c = s != null && cap(o); return c ? Math.min(s, c[0]) : s; }

/* Each rule returns [level, title, evidence]. Rules were run over every actively traded NSE company, and any that fired on
   so many companies that it said nothing was tightened or dropped. c.sc is the extra record from xdata/scoring, when it has loaded. */
function checks(o, c) {
  const out = [], add = (l, t, e) => out.push([l, t, e]), f = v => Math.round(v).toLocaleString('en-IN'), cr = v => 'Rs ' + (Math.abs(v) < 10 ? v.toFixed(1) : f(v)) + ' crore', cy = Object.keys(c.c || {}).slice(-5), T = c.ttm || {}, A = c.a || {}, B = c.b || {}, X = c.sc || {}, sum = a => a.reduce((x, y) => x + y, 0);
  /* filings and auditors */
  for (const e of X.e || []) add(/auditor|late/.test(e[1]) ? 'watch' : 'bad', e[1], `Told the exchange on ${new Date(e[0] + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}. Read the notice before judging it`);
  if (X.miss != null) add('bad', 'September 2026 results are not on file', X.miss ? `The last results on NSE in the standard format are for ${X.miss}` : 'NSE has no results from this company in the standard format');
  else if (X.late?.length) add(X.late.length > 1 ? 'bad' : 'watch', 'Standard results file came late', X.late.map(z => `${z[0]}: ${z[1]} days after the quarter ended, against a limit of ${z[2]}`).join('. ') + '. The PDF may have come earlier');
  /* trading and profit */
  if (o.brk) add('watch', 'Some past returns are hidden', `The price series jumps on ${new Date(brkIso(o) + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}, which looks like a split, bonus issue or demerger that the price source did not adjust for. The chart shows a jump that was not a gain or loss`);
  if (o.thin) add('bad', 'Thinly traded, so hard to buy or sell', `About Rs ${(o.tov || 0).toFixed(2)} crore changes hands a day. Even small orders can move the price`);
  if (o.adj != null && o.adj < 0) add('bad', 'Loss-making without one-offs', `Loss of ${cr(-o.adj)} over 12 months`);
  else if (o.loss) add('bad', 'The core business is losing money', `Operating loss of ${cr(-o.op)}. Profit came from other sources`);
  else { const q = Object.values(c.q || {}).length && c.q['Sep 2026']; if (q && q.adj < 0) add('watch', 'The latest quarter was a loss', `Loss of ${cr(-q.adj)} in the September 2026 quarter, without one-offs`); }
  if (o.one != null && Math.abs(o.one) > 15) add('watch', o.one > 0 ? 'One-time gains lifted reported profit' : 'One-time losses cut reported profit', `${cr(Math.abs(T.exc || 0))} of one-time ${o.one > 0 ? 'gains' : 'losses'}, or ${Math.abs(o.one)}% of pre-tax profit. The app removes them from P/E, growth and returns`);
  if (o.lump) add('watch', 'Profit is lumpy', o.lump >= 100 ? 'One quarter made all the profit, and the other three together lost money' : `One quarter made ${o.lump}% of the year's profit`);
  if (o.ois > 40) add('watch', 'Other income props up profit', `Interest, dividends and similar income equal ${o.ois}% of pre-tax profit`);
  if (o.jump) add('watch', `Sales jumped in ${o.jump}`, 'This could be a merger, takeover or accounting change, so growth across that year is left out of the score');
  if (!o.fin) {
    /* A lending arm records new loans as cash going out, so weak cash flow is not a warning by itself for these companies */
    const arm = (c.seg || []).find(x => /financ|lending|credit/i.test(x[0]) && x[1] > 0);
    /* cash: judged on the whole period, because one weak year is normal */
    if (o.cc != null && !o.loss) { if (arm && o.cc < 50) add('watch', 'Cash flow is blurred by a lending arm', `The "${arm[0]}" business counts new loans as cash going out, so operating cash flow was ${o.cc < 0 ? 'negative' : `only ${f(o.cc)}% of operating profit`} over three years`); else if (o.cc < 10) add('bad', 'Little of the profit arrives as cash', `Operating cash flow, after tax, was ${o.cc < 0 ? 'negative' : `only ${f(o.cc)}% of operating profit`} over three years`); else if (o.cc < 50) add('watch', 'Profit is slow to turn into cash', `Operating cash flow, after tax, was ${f(o.cc)}% of operating profit over three years`); else if (o.cc >= 75) add('good', 'Profit turns into cash', `Operating cash flow, after tax, was ${f(o.cc)}% of operating profit over three years`); }
    if (cy.length >= 3) { const cfo = sum(cy.map(y => c.c[y].cfo || 0)), fr = cy.map(y => c.c[y].fcf), tot = sum(fr);
      if (arm && tot < 0) ; else if (cfo < 0) add('bad', 'The business uses up more cash than it makes', `Operations used ${cr(-cfo)} over ${cy.length} years, before any spending on plant`);
      else if (tot < 0 && fr.at(-1) < 0) add('watch', 'It spends more than it earns in cash', `Operations brought in ${cr(cfo)} over ${cy.length} years, but plant and leases took ${cr(cfo - tot)}. That is common when a company is expanding, and it needs funding`);
      else if (fr.every(v => v > 0)) add('good', `Cash left over in all ${cy.length} years on file`, `${cr(tot)} in total, after spending on plant and leases`);
      const y = cy.at(-1), p = A[y], q = A['FY' + (y.slice(2) - 1)], d = c.c['FY' + (y.slice(2) - 1)]; if (!arm && p && q && d && p.adj > q.adj * 1.1 && q.adj > 0 && d.cfo > 0 && c.c[y].cfo < d.cfo * .6) add('watch', 'Profit rose while cash fell', `In ${y} profit without one-offs grew ${f((p.adj / q.adj - 1) * 100)}%, but cash from operations fell ${f((1 - c.c[y].cfo / d.cfo) * 100)}%`); }
    const a = A.FY23, b = A.FY26, m = B.FY23, n = B.FY26;
    if (a && b && m && n && a.rev > 0 && b.rev > 0 && m.rec != null && n.rec != null) { const p = m.rec / a.rev * 365, q = n.rec / b.rev * 365; if (q > p * 1.3 && q - p > 15 && q > 45) add('watch', 'Customers are taking longer to pay', `About ${f(p)} days of sales were owed in FY23, and ${f(q)} in FY26`); else if (p > 45 && q < p * .75) add('good', 'Customers are paying faster', `About ${f(p)} days of sales were owed in FY23, and ${f(q)} in FY26`); }
    if (a && b && m && n && a.rev > 0 && b.rev > 0 && m.stk > 0 && n.stk != null) { const p = m.stk / a.rev * 365, q = n.stk / b.rev * 365; if (q > p * 1.5 && q - p > 30) add('watch', 'Unsold stock is building up', `Inventory equalled ${f(p)} days of sales in FY23, and ${f(q)} in FY26`); }
    const l = B['Sep 26'] || n, e = B.FY25 || B.FY24; if (l && e && l.debt > e.debt * 1.4 && l.debt - e.debt > .25 * (l.eq || 1e9)) add('watch', 'Borrowings are rising fast', `From ${cr(e.debt)} in ${B.FY25 ? 'FY25' : 'FY24'} to ${cr(l.debt)}`);
    if (o.lease > (o.debt || 0) && o.lease > .3 * (o.eq || 1e9)) add('watch', 'Leases are a large hidden debt', `About ${cr(o.lease)}, estimated from lease payments, against borrowings of ${cr(o.debt || 0)}`);
    if (o.icr != null && o.debt + (o.lease || 0) > .1 * (o.eq || 0)) { if (o.icr < 1) add('bad', 'Profit does not cover interest', `Interest was ${cr(T.int || 0)} over 12 months, and profit before interest and tax covered ${o.icr < 0 ? 'none' : f(o.icr * 100) + '%'} of it`); else if (o.icr < 1.5) add('bad', 'Interest takes most of the profit', `Profit covers interest ${o.icr.toFixed(1)} times`); else if (o.icr < 2.5) add('watch', 'Interest takes a large share of profit', `Profit covers interest ${o.icr.toFixed(1)} times`); }
    if (o.debt != null && o.eq > 0 && o.debt + (o.lease || 0) < .1 * o.eq && !o.loss) add('good', 'Almost no debt', `Borrowings and leases are ${f((o.debt + (o.lease || 0)) / o.eq * 100)}% of shareholders' money`);
  }
  if (o.eq != null && o.eq < 0) add('bad', "Shareholders' money has been wiped out", `The company owes ${cr(-o.eq)} more than it owns`);
  if (o.lend) {
    if (o.gnpa == null) add('watch', 'Bad loans are not shown', 'The filing format has no figure for this lender. Check its investor presentation');
    else if (o.gnpa > 3) add(o.gnpa > 6 || o.nnpa > 2 ? 'bad' : 'watch', 'Bad loans are high', `Gross NPA ${o.gnpa}% of loans. After money set aside, ${o.nnpa ?? '–'}%`); else if (o.gnpa <= 2 && (o.nnpa ?? 0) < .75) add('good', 'Bad loans are low', `Gross NPA ${o.gnpa}% of loans. After money set aside, ${o.nnpa ?? '–'}%`);
    if (T.prov > 0 && T.op > 0 && T.prov / T.op > .5) add(T.prov > T.op ? 'bad' : 'watch', 'Bad loans eat much of the profit', `${cr(T.prov)} was set aside against ${cr(T.op)} of operating profit in 12 months`);
    if (o.roa != null && o.adj > 0) { if (o.roa < .5) add('watch', 'Thin profit on its loans', `It earns ${o.roa}% of total assets a year. Around 1% is the usual mark for a sound Indian bank`); else if (o.roa >= 1.5) add('good', 'Good profit on its loans', `It earns ${o.roa}% of total assets a year`); }
    if (c.npa?.cet > 0 && c.npa.cet < 11) add('watch', 'A thin safety cushion', `Core capital is ${c.npa.cet}% of risk-weighted loans. Most Indian banks hold more than 12%`);
    const p = B.FY25, n = B.FY26; if (p?.adv > 0 && n?.adv / p.adv > 1.4) add('watch', 'Lending is growing very fast', `Loans grew ${f((n.adv / p.adv - 1) * 100)}% in FY26. Fast lending can hide bad loans for a while`);
  }
  /* owners */
  if (o.pl > 5 && o.pr > 0) add(o.pl > 25 ? 'bad' : 'watch', 'Promoter shares are pledged or tied up', `${o.pl}% of the promoter holding, which is ${(o.pl * o.pr / 100).toFixed(1)}% of the company. The filing adds pledges for loans and promises not to sell, so read which one it is`);
  const w = X.sh || [], v = w.at(-1), z = v && w.find(x => x[0] === (v[0] === 'Sep 26' ? 'Sep 25' : 'FY' + (v[0].slice(2) - 1))) || v && v[0] === 'Sep 26' && w.find(x => x[0] === 'FY26'), g = v && z && z !== v ? (v[1] / z[1] - 1) * 100 : 0, w3 = w.find(x => x[0] === 'FY23'), g3 = v && w3 && w3 !== v ? (v[1] / w3[1] - 1) * 100 : 0;
  if (g > 10 || g3 > 25) add(g > 25 ? 'bad' : 'watch', 'New shares have cut each holder\'s slice', g > 10 ? `The share count rose ${f(g)}% since ${z[0]}, leaving out splits and bonuses. Shares issued for a merger count too` : `The share count rose ${f(g3)}% since FY23, leaving out splits and bonuses. Shares issued for a merger count too`);
  if (g3 < -2) add('good', 'The company has bought back shares', `The share count fell ${Math.abs(g3).toFixed(1)}% since FY23`);
  if (o.dpr != null && o.dpr < -3) { const by = g > 1 && o.pr ? (o.pr - o.dpr) * (1 - 1 / (1 + g / 100)) : 0; add('watch', "Promoters' share of the company fell", `Down ${Math.abs(o.dpr).toFixed(1)} points in a year to ${o.pr}%${by > Math.abs(o.dpr) * .6 ? '. Most of that is because new shares were issued' : ''}`); }
  if (o.dfi != null && o.fi != null) { const was = o.fi - o.dfi; if (o.dfi < -3 && -o.dfi > .2 * was) add('watch', 'Foreign investors have been selling', `Down ${Math.abs(o.dfi).toFixed(1)} points in a year to ${o.fi}%${o.ddi > 2 ? `. Indian institutions added ${o.ddi.toFixed(1)} points` : ''}`); else if (o.dfi > 2) add('good', 'Foreign investors have been buying', `Up ${o.dfi.toFixed(1)} points in a year to ${o.fi}%`); }
  const r = { bad: 0, watch: 1, good: 2 }; return out.sort((a, b) => r[a[0]] - r[b[0]]);
}
