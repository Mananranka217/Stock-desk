/* CORE. Shared helpers, tables, search, routing and event handling. Screens add themselves to P (pages) and V (company tabs). */
const view = $('#view'), store = { get(k, d) { try { return JSON.parse(localStorage.getItem('desk2.' + k)) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem('desk2.' + k, JSON.stringify(v)); } catch {} } };
const pct = (v, d = 1) => v == null ? '–' : (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%';
const cls = v => v == null ? '' : v >= 0 ? 'up' : 'dn', safe = u => /^https:\/\//.test(u || '') ? esc(u) : '#';
const link = (u, t) => `<a href="${safe(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;
const slug = s => s.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, ''), href = (s, t) => `#stock-${slug(s)}${t ? '-' + t : ''}`;
const crore = v => v == null ? '–' : Math.abs(v) >= 1e5 ? inr(v / 1e5, 2) + ' lakh cr' : inr(v, Math.abs(v) < 100 ? 1 : 0) + ' cr';
const day = d => new Date(d + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }), mon = d => new Date(d + 'T00:00').toLocaleDateString('en-IN', { month: 'short', year: '2-digit' });
const word = s => s >= 65 ? 'Strong' : s >= 45 ? 'Average' : 'Weak', COL = ['var(--c1)', 'var(--c2)', 'var(--c3)', 'var(--c4)', 'var(--c5)'];
const MENU = { home: 'Home', stocks: 'All stocks', screener: 'Screener', compare: 'Compare', watchlist: 'Watchlist', alerts: 'Alerts' };
const TABS = { overview: 'Overview', chart: 'Chart', financials: 'Financials', business: 'Business', ownership: 'Ownership', peers: 'Peers', news: 'Filings and AI', score: 'Score' };

