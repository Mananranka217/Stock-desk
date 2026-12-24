/* HOME AND SEARCH. The landing page (your stocks, the market, filings, dates) and the search box used on every page.
   Daily files in xdata/home are written by fetch_home.py. Each part hides or says so when its file is missing. */

/* ---------- search ----------
   Names people really type. Old names and symbols come from NSE's own lists (stocks.csv and xdata/home/names.json). */
const HOME_ALIAS = {
  RELIANCE: 'ril|reliance industries|jio|reliance jio', HDFCBANK: 'hdfc|hdfc bank|housing development finance corporation', TCS: 'tata consultancy|tata consultancy services', BHARTIARTL: 'airtel|bharti', ICICIBANK: 'icici', SBIN: 'sbi|state bank', INFY: 'infosys', HINDUNILVR: 'hul|unilever|hindustan lever|hll', LT: 'l&t|lnt|larsen|larsen and toubro|larsen toubro', 'M&M': 'mnm|mahindra|mahindra and mahindra', BAJFINANCE: 'bajaj finance|baf', BAJAJFINSV: 'bajaj finserv', HCLTECH: 'hcl|hcl tech', ITC: 'indian tobacco', KOTAKBANK: 'kotak|kmb', AXISBANK: 'axis', MARUTI: 'maruti|msil|suzuki', SUNPHARMA: 'sun pharma', TITAN: 'tanishq', ULTRACEMCO: 'ultratech', ASIANPAINT: 'asian paints|asian paint', NESTLEIND: 'nestle', LICI: 'lic|life insurance corporation', JIOFIN: 'jio financial|jio finance|jfs', ETERNAL: 'zomato|blinkit', PAYTM: 'paytm', NYKAA: 'nykaa', POLICYBZR: 'policybazaar|policy bazaar|paisabazaar', DMART: 'dmart|d mart|avenue supermart', INDIGO: 'indigo|interglobe', IDEA: 'vi|vodafone|idea', GROWW: 'groww', PWL: 'physics wallah|pw', LTM: 'ltimindtree|lti|mindtree|larsen infotech', TMPV: 'tata motors|tata motors passenger|tamo|jlr|jaguar', TMCV: 'tata motors commercial|tata commercial vehicles', VEDL: 'vedanta', HINDZINC: 'hzl', HINDALCO: 'hindalco', JSWSTEEL: 'jsw', TATASTEEL: 'tisco', TATAPOWER: 'tata power', SAIL: 'steel authority', NMDC: 'national mineral', COALINDIA: 'cil', POWERGRID: 'pgcil|power grid', NTPC: 'national thermal power', ADANIPORTS: 'apsez|adani port', ADANIENT: 'ael|adani', ADANIGREEN: 'agel|adani green', ADANIENSOL: 'aesl|adani transmission', AWL: 'adani wilmar|fortune oil', ATGL: 'adani gas|adani total gas', IOC: 'iocl|indian oil|indane', BPCL: 'bharat petroleum', HINDPETRO: 'hpcl|hindustan petroleum', ONGC: 'oil and natural gas', BANKBARODA: 'bob|baroda bank', BANKINDIA: 'boi', PNB: 'punjab national bank', UNIONBANK: 'ubi|union bank', CANBK: 'canara', INDUSINDBK: 'indusind|ibl', IDFCFIRSTB: 'idfc|idfc first', AUBANK: 'au bank|au small finance', FEDERALBNK: 'federal bank', KTKBANK: 'karnataka bank', 'J&KBANK': 'jk bank|jammu kashmir bank|j&k', KARURVYSYA: 'kvb', SOUTHBANK: 'sib|south indian bank', CUB: 'city union', MAHABANK: 'bom|maharashtra bank', SHRIRAMFIN: 'shriram transport|shriram', CHOLAFIN: 'chola|cholamandalam', MUTHOOTFIN: 'muthoot', PFC: 'power finance', RECLTD: 'rec|rural electrification', IRFC: 'railway finance', RVNL: 'rail vikas', IRCTC: 'railway catering', HAL: 'hindustan aeronautics', BEL: 'bharat electronics', BHEL: 'bharat heavy', BDL: 'bharat dynamics', MAZDOCK: 'mdl|mazagon dock|mazagaon dock', COCHINSHIP: 'csl|cochin shipyard', GRSE: 'garden reach', DRREDDY: 'dr reddy|dr reddys|drl|reddy labs', DIVISLAB: 'divis|divi', APOLLOHOSP: 'apollo hospital|ahel', MAXHEALTH: 'max hospital|max healthcare', LALPATHLAB: 'lal path lab|dr lal', TORNTPHARM: 'torrent pharma', ZYDUSLIFE: 'cadila|zydus', HEROMOTOCO: 'hero|hero honda|hero motocorp', 'BAJAJ-AUTO': 'bajaj auto|pulsar', EICHERMOT: 'royal enfield|eicher', TVSMOTOR: 'tvs', ASHOKLEY: 'ashok leyland', MOTHERSON: 'motherson|motherson sumi', BHARATFORG: 'bharat forge', TATACONSUM: 'tata tea|tata consumer', BRITANNIA: 'britannia', DABUR: 'dabur', GODREJCP: 'gcpl|godrej consumer', COLPAL: 'colgate', UNITDSPR: 'usl|mcdowell|diageo|united spirits', UBL: 'kingfisher|united breweries', VBL: 'varun beverage|pepsi', JUBLFOOD: 'dominos|jubilant food', DEVYANI: 'kfc', WESTLIFE: 'mcdonalds', PIDILITIND: 'fevicol|pidilite', HAVELLS: 'havells', DIXON: 'dixon', TRENT: 'zudio|westside', ABFRL: 'pantaloons', NAUKRI: 'naukri|info edge', PERSISTENT: 'persistent', TECHM: 'tech mahindra|tech m', WIPRO: 'wipro', COFORGE: 'niit technologies', TATAELXSI: 'elxsi', TATATECH: 'tata tech', OFSS: 'oracle|i-flex', SUZLON: 'suzlon', CDSL: 'central depository', BSE: 'bombay stock exchange', MCX: 'multi commodity', IEX: 'indian energy exchange', ANGELONE: 'angel broking', CAMS: 'computer age', KFINTECH: 'kfin|karvy', HDFCAMC: 'hdfc mutual fund|hdfc amc', HDFCLIFE: 'hdfc standard life', SBILIFE: 'sbi life', SBICARD: 'sbi cards|sbi card', ICICIGI: 'icici lombard', ICICILIFE: 'icici pru|icici prudential life', GICRE: 'gic|general insurance corporation', NIACL: 'new india assurance', CONCOR: 'container corporation', GMRAIRPORT: 'gmr', DLF: 'delhi land', LODHA: 'macrotech|lodha', GODREJPROP: 'godrej properties', PHOENIXLTD: 'phoenix mills', INDHOTEL: 'taj|ihcl|indian hotels', EIHOTEL: 'oberoi', SIEMENS: 'siemens', ENRIN: 'siemens energy', CGPOWER: 'cg power', CROMPTON: 'crompton', POWERINDIA: 'hitachi|hitachi energy|abb power', 'GVT&D': 'ge vernova|ge t and d', PIIND: 'pi|pi industries', SRF: 'srf', UPL: 'united phosphorus', DEEPAKNTR: 'deepak nitrite', FLUOROCHEM: 'gujarat fluorochemicals|gfl', TIINDIA: 'tube investments', SAMMAANCAP: 'indiabulls housing', YESBANK: 'yes', JPPOWER: 'jaypee power|jp power', RPOWER: 'reliance power', RELINFRA: 'reliance infra', OLAELEC: 'ola', SWIGGY: 'instamart', LENSKART: 'lenskart', HYUNDAI: 'hyundai', LGEINDIA: 'lg', KWIL: 'kwality walls|kwality wall', JSWDULUX: 'dulux|akzo nobel|akzo', JSWINFRA: 'jsw infra', IRB: 'irb infra', NBCC: 'nbcc', HUDCO: 'housing and urban development', MRF: 'madras rubber', APOLLOTYRE: 'apollo tyre', ACC: 'associated cement', AMBUJACEM: 'ambuja', SHREECEM: 'shree cement', DALBHARAT: 'dalmia', PAGEIND: 'jockey', BATAINDIA: 'bata', RELAXO: 'relaxo|sparx', VMM: 'vishal mega mart', FIRSTCRY: 'firstcry|brainbees', IXIGO: 'ixigo|le travenues', EASEMYTRIP: 'easemytrip|easy trip', HONASA: 'mamaearth', DELHIVERY: 'delhivery', CCAVENUE: 'infibeam', ABCAPITAL: 'aditya birla capital', GRASIM: 'grasim', IGL: 'indraprastha gas', MGL: 'mahanagar gas', PETRONET: 'petronet', NATIONALUM: 'nalco', PVRINOX: 'pvr|inox leisure|inox movies', KPITTECH: 'kpit', TATACHEM: 'tata chemicals', TATACOMM: 'vsnl|tata communications', TTML: 'tata teleservices', BHARATCOAL: 'bccl', MTARTECH: 'mtar', DATAPATTNS: 'data patterns'
};
const HOME_IND = { banks: 'Banks - Regional', bank: 'Banks - Regional', banking: 'Banks - Regional', insurance: 'Insurance - Life', cement: 'Building Materials', defence: 'Aerospace & Defense', defense: 'Aerospace & Defense', hospitals: 'Medical Care Facilities', hotels: 'Lodging', jewellery: 'Luxury Goods', sugar: 'Confectioners', railways: 'Railroads', railway: 'Railroads', fertilisers: 'Agricultural Inputs', fertilizer: 'Agricultural Inputs', nbfc: 'Credit Services', amc: 'Asset Management', 'mutual fund': 'Asset Management', paints: 'Specialty Chemicals', shipping: 'Marine Shipping', logistics: 'Integrated Freight & Logistics', liquor: 'Beverages - Wineries & Distilleries', alcohol: 'Beverages - Wineries & Distilleries', footwear: 'Footwear & Accessories', coal: 'Thermal Coal', aviation: 'Airlines', 'housing finance': 'Mortgage Finance', diagnostics: 'Diagnostics & Research', semiconductor: 'Semiconductors', education: 'Education & Training Services', restaurant: 'Restaurants', cables: 'Electrical Equipment & Parts', renewable: 'Utilities - Renewable', renewables: 'Utilities - Renewable', solar: 'Solar', electronics: 'Consumer Electronics', packaging: 'Packaging & Containers', textile: 'Textile Manufacturing' };
const HOME_SEC = { it: 'Information Technology', tech: 'Information Technology', software: 'Information Technology', auto: 'Automobile and Auto Components', automobile: 'Automobile and Auto Components', pharma: 'Healthcare', health: 'Healthcare', fmcg: 'Fast Moving Consumer Goods', oil: 'Oil Gas & Consumable Fuels', 'oil and gas': 'Oil Gas & Consumable Fuels', energy: 'Oil Gas & Consumable Fuels', metal: 'Metals & Mining', metals: 'Metals & Mining', mining: 'Metals & Mining', 'real estate': 'Realty', realty: 'Realty', property: 'Realty', finance: 'Financial Services', financials: 'Financial Services', telecom: 'Telecommunication', media: 'Media Entertainment & Publication', infra: 'Construction', infrastructure: 'Construction', paper: 'Forest Materials' };
const HOME_TABWORD = { chart: 'chart', charts: 'chart', graph: 'chart', financial: 'financials', financials: 'financials', results: 'financials', result: 'financials', profit: 'financials', sales: 'financials', 'balance sheet': 'financials', 'cash flow': 'financials', business: 'business', segments: 'business', ownership: 'ownership', shareholding: 'ownership', promoter: 'ownership', promoters: 'ownership', holders: 'ownership', deals: 'ownership', peers: 'peers', competitors: 'peers', filings: 'news', news: 'news', announcements: 'news', concall: 'news', transcript: 'news', presentation: 'news', score: 'score' };
const HOME_PAGES = [['home', 'Home', 'start market overview'], ['stocks', 'All stocks', 'all companies list every stock'], ['screener', 'Screener', 'screens screen filter build a screen scanner'], ['compare', 'Compare', 'comparison versus side by side'], ['watchlist', 'Watchlist', 'watch list my stocks favourites'], ['alerts', 'Alerts', 'alert price alert notify']];
const HOME_NOTE = { TMCV: 'commercial vehicles', TMPV: 'cars and Jaguar Land Rover' };
const homeNorm = s => String(s).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f'’.]/g, '').replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').trim();
/* Folds spellings that sound alike: ph and f, w and v, double letters, long vowels */
const homeSound = s => s.replace(/ph/g, 'f').replace(/ck|q|c(?=[aoulrkt])/g, 'k').replace(/w/g, 'v').replace(/z/g, 's').replace(/ee|ea|ie|y/g, 'i').replace(/oo|ou/g, 'u').replace(/sh/g, 's').replace(/(?<=[bcdgjkpt])h/g, '').replace(/x/g, 'ks').replace(/(.)\1+/g, '$1');
const homeMask = s => { let m = 0; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); m |= 1 << (c > 96 ? c - 97 : 26 + c % 5); } return m; };
const homeBits = n => { n -= n >>> 1 & 0x55555555; n = (n & 0x33333333) + (n >>> 2 & 0x33333333); return (n + (n >>> 4) & 0x0f0f0f0f) * 0x01010101 >>> 24; };
/* Letters added, dropped, changed or swapped. Lets b run on, because the person may still be typing. Stops above max */
const homeEdit = (() => {
  let p2 = new Float64Array(40), p1 = new Float64Array(40), now = new Float64Array(40);
  return (a, b, max) => {
    const n = a.length, m = Math.min(b.length, n + max, 38); for (let j = 0; j <= m; j++) p1[j] = j;
    for (let i = 1; i <= n; i++) { now[0] = i; let low = i; for (let j = 1; j <= m; j++) { const same = a[i - 1] === b[j - 1]; let v = Math.min(p1[j] + 1, now[j - 1] + 1, p1[j - 1] + (same ? 0 : 1)); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, p2[j - 2] + 1); now[j] = v; if (v < low) low = v; } if (low > max) return 99; const t = p2; p2 = p1; p1 = now; now = t; }
    let best = 99; const whole = b.length <= m; for (let j = Math.max(0, n - max); j <= m; j++) { const v = p1[j] + (j === b.length ? 0 : .25); if (v < best) best = v; } return whole || best < 99 ? best : 99;
  };
})();
let homeIx = null, homeOld = {};
function homeIndex() {
  const docs = [], words = new Map(), put = (w, i) => { if (w.length < 1) return; let e = words.get(w); if (!e) words.set(w, e = { w, s: w.length > 3 ? homeSound(w) : w, m: 0, k: 0, d: new Set() }); e.d.add(i); };
  S.forEach((o, i) => {
    const name = homeNorm(short(o.n).replace(/ India$/, m => m)), sym = homeNorm(o.s), p = [[name, 'name', 5]], add = (t, kind, bonus, say) => { t = homeNorm(t); if (t) p.push([t, kind, bonus, say]); };
    add(o.s, 'symbol', 4); (HOME_ALIAS[o.s] || '').split('|').forEach(a => a && add(a, 'alias', 0)); if (name.startsWith('the ')) add(name.slice(4), 'name', 5);
    (o.alt || '').split(' ').forEach(a => a && add(a, 'old', 0, a)); (homeOld[o.s] || []).forEach(a => add(a, 'old', -200, a));
    const w = name.split(' ').filter(x => x !== 'and' && x !== 'of' && x !== 'the'), ini = w.length > 2 && w.map(x => x[0]).join('');
    for (const [t] of p) { t.split(' ').forEach(x => put(x, i)); if (t.includes(' ')) put(t.replace(/ /g, ''), i); }
    docs.push({ o, name, sym, p: p.map(([t, k, b, say]) => ({ t, c: t.replace(/ /g, ''), k, b, say })), ini, up: Math.log10(Math.max(1, o.mc || 1)) * 11 - (o.thin ? 6 : 0) });
  });
  const W = [...words.values()]; W.forEach(e => { e.m = homeMask(e.w); e.k = homeMask(e.s); });
  const groups = []; for (const [kind, f] of [['sec', 'sec'], ['ind', 'ind']]) { const n = {}; S.forEach(o => { if (o[f] && o[f] !== 'Unclassified') n[o[f]] = (n[o[f]] || 0) + 1; }); for (const g in n) if (kind === 'sec' || !(groups.some(x => x.v === g))) groups.push({ kind, v: g, n: n[g], t: homeNorm(g), also: Object.entries(kind === 'sec' ? HOME_SEC : HOME_IND).filter(x => x[1] === g).map(x => x[0]) }); }
  return homeIx = { docs, W, groups, screens: Object.keys(SCREENS).map(n => [n, homeNorm(n)]) };
}
const HOME_NOISE = new Set(['ltd', 'limited', 'share', 'shares', 'price', 'stock', 'stocks', 'nse', 'co', 'company', 'and', 'the', 'of', 'pvt']);
/* Companies for a query, best first: [score, row, why it matched] */
function homeCompanies(raw, max = 8) {
  const ix = homeIx || homeIndex(); let q = homeNorm(raw); if (!q) return [];
  const cut = q.replace(/\b(share price|stock price|share|shares|price|ltd|limited|nse)\b/g, ' ').replace(/\s+/g, ' ').trim(); if (cut) q = cut;
  q = q.replace(/\blnt\b/g, 'l and t').replace(/\bmnm\b/g, 'm and m').replace(/\bl n t\b/g, 'l and t').replace(/\bm n m\b/g, 'm and m');
  const qc = q.replace(/ /g, ''), out = new Map(), hit = (i, v, say) => { const e = out.get(i); if (!e || v > e[0]) out.set(i, [v, say]); };
  ix.docs.forEach((d, i) => {
    for (const p of d.p) {
      const say = p.k === 'alias' && !d.name.startsWith(q) && !d.sym.startsWith(q) ? 'also called ' + raw.trim().slice(0, 24) : p.say ? 'earlier ' + p.say : '';
      if (p.t === q) hit(i, 1000 + p.b, say); else if (qc.length > 2 && p.c === qc) hit(i, 960 + p.b, say);
      else if (p.t.startsWith(q)) hit(i, (p.k === 'old' ? 720 : 800) + p.b + (p.t[q.length] === ' ' ? 45 : 0), p.k === 'name' || p.k === 'symbol' ? '' : p.k === 'alias' && !d.name.startsWith(q) && !d.sym.startsWith(q) ? 'also called ' + p.t : say);
      else if (qc.length > 2 && p.c.startsWith(qc)) hit(i, (p.k === 'old' ? 700 : 770) + p.b, p.say ? say : '');
    }
    if (d.ini && qc.length > 2 && d.ini === qc) hit(i, 700, '');
  });
  // Every word must match a word of the company, in any order
  let tk = q.split(' ').filter(w => !HOME_NOISE.has(w)); if (!tk.length) tk = q.split(' ');
  const best = Math.max(0, ...[...out.values()].map(x => x[0])), pass1 = tk.map(t => { const m = new Map(); for (const e of ix.W) if (e.w.startsWith(t)) { const v = e.w === t ? 0 : .12; for (const i of e.d) if (!(m.get(i) <= v)) m.set(i, v); } return m; });
  const join = (maps, less = 0) => { const [a, ...r] = [...maps].sort((x, y) => x.size - y.size); for (const [i, v] of a) { let c = v, ok = true; for (const m of r) { const x = m.get(i); if (x == null) { ok = false; break; } c += x; } if (ok) hit(i, (c < .9 ? 640 - 60 * c : 540 - 110 * c) - less, ''); } };
  join(pass1);
  if (qc.length > 3 && best < 720 && (out.size < 3 || Math.max(0, ...[...out.values()].map(x => x[0])) < 560)) {
    const near = (t, m) => {
      const lim = t.length < 4 ? 0 : t.length < 6 ? 1 : 2; if (!lim) return m; const s = homeSound(t), a = homeMask(t), b = homeMask(s);
      for (const e of ix.W) {
        if (e.w.length < t.length - lim || e.w.length < 3) continue; let v = 99;
        // letters of the query that the word lacks each need an edit
        if (homeBits(a & ~e.m) <= lim) v = homeEdit(t, e.w, lim) + (t[0] === e.w[0] ? 0 : .35);
        if (v > 1 && s.length > 2 && homeBits(b & ~e.k) <= 1) v = Math.min(v, homeEdit(s, e.s, 1) + .5 + (s[0] === e.s[0] ? 0 : .35));
        if (v <= lim + .4) { v = Math.max(v, .9); for (const i of e.d) if (!(m.get(i) <= v)) m.set(i, v); }
      }
      return m;
    };
    const wide = tk.map((t, j) => near(t, new Map(pass1[j]))); join(wide); if (tk.length > 1) join([near(qc, new Map())]);
    // Nothing has every word, so accept companies that miss one, such as MRF for "mrf tyre"
    if (!out.size && tk.length > 1) wide.forEach((_, j) => { const rest = wide.filter((x, n) => n !== j); if (tk.some((t, n) => n !== j && t.length > 2)) join(rest, 180 + 40 * Math.log10(1 + Math.min(...rest.map(m => m.size)))); });
  }
  return [...out].map(([i, [v, say]]) => [v + ix.docs[i].up * (v < 560 ? 1.5 : 1), ix.docs[i].o, say]).sort((a, b) => b[0] - a[0]).slice(0, max);
}
const homeRank = q => homeCompanies(q).map(x => x[1]);
/* Everything the box can find, in groups, strongest group first */
function homeSearch(raw, only) {
  const q = homeNorm(raw); if (!q) return []; const co = homeCompanies(raw, 8), top = co[0]?.[0] || 0, groups = [];
  if (!only && q.includes(' ')) for (const n of [2, 1]) { const w = q.split(' '), t = HOME_TABWORD[w.slice(-n).join(' ')]; if (t && w.length > n && top < 700) { const c = homeCompanies(w.slice(0, -n).join(' '), 3).filter(x => x[0] > 600); if (c.length) { groups.push([2000, 'Go straight to', c.map(([, o]) => ({ kind: 'co', o, tab: t }))]); break; } } }
  if (co.length) groups.push([top, 'Companies', co.map(([, o, say]) => ({ kind: 'co', o, say }))]);
  if (!only) {
    const fit = (t, also = []) => t === q || also.includes(q) ? 1100 : t.startsWith(q) || also.some(a => a.startsWith(q)) && q.length > 2 ? 760 : q.length > 2 && t.split(' ').some(w => w.startsWith(q)) ? 600 : q.length > 4 && [t, ...also].some(a => homeEdit(q, a, 1) <= 1) ? 560 : 0, best = a => a.filter(x => x[0]).sort((x, y) => y[0] - x[0] || (y[1].n || 0) - (x[1].n || 0));
    // an exact company symbol still comes before a sector of the same name
    const g = best(homeIx.groups.map(x => [fit(x.t, x.also), x])).slice(0, 4); if (g.length) groups.push([Math.min(g[0][0], top >= 1000 && top !== 0 && co[0][1].s.toLowerCase() === q ? 990 : 9999), 'Sectors and industries', g.map(x => x[1])]);
    const p = best(HOME_PAGES.map(([h, n, k]) => [Math.max(fit(homeNorm(n)), q.length > 3 && k.includes(q) ? 500 : 0), { kind: 'page', h, n }])); if (p.length) groups.push([p[0][0], 'Pages', p.slice(0, 3).map(x => x[1])]);
    const s = best(homeIx.screens.map(([n, t]) => [q.length > 2 ? Math.min(fit(t), 950) : 0, { kind: 'screen', n }])); if (s.length) groups.push([s[0][0] - 20, 'Ready-made screens', s.slice(0, 3).map(x => x[1])]);
  }
  return groups.sort((a, b) => b[0] - a[0]).map(([, n, items]) => [n, items]);
}
const homeRecent = () => store.get('recent', []).filter(s => BY[s]);
const homeRemember = s => store.set('recent', [s, ...store.get('recent', []).filter(x => x !== s)].slice(0, 6));
const homeLoadNames = () => homeLoadNames.p ||= api._json('xdata/home/names.json').then(d => { homeOld = d.rows || {}; homeIx = null; setTimeout(homeIndex, 60); }).catch(() => {});
/* The search box. pick(o) is called when a company is chosen. Without it the box also finds pages, sectors and screens, and opens them. */
function homeFinder(box, label, pick) {
  const id = box.id + '-q'; box.innerHTML = `<input id="${id}" type="text" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="${id}-l" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="60" placeholder="${esc(label)}" aria-label="${esc(label)}"><div class="hits home-hits" id="${id}-l" role="listbox" aria-label="Search results" hidden></div>`;
  const i = box.firstChild, l = box.lastChild; let flat = [], at = 0, inside = null;
  const shut = () => { l.hidden = true; i.setAttribute('aria-expanded', false); i.removeAttribute('aria-activedescendant'); };
  const url = x => x.kind === 'co' ? href(x.o.s, x.tab) : x.kind === 'page' ? '#' + x.h : x.kind === 'screen' ? '#screener' : '#stocks';
  const go = x => {
    if (x.kind === 'ind') { inside = x; i.value = x.v; i.focus(); show(true); return; }
    shut(); i.value = ''; inside = null; i.blur(); if (x.kind === 'co') { homeRemember(x.o.s); if (pick) return pick(x.o); }
    if (x.kind === 'sec') { all = { ...all, sec: x.v, size: '', q: '' }; if (tables.all) tables.all.page = 0; } if (x.kind === 'screen') load(SCREENS[x.n][1], 'p:' + x.n);
    const h = url(x); if (location.hash === h || (h === '#home' && !location.hash)) render(); else location.hash = h.slice(1);
  };
  const line = (x, j) => {
    const o = x.o, a = `role="option" id="${id}-${j}" aria-selected="${j === at}" data-j="${j}" href="${url(x)}" tabindex="-1"`;
    if (x.kind === 'co') return `<a ${a}><span>${esc(short(o.n))}${x.tab ? `, ${TABS[x.tab]}` : ''}<small>${esc(o.s)}${HOME_NOTE[o.s] ? ', ' + HOME_NOTE[o.s] : x.say ? ', ' + esc(x.say) : ''}, ${esc(o.sec)}</small></span><span class="home-r">${inr(o.px, 2)}<small class="${cls(o.chg)}">${pct(o.chg, 2)}</small></span></a>`;
    if (x.kind === 'page' || x.kind === 'screen') return `<a ${a}><span>${esc(x.n)}${x.kind === 'screen' ? `<small>${esc(SCREENS[x.n][0])}</small>` : ''}</span></a>`;
    return `<a ${a}><span>${esc(x.v)}<small>${x.kind === 'sec' ? 'Sector' : 'Industry'}, ${inr(x.n)} ${x.n === 1 ? 'company' : 'companies'}</small></span></a>`;
  };
  const paint = g => { let j = 0; flat = g.flatMap(x => x[1]); l.innerHTML = g.map(([n, items], k) => `<div role="group" aria-labelledby="${id}-g${k}"><div class="home-g" id="${id}-g${k}">${esc(n)}${n === 'Recent' ? '<button type="button" data-home-clear tabindex="-1">Clear</button>' : ''}</div>${items.map(x => line(x, j++)).join('')}</div>`).join('') || '<p style="padding:14px">Nothing matches that. Try the company name, its NSE symbol, or an old name.</p>'; };
  const mark = () => { l.querySelectorAll('[data-j]').forEach(e => { const on = +e.dataset.j === at; e.setAttribute('aria-selected', on); if (on) e.scrollIntoView({ block: 'nearest' }); }); flat.length ? i.setAttribute('aria-activedescendant', `${id}-${at}`) : i.removeAttribute('aria-activedescendant'); };
  function show(keep) {
    if (keep !== true) inside = null; const v = i.value.trim(); at = 0;
    const g = inside ? [[`Largest in ${inside.v}`, S.filter(o => o.ind === inside.v).slice(0, 25).map(o => ({ kind: 'co', o }))]] : v ? homeSearch(v, !!pick) : !pick && homeRecent().length ? [['Recent', homeRecent().map(s => ({ kind: 'co', o: BY[s] }))]] : [];
    if (!v && !g.length) return shut(); paint(g); l.hidden = false; l.scrollTop = 0; i.setAttribute('aria-expanded', true); mark();
  }
  i.oninput = () => show(); i.onfocus = () => { homeLoadNames(); if (l.hidden) show(); }; i.onclick = () => l.hidden && show(); i.onblur = () => setTimeout(() => document.activeElement !== i && shut(), 180);
  i.onkeydown = e => {
    const n = flat.length, k = e.key;
    if (k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); if (l.hidden) return show(); if (n) { at = (at + (k === 'ArrowDown' ? 1 : -1) + n) % n; mark(); } }
    else if (k === 'PageDown' || k === 'PageUp') { if (!l.hidden && n) { e.preventDefault(); at = Math.max(0, Math.min(n - 1, at + (k === 'PageDown' ? 5 : -5))); mark(); } }
    else if (k === 'Enter') { if (!l.hidden && flat[at]) { e.preventDefault(); go(flat[at]); } } else if (k === 'Escape') { e.preventDefault(); if (i.value) { i.value = ''; show(); } else { shut(); i.blur(); } } else if (k === 'Tab') shut();
  };
  l.onpointerdown = e => e.preventDefault(); l.onpointermove = e => { const a = e.target.closest('[data-j]'); if (a && +a.dataset.j !== at) { at = +a.dataset.j; l.querySelectorAll('[data-j]').forEach(x => x.setAttribute('aria-selected', +x.dataset.j === at)); i.setAttribute('aria-activedescendant', `${id}-${at}`); } };
  l.onclick = e => { if (e.target.closest('[data-home-clear]')) { e.stopPropagation(); store.set('recent', []); shut(); i.focus(); return; } const a = e.target.closest('[data-j]'); if (a && !(e.ctrlKey || e.metaKey)) { e.preventDefault(); e.stopPropagation(); go(flat[+a.dataset.j]); } };
}
document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { const b = $('#homefind-q') || $('#find-q'); if (b) { e.preventDefault(); b.focus(); b.select(); } } });

