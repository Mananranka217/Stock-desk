/* FINANCIALS and BUSINESS tabs.
   Reads xdata/financials/fNN.json: up to 16 quarters, every year on file, balance sheets, cash flow and segments, built from filings on NSE.
   If that file is missing, the shorter history in the company record is shown instead. */
const finState = { tab: 'q', view: 'cr', open: new Set(), pick: ['rev'], seg: 'y', segView: 'rev' }, finCache = {}, finLoad = {};
const finOrd = l => { const m = /^(\w{3}) (\d{4})$/.exec(l); if (m) return +m[2] * 4 + { Mar: 0, Jun: 1, Sep: 2, Dec: 3 }[m[1]]; const y = /^FY(\d\d)$/.exec(l); return y ? +y[1] : null; };
const finLab = (n, q) => q ? ['Mar', 'Jun', 'Sep', 'Dec'][n % 4] + ' ' + Math.floor(n / 4) : 'FY' + String(n).padStart(2, '0');
const finSum = (...a) => a.some(v => v != null) ? a.reduce((s, v) => s + (v || 0), 0) : null, finOk = (...a) => a.every(v => v != null && isFinite(v));
const finWord = { C: 'consolidated', S: 'standalone' };

/* ---------- data ---------- */
function finOpen(t) { const o = { l: t?.l || [], b: t?.b || '', f: t?.f || [], r: {} }; for (const k in t?.r || {}) o.r[k] = Array.isArray(t.r[k]) ? t.r[k] : t.r[k].split(',').map(v => v === '' ? null : +v); return o; }
function finPrep(d) {
  const x = { k: d.k, b: d.b, q: finOpen(d.q), y: finOpen(d.y), bs: finOpen(d.bs), cf: finOpen(d.cf), ye: d.ye, x: d.x || {}, sq: d.sq, sy: d.sy, thin: d.thin };
  for (const t of [x.q, x.y]) { const r = t.r; r.own ||= r.np || []; r.np ||= r.own; r.adj ||= r.own; }
  const B = x.bs.r; if (!B.debt) B.debt = x.bs.l.map((_, i) => finSum(B.dl?.[i], B.ds?.[i])); if (!B.fa) B.fa = x.bs.l.map((_, i) => finSum(B.ppe?.[i], B.itg?.[i]));
  return x;
}
/* Same shape, from the shorter record in data/ */
function finOld(c) {
  const t = (o, map = {}) => { const l = Object.keys(o || {}).filter(k => finOrd(k) != null || k === 'Sep 26'), r = {}; l.forEach((k, i) => { for (const f in o[k]) (r[map[f] || f] ||= l.map(() => null))[i] = o[k][f]; }); return { l, b: (c.basis === 'Standalone' ? 'S' : 'C').repeat(l.length), r }; };
  return finPrep({ thin: 1, k: { BANKING: 'bk', LI: 'li', GI: 'gi', NBFC_INDAS: 'nb' }[c.type] || 'co', b: c.basis === 'Standalone' ? 'S' : 'C', q: t(c.q), y: t(c.a), bs: t(c.b, c.type === 'BANKING' ? { dep: 'depo' } : {}), cf: t(c.c) });
}
async function finGet(s) { return finCache[s] ||= finPrep(await (async () => { const f = `xdata/financials/f${api._hash(s)}.json`, all = await (finLoad[f] ||= api._json(f).catch(e => { delete finLoad[f]; throw e; })); if (!all[s]) throw 0; return all[s]; })()); }
/* Returns the data, or asks for it and redraws the tab when it arrives */
function finNeed(o, c) {
  if (finCache[o.s]) return finCache[o.s];
  finGet(o.s).catch(() => { finCache[o.s] = finOld(c); }).then(() => { if (cur?.o === o && (cur.tab === 'financials' || cur.tab === 'business')) tabBody(); }); return null;
}
/* Value for a label. Prev = one year earlier, only if it was filed on the same basis and under the same rules */
const finAt = (t, k, l) => { const i = t.l.indexOf(l); return i < 0 ? null : t.r[k]?.[i] ?? null; };
const finSame = (t, i, j) => i >= 0 && j >= 0 && t.b[i] === t.b[j] && /k/.test(t.f[i] || '') === /k/.test(t.f[j] || '') && !/m1/.test((t.f[i] || '') + (t.f[j] || ''));
const finBack = (t, i, n) => { const j = t.l.indexOf(finLab(finOrd(t.l[i]) - n, / /.test(t.l[i]))); return finSame(t, i, j) ? j : -1; };
const finGrow = (a, b) => a > 0 && b != null ? (b / a - 1) * 100 : null;
/* Sum of four quarters ending at quarter i, only if all four are on file and comparable */
function finFour(t, k, i) { let s = 0; for (let n = 0; n < 4; n++) { const j = n ? finBack(t, i, n) : i; if (j < 0 || t.r[k]?.[j] == null) return null; s += t.r[k][j]; } return s; }

/* ---------- ratios ---------- */
const finLender = d => d.k === 'bk' || (d.k === 'nb' && (() => { const i = d.bs.l.length - 1; return d.bs.r.adv?.[i] > .4 * d.bs.r.tot?.[i]; })());
const FINDEF = {
  roe: ["Return on equity", "Owners' profit without one-offs, divided by average shareholders' funds"], nm: ['Net margin, without one-offs', "Owners' profit without one-offs, divided by sales"], at: ['Sales per rupee of assets', 'Sales divided by average total assets'], lev: ['Assets per rupee of equity', "Average total assets divided by average shareholders' funds. Higher means more borrowed money"],
  roce: ['Return on capital employed', "Profit before tax, interest and one-time items, divided by average shareholders' funds, minority interest and borrowings. Lease debt is left out here, so this can differ from the overview page"], roa: ['Return on assets', "Owners' profit without one-offs, divided by average total assets"],
  opm: ['Operating margin', 'Profit before interest, depreciation, tax, other income and one-time items, divided by sales'], npm: ['Net margin, as reported', "Owners' reported profit divided by sales"], tr: ['Tax rate', 'Tax divided by profit before tax'],
  de: ['Borrowings to equity', "Year-end borrowings divided by shareholders' funds. Leases are left out"], icr: ['Interest cover', 'Profit before tax, interest and one-time items, divided by interest'],
  dd: ['Days customers take to pay', 'Average customer dues divided by sales, times 365'], id: ['Days stock is held', 'Average inventory divided by materials and goods used, times 365'], pd: ['Days taken to pay suppliers', 'Average trade payables divided by materials and goods used, times 365'], ccc: ['Cash cycle', 'Customer days plus stock days less supplier days. It is the time money is tied up in the business'],
  ato: ['Asset turnover', 'Sales divided by average total assets'], wcd: ['Working capital days', 'Average current assets without cash, less current liabilities without short-term borrowings, divided by sales, times 365'],
  cop: ['Cash against operating profit', 'Cash from operations, after tax, divided by operating profit'], cnp: ['Cash against net profit', "Cash from operations divided by owners' reported profit. Not shown in a loss year"], fcf: ['Free cash flow, after leases', 'Cash from operations less capital spending and lease payments'], pay: ['Dividend payout', "Dividends paid in the year, from the cash flow statement, divided by owners' reported profit"],
  nim: ['Net interest margin', 'Interest earned less interest paid, divided by average loans, investments and cash. Lenders quote their own version, which can differ slightly'], ci: ['Cost to income', 'Operating costs divided by net interest income plus other income'], cc: ['Credit cost', 'Provisions, or loan losses, divided by average loans'], gnpa: ['Gross bad loans', 'Gross NPA as a share of loans, as filed for the standalone bank'], nnpa: ['Net bad loans', 'Bad loans left after provisions, as filed for the standalone bank'], cet: ['Core capital ratio', 'CET1 ratio, as filed'], cd: ['Loans to deposits', 'Loans divided by deposits at year end'], lg: ['Growth in loans', 'Change in loans over the year'], dg: ['Growth in deposits', 'Change in deposits over the year'], sp: ['Net interest margin', 'Interest earned less interest paid, divided by average loans'],
  solv: ['Solvency ratio', 'Capital held divided by capital required, as filed. The regulator asks for at least 1.5 times'], p13: ['Policies kept after 13 months', 'Persistency ratio for the 13th month, as filed'], p61: ['Policies kept after 61 months', 'Persistency ratio for the 61st month, as filed'], eom: ['Expenses of management', 'Share of premium spent on running the business, as filed'], icl: ['Claims ratio', 'Claims as a share of premium earned, as filed'], comb: ['Combined ratio', 'Claims and expenses as a share of premium, as filed. Above 100% means a loss on insurance itself'], pg: ['Growth in premium', 'Change in net premium over the year']
};
function finRatios(d) {
  const { y, bs, cf } = d, L = y.l, F = {}, set = (k, i, v) => { if (v != null && isFinite(v)) (F[k] ||= L.map(() => null))[i] = v; }, lend = finLender(d), ins = /li|gi|ix/.test(d.k);
  L.forEach((l, i) => {
    const Y = k => y.r[k]?.[i] ?? null, bi = bs.l.indexOf(l), same = bi >= 0 && bs.b[bi] === y.b[i], B = k => same ? bs.r[k]?.[bi] ?? null : null, pl = finLab(finOrd(l) - 1), pj = bs.l.indexOf(pl), P = k => same && pj >= 0 && bs.b[pj] === bs.b[bi] ? bs.r[k]?.[pj] ?? null : null, long = /m1/.test(y.f[i] || ''), av = k => { const a = long ? null : B(k), b = P(k); return a == null || b == null ? null : (a + b) / 2; };
    const ci = cf.l.indexOf(l), C = k => ci >= 0 && cf.b[ci] === y.b[i] ? cf.r[k]?.[ci] ?? null : null, rev = Y('rev'), adj = Y('adj'), eq = av('eq'), tot = av('tot'), good = B('eq') > 0 && P('eq') > 0;
    const ebit = finOk(Y('pbt')) ? Y('pbt') - (Y('exc') || 0) + (Y('int') || 0) : null, pos = rev > 0;
    if (good && adj != null) set('roe', i, adj / eq * 100);
    if (tot > 0 && adj != null) set('roa', i, adj / tot * 100);
    if (Y('pbt') > 0 && Y('tax') != null) set('tr', i, Y('tax') / Y('pbt') * 100);
    if (Y('own') > 0 && C('div') != null) set('pay', i, C('div') / Y('own') * 100);
    for (const k of ['gnpa', 'nnpa', 'cet', 'solv', 'p13', 'p61', 'eom', 'icl', 'comb']) set(k, i, d.x[k]?.[l]);
    if (ins) { const j = finBack(y, i, 1); if (j >= 0) set('pg', i, finGrow(y.r.rev?.[j], rev)); return; }
    if (pos) { if (adj != null) set('nm', i, adj / rev * 100); if (Y('own') != null) set('npm', i, Y('own') / rev * 100); if (tot > 0) set('at', i, rev / tot); }
    if (good && tot > 0) set('lev', i, tot / eq);
    if (lend) {
      const nii = d.k === 'bk' ? finOk(rev, Y('int')) ? rev - Y('int') : null : finOk(Y('ii'), Y('int')) ? Y('ii') - Y('int') : null, base = d.k === 'bk' ? finOk(av('adv'), av('inv'), av('cash')) ? av('adv') + av('inv') + av('cash') : null : av('adv');
      if (nii != null && base > 0) set(d.k === 'bk' ? 'nim' : 'sp', i, nii / base * 100);
      const inc = d.k === 'bk' ? finOk(nii, Y('oi')) ? nii + Y('oi') : null : finOk(rev, Y('int')) ? rev + (Y('oi') || 0) - Y('int') : null, cost = d.k === 'bk' ? Y('opx') : finSum(Y('emp'), Y('oth'), Y('fee'), Y('dep')); if (inc > 0 && cost != null) set('ci', i, cost / inc * 100);
      const pr = d.k === 'bk' ? Y('prov') : Y('imp'); if (pr != null && av('adv') > 0) set('cc', i, pr / av('adv') * 100);
      if (P('adv') > 0 && B('adv') != null) set('lg', i, (B('adv') / P('adv') - 1) * 100); if (P('depo') > 0 && B('depo') != null) set('dg', i, (B('depo') / P('depo') - 1) * 100); if (B('depo') > 0 && B('adv') != null) set('cd', i, B('adv') / B('depo') * 100);
      if (d.k === 'nb' && B('eq') > 0 && B('debt') != null) set('de', i, (B('debt') + (B('depo') || 0)) / B('eq')); return;
    }
    if (pos && Y('op') != null) set('opm', i, Y('op') / rev * 100);
    if (tot > 0 && pos) set('ato', i, rev / tot);
    const cap = finOk(eq, av('debt')) ? eq + (av('mi') || 0) + av('debt') : null; if (ebit != null && cap > 0) set('roce', i, ebit / cap * 100);
    if (B('eq') > 0 && B('debt') != null) set('de', i, B('debt') / B('eq'));
    if (Y('int') > 0 && ebit != null && Y('int') > rev * .0005) set('icr', i, ebit / Y('int'));
    if (d.k === 'co' && pos) {
      const mat = Y('mat') > rev * .1 ? Y('mat') : null, dd = av('rec') != null ? av('rec') / rev * 365 : null, id = mat && av('stk') != null ? av('stk') / mat * 365 : null, pd = mat && av('pay') != null ? av('pay') / mat * 365 : null;
      set('dd', i, dd); set('id', i, id); set('pd', i, pd); if (finOk(dd, id, pd)) set('ccc', i, dd + id - pd);
      const wc = f => finOk(f('ca'), f('cl')) ? f('ca') - (f('cash') || 0) - (f('cl') - (f('ds') || 0)) : null, a = wc(B), b = wc(P); if (finOk(a, b)) set('wcd', i, (a + b) / 2 / rev * 365);
      if (C('cfo') != null) { if (Y('op') > 0) set('cop', i, C('cfo') / Y('op') * 100); if (Y('own') > 0) set('cnp', i, C('cfo') / Y('own') * 100); set('fcf', i, C('cfo') - (C('capex') || 0) - (C('lease') || 0)); }
    }
  });
  return F;
}