/* Every number a person can filter, sort or set an alert on */
const M = {
  px: ['Price', 'Rs', v => inr(v, 2)], chg: ['Day change', '%', v => pct(v, 2), 1], mc: ['Market cap', 'Rs crore', v => inr(v)], pe: ['P/E, without one-offs', 'times', v => inr(v, 1)], per: ['P/E, as reported', 'times', v => inr(v, 1)], pb: ['Price to book', 'times', v => inr(v, 2)], ev: ['EV to EBITDA', 'times', v => inr(v, 1)], ps: ['Price to sales', 'times', v => inr(v, 2)], dy: ['Dividend yield', '%', v => inr(v, 2) + '%'],
  roe: ['Return on equity', '%', v => inr(v, 1) + '%'], roce: ['Return on capital', '%', v => inr(v, 1) + '%'], roa: ['Return on assets, lenders', '%', v => inr(v, 2) + '%'], opm: ['Operating margin', '%', v => inr(v, 1) + '%'], npm: ['Net margin', '%', v => inr(v, 1) + '%'], cc: ['Cash conversion, 3 years', '%', v => inr(v) + '%'], fy: ['Free cash flow yield', '%', v => inr(v, 1) + '%'],
  rev: ['Sales, 12 months', 'Rs crore', v => inr(v)], np: ['Net profit, 12 months', 'Rs crore', v => inr(v)], adj: ['Profit without one-offs, 12 months', 'Rs crore', v => inr(v)], one: ['One-time items, share of profit', '%', v => pct(v, 0)], ois: ['Other income, share of profit', '%', v => inr(v) + '%'], qs: ['Quarterly sales growth', '%', v => pct(v), 1], qp: ['Quarterly profit growth', '%', v => pct(v), 1], s3: ['Sales growth, 3 years', '%', v => pct(v), 1], p3: ['Profit growth, 3 years', '%', v => pct(v), 1], s5: ['Sales growth, 5 years', '%', v => pct(v), 1], p5: ['Profit growth, 5 years', '%', v => pct(v), 1],
  lease: ['Lease debt, estimated', 'Rs crore', v => inr(v)], de: ['Debt to equity, with leases', 'times', v => inr(v, 2)], icr: ['Interest cover', 'times', v => v > 100 ? '100+' : inr(v, 1)], gnpa: ['Gross NPA, banks', '%', v => inr(v, 2) + '%'], pl: ['Promoter shares pledged or tied up', '%', v => inr(v, 1) + '%'], pr: ['Promoter holding', '%', v => inr(v, 1) + '%'], fi: ['Foreign holding', '%', v => inr(v, 1) + '%'], di: ['Indian institutions', '%', v => inr(v, 1) + '%'], dfi: ['Foreign holding change, 1 year', 'points', v => (v > 0 ? '+' : '') + inr(v, 2), 1], ddi: ['Indian institutions change, 1 year', 'points', v => (v > 0 ? '+' : '') + inr(v, 2), 1],
  r1m: ['Return, 1 month', '%', v => pct(v), 1], r6m: ['Return, 6 months', '%', v => pct(v), 1], r1y: ['Return, 1 year', '%', v => pct(v), 1], r3y: ['Return, 3 years', '%', v => pct(v), 1], r5y: ['Return, 5 years', '%', v => pct(v), 1], offhi: ['Below 52-week high', '%', v => pct(v), 1], rsi: ['RSI, 14 days', '', v => inr(v, 1)], v50: ['Against 50-day average', '%', v => pct(v), 1], v200: ['Against 200-day average', '%', v => pct(v), 1], tov: ['Daily trading value', 'Rs crore', v => inr(v, v < 10 ? 2 : 0)], vr: ['Volume against 20-day average', 'times', v => inr(v, 1)], del: ['Delivery share, last session', '%', v => inr(v, 1) + '%'], score: ['Score', 'out of 100', v => inr(v)]
};
/* Short column headings for tables */
const HEAD = { chg: 'Day', mc: 'Market cap', pe: 'P/E', per: 'P/E reported', pb: 'P/B', ev: 'EV/EBITDA', ps: 'P/S', dy: 'Yield', roe: 'ROE', roce: 'ROCE', roa: 'ROA', opm: 'Op. margin', cc: 'Cash conv.', fy: 'FCF yield', rev: 'Sales', np: 'Net profit', adj: 'Profit ex one-offs', one: 'One-offs', ois: 'Other income', qs: 'Sales, qtr', qp: 'Profit, qtr', s3: 'Sales 3Y', p3: 'Profit 3Y', s5: 'Sales 5Y', p5: 'Profit 5Y', lease: 'Lease debt', de: 'Debt/equity', icr: 'Int. cover', gnpa: 'Gross NPA', pl: 'Pledge', pr: 'Promoter', fi: 'Foreign', di: 'Indian inst.', dfi: 'Foreign, 1Y', ddi: 'Indian, 1Y', r1m: '1M', r6m: '6M', r1y: '1Y', r3y: '3Y', r5y: '5Y', offhi: 'Off high', rsi: 'RSI', v50: 'vs 50-day', v200: 'vs 200-day', tov: 'Traded/day', vr: 'Volume x', del: 'Delivery' };
const cell = (o, k) => o[k] == null ? '–' : `<span class="${M[k][3] ? cls(o[k]) : ''}">${M[k][2](o[k])}</span>`;
const SCREENS = {
  'Quality at a fair price': ['High returns, little debt and a P/E under 25', [['roce', '>', 20], ['de', '<', .5], ['pe', '<', 25], ['mc', '>', 1000]]], 'Fast growers': ['Sales and profit growing quickly for 3 years and still going', [['s3', '>', 20], ['p3', '>', 25], ['qp', '>', 15], ['mc', '>', 1000]]],
  'Cash machines': ['Profit that turns into cash, with a real cash yield', [['cc', '>', 90], ['fy', '>', 5], ['roce', '>', 15], ['mc', '>', 500]]], 'Dividend payers': ['Yield above 3%, backed by profit', [['dy', '>', 3], ['roe', '>', 12], ['de', '<', 1], ['mc', '>', 1000]]],
  'Institutions are buying': ['Foreign and Indian institutions both added', [['dfi', '>', 1], ['ddi', '>', 1], ['mc', '>', 1000]]], 'Beaten down, still earning': ['Down 30% from the high with solid returns', [['offhi', '<', -30], ['roce', '>', 18], ['qp', '>', 0], ['mc', '>', 1000]]],
  'Oversold': ['RSI under 30, so selling has been heavy', [['rsi', '<', 30], ['mc', '>', 1000]]], 'Near a 52-week high': ['Within 2% of the highest price in a year', [['offhi', '>', -2], ['mc', '>', 1000]]], 'Above both averages': ['Price is over its 50-day and 200-day averages', [['v50', '>', 0], ['v200', '>', 0], ['r1m', '>', 5], ['mc', '>', 1000]]], 'Cheap with low debt': ['P/E under 12, little debt, still profitable', [['pe', '<', 12], ['de', '<', .3], ['roe', '>', 12], ['mc', '>', 500]]],
  'Strong momentum': ['Rising for a year and near the high', [['r1y', '>', 40], ['offhi', '>', -8], ['v200', '>', 10], ['mc', '>', 1000]]], 'Unusual volume': ['Traded at least 3 times its normal volume', [['vr', '>', 3], ['mc', '>', 500]]], 'Pledge warning': ['Over a quarter of promoter shares are pledged or tied up', [['pl', '>', 25], ['mc', '>', 300]]]
};