/* ---------- home page ---------- */
const homeSt = { per: 'chg', size: '', list: 'vr', feed: '', mine: false, act: '', big: true, more: 0, ev: false, add: false };
const HOME_PER = { chg: ['Day', 'in the last session'], r1m: ['1 month', 'over 1 month'], r1y: ['1 year', 'over 1 year'] };
const HOME_TYPES = { orders: 'Orders', results: 'Results', ratings: 'Credit ratings', deals: 'Acquisitions and mergers', payouts: 'Dividends, bonuses, buybacks', funds: 'Fund raising', growth: 'New plants and products', people: 'Management', trouble: 'Legal and regulatory', press: 'Press releases' };
const homeToday = () => new Date(Date.now() + 198e5).toISOString().slice(0, 10), homeAge = d => Math.round((Date.parse(homeToday()) - Date.parse(d.slice(0, 10))) / 864e5);
let homeX = null;
const homeFiles = () => homeFiles.p ||= Promise.all(['feed', 'deals', 'results', 'actions'].map(f => api._json(`xdata/home/${f}.json`).catch(() => null))).then(([feed, deals, results, actions]) => { const ok = d => d && Array.isArray(d.rows) ? d : null; if (!feed && !deals && !results && !actions) homeFiles.p = null; return homeX = { feed: ok(feed), deals: ok(deals), results: ok(results), actions: ok(actions) }; });
/* The daily market file is used instead when these lists have fallen more than 3 days behind it */
const homeFresh = d => d && homeAge(d.fetched) <= homeAge(MK.asOf) + 3 ? d : null;
const homeSyms = () => [...new Set([...(store.get('holdings', null) || []).map(h => h && h.s), ...watch])].filter(s => BY[s]);
const homeSeg = (k, list, now) => list.map(([v, n]) => `<button data-home-${k}="${v}" aria-pressed="${v === now}">${n}</button>`).join('');
const homeLink = u => u.startsWith('http') ? u : (homeX.feed.base || '') + u;
const homeName = (s, t) => `<a class="co" href="${href(s, t)}">${esc(short(BY[s].n))}</a>`;
/* Profit against a year ago, in words when a percentage would mislead */
function homeGrowth(now, old) { return now == null || old == null ? ['–', ''] : old > 0 && now >= 0 ? [pct((now / old - 1) * 100, 0), cls(now - old)] : old > 0 ? ['Turned to a loss', 'dn'] : now >= 0 ? ['Back to profit', 'up'] : now > old ? ['Smaller loss', 'up'] : now < old ? ['Bigger loss', 'dn'] : ['Same loss', '']; }