/* ---------- table rows: {k, n: name, u: unit, v: values, sub, bold, head} ---------- */
function finTable(d, tab) {
  const q = tab === 'q', bank = d.k === 'bk', ins = /li|gi|ix/.test(d.k);
  if (tab === 'r') {
    const F = finRatios(d), P = ['%'], u = { icr: 'x', de: 'x', at: 'x', lev: 'x', ato: 'x', solv: 'x', dd: 'd', id: 'd', pd: 'd', ccc: 'd', wcd: 'd', fcf: 'cr' }, R = (k, sub, bold) => F[k] && { k, n: FINDEF[k][0], u: u[k] || P[0], v: F[k], sub: sub?.map(s => R(s)).filter(Boolean), bold, dp: /^(gnpa|nnpa|nim|sp|cc|roa)$/.test(k) ? 2 : 1 }, H = n => ({ head: n });
    const G = finLender(d) ? [H('Returns'), R('roe', ['roa', 'lev'], 1), R('roa'), H('Lending'), R('nim'), R('sp'), R('ci'), R('cc'), R('gnpa'), R('nnpa'), R('cet'), H('Growth and funding'), R('lg'), R('dg'), d.k === 'bk' && R('cd'), R('de'), R('pay')]
      : ins ? [H('Returns'), R('roe', null, 1), H('Insurance'), R('solv'), R('comb'), R('icl'), R('eom'), R('p13'), R('p61'), R('pg'), R('pay')]
      : [H('Returns'), R('roe', ['nm', 'at', 'lev'], 1), R('roce', null, 1), R('roa'), H('Margins'), R('opm'), R('npm'), R('tr'), H('Debt'), R('de'), R('icr'), H('Working capital'), R('dd'), R('id'), R('pd'), R('ccc'), R('wcd'), R('ato'), H('Cash'), R('cop'), R('cnp'), R('fcf'), R('pay')];
    const rows = G.filter(Boolean).filter((r, i, a) => !r.head || (a[i + 1] && !a[i + 1].head)); return { t: d.y, l: d.y.l, rows };
  }
  const t = { q: d.q, y: d.y, b: d.bs, c: d.cf }[tab], keep = tab === 'b' ? t.l.map((l, i) => i).filter(i => !/e/.test(t.f[i] || '')) : t.l.map((l, i) => i), g = k => keep.map(i => t.r[k]?.[i] ?? null), l = keep.map(i => t.l[i]), calc = f => keep.map(i => { const v = f(k => t.r[k]?.[i] ?? null); return v == null || !isFinite(v) ? null : v; });
  const R = (k, n, o = {}) => ({ k, n, u: 'cr', v: o.v || g(k), ...o, sub: o.sub?.filter(r => r.v.some(v => v)) });
  const T = { t: { ...t, l, b: keep.map(i => t.b[i]).join(''), f: keep.map(i => t.f[i] || '') }, l }; let rows;
  if (tab === 'q' || tab === 'y') {
    const tail = [R('adj', 'Profit without one-offs', { bold: 1 }), R('eps', 'Earnings per share, Rs', { u: 'rs' })], pct = (k, n, f, o = {}) => R(k, n, { u: '%', v: calc(f), ...o }), xr = k => R(k, FINDEF[k][0], { u: k === 'solv' ? 'x' : '%', dp: /npa/.test(k) ? 2 : 1, v: l.map(x => d.x[k]?.[x] ?? null) }), np = R('own', 'Net profit', { bold: 1, sub: t.r.np !== t.r.own ? [R('np', 'Before minority share'), R('mi', "Minority shareholders' share", { v: calc(f => finOk(f('np'), f('own')) ? f('np') - f('own') : null) }), R('jv', 'Share of associates and joint ventures'), R('disc', 'From businesses sold or split off')] : [R('jv', 'Share of associates and joint ventures'), R('disc', 'From businesses sold or split off')] });
    const pay = tab === 'y' ? [R('pay', 'Dividend payout', { u: '%', v: finRatios(d).pay || [] })] : [];
    if (bank) rows = [R('rev', 'Interest earned', { bold: 1 }), R('int', 'Interest paid'), R('nii', 'Net interest income', { bold: 1, v: calc(f => finOk(f('rev'), f('int')) ? f('rev') - f('int') : null) }), R('oi', 'Other income'), R('opx', 'Operating costs', { sub: [R('emp', 'Employees'), R('oth', 'Other costs')] }), R('op', 'Profit before provisions', { bold: 1 }), R('prov', 'Provisions'), R('exc', 'One-time items'), R('pbt', 'Profit before tax'), R('tax', 'Tax'), np, ...tail, ...pay, xr('gnpa'), xr('nnpa'), xr('cet')];
    else if (d.k === 'li') rows = [R('rev', 'Net premium', { bold: 1, sub: [R('fyp', 'First-year premium'), R('rnp', 'Renewal premium'), R('sgp', 'Single premium')] }), R('oi', 'Investment income, policyholders'), R('ben', 'Benefits paid'), R('com', 'Commission'), R('opx', 'Operating costs'), R('trf', 'Moved to shareholders'), R('pbt', 'Profit before tax'), R('tax', 'Tax'), np, ...tail, ...pay, xr('solv'), xr('p13'), xr('p61'), xr('eom')];
    else if (ins) rows = [R('gpw', 'Premium written, gross'), R('npw', 'Premium written, net'), R('rev', d.k === 'ix' ? 'Premium earned, or insurance revenue' : 'Premium earned', { bold: 1 }), R('clm', 'Claims'), R('com', 'Commission'), R('opx', 'Operating costs'), R('uw', 'Profit from insurance itself'), R('oi', 'Investment income'), R('pbt', 'Profit before tax'), R('tax', 'Tax'), np, ...tail, ...pay, xr('comb'), xr('icl'), xr('eom'), xr('solv')];
    else rows = [R('rev', d.k === 'nb' ? 'Revenue' : 'Sales', { bold: 1, sub: [R('ii', 'Interest earned')] }), R('cost', d.k === 'nb' ? 'Costs before interest' : 'Costs', { v: calc(f => finOk(f('rev'), f('op')) ? f('rev') - f('op') : null), sub: [R('mat', 'Materials and goods'), R('emp', 'Employees'), R('fee', 'Fees and commission'), R('imp', 'Loan losses'), R('fvl', 'Loss on investments'), R('oth', 'Other costs')] }), R('op', d.k === 'nb' ? 'Profit before interest' : 'Operating profit', { bold: 1 }), pct('opm', d.k === 'nb' ? 'Margin before interest' : 'Operating margin', f => f('rev') > 0 && f('op') != null ? f('op') / f('rev') * 100 : null), R('oi', 'Other income'), R('int', 'Interest'), R('dep', 'Depreciation'), R('exc', 'One-time items'), R('pbt', 'Profit before tax', { bold: 1 }), R('tax', 'Tax', { sub: [pct('tr', 'Tax rate', f => f('pbt') > 0 && f('tax') != null ? f('tax') / f('pbt') * 100 : null)] }), np, ...tail, ...pay];
    if (tab === 'y') finTtm(d, T, rows);
  } else if (tab === 'b') {
    const rest = (k, n, tot, parts) => R(k, n, { v: calc(f => { if (f(tot) == null) return null; const v = f(tot) - parts.reduce((s, p) => s + (f(p) || 0), 0); return v < -.01 * f(tot) ? null : Math.round(v * 10) / 10; }) }), H = n => ({ head: n }), eq = R('eq', "Shareholders' funds", { bold: 1, sub: [R('sc', 'Share capital'), R('res', 'Reserves', { v: calc(f => finOk(f('eq'), f('sc')) ? Math.round((f('eq') - f('sc')) * 10) / 10 : null) })] }), debt = R('debt', 'Borrowings', { sub: [R('dl', 'Long-term'), R('ds', 'Short-term')] }), cash = R('cash', 'Cash and bank'), tot = R('tot', 'Total assets', { bold: 1 }), fa = R('fa', 'Fixed assets', { sub: [R('ppe', 'Land, plant and equipment'), R('itg', 'Intangibles and goodwill')] });
    rows = bank ? [H('Where the money comes from'), eq, R('depo', 'Deposits'), debt, rest('ol', 'Other liabilities', 'tot', ['eq', 'depo', 'debt']), H('Where it is used'), R('adv', 'Loans given'), R('inv', 'Investments'), cash, fa, rest('oa', 'Other assets', 'tot', ['adv', 'inv', 'cash', 'fa']), tot]
      : ins ? [H('Where the money comes from'), eq, debt, R('phf', "Policyholders' funds"), H('Where it is used'), R('inv', 'Investments'), tot]
      : d.k === 'nb' ? [H('Where the money comes from'), eq, R('mi', 'Minority interest'), R('depo', 'Deposits'), debt, rest('ol', 'Other liabilities', 'tot', ['eq', 'mi', 'depo', 'debt']), H('Where it is used'), R('adv', 'Loans given'), R('inv', 'Investments'), cash, R('rec', 'Customer dues'), fa, rest('oa', 'Other assets', 'tot', ['adv', 'inv', 'cash', 'rec', 'fa']), tot]
      : [H('Where the money comes from'), eq, R('mi', 'Minority interest'), debt, R('pay', 'Trade payables'), R('ofl', 'Other financial dues, with leases'), rest('ol', 'Other liabilities', 'tot', ['eq', 'mi', 'debt', 'pay', 'ofl']), H('Where it is used'), fa, R('cwip', 'Under construction'), R('inv', 'Investments'), R('stk', 'Inventory'), R('rec', 'Customer dues'), cash, rest('oa', 'Other assets', 'tot', ['fa', 'cwip', 'inv', 'stk', 'rec', 'cash']), tot];
  } else {
    const neg = (k, n) => R(k, n, { v: g(k).map(v => v == null ? null : -v) });
    rows = [R('cfo', 'Cash from operations', { bold: 1, sub: [R('cop', 'Before tax'), R('wst', 'Change in inventory'), R('wrc', 'Change in customer dues'), R('wpy', 'Change in trade payables')] }), R('cfi', 'Cash from investing', { bold: 1, sub: [neg('capex', 'Capital spending'), R('sal', 'Sale of fixed assets')] }), R('cff', 'Cash from financing', { bold: 1, sub: [R('bin', 'Borrowed'), neg('brp', 'Borrowings repaid'), neg('ipd', 'Interest paid'), neg('div', 'Dividends paid'), neg('lease', 'Lease payments')] }), R('net', 'Net change in cash', { v: calc(f => finOk(f('cfo'), f('cfi'), f('cff')) ? Math.round((f('cfo') + f('cfi') + f('cff')) * 10) / 10 : null) })];
    if (d.k === 'co') rows.push(R('fcf', 'Free cash flow, after leases', { bold: 1, v: calc(f => f('cfo') == null ? null : f('cfo') - (f('capex') || 0) - (f('lease') || 0)) }));
    else rows = rows.map(r => ({ ...r, sub: r.sub?.filter(s => d.k === 'nb' || s.k === 'div') }));
  }
  T.rows = rows.filter((r, i, a) => r.head ? a[i + 1] : r.v.some(v => v)).filter((r, i, a) => !r.head || (a[i + 1] && !a[i + 1].head)); return T;
}
/* Adds the latest four quarters as a last column of the yearly table */
function finTtm(d, T, rows) {
  const n = d.q.l.length - 1, last = T.l.length - 1; if (n < 0 || finFour(d.q, 'rev', n) == null || finFour(d.q, 'own', n) == null || !T.l.length || d.q.b[n] !== T.t.b[last] || d.q.l[n].startsWith((d.ye || 'March').slice(0, 3))) return;
  const sum = (k, i) => finFour(d.q, k, i), p = finBack(d.q, n, 4), wrap = r => { if (r.head) return; const Q = finRowOf(d, r.k), f = i => i < 0 ? null : r.k === 'opm' ? sum('rev', i) > 0 && sum('op', i) != null ? sum('op', i) / sum('rev', i) * 100 : null : r.k === 'tr' ? sum('pbt', i) > 0 && sum('tax', i) != null ? sum('tax', i) / sum('pbt', i) * 100 : null : r.u === '%' || r.u === 'x' ? null : r.k === 'cost' ? finOk(sum('rev', i), sum('op', i)) ? sum('rev', i) - sum('op', i) : null : r.k === 'nii' ? finOk(sum('rev', i), sum('int', i)) ? sum('rev', i) - sum('int', i) : null : r.k === 'mi' ? finOk(sum('np', i), sum('own', i)) ? sum('np', i) - sum('own', i) : null : Q ? sum(r.k, i) : null, v = f(n); r.v = [...r.v, v == null ? null : +v.toFixed(2)]; r.was = f(p); r.sub?.forEach(wrap); };
  rows.forEach(wrap); T.ttm = d.q.l[n]; T.l = [...T.l, '12 months']; T.t = { ...T.t, l: T.l, b: T.t.b + d.q.b[n], f: [...T.t.f, ''] };
}
const finRowOf = (d, k) => d.q.r[k];
/* Turns figures into the chosen view */
function finView(T, r, view, d) {
  const { t, l } = T; if (view === 'cr') return { v: r.v, u: r.u };
  if (view === 'sh') {
    if (r.u !== 'cr') return { v: r.v, u: r.u }; const all = T.rows.flatMap(x => x.head ? [] : [x]), f = k => all.find(x => x.k === k)?.v, base = T.tab === 'b' ? f('tot') : T.tab === 'c' ? l.map((x, i) => { const j = d.y.l.indexOf(x); return j >= 0 && d.y.b[j] === t.b[i] ? d.y.r.rev[j] : null; }) : d.k === 'bk' ? l.map((_, i) => finSum(f('rev')?.[i], f('oi')?.[i])) : f('rev');
    return { v: r.v.map((v, i) => v == null || !(base?.[i] > 0) ? null : v / base[i] * 100), u: '%' };
  }
  const step = view === 'qq' ? 1 : / /.test(l[0]) ? 4 : 1, diff = r.u === '%' || r.u === 'x' || r.u === 'd';
  return { v: r.v.map((v, i) => { if (v == null) return null; let a; if (l[i] === '12 months') a = r.was; else { if (finOrd(l[i]) == null) return null; const j = finBack(t, i, step); a = j < 0 ? null : r.v[j]; } return a == null ? null : diff ? v - a : finGrow(a, v); }), u: diff ? 'pt' : 'ch' };
}
const finFmt = (v, u, dp) => v == null ? '–' : u === 'cr' ? inr(v, Math.abs(v) < 10 && v % 1 ? 2 : Math.abs(v) < 100 && v % 1 ? 1 : 0) : u === 'rs' ? inr(v, 2) : u === '%' ? inr(v, dp ?? 1) + '%' : u === 'x' ? (Math.abs(v) > 100 ? 'over 100' : inr(v, 2)) : u === 'd' ? inr(v) : u === 'ch' ? (v > 999 ? 'over 10 times' : pct(v)) : (v > 0 ? '+' : v < 0 ? '−' : '') + inr(Math.abs(v), dp ?? 1);
const finUnit = { cr: 'Rs crore', '%': '%', x: 'times', d: 'days', rs: 'Rs', ch: '% change', pt: 'change in points' };
/* A quarter or year where one-time items moved profit by over a tenth */
const finOne = (t, i) => { const a = t.r.adj?.[i], b = t.r.own?.[i]; return a != null && b != null && Math.abs(b - a) > .1 * Math.max(Math.abs(a), Math.abs(b)) && Math.abs(b - a) > .5; };
/* Columns with missing periods squeezed into one narrow gap */
function finCols(l) { const out = []; l.forEach((x, i) => { const n = finOrd(x), p = i ? finOrd(l[i - 1]) : null; if (n != null && p != null && n - p > 1) out.push({ gap: n - p - 1, from: finLab(p + 1, / /.test(x)), to: finLab(n - 1, / /.test(x)) }); out.push({ i, x }); }); return out; }