/* Typical values for a company's own industry, or its sector when the industry is small */
const GROUP = {};
function rival(o, k) {
  const g = (f, v) => GROUP[f + v + k] ||= S.filter(x => x[f] === v && x[k] != null).map(x => x[k]).sort((p, q) => p - q);
  let a = g('ind', o.ind), n = 'Industry'; if (a.length < 8) { a = g('sec', o.sec); n = 'Sector'; } if (a.length < 5 || o[k] == null) return null;
  return { n, mid: median(a), at: a.filter(v => v < o[k]).length / (a.length - 1 || 1) };
}
const LOWER = new Set(['pe', 'pb', 'ev', 'ps', 'de', 'pl', 'gnpa']), PLAIN = new Set(['mc', 'adj', 'one', 'ois', 'lease', 'vr', 'px', 'rev', 'np', 'tov', 'rsi', 'pr', 'fi', 'di', 'del', 'score', 'chg']);
const RATIOS = ['mc', 'pe', 'pb', 'roe', 'roce', 'de', 'dy', 's3', 'p3', 'opm'], LEND = { roce: 'roa', de: 'gnpa', opm: 'npm' };
function ratio(o, k) {
  const r = PLAIN.has(k) ? null : rival(o, k), up = r && r.at > .66, dn = r && r.at < .34, good = LOWER.has(k) ? dn : up, bad = LOWER.has(k) ? up : dn;
  const say = k === 'pe' && o.per && o.pe && Math.abs(o.per / o.pe - 1) > .1 ? `<b class="watch">${M.per[2](o.per)}</b> as reported` : k === 'mc' && o.rk ? `Rank ${inr(o.rk)} on NSE` : r ? `<b class="${good ? 'good' : bad ? 'bad' : ''}">${up ? 'High' : dn ? 'Low' : 'Typical'}</b> ${r.n.toLowerCase()} ${M[k][2](r.mid)}` : '&nbsp;';
  return `<div class="ratio">${editing ? `<button data-rem="${k}" aria-label="Remove ${M[k][0]}">✕</button>` : ''}<span>${M[k][0]}</span><strong>${o[k] == null ? '–' : k === 'mc' ? crore(o[k]) : M[k][2](o[k])}</strong><small>${say}</small></div>`;
}
/* One plain sentence for each part of the score */
const SAY = {
  quality: o => o.roe == null ? '' : `Earns ${inr(o.roe, 1)}% a year on shareholders' money${o.cc != null ? `, and ${inr(o.cc)}% of operating profit arrives as cash` : ''}.`,
  growth: o => [o.s3 != null && `Sales ${o.s3 >= 0 ? 'grew' : 'shrank'} ${inr(Math.abs(o.s3), 1)}% a year over 3 years`, o.qp != null && `latest quarterly profit is ${o.qp >= 0 ? 'up' : 'down'} ${inr(Math.abs(o.qp))}%`].filter(Boolean).join(', ').replace(/^./, x => x.toUpperCase()) + (o.s3 != null || o.qp != null ? '.' : ''),
  value: o => { const r = rival(o, 'pe'); return o.pe == null ? 'No P/E, because it made no profit without one-offs in 12 months.' : `P/E without one-offs is ${inr(o.pe, 1)}${r ? `, against ${inr(r.mid, 1)} for its ${r.n.toLowerCase()}` : ''}.`; },
  safety: o => o.gnpa != null ? `Bad loans are ${inr(o.gnpa, 2)}% of lending.` : o.de != null ? `Debt with leases is ${inr(o.de, 2)} times shareholders' money${o.icr != null ? `, and profit covers interest ${o.icr > 100 ? 'over 100' : inr(o.icr, 1)} times` : ''}.` : '',
  trend: o => o.v200 == null ? '' : `Price is ${inr(Math.abs(o.v200), 1)}% ${o.v200 >= 0 ? 'above' : 'below'} its 200-day average.`,
  owners: o => o.dfi == null ? '' : `Foreign funds ${o.dfi >= 0 ? 'added' : 'cut'} ${inr(Math.abs(o.dfi), 1)} points, Indian funds ${o.ddi >= 0 ? 'added' : 'cut'} ${inr(Math.abs(o.ddi || 0), 1)}.`
};
const grade = v => v >= 65 ? ['High', 'good'] : v >= 40 ? ['Average', 'watch'] : ['Low', 'bad'];
function about(o, c, n) {
  const g = (c.seg || []).filter(x => x[1] > 0).sort((x, y) => y[1] - x[1]), t = g.reduce((s, x) => s + x[1], 0), size = o.size ? `${{ Large: 'A large', Mid: 'A mid-sized', Small: 'A small', Micro: 'A very small' }[o.size]} company in ${o.ind.toLowerCase()}, number ${inr(o.rk)} on NSE by market cap.` : `A company in ${o.ind.toLowerCase()}.`;
  return (n?.about ? n.about + ' ' : g.length > 1 ? `Largest business is ${g[0][0]} at ${Math.round(g[0][1] / t * 100)}% of segment revenue, then ${g[1][0]} at ${Math.round(g[1][1] / t * 100)}%. ` : '') + size;
}
let ov = { range: '1Y', nifty: false }, editing = false, ratios = store.get('ratios', RATIOS);
let S = [], BY = {}, SLUG = {}, MK, sample = null, downloads = null, redraw = [], tables = {}, token = 0;
let weights = { ...WEIGHTS, ...store.get('weights', {}) }, watch = store.get('watch', ['RELIANCE', 'HDFCBANK', 'TCS']), cmp = store.get('cmp', ['RELIANCE', 'IOC', 'BHARTIARTL']), saved = store.get('screens', {});
let alerts = store.get('alerts', [{ s: 'RELIANCE', k: 'rsi', op: '<', v: 30 }, { s: 'HDFCBANK', k: 'px', op: '>', v: 900 }]), rules = store.get('rules', SCREENS['Quality at a fair price'][1]), scr = store.get('scr', { sec: '', size: '' }), drawn = store.get('draw', {});
let META = {}, BT = null, pc = null, tool = '', full = false;
let all = { sec: '', size: '', q: '', liq: false }, ch = { range: '1Y', type: 'candle', s50: true, s200: true, bb: false }, period = 'annual', stmt = 'pl', mover = 'chg', moverUp = true;