/* ---------- your stocks: one line per event, most important first ---------- */
function homeEvents(syms, cross) {
  const out = [], X = homeX || {}, px = MK.asOf.slice(0, 10), put = (s, w, d, html, tab) => { const age = Math.max(0, homeAge(d)); out.push({ s, w: w - Math.min(30, age * 3), d, html, tab }); };
  const set = new Set(syms), rs = v => 'Rs ' + crore(v).replace(/ cr$/, ' crore');
  for (const s of syms) {
    const o = BY[s], c = o.chg;
    if (c != null && Math.abs(c) >= 3) put(s, 44 + Math.min(12, Math.abs(c)) * 3, px, `<span class="${cls(c)}">${c > 0 ? 'Rose' : 'Fell'} ${inr(Math.abs(c), 1)}%</span> to ${inr(o.px, 2)}`, 'chart');
    if (o.offhi != null && o.hi && o.offhi >= -1) put(s, 60, px, `Within 1% of its 52-week high of ${inr(o.hi, 2)}`, 'chart');
    else if (o.lo && o.px && o.px / o.lo <= 1.01) put(s, 64, px, `Within 1% of its 52-week low of ${inr(o.lo, 2)}`, 'chart');
    if (o.vr >= 2.5) put(s, 48 + Math.min(10, o.vr) * 2, px, `Traded ${inr(o.vr, 1)} times its usual volume${c == null ? '' : `, price <span class="${cls(c)}">${pct(c, 1)}</span>`}`, 'chart');
    if (cross?.[s]) put(s, 66, px, `Moved <span class="${cross[s][0] > 0 ? 'up">above' : 'dn">below'}</span> its 200-day average of ${inr(cross[s][1], 2)}`, 'chart');
  }
  for (const r of X.results?.rows || []) if (set.has(r[1]) && homeAge(r[0]) <= 21) { const v = r[5] ?? r[4], old = r[8] ?? r[7], [g, k] = homeGrowth(v, old); put(r[1], 95, r[0], `Filed ${esc(r[2])} results: ${v < 0 ? 'loss' : 'profit'} of ${rs(Math.abs(v))}${g === '–' ? '' : `, <span class="${k}">${g.toLowerCase()}</span> against a year ago`}`, 'financials'); }
  const D = {}; for (const r of homeFresh(X.deals)?.rows || MK.deals) if (set.has(r[0]) && homeAge(r[1]) <= 10) (D[r[0]] ||= []).push(r);
  for (const s in D) { const a = D[s].sort((x, y) => y[7] - x[7]), n = a.length; a.slice(0, 2).forEach((r, i) => put(s, 58 + Math.min(20, r[7] / (BY[s].mc || 1e9) * 1000) - i * 6, r[1], `${esc(r[2])} <span class="${r[4] === 'Buy' ? 'up">bought' : 'dn">sold'}</span> ${rs(r[7])} of shares, a ${r[3].toLowerCase()} deal${i === 1 && n > 2 ? `. ${n - 2} more ${n === 3 ? 'deal' : 'deals'} this week` : ''}`, 'ownership')); }
  const W = { trouble: 60, deals: 70, orders: 68, payouts: 72, funds: 58, ratings: 52, growth: 54, people: 46, press: 38, results: 74, other: 36 }, F = {}, has = new Set((X.results?.rows || []).filter(r => homeAge(r[0]) <= 21).map(r => r[1]));
  for (const r of X.feed?.rows || []) if (set.has(r[1]) && !(r[2] === 'results' && has.has(r[1]))) (F[r[1] + r[2] + r[0].slice(0, 10)] ||= []).push(r);
  for (const k in F) { const a = F[k], r = a[0], big = /insolven|auditor resigned|default|suspen|fraud/i.test(r[3]) ? 30 : 0; put(r[1], (W[r[2]] || 40) + big, r[0], `${link(homeLink(r[4]), r[3])}${a.length > 1 ? ` <span class="mute">and ${a.length - 1} more</span>` : ''}`, 'news'); }
  const today = homeToday(); for (const r of homeDates()) if (set.has(r[1])) { const n = -homeAge(r[0]); if (n <= 30) out.push({ s: r[1], w: 78 - n * 1.5, d: r[0], next: true, tab: r[2] === 'Results' ? 'financials' : 'news', html: homeDateText(r, n) }); }
  // The third and later lines about one company give way to other companies
  const seen = {}; out.sort((a, b) => b.w - a.w); out.forEach(e => { seen[e.s] = (seen[e.s] || 0) + 1; e.w -= Math.max(0, seen[e.s] - 2) * 9; }); return out.sort((a, b) => b.w - a.w);
}
const homeDates = () => (homeX?.actions?.rows || []).filter(r => BY[r[1]] && r[0] >= homeToday() && !(/meeting$|^Results/.test(r[2]) && homeX.actions.fetched >= r[0] + 'T15:30'));
// Meetings held on the day of the check are left out, because their outcome is in the filings
function homeDateText(r, n) {
  const [d, , k, t] = r, when = n === 0 ? 'on the day this was checked' : n === 1 ? 'tomorrow' : `on ${day(d)}`, amt = [...(t || '').matchAll(/R[se]\.?\s*([\d.]+\d|\d+)/g)].map(m => +m[1]), at = n === 0 ? 'today' : when;
  if (k === 'Results') return `Board meets ${at} to approve quarterly results`; if (/meeting$/.test(k)) return `Board meets ${at} to consider ${{ 'Dividend meeting': 'a dividend', 'Buyback meeting': 'a buyback of shares', 'Bonus meeting': 'bonus shares', 'Split meeting': 'a share split', 'Fund raising meeting': 'raising money' }[k]}`;
  if (k === 'Dividend') return `Last day to own it for the dividend is the session before ${n === 0 ? 'today' : day(d)}${amt.length ? `: Rs ${inr(amt.reduce((a, b) => a + b, 0), 2).replace(/\.00$/, '')} a share` : ''}`; if (k === 'Split' && amt.length === 2) return `Splits ${at}: face value goes from Rs ${amt[0]} to Rs ${amt[1]}`; if (k === 'Bonus') return `Bonus shares ${esc((t.match(/\d+\s*:\s*\d+/) || [''])[0])} for people who own it before ${n === 0 ? 'today' : day(d)}`; return `${esc(k)} ${at}`;
}
/* The daily price file has no yesterday's average, so likely crossings are checked against the full price history */
async function homeCross(syms) {
  const out = {}, near = syms.filter(s => { const o = BY[s]; return o.v200 != null && o.chg != null && Math.abs(o.v200) <= Math.abs(o.chg) + .8; }).slice(0, 12);
  for (const s of near) try { const p = await api.prices(s), x = [...p.early, ...p.day.map(d => d.c)], n = x.length; if (n < 201) continue; const avg = (e) => mean(x.slice(e - 200, e)), a = avg(n), b = avg(n - 1), up = x[n - 1] >= a, was = x[n - 2] >= b; if (up !== was) out[s] = [up ? 1 : -1, a]; } catch { }
  return out;
}
function homeMine(cross) {
  const syms = homeSyms(), hold = (store.get('holdings', null) || []).filter(h => h && BY[h.s] && h.q > 0), sample0 = store.get('watch', null) === null && !hold.length;
  if (!syms.length || homeSt.add) {
    return `<div class="home-add"><h2>${syms.length ? 'Add stocks' : 'See what matters for your own stocks'}</h2><p class="mute">${syms.length ? 'They go to your watchlist, saved in this browser.' : 'Add the companies you own or follow. This page then shows their results, big trades, filings and price moves, most important first. It is saved in this browser, with no sign-up.'}</p><div class="find big" id="homeadd"></div>
      <div class="home-chips"><span class="mute">Quick add</span>${S.filter(o => !watch.includes(o.s)).slice(0, 8).map(o => `<button class="btn" data-home-quick="${esc(o.s)}">${esc(o.s)}</button>`).join('')}</div>
      <details><summary>Paste a list</summary><label for="homelist">Names or symbols, separated by commas or new lines</label><textarea id="homelist" rows="3" placeholder="INFY, HUL, Tata Steel"></textarea><button class="btn go" data-home-paste="1">Add these</button><p class="note" id="homelistmsg" aria-live="polite"></p></details>${syms.length ? `<p><button class="link" data-home-add="">Done. ${syms.length === 1 ? '1 stock' : syms.length + ' stocks'} on your list</button></p>` : ''}</div>`;
  }
  const rows = syms.map(s => BY[s]), mv = [...rows].sort((a, b) => Math.abs(b.chg ?? -1) - Math.abs(a.chg ?? -1)), up = rows.filter(o => o.chg > 0).length, dn = rows.filter(o => o.chg < 0).length, ev = homeEvents(syms, cross), show = homeSt.ev ? ev.slice(0, 60) : ev.slice(0, 8);
  let gain = 0, base = 0; hold.forEach(h => { const o = BY[h.s]; if (o.px && o.chg != null) { const was = o.px / (1 + o.chg / 100); gain += (o.px - was) * h.q; base += was * h.q; } });
  const Q = Object.fromEntries(hold.map(h => [h.s, h.q])), mine = base && mv.slice(0, 8).filter(o => Q[o.s]).length > 3;
  return `<div class="head home-head"><h2>Your stocks</h2><small>${up} rose, ${dn} fell${base ? `. Holdings <b class="${cls(gain)}">${gain < 0 ? '−' : '+'}Rs ${inr(Math.abs(gain))} (${pct(gain / base * 100, 2)})</b> in the last session` : ''}</small><div class="seg"><button data-home-add="1">Add stocks</button></div></div>
    ${sample0 ? '<p class="home-hint">These three are examples. <button class="link" data-home-add="1">Add your own stocks</button></p>' : ''}
    <div class="home-mine"><div>${homeX ? (show.length ? `<ul class="home-ev">${show.map(e => `<li><a class="co" href="${href(e.s, e.tab)}" title="${esc(BY[e.s].n)}, open ${esc(TABS[e.tab])}">${esc(BY[e.s].s)}</a><span>${e.html}</span><small>${e.next ? 'Coming up' : day(e.d.slice(0, 10))}</small></li>`).join('')}</ul>${ev.length > 8 ? `<button class="link" data-home-ev="${homeSt.ev ? '' : 1}">${homeSt.ev ? 'Show fewer' : `Show all ${ev.length}`}</button>` : ''}` : '<p class="mute" style="padding:12px 0">Nothing unusual. No filings, big trades, results or sharp price moves for your stocks in the latest saved data.</p>') : '<p class="mute" style="padding:12px 0">Checking filings, trades and results…</p>'}</div>
    <div><table class="home-t home-fix"><thead><tr><th>Biggest moves first</th><th>Price</th><th>Day</th>${mine ? '<th>Yours, Rs</th>' : '<th>1 month</th>'}</tr></thead><tbody>${mv.slice(0, 8).map(o => `<tr><td>${homeName(o.s)}</td><td>${inr(o.px, 2)}</td><td>${cell(o, 'chg')}</td><td>${mine ? Q[o.s] && o.chg != null ? `<span class="${cls(o.chg)}">${o.chg < 0 ? '−' : '+'}${inr(Math.abs(o.px - o.px / (1 + o.chg / 100)) * Q[o.s])}</span>` : '–' : cell(o, 'r1m')}</td></tr>`).join('')}</tbody></table>${mv.length > 8 ? `<p class="note"><a href="#watchlist">All ${mv.length} stocks</a></p>` : ''}</div></div>`;
}