/* ---------- chart: grouped columns, one panel for each unit ---------- */
function finBars(el, labels, series, u, dp) {
  const W = el.clientWidth || 600, h = 210, R = 62, L = 2, T = 10, Bm = 24, iw = W - L - R, ih = h - T - Bm, all = series.flatMap(s => s.v).filter(v => v != null); if (!all.length) { el.innerHTML = '<p class="note">Nothing to draw for this row.</p>'; return; }
  const hi = Math.max(0, ...all) * 1.06, lo = Math.min(0, ...all) * 1.06, sp = hi - lo || 1, y = v => T + (hi - v) / sp * ih, s = iw / labels.length, m = series.length, bw = Math.max(2, Math.min(30, (s * .78) / m)), f = v => u === 'cr' && Math.abs(v) >= 1e5 ? inr(v / 1e5, 1) + ' lakh' : u === '%' || u === 'ch' ? inr(v) + '%' : inr(v, Math.abs(hi - lo) < 5 ? 1 : 0);
  let g = nice(lo, hi, 3).map(v => `<line x1="${L}" x2="${L + iw}" y1="${y(v)}" y2="${y(v)}" stroke="${v === 0 ? 'var(--mute)' : 'var(--rule)'}" stroke-width=".8"/><text x="${L + iw + 7}" y="${y(v) + 4}">${f(v)}</text>`).join('');
  labels.forEach((x, i) => { const cx = L + s * (i + .5); if (x.gap) { g += `<text x="${cx}" y="${T + ih - 6}" text-anchor="middle">gap</text>`; return; } series.forEach((r, j) => { const v = r.v[x.i]; if (v == null) return; g += `<rect x="${(cx - bw * m / 2 + bw * j + .5).toFixed(1)}" width="${Math.max(1, bw - 1.5).toFixed(1)}" y="${Math.min(y(0), y(v)).toFixed(1)}" height="${Math.max(1, Math.abs(y(v) - y(0))).toFixed(1)}" rx="${bw > 8 ? 2 : 0}" fill="${r.c}"/>`; }); });
  const st = Math.ceil(labels.length / (iw / 66)); labels.forEach((x, i) => { if (!x.gap && (labels.length - 1 - i) % st === 0) g += `<text x="${L + s * (i + .5)}" y="${h - 5}" text-anchor="middle">${esc(x.x.replace(' 20', ' '))}</text>`; });
  el.innerHTML = `<svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="${esc(series.map(r => r.n).join(', '))}. The table below has the figures.">${g}</svg>`;
  const sv = el.firstChild; sv.onpointermove = e => { const x = labels[Math.floor((e.clientX - sv.getBoundingClientRect().left - L) / s)]; if (!x) return hideTip(); showTip(e, x.gap ? `Not on file: ${x.from}${x.gap > 1 ? ' to ' + x.to : ''}` : [x.x, ...series.map(r => `${r.n}: ${finFmt(r.v[x.i], u, dp)}`)].join('\n')); }; sv.onpointerleave = hideTip;
}