/* ---------- small pieces ---------- */
const plot = (id, fn, o) => redraw.push(() => { const e = document.getElementById(id); if (e) fn(e, o); });
const bar = (n, v, w, c = 'var(--link)', o = '') => `<div class="bar"><span>${esc(n)}</span><div class="track"><i style="width:${Math.max(0, Math.min(100, w || 0))}%;--c:${c}"></i></div><em>${v}${o}</em></div>`;
const kv = rows => `<div class="kv">${rows.filter(Boolean).map(([k, v, c]) => `<div><span>${esc(k)}</span><b class="${c || ''}">${v}</b></div>`).join('')}</div>`;
const mk = (o, ks) => kv(ks.map(k => [M[k][0] + (M[k][1] === 'Rs crore' ? ', Rs crore' : ''), o[k] == null ? '–' : M[k][2](o[k]), M[k][3] ? cls(o[k]) : '']));
const star = s => `<button class="star" data-star="${esc(s)}" aria-pressed="${watch.includes(s)}" aria-label="${watch.includes(s) ? 'Remove from' : 'Add to'} watchlist">${watch.includes(s) ? '★' : '☆'}</button>`;
const co = o => `<a class="co" href="${href(o.s)}" title="${esc(o.n)}">${esc(short(o.n))}</a> <small>${esc(o.s)}</small>`;
/* Says plainly how old the prices are */
const stamp = () => { const d = new Date(MK.asOf + '+05:30'), z = { timeZone: 'Asia/Kolkata' }, dm = d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', ...z }), old = Math.floor((Date.now() - d) / 864e5); return (MK.closed ? `Closing prices, ${dm}` : `Prices from ${d.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', ...z })}, ${dm}. Not live`) + (old > 4 ? `. ${old} days old` : ''); };
const why = o => { const n = noScore(o), c = !n && cap(o); return n ? n + '.' : c ? `Held at ${c[0]} or below because ${c[1]}.` : ''; };
const short = n => n.replace(/\s+(Limited|Ltd\.?)$/i, '').replace(/\s*\(India\)$/i, ' India');
const opts = (list, v, any) => `<option value="">${any}</option>` + list.map(x => `<option ${x === v ? 'selected' : ''}>${esc(x)}</option>`).join('');
const SEC = () => [...new Set(S.map(o => o.sec))].sort(), SIZE = ['Large', 'Mid', 'Small', 'Micro'];

/* Sortable, paged table. rowsFn is read again on every sort or page. */
function table(id, rows, def, sort, extra = '', must = []) {
  const t = tables[id] ||= { sort: sort || ['mc', -1], page: 0 }; t.rows = rows; t.def = def; t.must = must; t.cols = [...new Set([...store.get('cols.' + id, def).filter(k => M[k]), ...must])]; t.extra = extra; return `<div id="t-${id}">${tableBody(id)}</div>`;
}
function tableBody(id) {
  const t = tables[id], [k, dir] = t.sort, r = [...t.rows].sort((a, b) => k === 'n' ? a.n.localeCompare(b.n) * dir : a[k] == null ? 1 : b[k] == null ? -1 : (a[k] - b[k]) * dir), n = 50, pages = Math.max(1, Math.ceil(r.length / n)); t.page = Math.min(t.page, pages - 1); t.sorted = r;
  const from = t.page * n, h = (c, l, full) => `<button data-sort="${id}|${c}" title="${esc(full || l)}" ${c === k ? `aria-sort="${dir > 0 ? 'ascending' : 'descending'}"` : ''}>${l}${c === k ? (dir > 0 ? ' ↑' : ' ↓') : ''}</button>`;
  const bar = `<div class="tbar"><b aria-live="polite">${r.length === 1 ? '1 stock' : inr(r.length) + ' stocks'}</b><div class="seg"><button data-cols="${id}" aria-expanded="${!!t.pick}">Columns</button>${t.extra}</div></div>${t.pick ? `<fieldset class="pick"><legend>Columns to show</legend>${Object.entries(M).map(([c, x]) => `<label><input type="checkbox" data-col="${id}|${c}" ${t.cols.includes(c) ? 'checked' : ''} ${t.must.includes(c) ? 'disabled' : ''}>${x[0]}</label>`).join('')}<div><button class="btn" data-colreset="${id}">Reset columns</button></div></fieldset>` : ''}`;
  if (!r.length) return bar + '<p style="padding:20px 0">No stock matches. Loosen a rule or clear a filter.</p>';
  return `${bar}<div class="scroll tall"><table class="tight"><thead><tr><th class="name">${h('n', 'Company')}</th>${t.cols.map(c => `<th>${h(c, HEAD[c] || M[c][0], M[c][0])}</th>`).join('')}<th></th></tr></thead><tbody>${r.slice(from, from + n).map(o => `<tr><td class="name">${co(o)}</td>${t.cols.map(c => `<td>${cell(o, c)}</td>`).join('')}<td class="st">${star(o.s)}</td></tr>`).join('')}</tbody></table></div>
  <div class="tbar"><small>${inr(from + 1)} to ${inr(Math.min(from + n, r.length))} of ${inr(r.length)}. Market cap, sales and trading value in Rs crore.</small>${pages > 1 ? `<div class="seg"><button data-page="${id}|-1" ${t.page ? '' : 'disabled'}>Previous</button><button data-page="${id}|1" ${t.page < pages - 1 ? '' : 'disabled'}>Next</button></div>` : ''}</div>`;
}
const redo = id => { const e = $('#t-' + id); e.innerHTML = tableBody(id); edges(); };
/* Fades the right edge while more columns are off screen */
const edges = () => document.querySelectorAll('.scroll').forEach(e => { const f = () => e.classList.toggle('more', e.scrollWidth - e.clientWidth - e.scrollLeft > 4); e.onscroll = f; f(); });

/* ---------- search ---------- */
/* The search box lives in home.js, which loads after this file */
const rank = q => homeRank(q), finder = (box, label, pick) => homeFinder(box, label, pick);

/* ---------- market pages ---------- */
const pass = (o, rs) => rs.every(([k, op, v]) => o[k] != null && isFinite(v) && (op === '>' ? o[k] >= v : o[k] <= v));
const scope = (f) => S.filter(o => (!f.sec || o.sec === f.sec) && (!f.size || o.size === f.size) && (f.liq === false || !o.thin));
const P = {};

/* ---------- company pages ---------- */
const peersOf = o => comparePeers(o).map(x => x.o);
const noFile = '<p>This company has no structured results on NSE yet, so only prices are shown. New listings and suspended companies often look like this.</p>';
const V = {};

/* ---------- actions ---------- */
let cur = null, ctl;
function rescore() { S.forEach(o => { const v = score(o, weights); o.score = v == null ? null : Math.round(v); }); }
async function xlsx(kind) {
  const msg = $('#msg') || $('#hmsg'); if (msg) msg.textContent = 'Preparing the file…';
  try {
    if (!window.XLSX) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js'; s.onload = ok; s.onerror = no; document.head.append(s); });
    const wb = XLSX.utils.book_new(), add = (n, a) => XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(a), n); let name;
    if (kind === 'co') { const { o, c, p } = cur, grid = d => { const k = Object.keys(d), r = [...new Set(k.flatMap(x => Object.keys(d[x])))], T = { rev: 'Sales', oi: 'Other income', int: 'Interest', dep: 'Depreciation', op: 'Operating profit', exc: 'One-time items', pbt: 'Profit before tax', tax: 'Tax', np: 'Net profit', own: "Owners' share of profit", eps: 'EPS', emp: 'Employee cost', mat: 'Raw materials', oth: 'Other expenses', opx: 'Operating costs', prov: 'Provisions', eq: "Shareholders' funds", mi: 'Minority interest', debt: 'Borrowings', pay: 'Trade payables', ca: 'Current assets', cl: 'Current liabilities', fa: 'Fixed assets', cwip: 'Under construction', inv: 'Investments', stk: 'Inventory', rec: 'Customer dues', cash: 'Cash and bank', tot: 'Total assets', adv: 'Loans given', cfo: 'Cash from operations', cfi: 'Cash from investing', cff: 'Cash from financing', capex: 'Capital spending', fcf: 'Free cash flow, after leases', lease: 'Lease payments', ofl: 'Other financial dues, with leases', adj: 'Profit without one-offs' }; return [['Rs crore', ...k], ...r.map(x => [x === 'dep' && c.type === 'BANKING' ? 'Deposits' : T[x] || x, ...k.map(y => d[y][x] ?? null)])]; };
      name = o.s; add('Ratios', [['Measure', 'Value', 'Unit'], ...Object.entries(M).map(([k, x]) => [x[0], o[k], x[1]])]); if (Object.keys(c.a).length) add('Yearly', grid(c.a)); if (Object.keys(c.q).length) add('Quarterly', grid(c.q)); if (Object.keys(c.b).length) add('Balance sheet', grid(c.b)); if (Object.keys(c.c).length) add('Cash flow', grid(c.c)); if (c.own) add('Ownership', [['Quarter', 'Promoters %', 'Foreign %', 'Indian institutions %', 'Mutual funds %', 'Shareholders', 'Pledged %'], ...Object.entries(c.own).map(([q, v]) => [q, ...v])]); if (p) add('Prices', [['Date', 'Open', 'High', 'Low', 'Close', 'Volume'], ...p.day.map(d => [d.d, d.o, d.h, d.l, d.c, d.v])]);
    } else { name = 'screen'; const t = tables[kind]; add('Screen', [['Symbol', 'Company', 'Sector', ...Object.values(M).map(x => x[0])], ...t.sorted.map(o => [o.s, o.n, o.sec, ...Object.keys(M).map(k => o[k])])]); }
    await downloads.save({ filename: `${name}_stock_desk.xlsx`, data: new Blob([XLSX.write(wb, { type: 'array', bookType: 'xlsx' })], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }) }); if (msg) msg.textContent = 'Excel file ready.';
  } catch { if (msg) msg.textContent = 'The file was not saved. Try again.'; }
}
const keepRules = () => { store.set('rules', rules); store.set('scr', scr); tables.scr && (tables.scr.page = 0); };
const load = (r, name) => { rules = r.map(x => [...x]); scr = { sec: '', size: '', liq: scr.liq, name }; keepRules(); if (location.hash === '#screener') render(); };

document.addEventListener('click', async e => {
  const b = e.target.closest('button,a'); if (!b) return; const d = b.dataset;
  if (d.ov) { ov.range = d.ov; tabBody(); $(`[data-ov="${d.ov}"]`)?.focus({ preventScroll: true }); } else if (d.nif) { ov.nifty = !ov.nifty; tabBody(); $('[data-nif]')?.focus({ preventScroll: true }); }
  else if (d.edit) { editing = !editing; tabBody(); $('[data-edit]')?.focus({ preventScroll: true }); } else if (d.rem) { ratios = ratios.filter(k => k !== d.rem && !(cur.o.fin && LEND[k] === d.rem)); store.set('ratios', ratios); tabBody(); } else if (d.rdef) { ratios = [...RATIOS]; store.set('ratios', ratios); tabBody(); }
  else if (d.star) { watch = watch.includes(d.star) ? watch.filter(x => x !== d.star) : [d.star, ...watch]; store.set('watch', watch); strip(); if (location.hash === '#watchlist') render(); else document.querySelectorAll(`[data-star="${CSS.escape(d.star)}"]`).forEach(x => { const on = watch.includes(d.star); x.setAttribute('aria-pressed', on); x.firstChild.data = on ? '★' : '☆'; if (x.dataset.long) x.lastChild.data = on ? ' Watching' : ' Watch'; }); }
  else if (d.sort) { const [id, k] = d.sort.split('|'), t = tables[id]; t.sort = t.sort[0] === k ? [k, -t.sort[1]] : [k, k === 'n' ? 1 : -1]; t.page = 0; redo(id); $(`[data-sort="${id}|${k}"]`)?.focus({ preventScroll: true }); }
  else if (d.page) { const [id, n] = d.page.split('|'); tables[id].page += +n; redo(id); $('#t-' + id).scrollIntoView({ block: 'start' }); scrollBy(0, -90); }
  else if (d.cols) { const t = tables[d.cols]; t.pick = !t.pick; redo(d.cols); $(`[data-cols="${d.cols}"]`).focus({ preventScroll: true }); } else if (d.colreset) { const t = tables[d.colreset]; try { localStorage.removeItem('desk2.cols.' + d.colreset); } catch {} t.cols = [...new Set([...t.def, ...t.must])]; redo(d.colreset); }
  else if (b.id === 'tolist') { $('#scrout').scrollIntoView({ block: 'start' }); scrollBy(0, -110); }
  else if (d.tool) { tool = tool === d.tool ? '' : d.tool; pc?.tool(tool || null); document.querySelectorAll('[data-tool]').forEach(x => x.setAttribute('aria-pressed', x.dataset.tool === tool)); $('#hint').textContent = tool === 't' ? 'Click the start of the line, then the end.' : tool === 'l' ? 'Click the price where you want the level.' : 'Drawing stopped.'; } else if (d.draw) pc?.[d.draw]();
  else if (d.zoom) +d.zoom ? pc?.zoom(+d.zoom) : pc?.fit(); else if (d.full) goFull(!full);
  else if (d.sec !== undefined && b.tagName === 'A') { all = { ...all, sec: d.sec, size: '', q: '' }; tables.all && (tables.all.page = 0); }
  else if (d.screen) load(SCREENS[d.screen][1], 'p:' + d.screen); else if (d.unsave) { delete saved[d.unsave]; scr.name = ''; store.set('screens', saved); render(); }
  else if (d.mover) { mover = d.mover; render(); } else if (d.mup !== undefined) { moverUp = !!d.mup; render(); }
  else if (d.rdel) { rules.splice(+d.rdel, 1); scr.name = ''; keepRules(); render(); } else if (b.id === 'radd') { rules.push(['roe', '>', 15]); scr.name = ''; keepRules(); render(); }
  else if (b.id === 'ssave') { const n = $('#sname').value.trim(); if (!n) return $('#sname').focus(); saved[n.slice(0, 40)] = rules.map(x => [...x]); scr.name = 's:' + n.slice(0, 40); keepRules(); store.set('screens', saved); render(); } else if (b.id === 'sayit') describe();
  else if (d.cdel) { cmp = cmp.filter(x => x !== d.cdel); store.set('cmp', cmp); render(); } else if (d.cset) { cmp = d.cset.split('|').slice(0, 5); store.set('cmp', cmp); location.hash = 'compare'; }
  else if (d.adel) { alerts.splice(+d.adel, 1); store.set('alerts', alerts); render(); }
  else if (d.ch) { if (d.ch === 'range') ch.range = d.v; else if (d.ch === 'type') ch.type = d.v; else ch[d.ch] = !ch[d.ch]; tool = ''; tabBody(); $(`[data-ch="${d.ch}"]${d.ch === 'range' ? `[data-v="${d.v}"]` : ''}`)?.focus({ preventScroll: true }); }
  else if (d.p) { period = d.p; tabBody(); } else if (d.st) { stmt = d.st; tabBody(); } else if (d.xl) xlsx(d.xl); else if (d.ask) { $('#q').value = d.ask; ask(); } else if (b.id === 'ask') ask();
  else if (b.id === 'copy') { const t = [...$('#tbl').querySelectorAll('tr')].map(r => [...r.cells].map(c => c.textContent).join('\t')).join('\n'); try { await navigator.clipboard.writeText(t); $('#msg').textContent = 'Table copied. Paste it into Excel or Sheets.'; } catch { $('#msg').textContent = 'Copying was blocked. Select the table and copy it by hand.'; } }
  else if (b.id === 'reset') { weights = { ...WEIGHTS }; store.set('weights', weights); rescore(); tabBody(); }
});
view.addEventListener('change', e => {
  const i = e.target.id, v = e.target.value, m = /^r([kov])(\d+)$/.exec(i);
  if (e.target.dataset.col) { const [id, k] = e.target.dataset.col.split('|'), t = tables[id]; t.cols = e.target.checked ? [...t.cols, k] : t.cols.filter(x => x !== k); store.set('cols.' + id, t.cols.filter(x => !t.must.includes(x) || t.def.includes(x))); redo(id); $(`[data-col="${id}|${k}"]`)?.focus({ preventScroll: true }); }
  else if (i === 'preset') { if (v) load(v[0] === 'p' ? SCREENS[v.slice(2)][1] : saved[v.slice(2)], v); else { scr.name = ''; keepRules(); render(); } }
  else if (i === 'sliq') { scr.liq = e.target.checked; keepRules(); $('#scrout').innerHTML = P.found(); edges(); } else if (i === 'aliq') { all.liq = e.target.checked; render(); }
  else if (i === 'addr' && v) { ratios = [...ratios, v].slice(0, 16); store.set('ratios', ratios); tabBody(); }
  else if (m && m[1] === 'v') { if (scr.name?.startsWith('p:')) { scr.name = ''; $('#preset').value = ''; } } else if (m) { scr.name = ''; rules[m[2]][{ k: 0, o: 1, v: 2 }[m[1]]] = m[1] === 'v' ? parseFloat(v) : v; keepRules(); render(); $('#' + i)?.focus({ preventScroll: true }); }
  else if (i === 'ssec' || i === 'ssize') { scr[i.slice(1)] = v; keepRules(); render(); } else if (i === 'asec' || i === 'asize') { all[i.slice(1)] = v; tables.all && (tables.all.page = 0); render(); }
});
view.addEventListener('input', e => {
  const i = e.target.id; if (i === 'aq') { all.q = e.target.value; tables.all.page = 0; const q = all.q.toLowerCase(); $('#alltable').innerHTML = table('all', scope(all).filter(o => o.n.toLowerCase().includes(q) || o.s.toLowerCase().includes(q)), tables.all.def); edges(); }
  const rv = /^rv(\d+)$/.exec(i); if (rv) { rules[rv[1]][2] = parseFloat(e.target.value); keepRules(); $('#scrout').innerHTML = P.found(); edges(); }
  if (i.startsWith('w-')) { const k = i.slice(2); weights[k] = +e.target.value; $('#o-' + k).textContent = weights[k]; store.set('weights', weights); rescore(); const s = score(cur.o, weights); if (s != null) $('#why').textContent = `${short(cur.o.n)} scores ${Math.round(s)}`; }
});
view.addEventListener('submit', e => { if (e.target.id !== 'af') return; e.preventDefault(); const s = $('#as').value.trim().toUpperCase(), v = parseFloat($('#av').value); if (!BY[s]) { $('#amsg').textContent = 'No NSE company has that symbol. Pick one from the list.'; return; } alerts.unshift({ s, k: $('#ak').value, op: $('#ao').value, v }); store.set('alerts', alerts); render(); });
function goFull(on) { full = on; document.documentElement.classList.toggle('lock', on); if (cur?.tab === 'chart' && $('#pcwrap')) { $('#pcwrap').classList.toggle('full', on); const b = $('[data-full]'); b.textContent = on ? 'Exit full screen' : 'Full screen'; b.setAttribute('aria-pressed', on); pc?.wheel(on); setTimeout(() => pc?.fit(), 120); $('#hint').textContent = on ? 'Scroll or pinch to zoom. Drag to move. Press Esc to leave full screen.' : 'Drag to move, pinch or use the zoom buttons. Drawings are saved in this browser.'; b.focus({ preventScroll: true }); } }
document.addEventListener('keydown', e => { if (e.key === 'Escape' && tool) { tool = ''; pc?.tool(null); document.querySelectorAll('[data-tool]').forEach(x => x.setAttribute('aria-pressed', false)); } else if (e.key === 'Escape' && full) goFull(false); if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); $('#find-q').focus(); } });

/* ---------- shell ---------- */
function strip() { $('#strip').innerHTML = `<span class="age">${stamp()}</span>` + MK.indices.map(x => `<span>${x[0]} <b>${inr(x[1])}</b> ${x[2] == null ? '<em>earlier close</em>' : `<em class="${cls(x[2])}">${pct(x[2], 2)}</em>`}</span>`).join('') + watch.map(s => BY[s]).filter(Boolean).slice(0, 12).map(o => `<a href="${href(o.s)}">${esc(o.s)} <b>${inr(o.px, 1)}</b> <em class="${cls(o.chg)}">${pct(o.chg, 2)}</em></a>`).join(''); }
const measure = () => document.documentElement.style.setProperty('--hh', $('.top').offsetHeight + 'px');
function draw() { redraw.forEach(f => f()); view.querySelectorAll('.scroll').forEach(e => { if (e.closest('#tbl') || e.id === 'tbl') e.scrollLeft = e.scrollWidth; }); edges(); }
function tabBody() { redraw = []; priceChart.stop(); pc = null; hideTip(); const { o, c, p, n, tab } = cur; $('#tab').innerHTML = V[tab](o, c, p, n); draw(); }
async function render() {
  const t = ++token, h = location.hash.slice(1) || 'home', m = /^stock-([a-z0-9]+)(?:-([a-z]+))?$/.exec(h), page = m && SLUG[m[1]] ? 'stock' : P[h] ? h : 'home'; hideTip(); redraw = []; priceChart.stop(); pc = null; tool = ''; if (full && m?.[2] !== 'chart') goFull(false);
  $('#menu').innerHTML = Object.entries(MENU).map(([k, n]) => `<a href="#${k}" ${k === page || (k === 'investors' && page.startsWith('investor-')) || (k === 'industries' && /^(industry|sector)-/.test(page)) ? 'aria-current="page"' : ''}>${n}</a>`).join('');
  const onMenu = $('#menu [aria-current]'); if (onMenu) $('#menu').scrollLeft = onMenu.offsetLeft - $('#menu').offsetLeft - 60;
  if (page !== 'stock') { cur = null; const html = await P[page](t); if (t !== token || html == null) return; view.innerHTML = html; if ($('#hero')) finder($('#hero'), 'Company name or symbol'); if ($('#cadd')) finder($('#cadd'), 'Add a company', o => { if (!cmp.includes(o.s)) cmp.push(o.s); store.set('cmp', cmp); render(); }); if ($('#wadd')) finder($('#wadd'), 'Company name or symbol', o => { if (!watch.includes(o.s)) watch.unshift(o.s); store.set('watch', watch); render(); }); draw(); return; }
  const o = SLUG[m[1]], tab = TABS[m[2]] ? m[2] : 'overview';
  const act = `<div class="seg"><button class="btn" data-star="${esc(o.s)}" data-long="1" aria-pressed="${watch.includes(o.s)}">${watch.includes(o.s) ? '★' : '☆'}<span hidden></span>${watch.includes(o.s) ? ' Watching' : ' Watch'}</button><button class="btn" data-cset="${esc([o.s, ...cmp.filter(x => x !== o.s)].slice(0, 5).join('|'))}">Compare</button>${downloads ? '<button class="btn" data-xl="co">Excel</button>' : ''}</div>`, chg = `<b class="${cls(o.chg)}">${pct(o.chg, 2)}</b>`;
  view.innerHTML = `${tab === 'overview' ? `<div class="cohead"><div><div class="tags"><a href="${industryHref('sec', o.sec)}">${esc(o.sec)}</a>${o.ind && !/^(Unclassified|Shell Companies)$/.test(o.ind) ? `<a href="${industryHref('ind', o.ind)}">${esc(industryName(o.ind))}</a>` : ''}${o.size ? `<span>${o.size} cap</span>` : ''}<span>NSE: ${esc(o.s)}</span>${o.thin ? '<span class="warn">Thinly traded</span>' : ''}</div><h1>${esc(short(o.n))}</h1></div><div class="quote"><span class="price">${inr(o.px, 2)}</span>${chg}<small>Rupees. ${stamp()}</small>${act}<small id="hmsg" aria-live="polite"></small></div></div>` : `<div class="slim"><h1>${esc(short(o.n))}</h1><b>${inr(o.px, 2)}</b>${chg}${o.score == null ? '' : `<small>Score ${o.score}</small>`}${o.thin ? '<small class="watch">Thinly traded</small>' : ''}<small id="hmsg" aria-live="polite"></small>${act}</div>`}<nav class="tabs" aria-label="Company sections">${Object.entries(TABS).map(([k, x]) => `<a href="${href(o.s, k)}" ${k === tab ? 'aria-current="page"' : ''}>${x}</a>`).join('')}</nav><div id="tab"><p class="mute">Loading filings…</p></div>`;
  const a = $('.tabs [aria-current]'), bx = $('.tabs'); bx.scrollLeft = a.offsetLeft - bx.offsetLeft - 60;
  try { const [c, p, n] = await Promise.all([api.company(o.s), api.prices(o.s), api.notes(o.s)]); if (t !== token) return; cur = { o, c, p, n, tab }; if ($('#about')) $('#about').textContent = about(o, c, n); tabBody(); }
  catch { if (t === token) $('#tab').innerHTML = '<p>The filings for this company did not load. Reload the page to try again.</p>'; }
}
let prev = ''; addEventListener('hashchange', () => { const k = location.hash.split('-').slice(0, 2).join('-'); render(); if (k !== prev) scrollTo(0, 0); prev = k; });
let rw = 0; const ro = new ResizeObserver(() => { if (view.clientWidth !== rw) { rw = view.clientWidth; measure(); draw(); } });
