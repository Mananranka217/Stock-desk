/* COMPARE OVER TIME. One date filter over every dated figure on file, for up to five companies.
   Statements reuse the rows of the Financials tab, so names and definitions match.
   Rules: up to 18 months, results add up the quarters that ended inside the dates and are set against the same quarters a year earlier.
   Longer than that, they show the last full year inside the dates and growth a year since the start. */
const cmpdUi = { per: '12M', from: '', to: '', g: 'Key points', q: '', k: 'p.ret', idx: false, err: '', ...store.get('cmpd', {}) };
let cmpdNow = null;
const CMPD_PER = { '1M': 1, '3M': 3, '6M': 6, '12M': 12, '3Y': 36, '5Y': 60, All: 0 }, CMPD_MIN = '2018-04-01';
const CMPD_KEY = ['p.ret', 'p.tot', 'p.fall', 'p.vol', 'v.pe', 'v.peavg', 's.rev', 's.op', 's.opm', 's.nii', 's.adj', 'b.eq', 'b.debt', 'b.cash', 'b.adv', 'c.cfo', 'c.fcf', 'r.roe', 'r.roce', 'r.nim', 'r.gnpa', 'o.0', 'o.1', 'o.2'];
const cmpdSave = () => store.set('cmpd', { per: cmpdUi.per, from: cmpdUi.from, to: cmpdUi.to, g: cmpdUi.g, k: cmpdUi.k });
const cmpdDay = d => new Date(d + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
const cmpdIso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
/* Same day some months back, or the last day of a shorter month */
function cmpdBack(iso, m) { const d = new Date(iso + 'T00:00'), n = d.getDate(); d.setDate(1); d.setMonth(d.getMonth() - m); d.setDate(Math.min(n, new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate())); return cmpdIso(d); }
/* The last day covered by a label such as Sep 2026, Sep 26 or FY26 */
function cmpdEnd(l) { const y = /^FY(\d\d)$/.exec(l); if (y) return `20${y[1]}-03-31`; const m = /^(Mar|Jun|Sep|Dec) (?:20)?(\d\d)$/.exec(l); return m ? `20${m[2]}-${{ Mar: '03-31', Jun: '06-30', Sep: '09-30', Dec: '12-31' }[m[1]]}` : null; }
function cmpdWindow(u = cmpdUi, today = compareToday()) {
  const to = u.per === 'custom' && u.to ? u.to : today, from = u.per === 'custom' && u.from ? u.from : u.per === 'All' ? CMPD_MIN : cmpdBack(to, CMPD_PER[u.per] || 12), days = (Date.parse(to) - Date.parse(from)) / 864e5; const pf = u.per === 'All' && MK?.weeks?.length ? compareIso(MK.weeks[0]) : from; return { from, to, pf, days, long: days > 550 };
}

/* ---------- prices inside the dates ---------- */
function cmpdPrice(rows, from, to) {
  let a = -1, b = -1; rows.forEach((r, i) => { if (r.d <= from) a = i; if (r.d <= to) b = i; }); const late = a < 0; if (late) a = 0; if (b <= a) return null;
  const w = rows.slice(a, b + 1), c = w.map(r => r.c), ret = c.slice(1).map((v, i) => v / c[i] - 1); let top = c[0], fall = 0; c.forEach(v => { top = Math.max(top, v); fall = Math.min(fall, v / top - 1); });
  const m = ret.reduce((s, v) => s + v, 0) / ret.length, sd = ret.length > 9 ? Math.sqrt(ret.reduce((s, v) => s + (v - m) ** 2, 0) / (ret.length - 1)) : null, ins = w.slice(1), full = ins.every(r => r.h != null);
  return { w, late, start: c[0], end: last(c), ret: (last(c) / c[0] - 1) * 100, fall: fall * 100, sd, rets: new Map(ins.map((r, i) => [r.d, ret[i]])), hi: Math.max(...ins.map(r => full ? r.h : r.c)), lo: Math.min(...ins.map(r => full ? r.l : r.c)), avg: mean(ins.map(r => r.c)), best: Math.max(...ret) * 100, worst: Math.min(...ret) * 100, up: ret.filter(v => v > 0).length / ret.length * 100, val: full ? mean(ins.map(r => r.c * r.v / 1e7)) : null };
}
function cmpdBeta(a, b) { const k = [...a.keys()].filter(d => b.has(d)); if (k.length < 40) return null; const x = k.map(d => b.get(d)), y = k.map(d => a.get(d)), mx = mean(x), my = mean(y), v = x.reduce((s, q) => s + (q - mx) ** 2, 0); return v ? x.reduce((s, q, i) => s + (q - mx) * (y[i] - my), 0) / v : null; }
/* Dividends with an ex-date inside the dates, in today's shares */
const cmpdDiv = (o, c, from, to) => (c?.act || []).filter(a => a[0] > from && a[0] <= to && /dividend/i.test(a[1])).reduce((s, a) => s + [...a[1].matchAll(/R[se]\.?\s*([\d.]*\d)/gi)].reduce((t, m) => t + +m[1], 0) / (compareInfo.splits[o.s] || []).filter(x => x[0] > a[0]).reduce((k, x) => k * x[1], 1), 0);

/* ---------- results inside the dates ----------
   Each returns {v, ch, u: unit of the change, t: which periods were used} */
const cmpdDiff = u => u === '%' || u === 'x' || u === 'd';
function cmpdChange(u, a, b, years = 1) { if (a == null || b == null) return null; if (cmpdDiff(u)) return b - a; if (!(a > 0)) return null; return years > 1 ? b > 0 ? ((b / a) ** (1 / years) - 1) * 100 : null : (b / a - 1) * 100; }
function cmpdQuarters(T, r, ends) {
  const at = shift => ends.map(e => T.l.findIndex(l => finOrd(l) === e - shift)), f = i => r.v[i] ?? null, ref = at(0)[ends.length - 1];
  const sum = (ix, get) => { let s = 0; for (const i of ix) { if (i < 0 || !finSame(T.t, i, ref)) return null; const v = get(i); if (v == null) return null; s += v; } return s; }, raw = k => i => T.t.r[k]?.[i] ?? null;
  const val = ix => { if (r.k === 'opm') { const a = sum(ix, raw('op')), b = sum(ix, raw('rev')); return a != null && b > 0 ? a / b * 100 : null; } if (r.k === 'tr') { const a = sum(ix, raw('tax')), b = sum(ix, raw('pbt')); return a != null && b > 0 ? a / b * 100 : null; } if (cmpdDiff(r.u)) { const i = last(ix); return i < 0 || !finSame(T.t, i, ref) ? null : f(i); } return sum(ix, f); };
  const v = val(at(0)), old = val(at(4)); return { v, ch: cmpdChange(r.u, old, v), old };
}
/* Yearly figures. base = the year the change is measured from */
function cmpdYears(T, r, W, long, base) {
  const ix = T.l.map((l, i) => i).filter(i => /^FY/.test(T.l[i]) && cmpdEnd(T.l[i]) <= W.to && r.v[i] != null); if (!ix.length) return { v: null, ch: null }; const b = last(ix); if (cmpdEnd(T.l[b]) <= W.from && long) return { v: null, ch: null };
  const want = long ? base ?? Math.max(...ix.filter(i => cmpdEnd(T.l[i]) <= W.from).map(i => finOrd(T.l[i])), -1) : finOrd(T.l[b]) - 1, a = T.l.findIndex(l => finOrd(l) === want && /^FY/.test(l)), n = finOrd(T.l[b]) - want, ok = a >= 0 && n > 0 && finSame(T.t, a, b); return { v: r.v[b], ch: ok ? cmpdChange(r.u, r.v[a], r.v[b], n) : null, t: ok ? `${T.l[b]}, against ${T.l[a]}` : T.l[b], y: T.l[b], n };
}
/* Year-end and half-year figures: the latest on or before the end date, against the latest on or before the start date */
function cmpdPoint(l, v, W, u, same = () => true, years = false) {
  const pick = d => { let j = -1; l.forEach((x, i) => { const e = cmpdEnd(x); if (e && e <= d && v[i] != null && (j < 0 || e > cmpdEnd(l[j]))) j = i; }); return j; }, b = pick(W.to), a = pick(W.from); if (b < 0) return { v: null, ch: null };
  const ok = a >= 0 && a !== b && same(a, b); return { v: v[b], ch: ok ? cmpdChange(u, v[a], v[b]) : null, t: ok ? `${l[b]}, against ${l[a]}` : l[b], y: l[b], b: ok ? l[a] : null };
}

const CMPD_FAIR = { 'p.ret': ['r1y', 1], 'p.tot': ['r1y', 1], 'p.fall': ['r1y', 1], 'p.vol': ['r1y', -1], 'p.over': ['r1y', 1], 'v.pe': ['pe', -1], 'v.peavg': ['pe', -1], 'v.pb': ['pb', -1], 's.opm': ['opm', 1], 's.gnpa': ['gnpa', -1], 's.nnpa': ['gnpa', -1], 'r.roe': ['roe', 1], 'r.roce': ['roce', 1], 'r.roa': ['roa', 1], 'r.opm': ['opm', 1], 'r.npm': ['npm', 1], 'r.nm': ['npm', 1], 'r.de': ['de', -1], 'r.icr': ['icr', 1], 'r.cop': ['cc', 1], 'r.nim': ['roa', 1], 'r.sp': ['roa', 1], 'r.ci': ['roa', -1], 'r.cc': ['roa', -1], 'r.gnpa': ['gnpa', -1], 'r.nnpa': ['gnpa', -1], 'r.ccc': ['opm', -1], 'o.5': ['pl', -1] };
const CMPD_OWN = ['Promoters', 'Foreign investors', 'Indian institutions', 'Mutual funds', 'Number of shareholders', 'Pledged or tied up, share of promoter holding'];

/* Builds every row for the chosen dates: {k, g, n: name, u: unit, c: [{v, ch, t}], line: () => {labels, data}} */
function cmpdRows(x, W) {
  const { A, C, data, D, V: val, H, Q } = x, out = [], n = A.length, week = !MK.days.length || W.pf < compareIso(MK.days[0]), nk = week ? 'week' : 'day', nl = (week ? MK.weeks : MK.days).map(compareIso), NF = MK.nifty?.[nk] ? cmpdPrice(nl.map((d, i) => ({ d, c: MK.nifty[nk][i] })).filter(r => r.c != null), W.pf, W.to) : null;
  const bad = o => brkOver(o, W.pf), PR = A.map((o, i) => data[i] && !bad(o) ? cmpdPrice(data[i][nk], W.pf, W.to) : null);
  const add = (g, k, name, u, c, more = {}) => { if (c.some(z => z.v != null)) out.push({ k, g, n: name, u, c, ...more }); }, per = f => A.map((o, i) => PR[i] ? { v: f(PR[i], o, i) } : { v: null }), ann = week ? Math.sqrt(52) : Math.sqrt(250), one = week ? 'week' : 'day';
  const ok = PR.map(p => p && !p.late ? p : null), rt = f => A.map((o, i) => ok[i] ? { v: f(ok[i], o, i) } : { v: null }), divOk = W.from >= cmpdBack(compareToday(), 12), P1 = { price: 1 };
  add('Price', 'p.ret', 'Return', 'ch', rt(p => p.ret), P1);
  if (divOk) { add('Price', 'p.tot', 'Return with dividends', 'ch', rt((p, o, i) => p.ret + cmpdDiv(o, C[i], W.from, W.to) / p.start * 100), P1); add('Price', 'p.div', 'Dividends a share', 'rs', rt((p, o, i) => cmpdDiv(o, C[i], W.from, W.to)), P1); }
  if (W.days > 440) add('Price', 'p.cagr', 'Return a year, on average', 'ch', rt(p => compareYearly(p.ret, W.pf, W.to)), P1);
  if (NF && !NF.late) add('Price', 'p.over', 'Ahead of or behind the Nifty 50, points', 'pt', rt(p => p.ret - NF.ret), P1);
  add('Price', 'p.start', 'Price at the start', 'rs', rt(p => p.start), P1); add('Price', 'p.end', 'Price at the end', 'rs', per(p => p.end), P1); add('Price', 'p.hi', 'Highest price', 'rs', per(p => p.hi), P1); add('Price', 'p.lo', 'Lowest price', 'rs', per(p => p.lo), P1); add('Price', 'p.avg', 'Average closing price', 'rs', per(p => p.avg), P1);
  add('Price', 'p.fall', 'Biggest fall from a high', 'ch', per(p => p.fall), P1); add('Price', 'p.vol', 'Volatility a year', '%', per(p => p.sd == null ? null : p.sd * ann * 100), P1); if (NF) add('Price', 'p.beta', 'Beta, movement against the Nifty', 'x', per(p => cmpdBeta(p.rets, NF.rets)), P1);
  add('Price', 'p.best', `Best ${one}`, 'ch', per(p => p.best), P1); add('Price', 'p.worst', `Worst ${one}`, 'ch', per(p => p.worst), P1); add('Price', 'p.up', `Share of ${one}s that rose`, '%', per(p => p.up), P1); add('Price', 'p.val', 'Value traded a day', 'cr', per(p => p.val), P1);

  for (const [k, nm, long] of [['pe', 'P/E', 'P/E without one-offs'], ['pb', 'Price to book', 'Price to book']]) {
    const R = A.map((o, i) => data[i] && !bad(o) ? ovwVal(o, data[i], val[i]?.val, k)?.rows : null), IN = R.map(r => r?.filter(z => z.v != null && z.d > W.pf && z.d <= W.to)), was = R.map(r => r && last(r.filter(z => z.v != null && z.d <= W.pf))), f = g => IN.map(r => ({ v: r?.length ? g(r.map(z => z.v)) : null }));
    const line = { line: () => { const L = [...new Set(IN.flatMap(r => r?.map(z => z.d) || []))].sort(); return { labels: L, xf: mon, data: IN.map(r => { const m = new Map((r || []).map(z => [z.d, z.v])); return L.map(d => m.get(d) ?? null); }), name: long }; } };
    add('Valuation', 'v.' + k, `${long}, at the end`, 'x', IN.map((r, i) => ({ v: r?.length ? last(r).v : null, ch: r?.length && was[i] ? last(r).v - was[i].v : null, t: 'Change since the start date' })), line);
    add('Valuation', `v.${k}avg`, `${nm}, average`, 'x', f(mean), line); add('Valuation', `v.${k}lo`, `${nm}, lowest`, 'x', f(v => Math.min(...v)), line); add('Valuation', `v.${k}hi`, `${nm}, highest`, 'x', f(v => Math.max(...v)), line);
  }

  /* statements */
  const ql = [...new Set(D.flatMap(d => d ? d.q.l.map(finOrd) : []))].filter(e => e != null).sort((a, b) => a - b), qe = e => cmpdEnd(finLab(e, 1)); let ends = ql.filter(e => qe(e) > W.from && qe(e) <= W.to), near = false; if (!ends.length) { const e = last(ql.filter(e => qe(e) <= W.to)); if (e != null) { ends = [e]; near = true; } }
  const used = { near, long: W.long, week, nf: NF, q: ends.map(e => finLab(e, 1)), fy: null, pr: PR };
  const flat = T => { let h = ''; return T.rows.flatMap(r => r.head ? (h = r.head, []) : [{ ...r, h }, ...(r.sub || []).map(s => ({ ...s, h, of: r.n }))]); };
  const group = (g, p, tab, calc) => {
    const T = D.map(d => d ? finTable(d, tab) : null), F = T.map(t => t ? flat(t) : []), keys = []; F.forEach(f => f.forEach((r, i) => { if (!keys.includes(r.k)) { const j = i ? keys.indexOf(f[i - 1].k) : -1; keys.splice(i ? j + 1 : keys.length, 0, r.k); } }));
    for (const k of keys) {
      const rs = F.map(f => f.find(r => r.k === k)), r0 = rs.find(Boolean), names = [...new Set(rs.filter(Boolean).map(r => r.n))], sub = rs.find(Boolean).of, c = calc(T, rs);
      add(g, `${p}.${k}`, names.join(' / ') + (sub && /^(Before tax|Long-term|Short-term|Other costs|Reserves)$/.test(names[0]) ? `, ${sub.toLowerCase()}` : ''), r0.u, c, { dp: r0.dp, sub: !!sub, tab, line: () => {
        const qy = tab === 'q', cut = l => { const e = cmpdEnd(l); return e && e <= W.to; }, L = [...new Set(T.flatMap((t, i) => rs[i] ? t.l.filter((l, j) => cut(l) && rs[i].v[j] != null) : []))].sort((a, b) => cmpdEnd(a) < cmpdEnd(b) ? -1 : 1), ins = L.filter(l => cmpdEnd(l) > W.from).length, keep = L.slice(-Math.max(ins + (W.long ? 1 : 0), qy ? 8 : 4));
        return { labels: keep, xf: l => l.replace(' 20', ' '), data: T.map((t, i) => keep.map(l => rs[i] ? rs[i].v[t.l.indexOf(l)] ?? null : null)), more: keep.length > ins, name: names.join(' / ') }; } });
    }
  };
  /* For "All", growth starts in the first year that every company with figures has */
  const base = (T, rs) => { if (cmpdUi.per !== 'All') return undefined; const f = T.map((t, i) => rs[i] ? t.l.filter((l, j) => /^FY/.test(l) && rs[i].v[j] != null).map(finOrd) : []).filter(a => a.length); return f.length ? Math.max(...f.map(a => Math.min(...a))) : undefined; };
  const yearly = long => (T, rs) => { const b = base(T, rs); return rs.map((r, i) => r ? cmpdYears(T[i], r, W, long, b) : { v: null }); };
  if (W.long) group('Profit and loss', 's', 'y', yearly(true)); else if (ends.length) group('Profit and loss', 's', 'q', (T, rs) => rs.map((r, i) => r ? cmpdQuarters(T[i], r, ends) : { v: null }));
  group('Balance sheet', 'b', 'b', (T, rs) => rs.map((r, i) => r ? cmpdPoint(T[i].l, r.v, W, r.u, (a, b) => T[i].t.b[a] === T[i].t.b[b]) : { v: null }));
  group('Cash flow', 'c', 'c', yearly(W.long)); group('Ratios', 'r', 'r', yearly(W.long));

  /* shareholding */
  const OW = A.map((o, i) => { const m = {}; Object.entries(C[i]?.own || {}).forEach(([q, v]) => m[q] = v); (H[i]?.v || []).forEach((v, j) => { const q = Q?.[j]; if (!v || !q || m[q]) return; m[q] = v[2] == null ? [v[0], , , , , ,] : [v[0], v[1], v[2] + (v[3] || 0) + (v[4] || 0), v[2], v[7], v[8]]; }); const l = Object.keys(m).sort((a, b) => cmpdEnd(a) < cmpdEnd(b) ? -1 : 1); return { l, m }; });
  CMPD_OWN.forEach((nm, j) => add('Ownership', 'o.' + j, nm, j === 4 ? 'no' : '%', OW.map(({ l, m }) => cmpdPoint(l, l.map(q => j === 5 && !m[q][0] ? null : m[q][j] ?? null), W, j === 4 ? 'no' : '%')), { dp: 2, line: () => { const L = [...new Set(OW.flatMap(z => z.l))].filter(l => cmpdEnd(l) <= W.to).sort((a, b) => cmpdEnd(a) < cmpdEnd(b) ? -1 : 1), ins = L.filter(l => cmpdEnd(l) > W.from).length, keep = L.slice(-Math.max(ins + 1, 5)); return { labels: keep, xf: l => l.replace(' 20', ' '), data: OW.map(z => keep.map(l => z.m[l]?.[j] ?? null)), more: true, name: nm }; } }));
  const s = out.find(r => r.k === 's.rev'), yr = out.filter(r => /^[cr]\./.test(r.k)).flatMap(r => r.c.map(z => z.y)).filter(Boolean).sort(); used.fy = last(yr) || null; used.by = [...new Set(out.filter(r => r.g === 'Balance sheet').flatMap(r => r.c.map(z => z.y)).filter(Boolean))]; used.oy = [...new Set(out.filter(r => r.g === 'Ownership').flatMap(r => r.c.map(z => z.y)).filter(Boolean))]; used.bb = [...new Set(out.filter(r => r.g === 'Balance sheet').flatMap(r => r.c.map(z => z.b)).filter(Boolean))]; used.sy = W.long && s ? [...new Set(s.c.map(z => z.y).filter(Boolean))] : null; used.bad = A.filter(bad);
  return { rows: out, used };
}

/* ---------- the section ---------- */
const cmpdFmt = (v, u, dp) => u === 'no' ? (v == null ? '–' : inr(v)) : u === 'rs' ? (v == null ? '–' : inr(v, 2)) : u === 'pt' ? (v == null ? '–' : (v > 0 ? '+' : v < 0 ? '−' : '') + inr(Math.abs(v), 1)) : finFmt(v, u, dp), cmpdUnit = u => ({ ...finUnit, ch: '%', pt: 'points', no: 'number' })[u] || '';
function cmpdCh(z, u) { if (z.ch == null || !isFinite(z.ch)) return ''; const d = cmpdDiff(u), z0 = Math.abs(z.ch) < .05, t = d ? (z0 ? '0.0' : (z.ch > 0 ? '+' : '−') + inr(Math.abs(z.ch), Math.abs(z.ch) < 100 ? 1 : 0)) : z.ch > 999 ? 'over 10x' : pct(z.ch); return `<small class="cmpd-ch" ${z.t ? `title="${esc(z.t)}"` : ''}>${t}</small>`; }
function cmpdBest(A, r) { const f = CMPD_FAIR[r.k]; if (!f || !compareFair(A, f[0])) return []; const v = r.c.map((z, i) => [z.v, i]).filter(z => z[0] != null && !(r.k.startsWith('v.') && z[0] <= 0)); if (v.length < 2) return []; const t = z => cmpdFmt(z, r.u, r.dp), b = v.reduce((a, z) => (z[0] - a[0]) * f[1] > 0 ? z : a); return v.every(z => t(z[0]) === t(b[0])) ? [] : v.filter(z => t(z[0]) === t(b[0])).map(z => z[1]); }
const CMPD_ALSO = { 's.rev': 'revenue turnover income topline', 's.op': 'ebitda', 's.opm': 'ebitda margin', 's.own': 'pat earnings', 's.adj': 'pat earnings net profit', 's.pbt': 'pbt', 's.dep': 'da', 's.int': 'finance cost', 's.nii': 'nii', 'b.debt': 'debt loans', 'b.dl': 'debt', 'b.ds': 'debt', 'b.eq': 'net worth equity', 'b.stk': 'stock', 'b.rec': 'receivables debtors', 'b.pay': 'payables creditors', 'b.cwip': 'cwip', 'b.depo': 'casa', 'c.cfo': 'operating cash flow ocf cfo', 'c.capex': 'capex', 'c.fcf': 'fcf', 'r.roe': 'roe', 'r.roce': 'roce', 'r.roa': 'roa', 'r.de': 'debt leverage', 'r.dd': 'receivable debtor days', 'r.id': 'inventory days', 'r.pd': 'payable creditor days', 'r.nim': 'nim', 'r.gnpa': 'npa', 'r.nnpa': 'npa', 's.gnpa': 'npa', 's.nnpa': 'npa', 'o.1': 'fii fpi', 'o.2': 'dii', 'o.3': 'mf', 'o.5': 'pledge', 'p.val': 'volume turnover liquidity', 'p.vol': 'risk', 'p.fall': 'drawdown' };
const CMPD_G = ['Key points', 'Price', 'Valuation', 'Profit and loss', 'Balance sheet', 'Cash flow', 'Ratios', 'Ownership'];
function cmpdShown(rows) { const q = cmpdUi.q.trim().toLowerCase(), mine = store.get('cmpdMine', []); return q ? rows.filter(r => (r.n + ' ' + r.g + ' ' + (CMPD_ALSO[r.k] || '')).toLowerCase().includes(q)) : cmpdUi.g === 'My list' ? mine.map(k => rows.find(r => r.k === k)).filter(Boolean) : cmpdUi.g === 'All' ? rows : cmpdUi.g === 'Key points' ? CMPD_KEY.map(k => rows.find(r => r.k === k)).filter(Boolean) : rows.filter(r => r.g === cmpdUi.g); }
function cmpdSpan(g, W, u) {
  const list = a => compareList(a); if (g === 'Price') return `${cmpdDay(W.pf)} to ${cmpdDay(W.to)}${W.pf > W.from ? ', as far back as prices go' : ''}`; if (g === 'Valuation') return 'Weekly, using profit and book value already filed at the time. Small figure: change since the start';
  if (g === 'Profit and loss') return W.long ? `${list(u.sy || [])} full year. Small figure: growth a year` : `${u.q.length > 1 ? `${u.q.length} quarters added up, ${u.q[0]} to ${last(u.q)}` : `${u.q[0] || 'No'} quarter`}${u.near ? ', the latest before these dates' : ''}. Small figure: change on a year earlier`;
  if (g === 'Balance sheet') return `${list(u.by)}. ${u.bb.length ? `Small figure: change from ${list(u.bb)}, the last one filed before your start date` : 'No earlier one before your start date'}`; if (g === 'Ownership') return `${list(u.oy)}. Small figure: change since the start`;
  return `${u.fy || 'Latest'} full year, because these are filed once a year. Small figure: ${W.long ? g === 'Ratios' ? 'change since the start' : 'growth a year' : 'change on the year before'}`;
}
function cmpdTable() {
  const { A, R, W } = cmpdNow, rows = cmpdShown(R.rows), mine = store.get('cmpdMine', []); if (!rows.length) return `<p style="padding:16px 0">${cmpdUi.q ? 'No data point has that name. Try a shorter word.' : cmpdUi.g === 'My list' ? 'Your list is empty. Press ☆ beside any data point to add it here.' : 'Nothing is on file for these companies and dates.'}</p>`; const groups = [...new Set(rows.map(r => r.g))];
  return `<div class="scroll"><table class="tight cmpd-t"><thead><tr><th class="name">Data point</th>${A.map((o, i) => `<th><i class="compare-dot" style="background:${COL[i]}"></i><a class="co" href="${href(o.s)}">${esc(o.s)}</a></th>`).join('')}</tr></thead>${groups.map(g => `<tbody><tr class="cmpd-g"><th colspan="${A.length + 1}" scope="rowgroup"><span>${g}<small>${esc(cmpdSpan(g, W, R.used))}</small></span></th></tr>${rows.filter(r => r.g === g).map(r => { const b = cmpdBest(A, r); return `<tr class="${r.k === cmpdUi.k ? 'on' : ''}"><td class="name"><button class="cmpd-pin" data-cmpd-pin="${r.k}" aria-pressed="${mine.includes(r.k)}" aria-label="${mine.includes(r.k) ? 'Remove from' : 'Add to'} my list: ${esc(r.n)}">${mine.includes(r.k) ? '★' : '☆'}</button><button class="cmpd-n${r.sub ? ' sub' : ''}" data-cmpd-row="${r.k}" aria-pressed="${r.k === cmpdUi.k}" title="Draw ${esc(r.n)}">${esc(r.n)}${r.u === 'cr' || r.price && r.u === 'rs' ? '' : ''}</button></td>${r.c.map((z, i) => `<td>${b.includes(i) ? `<b class="compare-best">${cmpdFmt(z.v, r.u, r.dp)}<span class="compare-sr"> better</span></b>` : `<span class="${r.u === 'ch' || r.u === 'pt' ? cls(z.v) : z.v < 0 ? 'dn' : ''}">${cmpdFmt(z.v, r.u, r.dp)}</span>`}${r.g === 'Price' || /avg|lo$|hi$/.test(r.k) && r.g === 'Valuation' ? '' : cmpdCh(z, r.u) || '<small class="cmpd-ch"></small>'}</td>`).join('')}</tr>`; }).join('')}</tbody>`).join('')}</table></div>`;
}
/* Data for the chart at the top: price from 100, or the chosen data point */
function cmpdLine() {
  const { A, R, W, x } = cmpdNow, r = R.rows.find(z => z.k === cmpdUi.k) || R.rows[0]; if (!r) return null;
  if (r.price) { const wk = R.used.week, all = (wk ? MK.weeks : MK.days).map(compareIso), st = last(all.filter(d => d <= W.pf)) || all[0], dates = all.filter(d => d >= st && d <= W.to), nf = MK.nifty?.[wk ? 'week' : 'day'], rows = compareMaps(A, x.data, wk).filter(z => !R.used.bad.includes(z.o)); if (dates.length < 2) return null; const s = compareSeries([...rows, ...(nf ? [{ name: 'Nifty 50', color: 'var(--mute)', dash: '5 4', nf: 1, at: new Map(all.map((d, i) => [d, nf[i]])) }] : [])], dates), use = s.use.filter(z => compareUi.nifty || !z.nf); return { r, price: s, labels: s.dates, xf: W.days < 100 ? day : mon, title: 'Share price, starting at 100', series: use.map(z => ({ name: z.name, color: z.color, dash: z.dash, width: z.nf ? 1.5 : 2, data: z.idx })), guides: [100], fmt: (v, t) => t ? v.toFixed(1) : Math.round(v) + '' }; }
  const l = r.line(), can = r.u === 'cr' || r.u === 'no', j = cmpdUi.idx && can ? l.labels.findIndex((_, i) => l.data.every(d => d.every(v => v == null) || d[i] > 0)) : -1, ix = j >= 0, big = Math.max(...l.data.flat().filter(v => v != null).map(Math.abs));
  return { r, l, can, ix, labels: l.labels, xf: l.xf, title: l.name, unit: ix ? `starting at 100 in ${l.labels[j]}` : cmpdUnit(r.u), more: l.more, zero: !ix && can, guides: ix ? [100] : null, series: A.map((o, i) => ({ name: short(o.n), color: COL[i], data: ix ? l.data[i].map((v, n) => n < j || v == null || !(l.data[i][j] > 0) ? null : v / l.data[i][j] * 100) : l.data[i] })), fmt: (v, t) => ix ? inr(v, t ? 1 : 0) : can && big >= 1e5 && !t ? inr(v / 1e5, 1) + ' lakh' : cmpdFmt(v, r.u, t ? r.dp : big < 10 ? 1 : 0) };
}
function cmpdHead() {
  const { A, R, W, x } = cmpdNow, L = cmpdNow.L = cmpdLine(), u = cmpdUi; if (!L) return '<p>No price history is on file for these companies and dates.</p>'; const p = L.price, n = [];
  if (p?.late.length) n.push(`The lines start when ${esc(compareList(p.late.map(z => z.name)))} began, so all cover the same days. The table still covers your full dates.`); if (p?.left.length) n.push(`${esc(compareList(p.left.map(z => z.name)))} left out, because the price history is too short.`); if (L.more) n.push('The chart also shows some earlier periods, so you can see the direction.'); if (R.used.bad.length) n.push(`${esc(compareList(R.used.bad.map(o => short(o.n))))} ${R.used.bad.length > 1 ? 'have' : 'has'} no price or valuation figures for these dates, because older prices miss a demerger, split or bonus issue.`);
  return `<div class="tbar"><h3>${esc(L.title)}${L.unit ? `<small class="mute">, ${L.unit}</small>` : ''}</h3><div class="seg">${p ? `<button data-cmpd-nifty="1" aria-pressed="${compareUi.nifty}">Nifty 50</button>` : L.can ? `<button data-cmpd-idx="1" aria-pressed="${L.ix}">Start at 100</button>` : ''}</div></div><div class="key">${L.series.map(s => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join('')}</div>
    ${L.series.some(s => s.data.some(v => v != null)) && L.labels.length > 1 ? `<div id="cmpd-c" role="img" aria-label="${esc(L.title)} chart"></div>` : '<p>Only one period is on file, so there is no line to draw. The figure is in the table.</p>'}${n.length ? `<p class="note">${n.join(' ')}</p>` : ''}
    ${p ? '' : `<details class="cmpd-d"><summary>Every period on the chart</summary><div class="scroll"><table class="tight"><thead><tr><th class="name">Company</th>${L.labels.slice(-24).map(l => `<th>${/^\d{4}-/.test(l) ? cmpdDay(l) : l}</th>`).join('')}</tr></thead><tbody>${A.map((o, i) => `<tr><td class="name">${esc(short(o.n))}</td>${L.l.data[i].slice(-24).map(v => `<td class="${v < 0 ? 'dn' : ''}">${cmpdFmt(v, L.r.u, L.r.dp)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>`}`;
}
const cmpdDraw = () => { const e = $('#cmpd-c'), L = cmpdNow?.L; if (e && L) lineChart(e, { labels: L.labels, h: 270, xfmt: L.xf, guides: L.guides, zero: L.zero, fmt: L.fmt, series: L.series }); };
function cmpdBar() {
  const u = cmpdUi, W = cmpdNow.W; return `<div class="cmpd-bar"><div class="seg" role="group" aria-label="Period">${Object.keys(CMPD_PER).map(p => `<button data-cmpd-per="${p}" aria-pressed="${u.per === p}" title="${{ '1M': 'Last month', '3M': 'Last 3 months', '6M': 'Last 6 months', '12M': 'Last 12 months', '3Y': 'Last 3 years', '5Y': 'Last 5 years', All: 'Everything on file' }[p]}">${p}</button>`).join('')}</div><div class="cmpd-dates"><label for="cmpd-from">From</label><input type="date" id="cmpd-from" min="${CMPD_MIN}" max="${compareToday()}" value="${W.from}"><label for="cmpd-to">to</label><input type="date" id="cmpd-to" min="${CMPD_MIN}" max="${compareToday()}" value="${W.to}"></div><p class="cmpd-err" role="alert">${esc(u.err)}</p></div>`;
}
function cmpdTools() {
  const u = cmpdUi, { R } = cmpdNow, mine = store.get('cmpdMine', []), n = g => g === 'All' ? R.rows.length : g === 'My list' ? mine.length : 0; return `<div class="cmpd-tools"><div class="seg" role="group" aria-label="Kind of data">${[...CMPD_G, 'All', 'My list'].map(g => `<button data-cmpd-g="${g}" aria-pressed="${!u.q && u.g === g}">${g}${n(g) ? ` (${n(g)})` : ''}</button>`).join('')}</div><input type="search" id="cmpd-q" placeholder="Find a data point" aria-label="Find a data point" value="${esc(u.q)}"></div>`;
}
const cmpdFoot = () => { const { A } = cmpdNow, fam = new Set(A.map(compareFamily)).size > 1; return `<p class="note" style="margin-top:8px">Rs crore unless marked. Tap a name to draw it, or ☆ to keep it in your list. A shaded figure is the better one, only where that is a fair comparison. A dash means a period is missing from the filings, so no part total is shown.${fam ? ' These companies are not alike, so names joined by “/” are the nearest match, not the same thing.' : ''} Small figures are percent for amounts, and points for ratios and shares. ${stamp()}.</p>`; };
function cmpdSection(x) { const W = cmpdWindow(); cmpdNow = { ...x, x, W, R: cmpdRows(x, W) }; if (!cmpdNow.R.rows.some(r => r.k === cmpdUi.k)) cmpdUi.k = 'p.ret'; compareAfter(cmpdDraw); return `<section id="cmpd"><h2 style="margin-bottom:10px">Compare over time</h2><div id="cmpd-b">${cmpdBar()}</div><div id="cmpd-h">${cmpdHead()}</div><div id="cmpd-w">${cmpdTools()}</div><div id="cmpd-x">${cmpdTable()}</div>${cmpdFoot()}</section>`; }
function cmpdRedo(sel, all = true) { if (!$('#cmpd') || !cmpdNow) return; if (all) { cmpdNow.W = cmpdWindow(); cmpdNow.R = cmpdRows(cmpdNow.x, cmpdNow.W); if (!cmpdNow.R.rows.some(r => r.k === cmpdUi.k)) cmpdUi.k = 'p.ret'; } $('#cmpd-b').innerHTML = cmpdBar(); $('#cmpd-h').innerHTML = cmpdHead(); $('#cmpd-w').innerHTML = cmpdTools(); $('#cmpd-x').innerHTML = cmpdTable(); cmpdDraw(); edges(); cmpdSave(); if (sel) $(sel)?.focus({ preventScroll: true }); }
/* Everything a company needs. A file that fails leaves its rows out */
async function cmpdLoad(A, C) {
  const h = o => `h${api._hash(o.s)}.json`, [D, V, H, m] = await Promise.all([Promise.all(A.map((o, i) => finGet(o.s).catch(() => C[i] ? finOld(C[i]) : null))), Promise.all(A.map(o => ovwLoad(o.s).catch(() => null))), Promise.all(A.map(o => ownLoad(h(o)).then(z => z[o.s]).catch(() => null))), ownLoad('meta.json').catch(() => null)]); return { D, V, H, Q: m?.quarters };
}
const cmpdSheet = () => { const { A, R, W } = cmpdNow; return [['From', W.from, 'To', W.to], [], ['Group', 'Data point', 'Unit', ...A.map(o => o.s), ...A.map(o => o.s + ' change'), 'Period'], ...R.rows.map(r => [r.g, r.n, cmpdUnit(r.u), ...r.c.map(z => z.v), ...r.c.map(z => z.ch ?? null), r.c.find(z => z.t)?.t || ''])]; };

document.addEventListener('click', e => {
  const b = e.target.closest?.('#cmpd button'); if (!b) return; const d = b.dataset, u = cmpdUi;
  if (d.cmpdPer) { u.per = d.cmpdPer; u.err = ''; cmpdRedo(`[data-cmpd-per="${u.per}"]`); } else if (d.cmpdG) { u.g = d.cmpdG; u.q = ''; cmpdRedo(`[data-cmpd-g="${u.g}"]`, false); }
  else if (d.cmpdRow) { u.k = d.cmpdRow; cmpdRedo(`[data-cmpd-row="${u.k}"]`, false); if ($('#cmpd-h').getBoundingClientRect().bottom < 120) { $('#cmpd-h').scrollIntoView({ block: 'start' }); scrollBy(0, -90); } }
  else if (d.cmpdPin) { const m = store.get('cmpdMine', []); store.set('cmpdMine', m.includes(d.cmpdPin) ? m.filter(k => k !== d.cmpdPin) : [...m, d.cmpdPin]); cmpdRedo(`[data-cmpd-pin="${d.cmpdPin}"]`, false); }
  else if (d.cmpdNifty) { compareUi.nifty = !compareUi.nifty; cmpdRedo('[data-cmpd-nifty]', false); } else if (d.cmpdIdx) { u.idx = !u.idx; cmpdRedo('[data-cmpd-idx]', false); }
});
document.addEventListener('change', e => {
  const i = e.target.id; if (i !== 'cmpd-from' && i !== 'cmpd-to') return; const f = $('#cmpd-from').value, t = $('#cmpd-to').value, u = cmpdUi, now = compareToday();
  if (!f || !t) { u.err = 'Enter both dates.'; } else if (f < CMPD_MIN || t > now) u.err = `Choose dates between ${cmpdDay(CMPD_MIN)} and ${cmpdDay(now)}.`; else if (Date.parse(t) - Date.parse(f) < 6 * 864e5) u.err = 'The end must be at least a week after the start.'; else { Object.assign(u, { err: '', per: 'custom', from: f, to: t }); cmpdRedo('#' + i); return; } $('.cmpd-err').textContent = u.err;
});
document.addEventListener('input', e => { if (e.target.id === 'cmpd-q') { cmpdUi.q = e.target.value; $('#cmpd-x').innerHTML = cmpdTable(); document.querySelectorAll('[data-cmpd-g]').forEach(b => b.setAttribute('aria-pressed', !cmpdUi.q && b.dataset.cmpdG === cmpdUi.g)); edges(); } });