/* ---------- growth and notes ---------- */
function finCagr(t, k, n) { const i = t.l.length - 1, j = n === 'max' ? t.l.findIndex((x, m) => m < i && finSame(t, i, m) && t.r[k]?.[m] > 0) : finBack(t, i, n); if (i < 1 || j < 0) return null; const y = finOrd(t.l[i]) - finOrd(t.l[j]), a = t.r[k]?.[j], b = t.r[k]?.[i]; return a > 0 && b > 0 && y > 0 ? { v: ((b / a) ** (1 / y) - 1) * 100, y, from: t.l[j] } : null; }
function finGrowth(o, d) {
  const { y, q } = d, n = q.l.length - 1, prev = n >= 0 ? finBack(q, n, 4) : -1, F = finRatios(d), last = y.l.length - 1, row = (a, v, t) => `<tr><td class="l">${a}</td><td class="${cls(v)}"><b>${v == null ? '–' : pct(v, 1)}</b>${t ? ` <small>${t}</small>` : ''}</td></tr>`;
  const tab = k => { const a = finCagr(y, k, 3), b = finCagr(y, k, 5), m = finCagr(y, k, 'max'), s = n >= 0 ? finFour(q, k, n) : null, w = prev >= 0 ? finFour(q, k, prev) : null, g = finGrow(w, s), one = finCagr(y, k, 1); return (m && m.y > 5 ? row(`${m.y} years, from ${m.from}`, m.v) : '') + row('5 years', b?.v) + row('3 years', a?.v) + (g != null ? row(`12 months to ${q.l[n]}`, g) : row(`Latest year, ${y.l[last] || '–'}`, one?.v)); };
  const an = (r, n) => r == null || r <= -100 ? null : ((1 + r / 100) ** (1 / n) - 1) * 100, roe = F.roe || [], avg = m => { const v = roe.slice(-m); return roe.length && v.length === m && v.every(x => x != null) ? mean(v) : null; }, k = roe.findIndex(v => v != null), run = k < 0 ? 0 : roe.length - k, plain = (a, v) => `<tr><td class="l">${a}</td><td><b>${v == null ? '–' : inr(v, 1) + '%'}</b></td></tr>`;
  const cap = { bk: 'Interest earned', nb: 'Revenue', li: 'Net premium', gi: 'Premium earned', ix: 'Premium earned' }[d.k] || 'Sales';
  return `<section><h2 style="margin-bottom:12px">Growth a year</h2><div class="fin-grow"><table><caption>${cap}</caption>${tab('rev')}</table><table><caption>Profit without one-offs</caption>${tab('adj')}</table><table><caption>Share price</caption>${row('5 years', an(o.r5y, 5))}${row('3 years', an(o.r3y, 3))}${row('1 year', o.r1y)}</table><table><caption>Return on equity, average</caption>${run > 5 && avg(run) != null ? plain(`${run} years`, avg(run)) : ''}${plain('5 years', avg(5))}${plain('3 years', avg(3))}${plain(`Latest year, ${y.l[last] || '–'}`, roe[last])}</table></div>
    <p class="note" style="margin-top:8px">Sales and profit are compounded growth rates to ${y.l[last] || 'the latest year'}. A dash means a year is missing, was a loss, was filed on another basis or did not cover 12 months. Share price is without dividends${o.jump ? `. Sales jumped in ${esc(o.jump)}, which can be a merger, a takeover or a change in accounting, so growth across that year is not all organic` : ''}.</p></section>`;
}
/* Short rule-based notes. Every one quotes the figures it rests on. */
function finNotes(o, d) {
  const out = [], add = (l, t, e) => out.push([l, t, e]), F = finRatios(d), { y, q, bs, cf } = d, n = y.l.length - 1, L = y.l[n], at = (k, i) => F[k]?.[i] ?? null, p1 = v => inr(v, 1) + '%', p2 = v => inr(v, 2) + '%', cr = v => 'Rs ' + inr(v, Math.abs(v) < 10 ? 2 : 0) + ' crore', back = m => { const i = y.l.indexOf(finLab(finOrd(L) - m)); return i; }; if (n < 0) return '';
  const lend = finLender(d), qn = q.l.length - 1, qp = qn >= 0 ? finBack(q, qn, 4) : -1;
  const trend = (k, name, up, f = p1, gap = 1) => { const v = at(k, n), a = [1, 2, 3].map(m => at(k, back(m))).filter(x => x != null); if (v == null || a.length < 2) return; const m = mean(a), df = v - m, flat = Math.abs(df) < gap; add(flat ? 'Steady' : df > 0 === up ? 'Better' : 'Weaker', `${name} ${flat ? 'has been steady' : df > 0 ? 'has risen' : 'has fallen'}`, `${f(v)} in ${L}, against an average of ${f(m)} over the ${a.length} years before`); };
  if (d.k === 'co') {
    trend('opm', 'Operating margin', true);
    if (qp >= 0 && q.r.rev[qn] > 0 && q.r.rev[qp] > 0 && finOk(q.r.op?.[qn], q.r.op?.[qp])) { const a = q.r.op[qp] / q.r.rev[qp] * 100, b = q.r.op[qn] / q.r.rev[qn] * 100; add(Math.abs(b - a) < 1 ? 'Steady' : b > a ? 'Better' : 'Weaker', 'Margin in the latest quarter', `${p1(b)} in ${q.l[qn]}, against ${p1(a)} a year earlier`); }
    const w = F.ccc?.[n] != null ? ['ccc', 'Cash cycle'] : ['dd', 'Time customers take to pay'], a = at(w[0], n), b = [3, 2].map(m => [at(w[0], back(m)), y.l[back(m)]]).find(x => x[0] != null); if (a != null && b) { const df = a - b[0]; add(Math.abs(df) < 7 ? 'Steady' : df < 0 ? 'Better' : 'Weaker', `${w[1]} ${Math.abs(df) < 7 ? 'is little changed' : df < 0 ? 'is shorter' : 'is longer'}`, `${inr(a)} days in ${L}, ${inr(b[0])} in ${b[1]}. ${df > 7 ? 'More money is tied up for each rupee of sales' : df < -7 ? 'Less money is tied up for each rupee of sales' : 'Money tied up in the business has kept pace with sales'}`); }
    const bi = bs.l.length - 1, dn = bs.r.debt?.[bi], c0 = [3, 2, 1].map(m => bs.l.indexOf(y.l[back(m)])).find(i => i >= 0 && bs.r.debt?.[i] != null && bs.b[i] === bs.b[bi] && !/e/.test(bs.f[i] || ''));
    if (dn != null && c0 != null) { const d0 = bs.r.debt[c0], ca = bs.r.cash?.[bi] || 0, end = bs.l[bi] === 'Sep 26' ? 'Sep 2026' : bs.l[bi], net = ca > dn, sm = Math.max(dn, d0) < .05 * (bs.r.eq?.[bi] || 0); add(sm || net ? 'Low' : dn > d0 * 1.15 ? 'Up' : dn < d0 * .85 ? 'Down' : 'Steady', net ? 'Cash is more than borrowings' : sm ? 'Borrowings are small' : `Borrowings ${dn > d0 * 1.15 ? 'have grown' : dn < d0 * .85 ? 'have come down' : 'are little changed'}`, `${cr(dn)} in ${end}, ${cr(d0)} in ${bs.l[c0]}. Cash and bank is ${cr(ca)}`); }
    const yrs = [2, 1, 0].map(back).filter(i => i >= 0 && cf.l.includes(y.l[i]) && y.r.op?.[i] != null), S1 = yrs.reduce((s, i) => s + finAt(cf, 'cfo', y.l[i]), 0), S2 = yrs.reduce((s, i) => s + y.r.op[i], 0); if (yrs.length === 3 && S2 > 0) { const r = S1 / S2 * 100; add(r >= 65 ? 'Good' : r >= 40 ? 'Mixed' : 'Weak', r >= 65 ? 'Profit turns into cash' : 'Profit is not fully turning into cash', `${cr(S1)} of cash from operations on ${cr(S2)} of operating profit over ${y.l[yrs[0]]} to ${L}, or ${inr(r)}%`); }
  } else if (lend) {
    trend(d.k === 'bk' ? 'nim' : 'sp', 'Net interest margin', true, p2, .15); trend('ci', 'Cost to income', false, p1, 2); trend('cc', 'Credit cost', false, p2, .15);
    const g = Object.keys(d.x.gnpa || {}).filter(k => / /.test(k)).sort((a, b) => finOrd(a) - finOrd(b)); if (g.length > 1) { const a = g[0], b = last(g), z = d.x.gnpa, df = z[b] - z[a]; add(Math.abs(df) < .15 ? 'Steady' : df < 0 ? 'Better' : 'Weaker', `Bad loans ${Math.abs(df) < .15 ? 'are little changed' : df < 0 ? 'have come down' : 'have risen'}`, `Gross NPA ${p2(z[b])} in ${b}, ${p2(z[a])} in ${a}. Standalone bank`); }
    if (at('lg', n) != null) add(at('lg', n) > 0 ? 'Up' : 'Down', `Loans ${at('lg', n) > 0 ? 'grew' : 'shrank'} ${p1(Math.abs(at('lg', n)))} in ${L}`, at('dg', n) != null ? `Deposits ${at('dg', n) > 0 ? 'grew' : 'shrank'} ${p1(Math.abs(at('dg', n)))}. ${d.k === 'bk' && at('cd', n) != null ? `Loans are ${inr(at('cd', n))}% of deposits` : ''}` : `Return on assets was ${at('roa', n) == null ? 'not measurable' : p2(at('roa', n))}`);
  } else if (/li|gi|ix/.test(d.k)) { trend('comb', 'Combined ratio', false); trend('solv', 'Solvency ratio', true, v => inr(v, 2) + ' times', .1); const i = q.l.map(l => d.x.solv?.[l]), b = i.findLastIndex(v => v != null); if (b >= 0) add(i[b] >= 1.5 ? 'Good' : 'Weak', 'Solvency', `${inr(i[b], 2)} times in ${q.l[b]}. The regulator asks for at least 1.5`); for (const [k, nm] of [['comb', 'Combined ratio'], ['p13', 'Policies kept after 13 months']]) { const z = d.x[k]; if (z) { const v = q.l.filter(l => z[l] != null), e = last(v), s = finLab(finOrd(e) - 4, 1); if (z[s] != null) { const df = z[e] - z[s], up = k === 'p13'; add(Math.abs(df) < 1 ? 'Steady' : df > 0 === up ? 'Better' : 'Weaker', nm, `${p1(z[e])} in ${e}, ${p1(z[s])} a year earlier${k === 'comb' && z[e] > 100 ? '. Above 100%, insurance itself loses money before investment income' : ''}`); } } } }
  else { trend('roe', 'Return on equity', true); trend('de', 'Borrowings to equity', false, v => inr(v, 2) + ' times', .2); }
  /* one-off items in the latest 12 months and latest year */
  const s = qn >= 0 ? finFour(q, 'own', qn) : null, a4 = qn >= 0 ? finFour(q, 'adj', qn) : null, one = finOk(s, a4) ? s - a4 : null; if (one != null) { const big = Math.abs(one) > .1 * Math.max(Math.abs(s), Math.abs(a4)) && Math.abs(one) > .5; add(big ? 'Check' : 'Clean', big ? `One-off items ${one > 0 ? 'lifted' : 'cut'} profit` : 'Few one-off items', `Reported profit ${cr(s)} in 12 months to ${q.l[qn]}, ${cr(a4)} without one-offs`); }
  const col = { Better: 'good', Good: 'good', Low: 'good', Clean: 'good', Down: d.k === 'co' ? 'good' : 'watch', Weaker: 'watch', Mixed: 'watch', Check: 'watch', Up: d.k === 'co' ? 'watch' : '', Weak: 'bad' };
  return out.length ? `<section><h2 style="margin-bottom:12px">What the numbers show</h2><ul class="fin-notes">${out.slice(0, 6).map(([l, t, e]) => `<li><span class="tag ${col[l] || 'mute'}">${l}</span><span><b>${esc(t)}</b>${esc(e)}.</span></li>`).join('')}</ul><p class="note" style="margin-top:8px">Written by fixed rules from the tables on this page. “Better” and “Weaker” describe the change, not whether to buy.</p></section>` : '';
}
/* Which quarter is usually big */
function finSeason(d) {
  const { q } = d, Y = {}; q.l.forEach((l, i) => { const n = finOrd(l), fy = Math.ceil(n / 4); if (!/k/.test(q.f[i] || '')) (Y[fy] ||= {})[(n - 1) % 4] = [q.r.rev[i], i]; }); const ys = Object.keys(Y), full = ys.filter(y => [0, 1, 2, 3].every(m => Y[y][m]?.[0] != null) && new Set([0, 1, 2, 3].map(m => q.b[Y[y][m][1]])).size === 1 && [0, 1, 2, 3].reduce((s, m) => s + Y[y][m][0], 0) > 0); if (full.length < 2) return '';
  const N = ['June', 'September', 'December', 'March'], sh = [0, 1, 2, 3].map(m => mean(full.map(y => Y[y][m][0] / [0, 1, 2, 3].reduce((s, k) => s + Y[y][k][0], 0) * 100))), hi = sh.indexOf(Math.max(...sh)), lo = sh.indexOf(Math.min(...sh)), steady = full.every(y => [0, 1, 2, 3].every(m => Y[y][m][0] <= Y[y][hi][0])), g = finCagr(d.y, 'rev', 3)?.v || 0;
  return `<section><h3 style="margin-bottom:6px">Seasons: the same quarter each year</h3><p>${sh[hi] - sh[lo] < 4 ? 'Sales are spread evenly over the year.' : `The ${N[hi]} quarter brings ${inr(sh[hi], 1)}% of the year's sales on average, the ${N[lo]} quarter ${inr(sh[lo], 1)}%.${steady ? ` ${N[hi]} was the biggest in every full year on file.` : ' The biggest quarter has changed from year to year.'}${g > 15 && hi === 3 ? ' Fast growth also makes later quarters look bigger.' : ''}`} Based on ${full.length} full years.</p>
    <div class="scroll" style="margin-top:8px"><table class="tight" style="max-width:760px"><thead><tr><th class="name">Quarter, Rs crore</th>${ys.map(y => `<th>${finLab(y % 100)}</th>`).join('')}<th>Share of year</th></tr></thead><tbody>${N.map((x, m) => `<tr><td class="name">${x}</td>${ys.map(y => `<td>${finFmt(Y[y][m]?.[0] ?? null, 'cr')}</td>`).join('')}<td><b>${inr(sh[m], 1)}%</b></td></tr>`).join('')}</tbody></table></div></section>`;
}

/* ---------- the working table ---------- */
const FINTAB = { q: 'Quarterly', y: 'Profit and loss', b: 'Balance sheet', c: 'Cash flow', r: 'Ratios' };
let finNow = null;
function finFlags(t, i, tab) { const f = t.f[i] || '', a = []; if (t.l[i] !== '12 months' && (tab === 'q' || tab === 'y') && finOne(t, i)) a.push('one-off'); if (/d/.test(f)) a.push('worked out'); if (/u/.test(f)) a.push('unit fixed'); if (/k/.test(f)) a.push('new rules'); const mo = /m(1\d)/.exec(f); if (mo) a.push(mo[1] + ' months'); if (/[op]/.test(f)) a.push('see note'); if (new Set(t.b).size > 1) a.push(finWord[t.b[i]]); return a; }
function finFoot(d, T, tab) {
  const t = T.t, has = r => t.l.filter((l, i) => r.test(t.f[i] || '')), P = [], list = a => a.length > 5 ? a.slice(0, 5).join(', ') + ` and ${a.length - 5} more` : a.join(', '), cols = finCols(t.l), gaps = cols.filter(c => c.gap);
  P.push(`${d.b === 'S' ? 'Standalone' : 'Consolidated'} figures as first filed or last revised on NSE${tab === 'r' ? '' : ', Rs crore'}. Later changes to old years are not carried back.`);
  if (new Set(t.b).size > 1) P.push(`<b>Two bases in one table.</b> Columns are marked consolidated (with subsidiaries) or standalone (the parent alone). Changes are not worked out across the two.`);
  if (d.ye) P.push(`The financial year ends in ${d.ye}, so FY26 here means the year to ${d.ye} 2026.`);
  if (tab === 'q' || tab === 'y') P.push('Earnings per share are as filed and are not adjusted for later bonus issues or share splits.');
  if (gaps.length) P.push(`<b>Gaps.</b> ${gaps.map(g => g.gap > 1 ? `${g.from} to ${g.to}` : g.from).join(', ')} ${gaps.length > 1 || gaps[0].gap > 1 ? 'are' : 'is'} not on file here. The company may have reported ${tab === 'q' ? 'them' : 'it'} elsewhere.`);
  if ((tab === 'q' || tab === 'y') && t.l.some((l, i) => l !== '12 months' && finOne(t, i))) P.push('<b>One-off</b> marks a period where one-time items, or a business sold or split off, moved profit by more than a tenth. “Profit without one-offs” takes them out, assuming 25% tax on one-time items.');
  if (has(/d/).length) P.push(`<b>Worked out:</b> ${list(has(/d/))} is the year-to-date figure less the quarters before it, because that quarter's own filing is not on file or gives the year-to-date figure as the quarter. If the company revised that quarter later, this can differ a little from what it first reported.`);
  if (has(/u/).length) P.push(`<b>Unit fixed:</b> ${list(has(/u/))} was filed in the wrong unit. The paid-up capital in the same filing is out by the same power of ten, so the figures were put right by that.`);
  if (has(/o/).length) P.push(`<b>Owners' profit corrected:</b> in ${list(has(/o/))} the filed owners' share does not match the filed earnings per share, but total profit does, so total profit is shown.`);
  if (has(/p/).length) P.push(`<b>Left out:</b> profit lines for ${list(has(/p/))}, because the filed profit does not match the filed earnings per share or the years around it.`);
  if (has(/m1/).length) P.push(`<b>Longer year:</b> ${list(has(/m1/))} covers 15 or 18 months because the company moved its year end. Growth and returns are not worked out against it.`);
  if (has(/k/).length) P.push(`<b>New rules:</b> from ${has(/k/)[0]} this insurer reports under new accounting rules (Ind AS 117), so sales and profit are not comparable with earlier quarters.`);
  if (tab === 'y' && has(/s/).length) P.push(`The four quarters do not add up to the year in ${list(has(/s/))}. This usually follows a business sold, split off or merged, or a restatement.`);
  if ((tab === 'c') && has(/t/).length) P.push(`The three parts do not add up to the filed change in cash in ${list(has(/t/))}. The filing itself does not tie, or currency changes are large.`);
  if (tab === 'r' && d.bs.f.some(f => /e/.test(f || ''))) P.push(`Balance sheets start in ${d.bs.l.find((l, i) => !/e/.test(d.bs.f[i] || '')) || 'later years'}. For ${list(d.bs.l.filter((l, i) => /e/.test(d.bs.f[i] || '')))}, shareholders' funds, where shown, are paid-up capital plus reserves from the results, and total assets, where shown, come from the segment note. Each is used only because the same line matches every later balance sheet within 1%.`);
  if (tab === 'r' || tab === 'b' || tab === 'c') P.push(tab === 'r' ? 'A dash means an input is missing. Averages need both the opening and closing balance sheet, so the first year is often blank.' : tab === 'b' ? 'Filings from before FY23 (FY24 for banks) carry no balance sheet in this format.' : 'Filings from before FY21 carry no cash flow in this format.');
  if (d.thin) P.push('<b>The longer history did not load,</b> so only the short record is shown. Reload the page to try again.');
  return P.map(p => `<p class="note">${p}</p>`).join('');
}
function finPicked() { const all = finNow.rows.flatMap(r => r.head ? [] : [r, ...(r.sub || [])]); let p = finState.pick.map(k => all.find(r => r.k === k)).filter(Boolean); if (!p.length) p = [all.find(r => r.k === { q: 'rev', y: 'rev', b: 'tot', c: 'cfo', r: 'roe' }[finNow.tab]) || all[0]].filter(Boolean); return p; }
function finWork(o, c, d) {
  const tab = finState.tab, T = finTable(d, tab); T.tab = tab; T.d = d; finNow = T; const hasQ = tab === 'q', views = tab === 'r' ? [] : [['cr', 'Rs crore'], ...(/li|gi|ix/.test(d.k) && tab !== 'b' ? [] : [['sh', tab === 'b' ? 'Share of assets' : d.k === 'bk' && tab !== 'c' ? 'Share of income' : tab === 'c' ? 'Share of sales' : d.k === 'nb' ? 'Share of revenue' : 'Share of sales']]), ['yy', hasQ ? 'Change on last year' : 'Change on year'], ...(hasQ ? [['qq', 'Change on last quarter']] : [])], view = views.some(v => v[0] === finState.view) ? finState.view : 'cr'; T.view = view;
  const seg = `<div class="fin-bar"><div class="seg" role="group" aria-label="Statement">${Object.entries(FINTAB).map(([k, n]) => `<button data-fin-tab="${k}" aria-pressed="${k === tab}">${n}</button>`).join('')}</div><div class="seg"><button class="btn" data-fin-copy="1">Copy table</button>${downloads ? '<button class="btn go" data-fin-xl="1">Download Excel</button>' : ''}</div></div>`;
  if (!T.l.length || !T.rows.length) return `${seg}<p id="fin-msg" class="note" aria-live="polite"></p><p>${{ q: 'No quarterly results', y: 'No yearly results', b: 'No balance sheet', c: 'No cash flow statement', r: 'Not enough filed figures for ratios' }[tab]} on file for this company in NSE's structured format.</p>`;
  const cols = finCols(T.l), pk = finPicked().map(r => r.k), body = (r, s) => {
    if (r.head) return `<tr><td class="name fin-h">${r.head}</td><td class="fin-h" colspan="${cols.length}"></td></tr>`;
    const w = finView(T, r, view, d), op = finState.open.has(r.k), sub = r.sub?.length;
    return `<tr class="${r.bold ? 'fin-b' : ''}${s ? ' fin-s' : ''}"><td class="name"><div>${sub ? `<button class="fin-x" data-fin-open="${r.k}" aria-expanded="${op}" aria-label="${op ? 'Hide' : 'Show'} the parts of ${esc(r.n)}">${op ? '▾' : '▸'}</button>` : '<span class="fin-i"></span>'}<button class="fin-r" data-fin-row="${r.k}" aria-pressed="${pk.includes(r.k)}" title="Draw this row">${esc(r.n)}${view === 'cr' && r.u !== 'cr' && !/, Rs$|[dD]ays/.test(r.n) && r.u !== '%' ? ` <small>${finUnit[r.u]}</small>` : ''}</button></div></td>${cols.map(x => x.gap ? '<td class="fin-gap">–</td>' : `<td class="${w.u === 'ch' || w.u === 'pt' ? cls(w.v[x.i]) : w.v[x.i] < 0 ? 'dn' : ''}">${finFmt(w.v[x.i], w.u, r.dp)}</td>`).join('')}</tr>` + (sub && op ? r.sub.map(x => body(x, 1)).join('') : '');
  };
  return `${seg}${views.length ? `<div class="fin-bar"><div class="seg" role="group" aria-label="Show figures as">${views.map(([k, n]) => `<button data-fin-view="${k}" aria-pressed="${k === view}">${n}</button>`).join('')}</div></div>` : ''}
    <div id="fin-chart"></div><p class="note" id="fin-msg" aria-live="polite" style="margin:4px 0 6px">Tap a row's name to draw it, up to three at once. The arrow opens its parts.</p>
    <div class="scroll fin-tab" id="tbl" tabindex="0" role="region" aria-label="${FINTAB[tab]} table"><table><thead><tr><th class="name">${FINTAB[tab]}</th>${cols.map(x => x.gap ? `<th class="fin-gap" title="${x.from}${x.gap > 1 ? ' to ' + x.to : ''}">${x.gap} missing</th>` : `<th>${x.x === 'Sep 26' ? 'Sep 2026' : x.x}${x.x === '12 months' ? `<small>to ${T.ttm}</small>` : ''}${finFlags(T.t, x.i, tab).map(f => `<small${f === 'one-off' ? ' class="watch"' : ''}>${f}</small>`).join('')}</th>`).join('')}</tr></thead><tbody>${T.rows.map(r => body(r)).join('')}</tbody></table></div>
    <div class="fin-foot">${finFoot(d, T, tab)}</div>
    ${tab === 'r' ? `<details class="fin-def"><summary>How each ratio is worked out</summary><dl>${T.rows.flatMap(r => r.head ? [] : [r, ...(r.sub || [])]).filter((r, i, a) => FINDEF[r.k] && a.findIndex(x => x.k === r.k) === i).map(r => `<dt>${FINDEF[r.k][0]}</dt><dd>${FINDEF[r.k][1]}.</dd>`).join('')}</dl></details>` : ''}`;
}
function finDraw() {
  const el = $('#fin-chart'); if (!el || !finNow?.rows.length) return; const T = finNow, p = finPicked().map((r, i) => { const w = finView(T, r, T.view, T.d); return { k: r.k, n: r.n, v: w.v, u: w.u, dp: r.dp, c: COL[i] }; }), U = [...new Set(p.map(r => r.u))], labels = finCols(T.l);
  el.innerHTML = U.map((u, j) => `<div class="fin-key">${p.filter(r => r.u === u).map(r => `<span><i style="background:${r.c}"></i>${esc(r.n)}</span>`).join('')}<span>${finUnit[u]}</span>${j === 0 && finState.pick.length > 1 ? '<button data-fin-clear="1">Clear rows</button>' : ''}</div><div class="fin-c" data-j="${j}"></div>`).join('');
  U.forEach((u, j) => { const r = p.filter(x => x.u === u); finBars(el.querySelector(`[data-j="${j}"]`), labels, r, u, r[0].dp); });
}
/* Redraws only the table block and keeps the scroll position and focus */
function finRedo(focus, keep = true) {
  const e = $('#fin-work'); if (!e || !cur) return; const s = $('#tbl'), x = s?.scrollLeft, y = s?.scrollTop, d = finCache[cur.o.s]; e.innerHTML = finWork(cur.o, cur.c, d); finDraw(); const t = $('#tbl'); if (t) { t.scrollLeft = keep && x != null ? x : t.scrollWidth; if (keep) t.scrollTop = y || 0; } edges(); if (focus) e.querySelector(focus)?.focus({ preventScroll: true });
}