/* ---------- the market ---------- */
function homeMarket() {
  const k = homeSt.per, live = S.filter(o => !o.thin && o.mc), a = live.filter(o => o[k] != null), up = a.filter(o => o[k] > 0).length, dn = a.filter(o => o[k] < 0).length, flat = a.length - up - dn, hi = live.filter(o => o.offhi != null && o.offhi >= -1).length, lo = live.filter(o => o.lo && o.px / o.lo <= 1.01).length, over = live.filter(o => o.v200 != null), ab = over.filter(o => o.v200 > 0).length;
  // Value now against value at the start, so each company counts by its size at the start
  const sec = SEC().map(s => { const g = a.filter(o => o.sec === s), was = g.reduce((t, o) => t + o.mc / (1 + o[k] / 100), 0); return g.length > 7 && s !== 'Unclassified' && { s, n: g.length, v: (g.reduce((t, o) => t + o.mc, 0) / was - 1) * 100 }; }).filter(Boolean).sort((x, y) => y.v - x.v), mx = Math.max(...sec.map(x => Math.abs(x.v))) || 1;
  const pool = a.filter(o => homeSt.size ? o.size === homeSt.size : o.mc >= 1000), mov = d => [...pool].sort((x, y) => (y[k] - x[k]) * d).filter(o => o[k] * d > 0).slice(0, 11), tab = (t, r) => `<div><table class="home-t"><thead><tr><th>${t}</th><th>Price</th><th>${HOME_PER[k][0]}</th></tr></thead><tbody>${r.map(o => `<tr><td>${homeName(o.s)}</td><td>${inr(o.px, 2)}</td><td>${cell(o, k)}</td></tr>`).join('') || '<tr><td colspan="3">None</td></tr>'}</tbody></table></div>`;
  const w = v => (v / (a.length || 1) * 100).toFixed(1);
  return `<div class="head home-head"><h2>The market</h2><small>${stamp()}</small><div class="seg" role="group" aria-label="Period">${homeSeg('per', Object.entries(HOME_PER).map(([v, x]) => [v, x[0]]), k)}</div></div>
    <div class="home-breadth"><div class="home-bar" role="img" aria-label="${inr(up)} stocks rose, ${inr(flat)} did not change and ${inr(dn)} fell"><i style="width:${w(up)}%;background:var(--up)"></i><i style="width:${w(flat)}%;background:var(--rule)"></i><i style="width:${w(dn)}%;background:var(--red)"></i></div>
    <p><b class="up">${inr(up)} rose</b> and <b class="dn">${inr(dn)} fell</b> ${HOME_PER[k][1]}. <b>${inr(hi)}</b> within 1% of a 52-week high, <b>${inr(lo)}</b> within 1% of a low. <b>${over.length ? Math.round(ab / over.length * 100) : '–'}%</b> are above their 200-day average.</p></div>
    <div class="home-mkt"><div><div class="seg home-size" role="group" aria-label="Company size">${homeSeg('size', [['', 'All sizes'], ['Large', 'Large'], ['Mid', 'Mid'], ['Small', 'Small'], ['Micro', 'Very small']], homeSt.size)}</div><div class="home-duo">${tab('Biggest gainers', mov(1))}${tab('Biggest losers', mov(-1))}</div><p class="note">${homeSt.size ? '' : 'Companies above Rs 1,000 crore in market cap. '}Stocks that trade under Rs 1 crore a day are left out everywhere in this section.</p></div>
    <div><h3 class="home-h3">Sectors, ${HOME_PER[k][0].toLowerCase()}</h3><div class="home-secs">${sec.map(x => `<a href="#stocks" data-sec="${esc(x.s)}" title="${esc(x.s)}, ${x.n} companies"><span>${esc(x.s)}</span><span class="home-tr"><i style="width:${Math.abs(x.v) / mx * 50}%;${x.v < 0 ? 'right' : 'left'}:50%;background:${x.v < 0 ? 'var(--red)' : 'var(--up)'}"></i></span><em class="${cls(x.v)}">${pct(x.v)}</em></a>`).join('')}</div><p class="note">Bigger companies count for more.</p></div></div>`;
}
function homeList() {
  const k = homeSt.list, live = S.filter(o => !o.thin && o.mc >= 500), r = (k === 'vr' ? live.filter(o => o.vr >= 2).sort((a, b) => b.vr - a.vr) : k === 'hi' ? live.filter(o => o.offhi != null && o.offhi >= -1).sort((a, b) => b.mc - a.mc) : live.filter(o => o.lo && o.px / o.lo <= 1.01).sort((a, b) => b.mc - a.mc)), T = { vr: ['Volume', o => inr(o.vr, 1) + ' times'], hi: ['52-week high', o => inr(o.hi, 2)], lo: ['52-week low', o => inr(o.lo, 2)] }[k];
  return `<div class="head home-head"><h2>Worth a look</h2><div class="seg" role="group" aria-label="List">${homeSeg('list', [['vr', 'Unusual volume'], ['hi', 'Near 52-week high'], ['lo', 'Near 52-week low']], k)}</div></div><div class="scroll"><table class="home-t"><thead><tr><th>${r.length === 1 ? '1 company' : inr(r.length) + ' companies'}</th><th>Price</th><th>Day</th><th>${T[0]}</th><th>Traded a day, Rs crore</th></tr></thead><tbody>${r.slice(0, 8).map(o => `<tr><td>${homeName(o.s, 'chart')}</td><td>${inr(o.px, 2)}</td><td>${cell(o, 'chg')}</td><td>${T[1](o)}</td><td>${cell(o, 'tov')}</td></tr>`).join('') || '<tr><td colspan="5">None in the last session.</td></tr>'}</tbody></table></div><p class="note">${k === 'vr' ? 'Shares traded in the last session against the 20-session average.' : 'Within 1% of the highest or lowest price in a year. Largest companies first.'} Market cap above Rs 500 crore.</p>`;
}
const homeAsOf = d => d ? `Checked ${day(d.fetched.slice(0, 10))}${homeAge(d.fetched) > 4 ? `, ${homeAge(d.fetched)} days ago` : ''}.` : '';
function homeResults() {
  const X = homeX.results; if (!X) return '<h2>Latest results</h2><p class="mute">The results list did not load. Company pages still show every filed result.</p>';
  const newest = new Set(), r = X.rows.filter(x => BY[x[1]] && !newest.has(x[1]) && newest.add(x[1]) && (!homeSt.big || BY[x[1]].mc >= 1000)).slice(0, 12), num = v => v == null ? '–' : inr(v, Math.abs(v) < 100 ? 1 : 0);
  return `<div class="head home-head"><h2>Latest results filed</h2><div class="seg" role="group" aria-label="Company size">${homeSeg('big', [['1', 'Above Rs 1,000 crore'], ['', 'All']], homeSt.big ? '1' : '')}</div></div><div class="scroll"><table class="home-t"><thead><tr><th>Company</th><th>Filed</th><th>Quarter</th><th>Sales</th><th>Change</th><th>Profit</th><th>Change</th></tr></thead><tbody>${r.map(x => { const p = x[5] ?? x[4], [s, sc] = homeGrowth(x[3], x[6]), [g, gc] = homeGrowth(p, x[8] ?? x[7]); return `<tr><td>${homeName(x[1], 'financials')}</td><td>${day(x[0])}</td><td>${esc(x[2])}</td><td>${num(x[3])}</td><td class="${sc}">${s}</td><td>${num(p)}</td><td class="${gc}">${g}</td></tr>`; }).join('') || '<tr><td colspan="7">No results filed recently.</td></tr>'}</tbody></table></div><p class="note">Rs crore, against the same quarter a year earlier. Profit leaves out one-time items at an assumed 25% tax. A dash means no year-ago figure is on file. ${homeAsOf(X)}</p>`;
}
function homeComing() {
  const X = homeX.actions; if (!X) return '<h2>Coming up</h2><p class="mute">The dates did not load.</p>'; const f = homeSt.act, T = { '': () => 1, r: k => k === 'Results', d: k => /^Dividend/.test(k), s: k => /^(Split|Bonus|Buyback|Rights|Demerger)/.test(k) }, all = homeDates().filter(r => T[f](r[2])), by = {}; all.sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : (BY[b[1]].mc || 0) - (BY[a[1]].mc || 0)); all.forEach(r => (by[r[0]] ||= []).push(r));
  const SAYS = { Results: 'results', Dividend: 'ex-dividend', Split: 'split', Bonus: 'bonus', Buyback: 'buyback', Rights: 'rights issue', Demerger: 'demerger' }, tag = k => SAYS[k] || 'board to consider ' + k.replace(' meeting', '').toLowerCase(), amt = r => r[2] === 'Dividend' ? (m => m.length ? ` Rs ${m.reduce((a, b) => a + +b[1], 0)}` : '')([...r[3].matchAll(/R[se]\.?\s*([\d.]+\d|\d+)/g)]) : r[2] === 'Bonus' ? ' ' + (r[3].match(/\d+\s*:\s*\d+/) || [''])[0] : '';
  return `<div class="head home-head"><h2>Coming up</h2><div class="seg" role="group" aria-label="Kind of date">${homeSeg('act', [['', 'All'], ['r', 'Results'], ['d', 'Dividends'], ['s', 'Splits, bonuses, buybacks']], f)}</div></div>${all.length ? `<dl class="home-dates">${Object.entries(by).slice(0, homeSt.actAll ? 99 : 6).map(([d, a]) => `<dt>${day(d)}</dt><dd>${a.map(r => `<span>${homeName(r[1], r[2] === 'Results' ? 'financials' : 'news')} <small>${esc(tag(r[2]) + amt(r))}</small></span>`).join('')}</dd>`).join('')}</dl>${Object.keys(by).length > 6 ? `<button class="link" data-home-actall="${homeSt.actAll ? '' : 1}">${homeSt.actAll ? 'Show fewer dates' : `Show all ${Object.keys(by).length} dates`}</button>` : ''}` : '<p class="mute">No dates of this kind in the saved list.</p>'}<p class="note">Dates companies have told NSE so far. To get a dividend you must own the share before its ex-dividend date. ${homeAsOf(X)}</p>`;
}
function homeFeed() {
  const X = homeFresh(homeX.feed), mine = new Set(homeSyms()); if (!X) return `<h2>Latest filings</h2><ul class="home-feed">${MK.feed.filter(f => BY[f[1]]).slice(0, 12).map(f => `<li><small>${day(f[0])}</small>${homeName(f[1], 'news')} ${link(f[4], f[3])}</li>`).join('')}</ul>`;
  // Without a filter, larger and traded companies only, so the list is worth reading
  const r = X.rows.filter(x => BY[x[1]] && (homeSt.mine ? mine.has(x[1]) : BY[x[1]].mc >= 1000 && (homeSt.feed || !BY[x[1]].thin)) && (homeSt.feed ? x[2] === homeSt.feed : homeSt.mine || !/people|trouble/.test(x[2]))), n = 12 + homeSt.more;
  return `<div class="head home-head"><h2>Latest filings</h2><label class="tick"><input type="checkbox" data-home-mine ${homeSt.mine ? 'checked' : ''}>Only my stocks</label></div><div class="seg home-types" role="group" aria-label="Type of filing">${homeSeg('feed', [['', 'All'], ...Object.entries(HOME_TYPES)], homeSt.feed)}</div>${r.length ? `<ul class="home-feed">${r.slice(0, n).map(x => `<li><small>${day(x[0].slice(0, 10))}, ${x[0].slice(11)}</small>${homeName(x[1], 'news')} ${link(homeLink(x[4]), x[3])}</li>`).join('')}</ul>${r.length > n ? `<button class="link" data-home-more="1">Show more, ${inr(r.length - n)} left</button>` : ''}` : `<p class="mute" style="padding:12px 0">No filings of this kind in these two weeks${homeSt.mine ? ' from your stocks' : ''}.</p>`}<p class="note">${homeSt.mine ? `The 14 days to ${day(X.fetched.slice(0, 10))}.` : `The 14 days to ${day(X.fetched.slice(0, 10))}, companies above Rs 1,000 crore.${homeSt.feed ? '' : ' Management changes and legal notices show under their own buttons.'}`} ${homeAsOf(X)}</p>`;
}
function homeDeals() {
  const X = homeFresh(homeX.deals), r = (X?.rows || MK.deals).filter(d => BY[d[0]]).slice().sort((a, b) => b[7] - a[7]).slice(0, 10);
  return `<div class="head home-head"><h2>Largest big trades</h2></div><ul class="home-feed">${r.map(d => `<li><small>${day(d[1])}</small>${homeName(d[0], 'ownership')}<br>${esc(d[2])} <span class="${d[4] === 'Buy' ? 'up">bought' : 'dn">sold'}</span> Rs ${inr(d[7])} crore at ${inr(d[6], 2)}</li>`).join('')}</ul><p class="note">Bulk and block deals of the last ${X ? '10' : '7'} days. ${X ? 'Buyers who sold the same amount the same day are left out. ' + homeAsOf(X) : ''}</p>`;
}
const homePut = (id, h) => { const e = document.getElementById(id); if (e) { e.innerHTML = h; edges(); } };
const homeMineDraw = async () => { homePut('home-mine', homeMine(homeMineDraw.x)); if ($('#homeadd')) { homeFinder($('#homeadd'), 'Add a company', o => { homeAdd([o.s]); $('#homeadd-q')?.focus(); }); return; } const s = homeSyms(), k = s.join(); if (homeX && homeMineDraw.k !== k) { homeMineDraw.k = k; homeMineDraw.x = await homeCross(s); if (Object.keys(homeMineDraw.x).length && !homeSt.add) homePut('home-mine', homeMine(homeMineDraw.x)); } };
function homeAdd(list) { homeSt.add = true; const had = store.get('watch', null) === null && !homeSt.kept ? [] : watch; homeSt.kept = true; watch = [...new Set([...list, ...had])]; store.set('watch', watch); strip(); homeMineDraw(); }
function homeMount() {
  const r = $('#homeroot'); if (!r || r.dataset.on) return; r.dataset.on = 1; homeFinder($('#homefind'), 'Company, symbol, sector or page'); homeMineDraw();
  // Lists arrive after the first paint
  setTimeout(() => homeFiles().then(() => { if (!r.isConnected) return; if (!homeSt.add) homeMineDraw(); homePut('home-res', homeResults()); homePut('home-act', homeComing()); homePut('home-feed', homeFeed()); homePut('home-deals', homeDeals()); }), 0);
}
Object.assign(P, {
  home() {
    homeSt.add = false; const rec = homeRecent().slice(0, 6), wait = '<p class="mute">Loading…</p>';
    redraw.push(homeMount); plot('nf', lineChart, { labels: MK.days.map(d => `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6)}`), h: 268, area: true, tag: true, xfmt: mon, fmt: v => inr(v), series: [{ name: 'Nifty 50', color: 'var(--c1)', data: MK.nifty.day }] });
    return `<div id="homeroot"><div class="hero home-hero"><div><h1>Search any stock on NSE</h1><div class="find big" id="homefind"></div><p class="note">${rec.length ? `Recent: ${rec.map(s => `<a href="${href(s)}">${esc(s)}</a>`).join(', ')}` : `${inr(S.length)} companies. Old names and short forms work too, such as HUL or Zomato.`}</p></div>
      <div class="idx">${MK.indices.map(x => `<div><small>${esc(x[0])}</small><b>${inr(x[1], 0)}</b><span class="${cls(x[2])}">${x[2] == null ? 'earlier close' : pct(x[2], 2)}</span></div>`).join('')}</div></div>
    <section id="home-mine"></section><section id="home-mkt">${homeMarket()}</section>
    <section class="home-two"><div id="home-list">${homeList()}</div><div><div class="head home-head"><h2>Nifty 50, one year</h2></div><div id="nf"></div></div></section>
    <section class="home-two"><div id="home-res">${wait}</div><div id="home-act">${wait}</div></section>
    <section class="home-two"><div id="home-feed">${wait}</div><div id="home-deals">${wait}</div></section>
    <section><div class="head home-head"><h2>Ready-made screens</h2><a href="#screener">Build your own</a></div><div class="home-screens">${Object.entries(SCREENS).map(([n, [d, r]]) => `<a href="#screener" data-screen="${esc(n)}" title="${esc(d)}">${esc(n)} <small>${S.filter(o => !o.thin && pass(o, r)).length}</small></a>`).join('')}</div></section></div>`;
  }
});
/* Buttons on the home page redraw only their own part and keep the focus */
view.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const at = Object.keys(b.dataset).find(k => k.startsWith('home')); if (!at) return; const v = b.dataset[at], k = at.slice(4).toLowerCase(), back = () => document.querySelector(`[data-home-${k}="${CSS.escape(v)}"]`)?.focus({ preventScroll: true });
  if (k === 'per' || k === 'size') { homeSt[k] = v; homePut('home-mkt', homeMarket()); back(); } else if (k === 'list') { homeSt.list = v; homePut('home-list', homeList()); back(); }
  else if (k === 'big') { homeSt.big = !!v; homePut('home-res', homeResults()); back(); } else if (k === 'act' || k === 'actall') { if (k === 'act') homeSt.act = v; else homeSt.actAll = !!v; homePut('home-act', homeComing()); k === 'act' ? back() : $('[data-home-actall]')?.focus({ preventScroll: true }); }
  else if (k === 'feed') { homeSt.feed = v; homeSt.more = 0; homePut('home-feed', homeFeed()); back(); } else if (k === 'more') { homeSt.more += 20; homePut('home-feed', homeFeed()); $('[data-home-more]')?.focus({ preventScroll: true }); }
  else if (k === 'ev') { homeSt.ev = !!v; homeMineDraw(); $('[data-home-ev]')?.focus({ preventScroll: true }); } else if (k === 'add') { homeSt.add = !!v; homeMineDraw(); v ? $('#homeadd-q')?.focus() : $('[data-home-add]')?.focus({ preventScroll: true }); }
  else if (k === 'quick') { homeAdd([v]); $('[data-home-quick]')?.focus({ preventScroll: true }); }
  else if (k === 'paste') { const t = $('#homelist').value.split(/[,;\n]+/).map(x => x.trim()).filter(Boolean).slice(0, 200), ok = [], no = []; t.forEach(x => { const r = BY[x.toUpperCase()] ? [2000, BY[x.toUpperCase()]] : homeCompanies(x, 1)[0]; r && r[0] > 900 ? ok.push(r[1].s) : no.push(x); }); if (ok.length) homeAdd(ok); const d = $('.home-add details'), m = $('#homelistmsg'); if (d) d.open = true; if (m) m.textContent = `${ok.length ? `Added ${[...new Set(ok)].join(', ')}. ` : ''}${no.length ? `Not sure about: ${no.join(', ')}. Search for ${no.length === 1 ? 'it' : 'them'} above.` : ''}` || 'Type at least one name.'; if (no.length) $('#homelist').value = no.join(', '); }
});
view.addEventListener('change', e => { if (e.target.dataset.homeMine !== undefined) { homeSt.mine = e.target.checked; homeSt.more = 0; homePut('home-feed', homeFeed()); $('[data-home-mine]')?.focus({ preventScroll: true }); } });