/* ---------- segments ---------- */
function finSeg(d, key) {
  const s = d[key]; if (!s) return null; const u = a => a.map(r => r.split(',').map(v => v === '' ? null : +v)), r = u(s.r), p = u(s.p), t = key === 'sq' ? d.q : d.y, tot = s.l.map((_, i) => r.reduce((a, x) => a + Math.max(0, x[i] || 0), 0)); return { l: s.l, n: s.n, r, p, tot, t, cut: s.cut };
}
function finBiz(d) {
  const has = { y: finSeg(d, 'sy'), q: finSeg(d, 'sq') }; if (!has[finState.seg]) finState.seg = has.y ? 'y' : 'q'; const S = has[finState.seg]; if (!S || S.n.length < 2) return null;
  const i = S.l.length - 1, order = S.n.map((n, k) => k).sort((a, b) => (S.r[b][i] || 0) - (S.r[a][i] || 0)), sh = (k, j) => S.tot[j] > 0 && S.r[k][j] != null ? S.r[k][j] / S.tot[j] * 100 : null, view = finState.segView, q = finState.seg === 'q', T = { l: S.l, t: { l: S.l, b: 'C'.repeat(S.l.length), f: [] } };
  const val = (k, j) => view === 'rev' ? S.r[k][j] : view === 'share' ? sh(k, j) : view === 'res' ? S.p[k][j] : view === 'mar' ? S.r[k][j] > 0 && S.p[k][j] != null && S.r[k][j] > .001 * S.tot[j] ? S.p[k][j] / S.r[k][j] * 100 : null : (() => { const m = S.l.indexOf(finLab(finOrd(S.l[j]) - (q ? 4 : 1), q)); return m < 0 ? null : finGrow(S.r[k][m], S.r[k][j]); })(), u = { rev: 'cr', res: 'cr', share: '%', mar: '%', gr: 'ch' }[view];
  return { S, order, sh, val, u, has, i, q };
}
function finBizHtml(o, c, d) {
  const B = finBiz(d); if (!B) return `<h2 style="margin-bottom:8px">Business segments</h2><p>${d.thin ? 'The segment history did not load. Reload the page to try again.' : 'No split is on file. The company reports a single line of business, or its filing did not carry a segment table.'}</p>`;
  const { S, order, sh, val, u, has, i, q } = B, view = finState.segView, cols = finCols(S.l), top = order[0], first = S.l.findIndex((_, j) => sh(top, j) != null && order.slice(0, 3).filter(k => sh(k, j) != null).length >= Math.min(2, order.length)), say = [];
  if (first >= 0 && first < i) { const mv = order.map(k => [k, sh(k, first), sh(k, i)]).filter(x => x[1] != null && x[2] != null).sort((a, b) => Math.abs(b[2] - b[1]) - Math.abs(a[2] - a[1]))[0]; if (mv && Math.abs(mv[2] - mv[1]) >= 2) say.push(`${S.n[mv[0]]} moved most, from ${inr(mv[1], 1)}% of segment revenue in ${S.l[first]} to ${inr(mv[2], 1)}% in ${S.l[i]}.`); else if (mv) say.push(`The mix is little changed since ${S.l[first]}.`); }
  const pr = order.filter(k => S.p[k][i] > 0), pt = pr.reduce((s, k) => s + S.p[k][i], 0), pm = pr.sort((a, b) => S.p[b][i] - S.p[a][i])[0]; if (pm != null) say.push(`${S.n[pm]} earns the most, ${inr(S.p[pm][i] / pt * 100)}% of the profit made by segments in profit.`); const lose = order.filter(k => S.p[k][i] < 0); if (lose.length) say.push(`${lose.slice(0, 3).map(k => S.n[k]).join(', ')} made a loss.`);
  return `<div class="head"><h2>${esc(S.n[top])} is the largest business, ${inr(sh(top, i))}% of revenue</h2>${has.y && has.q ? `<div class="seg"><button data-fin-seg="y" aria-pressed="${!q}">By year</button><button data-fin-seg="q" aria-pressed="${q}">By quarter</button></div>` : ''}</div><p style="margin-bottom:12px">${esc(say.join(' '))}</p>
    <p class="note">Share of segment revenue, ${S.l[0]}${i ? ` to ${S.l[i]}` : ''}</p><div id="fin-mix"></div>
    <div class="fin-bar" style="margin-top:14px"><div class="seg" role="group" aria-label="Show segments as">${[['rev', 'Revenue'], ['share', 'Share'], ['res', 'Profit'], ['mar', 'Margin'], ['gr', 'Growth']].map(([k, n]) => `<button data-fin-sv="${k}" aria-pressed="${view === k}">${n}</button>`).join('')}</div><div class="seg"><button class="btn" data-fin-copy="1">Copy table</button>${downloads ? '<button class="btn go" data-fin-xl="1">Download Excel</button>' : ''}</div></div><p class="note" id="fin-msg" aria-live="polite">${{ rev: 'Segment revenue, Rs crore, before removing sales between segments.', share: 'Share of all segment revenue.', res: 'Segment profit before interest and tax, Rs crore.', mar: 'Segment profit before interest and tax, as a share of segment revenue.', gr: `Change in revenue on ${q ? 'the same quarter last year' : 'the year before'}.` }[view]}</p>
    <div class="scroll fin-tab" id="tbl" tabindex="0" role="region" aria-label="Segment table"><table><thead><tr><th class="name">Segment</th>${cols.map(x => x.gap ? `<th class="fin-gap">${x.gap} missing</th>` : `<th>${x.x}</th>`).join('')}</tr></thead><tbody>${order.map(k => `<tr><td class="name">${esc(S.n[k])}</td>${cols.map(x => { if (x.gap) return '<td class="fin-gap">–</td>'; const v = val(k, x.i); return `<td class="${u === 'ch' ? cls(v) : v < 0 ? 'dn' : ''}">${finFmt(v, u)}</td>`; }).join('')}</tr>`).join('')}${view === 'rev' ? `<tr class="fin-b"><td class="name">All segments</td>${cols.map(x => x.gap ? '<td class="fin-gap">–</td>' : `<td>${finFmt(S.tot[x.i], 'cr')}</td>`).join('')}</tr>` : ''}</tbody></table></div>
    <div class="fin-foot"><p class="note">From the segment table in the company's results on NSE. Companies rename, split and merge segments, so a row can start or stop part way. Costs, income and assets not given to any segment are left out.${S.cut ? ` ${S.cut} very small ${S.cut > 1 ? 'segments are' : 'segment is'} not shown.` : ''}${/k/.test(d.q.f.join('')) ? ' From June 2026 this insurer reports under new rules without this split.' : ''}</p></div>`;
}
function finMix() {
  const el = $('#fin-mix'), d = cur && finCache[cur.o.s], B = d && finBiz(d); if (!el || !B) return; const { S, order } = B, avg = order.map(k => [k, S.l.reduce((s, _, j) => s + (B.sh(k, j) || 0), 0)]).sort((a, b) => b[1] - a[1]).map(x => x[0]), top = avg.slice(0, 5), rest = avg.slice(5), G = [...top.map((k, i) => ({ n: S.n[k], c: COL[i], f: j => Math.max(0, B.sh(k, j) || 0) })), ...(rest.length ? [{ n: rest.length > 1 ? 'Smaller segments' : S.n[rest[0]], c: 'var(--mute)', f: j => rest.reduce((s, k) => s + Math.max(0, B.sh(k, j) || 0), 0) }] : [])], cols = finCols(S.l), W = el.clientWidth || 600, h = 200, L = 42, T = 6, ih = h - T - 24, s = (W - L) / cols.length, bw = Math.min(64, s * .72); let g = [0, 50, 100].map(v => `<text x="0" y="${T + ih - v / 100 * ih + 4}">${v}%</text><line x1="${L}" x2="${W}" y1="${T + ih - v / 100 * ih}" y2="${T + ih - v / 100 * ih}" stroke="var(--rule)" stroke-width=".7"/>`).join('');
  const st = Math.ceil(cols.length / ((W - L) / 62)); cols.forEach((x, i) => { const cx = L + s * (i + .5); if (x.gap) { g += `<text x="${cx}" y="${T + ih - 6}" text-anchor="middle">gap</text>`; return; } let y = T + ih; G.forEach(r => { const v = r.f(x.i) / 100 * ih; if (v > 0) { y -= v; g += `<rect x="${cx - bw / 2}" width="${bw}" y="${y.toFixed(1)}" height="${Math.max(.5, v - 1.5).toFixed(1)}" fill="${r.c}"/>`; } }); if ((cols.length - 1 - i) % st === 0) g += `<text x="${cx}" y="${h - 5}" text-anchor="middle">${esc(x.x.replace(' 20', ' '))}</text>`; });
  el.innerHTML = `<div class="fin-key">${G.map(r => `<span><i style="background:${r.c}"></i>${esc(r.n)}</span>`).join('')}</div><svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="Share of revenue by segment. The table below has the figures.">${g}</svg>`; const sv = el.lastChild; sv.onpointermove = e => { const x = cols[Math.floor((e.clientX - sv.getBoundingClientRect().left - L) / s)]; if (!x || x.gap) return hideTip(); showTip(e, [x.x, ...G.map(r => `${r.n}: ${inr(r.f(x.i), 1)}%`)].join('\n')); }; sv.onpointerleave = hideTip;
}

/* ---------- copy and Excel ---------- */
async function finCopy() { const t = [...$('#tbl').querySelectorAll('tr')].map(r => [...r.cells].map(c => { const x = c.cloneNode(true); x.querySelectorAll('.fin-x').forEach(b => b.remove()); x.querySelectorAll('small').forEach(b => b.prepend(' ')); return x.textContent.replace(/\s+/g, ' ').trim().replace(/(\d),(?=\d)/g, '$1'); }).join('\t')).join('\n'), m = $('#fin-msg'); try { await navigator.clipboard.writeText(t); m.textContent = 'Table copied. Paste it into Excel or Sheets.'; } catch { m.textContent = 'Copying was blocked. Select the table and copy it by hand.'; } }
/* Every sheet as rows of plain values */
function finSheets(o, d) {
  const out = [], pad = s => '    ' + s, put = (T, name) => { if (!T.l.length || !T.rows.length) return; const head = [name + (name === 'Ratios' ? '' : ', Rs crore'), ...T.l.map((l, i) => l === '12 months' ? `12 months to ${T.ttm}` : l)], marks = ['Marks', ...T.l.map((l, i) => finFlags(T.t, i, T.tab).join(', '))], line = (r, s) => r.head ? [[r.head]] : [[(s ? pad(r.n) : r.n) + (r.u !== 'cr' && r.u !== 'rs' ? `, ${finUnit[r.u]}` : ''), ...T.l.map((_, i) => r.v[i] == null ? null : +(+r.v[i]).toFixed(2))], ...(r.sub || []).flatMap(x => line(x, 1))]; out.push([name, [head, ...(marks.slice(1).some(Boolean) ? [marks] : []), ...T.rows.flatMap(r => line(r))]]); };
  for (const k in FINTAB) { const T = finTable(d, k); T.tab = k; put(T, FINTAB[k]); }
  for (const [k, n] of [['sy', 'Segments by year'], ['sq', 'Segments by quarter']]) { const S = finSeg(d, k); if (S) out.push([n, [['Revenue, Rs crore', ...S.l], ...S.n.map((x, i) => [x, ...S.r[i]]), [], ['Profit before interest and tax, Rs crore', ...S.l], ...S.n.map((x, i) => [x, ...S.p[i]])]]); }
  out.push(['Notes', [[`${o.n} (${o.s})`], [`${d.b === 'S' ? 'Standalone' : 'Consolidated'} figures from company filings on NSE. Blank means not on file.`], ['Marks: one-off, worked out, unit fixed, see note, standalone or consolidated. The page explains each one.'], [], ...Object.values(FINDEF).map(x => [x[0], x[1]])]]); return out;
}
async function finXl() {
  const m = $('#fin-msg'), { o } = cur, d = finCache[o.s]; m.textContent = 'Preparing the file…';
  try {
    if (!window.XLSX) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js'; s.onload = ok; s.onerror = no; document.head.append(s); });
    const wb = XLSX.utils.book_new(); finSheets(o, d).forEach(([n, a]) => { const w = XLSX.utils.aoa_to_sheet(a); w['!cols'] = [{ wch: 40 }]; XLSX.utils.book_append_sheet(wb, w, n); });
    await downloads.save({ filename: `${o.s}_financials.xlsx`, data: new Blob([XLSX.write(wb, { type: 'array', bookType: 'xlsx' })], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }) }); if ($('#fin-msg')) $('#fin-msg').textContent = 'Excel file ready.';
  } catch { if ($('#fin-msg')) $('#fin-msg').textContent = 'The file was not saved. Try again.'; }
}
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !cur) return; const x = b.dataset;
  if (x.finTab) { finState.tab = x.finTab; finState.pick = []; finRedo(`[data-fin-tab="${x.finTab}"]`, false); } else if (x.finView) { finState.view = x.finView; finRedo(`[data-fin-view="${x.finView}"]`); }
  else if (x.finOpen) { finState.open.has(x.finOpen) ? finState.open.delete(x.finOpen) : finState.open.add(x.finOpen); finRedo(`[data-fin-open="${x.finOpen}"]`); }
  else if (x.finRow) { const p = finPicked().map(r => r.k), k = x.finRow; if (p.includes(k)) finState.pick = p.length > 1 ? p.filter(r => r !== k) : p; else finState.pick = [...p, k].slice(-3); finRedo(`[data-fin-row="${k}"]`); if (p.length === 3 && !p.includes(k)) $('#fin-msg').textContent = 'Three rows at most, so the first one was taken off the chart.'; }
  else if (x.finClear) { finState.pick = [last(finPicked()).k]; finRedo('[data-fin-row][aria-pressed=true]'); } else if (x.finCopy) finCopy(); else if (x.finXl) finXl();
  else if (x.finSeg || x.finSv) { if (x.finSeg) finState.seg = x.finSeg; else finState.segView = x.finSv; const l = $('#tbl')?.scrollLeft; $('#fin-biz').innerHTML = finBizHtml(cur.o, cur.c, finCache[cur.o.s]); finMix(); const t = $('#tbl'); if (t) t.scrollLeft = x.finSv ? l : t.scrollWidth; edges(); $(x.finSeg ? `[data-fin-seg="${x.finSeg}"]` : `[data-fin-sv="${x.finSv}"]`)?.focus({ preventScroll: true }); }
});

Object.assign(V, {
  financials(o, c) {
    if (!c) return noFile; const d = finNeed(o, c); if (!d) return '<p class="mute">Loading the longer history…</p>'; if (!d.q.l.length && !d.y.l.length) return noFile;
    if (!d.q.l.length && finState.tab === 'q') finState.tab = 'y'; redraw.push(finDraw);
    return `${finNotes(o, d)}<section><h2 style="margin-bottom:12px">Results and statements</h2><div id="fin-work">${finWork(o, c, d)}</div></section>${finGrowth(o, d)}${finSeason(d)}`;
  },
  business(o, c, p, n) {
    if (!c) return noFile; const d = finNeed(o, c); if (!d) return '<p class="mute">Loading the segment history…</p>'; redraw.push(finMix);
    const docs = (c.docs || []).filter(x => x[1] !== 'Call transcript' || c.docs.length < 4).slice(0, 4);
    return `<section id="fin-biz">${finBizHtml(o, c, d)}</section>
      <section><h3 style="margin-bottom:10px">Operating numbers</h3>${n ? `<div class="half">${n.metrics.map(x => { const m = Math.max(...x[2]), dp = Math.max(...x[2].map(v => (String(v).split('.')[1] || '').length)); return `<div><p style="font-weight:600">${esc(x[0])}</p>${x[2].map((v, i) => bar(x[1][i], inr(v, dp), v / m * 100, 'var(--c1)')).join('')}</div>`; }).join('')}</div>${kv(n.facts.map(f => [f[1], esc(f[0])]))}<p class="note" style="margin-top:10px">From company calls and presentations, checked by hand.</p>` : `<p>Not available here. Figures such as volumes, customers, stores or order book are not part of the structured results that companies file, and this page does not guess them.${docs.length ? ' The company may give them in these papers:' : ' Look for them in the company\'s investor presentation.'}</p>${docs.length ? `<ul class="list" style="margin-top:8px;max-width:680px">${docs.map(x => `<li>${link(x[2], x[1])}<small>${day(x[0])}</small></li>`).join('')}</ul>` : ''}`}</section>
      <section><h3 style="margin-bottom:8px">Company details</h3>${kv([['Sector', esc(o.sec)], ['Industry', esc(o.ind)], ['Listed on NSE', esc(c.listed)], ['ISIN', esc(c.isin)], ['Size', o.size ? `${o.size}, rank ${inr(o.rk)}` : '–']])}</section>`;
  }
});
