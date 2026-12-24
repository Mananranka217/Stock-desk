/* COMPANY OVERVIEW tab. Extra data sits in xdata/overview:
   eNN.json  a year of price-relevant filings and deals (most traded companies)
   vNN.json  earnings and book value per share with the date each became known
   sector.json  the middle daily move of each sector, and what the files cover
   All price arithmetic happens here, in the browser. */
const ovwDir = 'xdata/overview/', ovwStore = {}, ovwUi = { val: '', more: false, on: 0 };
let ovwSec = null;
const ovwLoad = async s => {
  const h = api._hash(s), get = f => ovwStore[f] ||= api._json(ovwDir + f).catch(() => null), [e, v, m] = await Promise.all([get(`e${h}.json`), get(`v${h}.json`), get('sector.json')]);
  ovwSec = m; return ovwStore['#' + s] = { ev: e?.[s] || null, val: v?.[s] || null, off: !v };
};
const ovwDate = (d, y = true) => new Date(d + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', ...(y ? { year: 'numeric' } : {}) });
const ovwTime = t => { const h = Math.floor(t / 100), m = t % 100; return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };
const ovwInc = (o, c) => c.type === 'BANKING' ? 'Interest income' : /^(LI|GI)$/.test(c.type) ? 'Premium' : o.fin ? 'Income' : 'Sales';
const ovwNum = v => v == null ? '–' : Math.abs(v) < .05 ? '0' : (v < 0 ? '−' : '') + inr(Math.abs(v), Math.abs(v) < 100 ? 1 : 0);

/* ---------- why it moved ----------
   A day counts when the move left after the sector's own move is at least 3 normal days in size and 3%. */
const OVW_W = { results: 10, news: 8, merger: 8, trouble: 8, deal: 7, sale: 7, order: 7, capital: 7, money: 7, licence: 6, legal: 5, update: 6, plant: 5, agreement: 4, people: 5, rating: 4, dividend: 3, press: 2.5, blank: 2.2, other: 2 };
const OVW_K = { results: 'Results', news: 'News query', merger: 'Merger', trouble: 'Default or fraud', deal: 'Acquisition', sale: 'Sale', order: 'Order', capital: 'Buyback or bonus', money: 'Share sale', licence: 'Approval', legal: 'Legal', update: 'Business update', plant: 'Plant', agreement: 'Agreement', people: 'Management', rating: 'Rating', dividend: 'Dividend', press: 'Press release', other: 'Update', blank: 'Topic not stated', ex: 'Ex-date', block: 'Block deal', bulk: 'Bulk deal' };
/* Large and mid-sized companies are measured against the other large ones in the sector */
const ovwKey = (o, sec) => o.rk <= sec?.big && sec.sec[o.sec + '|big'] ? o.sec + '|big' : o.sec;
function ovwDays(o, D, sec, mk) {
  const at = Object.fromEntries(mk.days.map((d, i) => [d, i])), sd = sec ? Object.fromEntries(sec.days.map((d, i) => [d, i])) : {}, sr = sec?.sec[ovwKey(o, sec)], key = d => d.replace(/-/g, ''), out = [];
  for (let i = 1; i < D.length; i++) {
    if (!mk.closed && i === D.length - 1) break;
    const a = at[key(D[i - 1].d)], b = at[key(D[i].d)]; if (a == null || b == null || !D[i - 1].c) continue;
    const r = (D[i].c / D[i - 1].c - 1) * 100, nf = (mk.nifty.day[b] / mk.nifty.day[a] - 1) * 100; let sc = null;
    if (sr) { let g = 1, ok = true; for (let j = a + 1; j <= b; j++) { const v = sr[sd[mk.days[j]]]; if (v == null) { ok = false; break; } g *= 1 + v / 100; } if (ok) sc = (g - 1) * 100; }
    out.push({ i, d: D[i].d, p: D[i - 1].d, gap: b - a, r, nf, sc, x: r - (sc ?? nf) });
  }
  return out;
}
/* Everything on file close to one session. when: 0 same day or since the last close, 1 later, 2 the day before */
/* A filing the day before or after counts in full only if it is the kind that moves prices on its own */
const OVW_LOOSE = new Set(['results', 'news', 'merger', 'money', 'trouble', 'order']);
function ovwNear(m, D, rows, deals, acts) {
  const prev = D[m.i - 1].d, before = D[m.i - 2]?.d, next = D[m.i + 1]?.d, hits = [];
  for (const r of rows) {
    const [d, t, k] = r; let w = -1;
    if ((d === m.d && t <= 1530) || (d === prev && t > 1530) || (d > prev && d < m.d)) w = 0; else if (d === m.d || (d > m.d && (!next || d < next)) || (d === next && t <= 1530)) w = 1; else if ((d === prev && t <= 1530) || (before && d === before && t > 1530) || (before && d > before && d < prev)) w = 2;
    if (w >= 0) hits.push({ w, k, r, s: OVW_W[k] * (!w ? 1 : OVW_LOOSE.has(k) && !(k === 'news' && w === 2) ? .45 : .3) });
  }
  for (const [d, t] of acts) if (d === m.d || (d > prev && d < m.d)) { const big = /demerg|bonus|split|sub-?division|rights|arrangement/i.test(t); hits.push({ w: 0, k: 'ex', r: [d, 900, 'ex', t], s: big ? 12 : 1.5 }); }
  for (const x of deals) if (x.d === m.d || x.d === prev || x.d === next) hits.push({ w: x.d === m.d ? 0 : x.d > m.d ? 1 : 2, k: x.k, r: [x.d, 1530, x.k, x], s: (x.d === m.d ? 6.5 : 2.5) * (x.pc >= .5 || x.cr >= 100 ? 1 : .5) });
  return hits.sort((a, b) => b.s - a.s);
}
function ovwMoves(o, c, D, dat, sec, mk) {
  const all = ovwDays(o, D, sec, mk); if (all.length < 60) return { few: all.length };
  const xs = all.map(m => m.x), mid = median(xs), usual = Math.max(.4, 1.4826 * median(xs.map(v => Math.abs(v - mid)))), min = Math.max(3, 3 * usual);
  const full = !!dat?.ev, rows = full ? dat.ev.e : (c.ann || []).filter(a => !/investor meet|newspaper|trading window/i.test(a[1])).map(a => [a[0], 1200, 'other', a[2], a[3], 1]), capped = !full && c.ann?.length >= 10 ? c.ann[c.ann.length - 1][0] : '', from = full ? sec?.from : !sec ? '9999' : capped > sec.short ? capped : sec.short;
  const deals = full ? dat.ev.d.map(x => ({ d: x[0], k: x[1], n: x[2], b: x[3] > 0, cr: x[4], pc: x[5] })) : (c.deals || []).map(x => ({ d: x[0], k: x[2].toLowerCase(), n: x[1], b: x[3] === 'Buy', cr: x[6], pc: o.mc ? x[6] / o.mc * 100 : 0 }));
  const newest = c.ann?.length && c.ann[0][0] > sec?.to ? c.ann[0][0] : sec?.to || '', last = full ? rows.concat((c.ann || []).filter(a => a[0] > sec.to).map(a => [a[0], 1200, 'other', a[2], a[3], 1])) : rows, big = [];
  for (const m of all.filter(m => Math.abs(m.x) >= min && m.r * m.x > 0 && Math.abs(m.r) >= Math.max(2, Math.abs(m.x) * .6)).sort((a, b) => Math.abs(b.x) - Math.abs(a.x))) if (big.length < 8 && !big.some(b => Math.abs(b.i - m.i) < 2)) big.push(m);
  const nearBig = new Set(big.flatMap(m => [m.i - 1, m.i, m.i + 1])), quiet = all.filter(m => !nearBig.has(m.i) && Math.abs(m.x) < usual && m.i > 1);
  big.forEach(m => { m.hits = ovwNear(m, D, last, deals, c.act || []); const next = D[m.i + 1]?.d; m.known = !!newest && m.p >= from && m.d <= newest; m.open = m.known && (!next || next > newest || next === newest && !full); });
  const strong = h => h.some(x => x.w === 0 && x.s >= 4), chance = full && quiet.length > 40 ? Math.round(quiet.filter(m => strong(ovwNear(m, D, last, deals, []))).length / quiet.length * 100) : null;
  big.sort((a, b) => a.i - b.i).forEach((m, i) => m.n = i + 1);
  return { big, usual, min, full, from, chance, to: newest };
}
function ovwHit(h, m, o) {
  const [d, t, k, x, file] = h.r, plain = k !== 'results' && h.r[5], u = file ? (/^https:/.test(file) ? file : 'https://nsearchives.nseindia.in/corporate/' + file) : '';
  if (k === 'ex') { const paid = [...x.matchAll(/R[se]\.?\s*([\d.]*\d)/gi)].reduce((s, v) => s + +v[1], 0), div = /dividend|distribution/i.test(x) && paid; return `From this day the shares traded ${div ? `without the dividend of Rs ${inr(paid, paid % 1 ? 2 : 0)}` : 'after this change'}: ${esc(x)}.${/demerg/i.test(x) ? ' The older prices here are not adjusted for the demerger, so this is not a real loss of value.' : ''}`; }
  if (k === 'bulk' || k === 'block') return `${d === m.d ? 'Same day' : d > m.d ? 'The next session' : 'The session before'}, a ${k} deal: ${esc(x.n)} ${x.b ? 'bought' : 'sold'} shares worth Rs ${ovwNum(x.cr)} crore${x.pc >= .05 ? `, ${inr(x.pc, 1)}% of the company` : ''}.`;
  const tm = plain ? '' : ', ' + ovwTime(t), when = d === m.d ? (plain || t <= 1530 ? `Same day${tm}` : `Same day, but after trading closed${tm}`) : d === m.p && t > 1530 ? (new Date(m.d) - new Date(d) < 9e7 ? `The evening before${tm}` : `After the previous close, ${ovwDate(d, false)}${tm}`) : d > m.p && d < m.d ? `${ovwDate(d, false)}, while the market was shut` : `${d < m.d ? 'Before' : 'After'} the move, ${ovwDate(d, false)}${tm}`;
  let say = x; if (k === 'results') { const [rv, pf] = [h.r[5], h.r[6]]; say = `Results for the ${x} quarter`; say += rv == null && pf == null ? '' : `. On a year ago, ${[rv != null && `${ovwInc(o, cur.c).toLowerCase()} ${pct(rv, 0)}`, pf != null && (pf === 'l' ? 'still a loss' : pf === 'tl' ? 'profit turned to loss' : pf === 'tp' ? 'loss turned to profit' : pf > 400 ? `profit without one-offs over ${Math.floor(pf / 100 + 1)} times` : `profit without one-offs ${pct(pf, 0)}`)].filter(Boolean).join(', ')}`; const [a, ...b] = say.split('. '); return `${when}: ${u ? link(u, a) : esc(a)}${b.length ? '. ' + esc(b.join('. ')) : ''}`; }
  return `${when}: ${u ? link(u, say) : esc(say)}`;
}
function ovwMovesHtml(o, c, D, dat) {
  const m = ovwNow = ovwMoves(o, c, D, dat, ovwSec, MK);
  if (m.few != null) return `<h2>Why it moved</h2><p>Only ${m.few} trading days are on file, too few to know what a normal day looks like for this stock.</p>`;
  const list = ovwUi.more ? m.big : [...m.big].sort((a, b) => Math.abs(b.x) - Math.abs(a.x)).slice(0, 4).sort((a, b) => a.n - b.n), sn = ovwSec?.sec[ovwKey(o, ovwSec)];
  return `<h2>Why it moved</h2><p class="note">${m.big.length ? `The largest one-day moves in a year after taking out the ${sn ? 'sector' : 'Nifty'} move. A normal day for this stock is about ${inr(m.usual, 1)}%.` : `No day in the past year stood out. A normal day is about ${inr(m.usual, 1)}%, and only moves of ${inr(m.min, 1)}% or more against the sector are marked.`}</p>
  <ol class="ovw-moves">${list.map(x => { const h = x.hits, top = h[0], also = h.slice(1).filter(y => y.s >= 4 && y.k !== top.k && y.w === 0).slice(0, 1); return `<li data-ovw-li="${x.n}" class="${ovwUi.on === x.n ? 'on' : ''}"><button data-ovw-mark="${x.n}" aria-label="Show move ${x.n} on the chart">${x.n}</button><div><b class="${cls(x.r)}">${pct(x.r)}</b> <span>${ovwDate(x.d)}</span> <small>${x.sc != null ? `sector ${pct(x.sc)}` : `Nifty ${pct(x.nf)}`}${x.gap > 1 ? `, after ${x.gap - 1} day${x.gap > 2 ? 's' : ''} without trades` : ''}</small><p>${top ? `<span class="ovw-k">${top.s < 3 && top.k !== 'ex' && top.k !== 'blank' ? 'Only a minor notice' : OVW_K[top.k]}</span> ${ovwHit(top, x, o)}${x.known ? '' : ` <small style="margin:0">(The filing list does not cover this date.)</small>`}${also.map(y => `<br><span class="ovw-k">${OVW_K[y.k]}</span> ${ovwHit(y, x, o)}`).join('')}` : x.known ? (x.open ? `No price-relevant filing found up to ${ovwDate(m.to)}, when the list was last loaded.` : 'No price-relevant filing found from the day before to the day after.') : `Not checked: ${x.d <= m.to || !m.to ? (m.from < '9' ? `the filing list for this company starts on ${ovwDate(m.from)}` : 'the filing list did not load') : `the filing list stops at ${ovwDate(m.to)}`}.`}</p></div></li>`; }).join('')}</ol>
  ${m.big.length > 4 ? `<button class="link" data-ovw-more="1" aria-expanded="${ovwUi.more}">${ovwUi.more ? 'Show fewer' : `Show all ${m.big.length} moves`}</button>` : ''}
  ${m.big.length ? `<details class="ovw-how"><summary>How to read this</summary><p>These filings came out close to the move. That does not prove they caused it. ${m.chance != null ? `This company also had a notable filing on ${m.chance}% of its ordinary, quiet days. ` : ''}${m.full ? `The list covers NSE filings from ${ovwDate(ovwSec.from)} to ${ovwDate(ovwSec.to)}, ${ovwTime(ovwSec.at)}, for ${inr(ovwSec.n)} companies that trade Rs 1 crore or more a day.` : m.from < '9' ? `This company trades less than Rs 1 crore a day, so only its latest filings are on file: from ${ovwDate(m.from)} to ${ovwDate(m.to)}, without the time of day. The year-long list covers ${inr(ovwSec.n)} more-traded companies.` : 'The filing list did not load, so nothing was checked.'} Routine papers such as newspaper copies, meeting schedules, share-option grants and small tax orders are left out. Some bulk and block deals are missing, because the exchange gives out at most 70 at a time. News that never reached the exchange is not included. ${sn ? `The sector figure is the middle move of ${ovwKey(o, ovwSec) !== o.sec ? 'the larger companies' : 'the actively traded companies'} in the sector.` : 'This sector has too few companies, so the Nifty 50 is used.'}</p></details>` : ''}`;
}
let ovwNow = null;
/* Numbered dots sit on the line that lineChart has just drawn, so they follow its scale */
function ovwMark(el, w) {
  const sv = el.querySelector('svg'), p = [...sv.querySelectorAll('path[fill="none"]')][0]; if (!sv || !p || !ovwNow?.big) return;
  const pts = p.getAttribute('d').split(/[ML]/).filter(Boolean).map(s => s.trim().split(' ').map(Number)), used = [], show = ovwUi.more ? ovwNow.big : ovwNow.big.filter(m => document.querySelector(`[data-ovw-li="${m.n}"]`));
  for (const m of show) {
    const i = w.findIndex(q => q.d === m.d), a = pts[i]; if (!a) continue; const up = m.x >= 0; let y = a[1] + (up ? -20 : 20);
    y = Math.max(13, Math.min(sv.clientHeight - 38, y)); while (used.some(u => Math.abs(u[0] - a[0]) < 21 && Math.abs(u[1] - y) < 21)) y += y > 40 && up ? -22 : 22; used.push([a[0], y]);
    sv.insertAdjacentHTML('beforeend', `<g class="ovw-dot${ovwUi.on === m.n ? ' on' : ''}" data-ovw-dot="${m.n}"><line x1="${a[0]}" y1="${a[1]}" x2="${a[0]}" y2="${y}"/><circle cx="${a[0]}" cy="${a[1]}" r="3"/><circle cx="${a[0]}" cy="${y}" r="10.5"/><text x="${a[0]}" y="${y + 4.8}" text-anchor="middle">${m.n}</text></g>`);
  }
}
const ovwPick = (n, go) => { ovwUi.on = ovwUi.on === n && !go ? 0 : n; document.querySelectorAll('[data-ovw-li]').forEach(e => e.classList.toggle('on', +e.dataset.ovwLi === ovwUi.on)); document.querySelectorAll('[data-ovw-dot]').forEach(e => e.classList.toggle('on', +e.dataset.ovwDot === ovwUi.on)); };

/* ---------- valuation against its own past ----------
   Each week's price over the 12-month figure that had been filed by then. */
function ovwVal(o, p, v, k) {
  const a = v?.[k === 'pe' ? 'e' : 'b'], w = p?.week || []; if (!a?.length || v.x || w.length < 105 || (k === 'pe' && !o.pe && !o.loss)) return null;
  const f = o.sf || 1, key = d => +d.replace(/-/g, ''), out = []; let j = -1, loss = 0;
  for (const q of w) { const t = key(q.d); while (j + 1 < a.length && a[j + 1][0] <= t) j++; if (j < 0) continue; const e = a[j][1] / f, x = e > 0 ? q.c / e : null; if (x == null) loss++; out.push({ d: q.d, v: x != null && x <= 300 ? x : null }); }
  const ok = out.map(x => x.v).filter(x => x != null), now = o[k]; if (ok.length < 104 || ok.length < out.length * .6 || now == null) return null;
  const end = ok[ok.length - 1]; if (Math.abs(end / now - 1) > .12) return null;                // the two methods must agree on the latest figure
  const s = [...ok].sort((x, y) => x - y), at = z => s[Math.round(z * (s.length - 1))]; const first = out.findIndex(x => x.v != null);
  return { k, rows: out.slice(first), now, mid: median(ok), lo: at(.25), hi: at(.75), min: s[0], max: s[s.length - 1], below: s.filter(x => x < now).length / s.length * 100, loss, n: ok.length, from: out[first].d, quarterly: k === 'pe' && v.q >= 12 };
}
const ovwSplit = c => (c.act || []).some(a => /demerg/i.test(a[1]));
function ovwValHtml(o, c, p, dat) {
  const pe = ovwVal(o, p, dat?.val, 'pe'), pb = ovwVal(o, p, dat?.val, 'pb'), have = { pe, pb }, k = have[ovwUi.val] ? ovwUi.val : o.fin && pb ? 'pb' : pe ? 'pe' : pb ? 'pb' : null, h = '<h2>Valuation against its own past</h2>', T = { pe: 'P/E without one-offs', pb: 'Price to book' };
  if (!k) return `${h}<p style="margin-top:8px">${dat?.off ? 'The earnings history did not load. Reload the page to try again.' : dat && !dat.val ? 'No earnings history is on file for this company.' : dat?.val?.x ? 'Hidden, because the profit, EPS and number of shares in the filings do not agree with each other.' : (p?.week || []).length < 105 ? 'Hidden, because less than two years of prices are on file.' : 'Hidden, because there are not enough years of profit or book value on file for a fair comparison.'}</p>`;
  const v = have[k], f = x => inr(x, k === 'pb' ? 2 : 1), pos = v.below; ovwUi.shown = v;
  plot('ovw-vc', el => { lineChart(el, { labels: v.rows.map(r => r.d), h: 230, tag: true, xfmt: mon, fmt: (x, t) => inr(x, t || v.max < 10 ? 1 : 0), series: [{ name: T[k], color: 'var(--link)', data: v.rows.map(r => r.v) }, { name: 'Middle value', color: 'var(--mute)', dash: '5 4', width: 1.5, data: v.rows.map(() => v.mid) }] }); const sv = el.firstChild, q = [...sv.querySelectorAll('path[fill="none"]')], n = q[1].getAttribute('d').split(/[ML ]/).filter(Boolean).map(Number), tx = [...sv.querySelectorAll('line')].slice(0, -1), g = [...sv.querySelectorAll('text')].slice(0, tx.length); if (g.length > 1) { const pts = v.rows.map((r, i) => [r.v, i]).filter(r => r[0] != null), all = q[0].getAttribute('d').split(/[ML]/).filter(Boolean).map(s => +s.trim().split(' ')[1]), hi = pts.reduce((a, b, i) => b[0] > pts[a][0] ? i : a, 0), lo = pts.reduce((a, b, i) => b[0] < pts[a][0] ? i : a, 0), y = x => all[hi] + (pts[hi][0] - x) / (pts[hi][0] - pts[lo][0]) * (all[lo] - all[hi]); sv.insertAdjacentHTML('afterbegin', `<rect class="ovw-band" x="4" width="${sv.clientWidth - 62}" y="${y(v.hi)}" height="${Math.max(2, y(v.lo) - y(v.hi))}"/>`); } });
  return `<div class="head" style="margin-bottom:6px">${h}<div class="seg ovw-seg">${['pe', 'pb'].filter(x => have[x]).map(x => `<button data-ovw-val="${x}" aria-pressed="${x === k}">${T[x]}</button>`).join('')}</div></div>
  <p>Now <b>${f(v.now)}</b> times. The middle value since ${mon(v.from)} is <b>${f(v.mid)}</b>, and half the time it was between <b>${f(v.lo)}</b> and <b>${f(v.hi)}</b>. It was lower than now in ${pos < 1 ? 'almost none' : pos > 99 ? 'nearly all' : Math.round(pos) + '%'} of ${v.n} weeks.</p>
  <div id="ovw-vc"></div><p class="note"><i class="ovw-sw"></i>Middle half of all weeks. Lowest ${f(v.min)}, highest ${f(v.max)}. ${k === 'pe' ? `Each week uses profit already filed by then: ${v.quarterly ? 'the last four quarters' : 'the last full year for most weeks, which can make the past look a little dearer for a growing company'}, without one-offs.` : 'Each week uses the last half-year or yearly book value already filed.'} Adjusted for splits and bonuses.${v.loss ? ` ${v.loss} loss-making week${v.loss > 1 ? 's are' : ' is'} left blank.` : ''}${ovwSplit(c) ? ' A demerger took place in the past year, so older values cover a larger company.' : o.jump ? ` Sales jumped in ${o.jump}, possibly a merger, so older values may not compare.` : ''}</p>`;
}

/* ---------- what matters most: one fact each on the business, its money, and the price or owners ---------- */
const ovwRoce = (a, b, c) => { if (!a || !b || a.pbt == null || !(b.eq > 0)) return null; const l = c?.lease ? Math.min(4 * c.lease, b.ofl || 4 * c.lease) : 0, e = b.eq + (b.mi || 0) + (b.debt || 0) + l; return e > 0 ? (a.pbt - (a.exc || 0) + (a.int || 0)) / e * 100 : null; };
function ovwFacts(o, c, val) {
  const out = [], add = (g, w, t, big, h, s) => out.push({ g, w, t, big, h, s }), T = c.ttm, ys = Object.keys(c.a).sort(), sales = ovwInc(o, c), gap = (r, up) => Math.abs(r.at - .5) * 2 * 60;
  const g3 = o.jump >= 'FY24' ? null : rival(o, 's3'), rr = rival(o, 'roce') || rival(o, 'roe'), rk = rival(o, 'roce') ? 'roce' : 'roe', q = c.q['Sep 2026'], q0 = c.q['Sep 2025'];
  if (T && T.adj < 0) add('biz', 100, 'bad', `Rs ${ovwNum(-T.adj)} cr loss`, 'Loses money', `The loss over 12 months, without one-offs, on ${sales.toLowerCase()} of Rs ${ovwNum(T.rev)} crore.`);
  else if (o.loss) add('biz', 90, 'bad', `Rs ${ovwNum(-o.op)} cr loss`, 'Core business loses money', 'That is the operating loss over 12 months. Profit came from other income.');
  if (g3) add('biz', 30 + gap(g3), g3.at > .66 ? 'good' : g3.at < .34 ? 'bad' : '', pct(o.s3) + ' a year', g3.at > .66 ? 'Growing faster than rivals' : g3.at < .34 ? 'Growing slower than rivals' : 'Growing in line with rivals', `${sales} over 3 years. The middle company in its ${g3.n.toLowerCase()} managed ${pct(g3.mid)}.`);
  if (o.qp != null && q?.adj != null && q0?.adj > 0) add('biz', 25 + Math.min(45, Math.abs(o.qp)), o.qp > 0 ? 'good' : 'bad', pct(o.qp), o.qp > 0 ? 'Latest profit is up' : 'Latest profit is down', `Rs ${ovwNum(q.adj)} crore without one-offs in the Sep 2026 quarter, against Rs ${ovwNum(q0.adj)} crore a year before.`);
  if (rr && !(T?.adj < 0)) add('biz', 25 + gap(rr) * .95, rr.at > .66 ? 'good' : rr.at < .34 ? 'bad' : '', M[rk][2](o[rk]), rr.at > .66 ? 'Earns high returns' : rr.at < .34 ? 'Earns low returns' : 'Earns typical returns', `Yearly return on ${rk === 'roce' ? 'all the capital it uses' : "shareholders' money"}. The middle company in its ${rr.n.toLowerCase()} earns ${M[rk][2](rr.mid)}.`);
  if (c.ovwTtm) for (let i = out.length; i--;) if (/profit is|returns/.test(out[i].h)) out.splice(i, 1);
  if (o.one != null && Math.abs(o.one) > 25 && T) add('biz', 62, 'watch', `Rs ${ovwNum(Math.abs(T.exc))} cr`, T.exc > 0 ? 'One-time gains lift profit' : 'One-time losses hide profit', `Reported profit is Rs ${ovwNum(T.own)} crore over 12 months. Without one-offs it is Rs ${ovwNum(T.adj)} crore.`);
  if (o.gnpa != null) add('cash', 70, o.gnpa > 4 ? 'bad' : o.gnpa > 2 ? 'watch' : 'good', o.gnpa + '%', o.gnpa > 2 ? 'Bad loans are high' : 'Bad loans are low', `Share of loans not being repaid on time (gross NPA).${o.nnpa != null ? ` After money set aside it is ${o.nnpa}%.` : ''}`);
  if (o.fin && !o.lend && c.b['Sep 26']?.eq != null && c.b.FY25?.eq > 0) add('cash', 30, '', pct((c.b['Sep 26'].eq / c.b.FY25.eq - 1) * 100), "Shareholders' funds", `Rs ${ovwNum(c.b['Sep 26'].eq)} crore in Sep 2026, against Rs ${ovwNum(c.b.FY25.eq)} crore in Mar 2025.`);
  if (o.lend && o.gnpa == null && c.b['Sep 26']?.adv && c.b.FY25?.adv > 0) add('cash', 40, '', pct((c.b['Sep 26'].adv / c.b.FY25.adv - 1) * 100), 'Loans given', `Rs ${ovwNum(c.b['Sep 26'].adv)} crore in Sep 2026, against Rs ${ovwNum(c.b.FY25.adv)} crore in Mar 2025. No bad-loan figure is on file.`);
  if (!o.fin && c.b && Object.keys(c.b).length) {
    const bk = Object.keys(c.b), b1 = c.b[bk[bk.length - 1]], by = ['FY23', 'FY24', 'FY25'].find(y => c.b[y]), b0 = by && c.b[by], n1 = bk[bk.length - 1] === 'Sep 26' ? 'Sep 2026' : 'Mar 20' + bk[bk.length - 1].slice(2);
    if (b0 && b1 && b1.eq > 0 && b1 !== b0) { const d = (b1.debt || 0) - (b0.debt || 0), z = Math.abs(d) / b1.eq; if (z > .1 && Math.max(b1.debt || 0, b0.debt || 0) > 5) add('cash', 40 + Math.min(45, z * 90), d > 0 ? 'watch' : 'good', `Rs ${ovwNum(b1.debt || 0)} cr`, d > 0 ? 'Borrowings have grown' : 'Borrowings have come down', `${n1}, against Rs ${ovwNum(b0.debt || 0)} crore in Mar 20${by.slice(2)}. Shareholders' money is Rs ${ovwNum(b1.eq)} crore.`); } if (b1?.eq > 0 && !out.some(x => x.g === 'cash')) { if ((b1.debt || 0) < (b1.cash || 0) && (b1.cash || 0) > .1 * b1.eq) add('cash', 42, 'good', `Rs ${ovwNum(b1.cash - (b1.debt || 0))} cr`, 'More cash than debt', `Cash and bank of Rs ${ovwNum(b1.cash)} crore ${b1.debt > .05 ? `against borrowings of Rs ${ovwNum(b1.debt)} crore` : 'and no borrowings'} in ${n1}.`); }
    if (o.icr != null && o.icr < 2 && !(T?.adj < 0 && o.icr < 0)) add('cash', 82, 'bad', inr(o.icr, 1) + ' times', 'Interest is hard to cover', 'Profit before interest, divided by interest, over 12 months. Below 1 means interest is not covered.');
    if (o.de != null && o.de > 1.5) add('cash', 70, 'bad', inr(o.de, 2) + ' times', 'Debt is high', "Borrowings and estimated lease dues against shareholders' money.");
    if (o.cc != null) add('cash', o.cc < 40 ? 72 : o.cc < 65 ? 55 : 41, o.cc < 40 ? 'bad' : o.cc < 65 ? 'watch' : 'good', inr(o.cc) + '%', o.cc < 65 ? 'Little profit turns into cash' : 'Profit turns into cash', `Cash from operations after tax, as a share of operating profit, over ${Object.keys(c.c).filter(y => ['FY24', 'FY25', 'FY26'].includes(y)).length} years.`);
  }
  if (o.qs != null && q && q0) add('biz', 24, o.qs > 0 ? 'good' : 'bad', pct(o.qs), `${sales} ${o.qs > 0 ? 'rose' : 'fell'} on a year ago`, `Rs ${ovwNum(q.rev)} crore in the Sep 2026 quarter, against Rs ${ovwNum(q0.rev)} crore a year before.`);
  if (o.pl > 5 && o.pr > 0) add('own', o.pl > 25 ? 95 : 72, o.pl > 25 ? 'bad' : 'watch', inr(o.pl, 1) + '%', 'Promoter shares are pledged or tied up', `Share of the promoters' holding given as security. They own ${inr(o.pr, 1)}% of the company.`);
  if (o.thin) add('own', 60, 'watch', `Rs ${inr(o.tov || 0, 2)} cr a day`, 'Hard to buy or sell', 'Average daily trading over 20 days. Small orders can move the price.');
  const v = val && ovwVal(o, val.p, val.v, o.fin ? 'pb' : 'pe'), nm = o.fin ? 'P/B' : 'P/E'; 
  if (v) add('own', 40 + Math.abs(v.below - 50) * .7, '', `${inr(v.now, o.fin ? 2 : 1)} times`, v.below < 25 ? `${nm} is low for this stock` : v.below > 75 ? `${nm} is high for this stock` : `${nm} is near its usual level`, `${nm} now. The middle value since ${mon(v.from)} is ${inr(v.mid, o.fin ? 2 : 1)}.`);
  else if (!c.ovwTtm) { const r = rival(o, 'pe'); if (r) add('own', 38 + gap(r) * .4, '', inr(o.pe, 1) + ' times', r.at < .34 ? 'P/E is lower than rivals' : r.at > .66 ? 'P/E is higher than rivals' : 'P/E is close to rivals', `P/E without one-offs. The middle company in its ${r.n.toLowerCase()} is at ${inr(r.mid, 1)}.`); }
  if (o.dpr != null && Math.abs(o.dpr) > 2) add('own', 50 + Math.min(30, Math.abs(o.dpr) * 2), o.dpr < 0 ? 'watch' : '', `${pct(o.dpr).replace('%', '')} points`, o.dpr < 0 ? 'Promoters own less' : 'Promoters own more', `Change in a year. They now hold ${inr(o.pr, 1)}%.`);
  const big = [['dfi', 'fi', 'Foreign funds'], ['ddi', 'di', 'Indian funds']].map(x => [Math.abs(o[x[0]] || 0), x]).sort((a, b) => b[0] - a[0])[0]; if (big[0] > 3) { const [a, b, t] = big[1]; add('own', 44 + Math.min(35, big[0] * 2.2), o[a] < 0 ? 'watch' : 'good', `${pct(o[a]).replace('%', '')} points`, `${t} ${o[a] < 0 ? 'cut' : 'raised'} their stake`, `Change in a year. They now hold ${inr(o[b], 1)}%.`); }
  if (!out.some(x => x.g === 'biz') && q?.adj != null) add('biz', 20, q.adj < 0 ? 'bad' : '', `Rs ${ovwNum(Math.abs(q.adj))} cr ${q.adj < 0 ? 'loss' : 'profit'}`, 'Latest quarter', `Without one-offs, on ${sales.toLowerCase()} of Rs ${ovwNum(q.rev)} crore in the Sep 2026 quarter.${q0 ? '' : ' The same quarter a year before is not on file.'}`);
  if (!out.some(x => x.g === 'own')) { const r = rival(o, 'pb'); if (r) add('own', 30, '', inr(o.pb, 1) + ' times', r.at < .34 ? 'Price to book is low' : r.at > .66 ? 'Price to book is high' : 'Price to book is typical', `Market value against shareholders' money. The middle company in its ${r.n.toLowerCase()} is at ${inr(r.mid, 1)}.`); }
  out.sort((a, b) => b.w - a.w); const three = ['biz', 'cash', 'own'].map(g => out.find(x => x.g === g)).filter(Boolean); for (const x of out) if (three.length < 3 && !three.includes(x)) three.push(x);
  return three.sort((a, b) => b.w - a.w);
}
const ovwFactHtml = (o, c, val) => { const f = ovwFacts(o, c, val); return f.map(x => `<div><span class="ovw-h ${x.t}">${x.h}</span><strong>${x.big}</strong><p>${esc(x.s)}</p></div>`).join('') || '<div><span class="ovw-h">No results on file</span><p>NSE has no structured results for this company, so only prices and filings are shown. New listings and suspended companies often look like this.</p></div>'; };

/* What it does and where the money comes from */
function ovwLead(o, c, n) {
  const all = (c.seg || []).filter(x => x[1] > 0 && !/^un-?allocat|inter.?segment|eliminat/i.test(x[0])).sort((a, b) => b[1] - a[1]), t = all.reduce((s, x) => s + x[1], 0), was = c.seg0, t0 = was && Object.entries(was).filter(x => x[1] > 0 && !/^un-?allocat|inter.?segment|eliminat/i.test(x[0])).reduce((s, x) => s + x[1], 0);
  const size = { Large: 'large', Mid: 'mid-sized', Small: 'small', Micro: 'very small' }[o.size], yrs = c.listed && (new Date(MK.asOf) - new Date(c.listed.replace(/-/g, ' '))) / 31557600000, neu = yrs < 1.5;
  const intro = `${n?.about ? esc(n.about) + ' ' : ''}${size ? `${size[0] === 'l' ? 'Large' : size === 'small' ? 'Small' : size === 'mid-sized' ? 'Mid-sized' : 'Very small'} company` : 'Company'} in ${esc(o.ind.toLowerCase())}${o.rk ? `, number ${inr(o.rk)} on NSE by market cap` : ''}${o.rev ? `, with ${ovwInc(o, c).toLowerCase()} of Rs ${crore(o.rev)} in 12 months` : ''}.${neu ? ` Listed on ${new Date(c.listed.replace(/-/g, ' ')).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}, so its history is short.` : ''}`;
  if (all.length < 2 || all.every(x => /^(all )?others?( segments?)?$/i.test(x[0].trim()))) return `<p class="ovw-lead">${intro}${all.length === 1 ? ` It reports one line of business: ${esc(all[0][0])}.` : c.ttm ? ' Its filing does not split sales by business.' : ''}</p>`;
  const sh = x => x[1] / t * 100, say = v => v < 1 ? 'under 1' : v > 99 ? 'over 99' : inr(v), oth = x => /^(all )?others?( segments?)?$/i.test(x[0].trim()), named = all.filter(x => !oth(x)), top = named.slice(0, 4), rest = t - top.reduce((s, x) => s + x[1], 0), bars = [...top, ...(rest > t * .001 ? [['Others', rest]] : [])], b = named[0], p0 = t0 && was[b[0]] > 0 ? was[b[0]] / t0 * 100 : null;
  return `<p class="ovw-lead">${intro} Largest business: <b>${esc(b[0])}</b>, ${say(sh(b))}% of segment revenue in the ${c.segq} quarter${p0 != null && c.segq === 'Sep 2026' && Math.abs(p0 - sh(b)) >= 1 ? `, against ${inr(p0)}% a year before` : ''}.</p>
  <div class="ovw-mix" role="img" aria-label="Share of segment revenue: ${esc(bars.map(x => `${x[0]} ${Math.round(sh(x))}%`).join(', '))}">${bars.map((x, i) => `<i style="flex:${sh(x)};background:${x[0] === 'Others' ? 'var(--mute)' : COL[i]}"></i>`).join('')}</div><p class="ovw-key">${bars.map((x, i) => `<span><i style="background:${x[0] === 'Others' ? 'var(--mute)' : COL[i]}"></i>${esc(x[0].length > 34 ? x[0].slice(0, 32) + '…' : x[0])} <b>${say(sh(x))}%</b></span>`).join('')}</p>`;
}

/* Five years on one strip, then the latest quarter and the owners */
function ovwStrip(o, c) {
  const ys = Object.keys(c.a).sort().slice(-5); if (!ys.length) return '<h2>Five years</h2><p style="margin-top:8px">No yearly results are on file. Companies whose year does not end in March are not loaded yet.</p>';
  const T = c.ttm, bk = c.b['Sep 26'], cols = [...ys, ...(T ? ['12m'] : [])], at = (y, f) => y === '12m' ? f(T, bk, c.c.FY26, 1) : c.a[y] ? f(c.a[y], c.b[y], c.c[y]) : null, div = (a, b) => a == null || !(b > 0) ? null : a / b * 100;
  const R = [[ovwInc(o, c), a => a.rev, ovwNum], ['Profit without one-offs', a => a.adj, ovwNum], ...(o.fin ? [['Net margin', a => div(a.own, a.rev), v => inr(v, 1) + '%'], ['Return on equity', (a, b, x, z) => z ? o.roe : b ? div(a.adj, b.eq) : null, v => inr(v, 1) + '%'], ...(o.lend ? [['Loans given', (a, b) => b?.adv, ovwNum]] : [])] : [['Operating margin', a => div(a.op, a.rev), v => inr(v, 1) + '%'], ['Return on capital', (a, b, x, z) => z ? o.roce : ovwRoce(a, b, x), v => inr(v, 1) + '%'], ['Borrowings', (a, b) => b?.debt, ovwNum]])];
  return `<div class="head" style="margin-bottom:6px"><h2>${ys.length === 5 ? 'Five years' : ys.length + ' year' + (ys.length > 1 ? 's' : '')} at a glance</h2><a href="${href(o.s, 'financials')}">All statements in Financials</a></div><div class="scroll"><table class="ovw-strip"><thead><tr><th class="name">Rs crore</th>${cols.map(y => `<th>${y === '12m' ? '12 months to Sep 26' : y}</th>`).join('')}</tr></thead><tbody>${R.map(([t, f, fmt]) => { const v = cols.map(y => at(y, f)).map(x => x != null && isFinite(x) ? x : null), mx = Math.max(...v.map(x => Math.abs(x || 0))) || 1; if (v.every(x => x == null)) return ''; return `<tr><td class="name"><a href="${href(o.s, 'financials')}">${t}</a></td>${v.map(x => `<td><span class="ovw-bar" aria-hidden="true"><i class="${x < 0 ? 'neg' : ''}" style="height:${x == null ? 0 : Math.max(2, Math.abs(x) / mx * 26)}px"></i></span>${x == null ? '–' : fmt(x)}</td>`).join('')}</tr>`; }).join('')}</tbody></table></div><p class="note" style="margin-top:6px">Years end in March. ${T && bk ? 'Borrowings, loans and capital in the last column are as of Sep 2026. ' : ''}${ys.length > 1 && +ys[ys.length - 1].slice(2) - +ys[0].slice(2) >= ys.length ? 'A year without a usable filing is left out. ' : ''}${o.jump ? `Sales jumped in ${o.jump}, possibly a merger or an accounting change.` : ''}${ovwBadNote(c)}</p>`;
}
function ovwQuarter(o, c) {
  const a = c.q['Sep 2026'], b = c.q['Sep 2025'], h = '<h2 style="margin-bottom:10px">Latest quarter</h2>'; if (!a) return `${h}<p>${Object.keys(c.q).length ? 'Results for the Sep 2026 quarter are not on file.' : 'No quarterly results on file.'}</p>`;
  const mg = x => x && x.rev > 0 && x.op != null ? x.op / x.rev * 100 : null, ch = (x, y) => x == null || y == null ? '–' : y <= 0 || x < 0 ? (x < 0 && y > 0 ? '<span class="dn">Now a loss</span>' : x > 0 && y < 0 ? '<span class="up">Now a profit</span>' : '–') : `<span class="${cls(x / y - 1)}">${pct((x / y - 1) * 100)}</span>`, row = (t, k) => a[k] == null ? '' : `<tr><td class="name">${t}</td><td>${ovwNum(a[k])}</td><td>${ovwNum(b?.[k])}</td><td>${ch(a[k], b?.[k])}</td></tr>`, m1 = o.fin ? null : mg(a), m0 = o.fin ? null : mg(b);
  return `${h}<div class="scroll"><table><thead><tr><th class="name">Rs crore</th><th>Sep 2026</th><th>Sep 2025</th><th>Change</th></tr></thead><tbody>${row(ovwInc(o, c), 'rev')}${row('Operating profit', 'op')}${m1 != null ? `<tr><td class="name">Operating margin</td><td>${inr(m1, 1)}%</td><td>${m0 == null ? '–' : inr(m0, 1) + '%'}</td><td>${m0 == null ? '–' : `<span class="${cls(m1 - m0)}">${pct(m1 - m0).replace('%', '')} points</span>`}</td></tr>` : ''}${row('Profit without one-offs', 'adj')}${row('Profit as reported', 'own')}</tbody></table></div>`;
}
function ovwOwners(o, c) {
  const q = Object.keys(c.own || {}), h = `<div class="head" style="margin-bottom:10px"><h2>Who owns it</h2><a href="${href(o.s, 'ownership')}">Ownership</a></div>`; if (!q.length) return h + '<p>No shareholding pattern on file.</p>';
  const a = c.own[q[0]], b = q.length > 1 ? c.own[q[q.length - 1]] : null, r = [['Promoters', 0], ['Foreign funds', 1], ['Indian funds and institutions', 2]], rest = x => x && Math.max(0, 100 - x[0] - x[1] - x[2]), line = (t, x, y) => `<tr><td class="name">${t}</td><td>${inr(x, 1)}%</td><td>${y == null ? '–' : inr(y, 1) + '%'}</td><td>${y == null ? '–' : Math.abs(x - y) < .05 ? 'Same' : `<span class="${cls(x - y)}">${pct(x - y).replace('%', '')} points</span>`}</td></tr>`;
  return `${h}<div class="scroll"><table><thead><tr><th class="name">Share of the company</th><th>${q[0]}</th><th>${b ? q[q.length - 1] : 'Earlier'}</th><th>Change</th></tr></thead><tbody>${r.map(([t, i]) => line(t, a[i], b?.[i])).join('')}${line('Public and others', rest(a), b && rest(b))}</tbody></table></div><p class="note" style="margin-top:6px">${a[5] > 0 ? `<b class="${a[5] > 5 ? 'bad' : 'watch'}">${inr(a[5], 1)}% of promoter shares are pledged or tied up.</b> ` : a[0] > 0 ? 'No promoter pledge reported. ' : 'No promoter holding reported. '}${a[4] ? inr(a[4]) + ' shareholders.' : ''}</p>`;
}

/* A few filings give an owners' share of profit that cannot be right: far from total profit, while EPS times shares matches total profit. Total profit is used there, and the page says so. */
function ovwFix(c, dat) {
  const off = p => p?.np && p.own != null && Math.abs(p.own / p.np - 1) > .3, f = (dat?.val?.f || []).filter(k => off(c.a[k]) || off(c.q[k])); if (!f.length) return c; const fix = p => p && { ...p, own: p.np, adj: Math.round((p.np - .75 * (p.exc || 0)) * 10) / 10 }, a = { ...c.a }, q = { ...c.q };
  f.forEach(k => { if (a[k]) a[k] = fix(a[k]); if (q[k]) q[k] = fix(q[k]); }); const l = ['Dec 2025', 'Mar 2026', 'Jun 2026', 'Sep 2026'], hit = l.some(k => f.includes(k)) && l.every(k => q[k]) && c.ttm, sum = k => l.reduce((s, x) => s + (q[x][k] || 0), 0);
  return { ...c, a, q, ttm: hit ? { ...c.ttm, own: sum('own'), adj: sum('adj') } : c.ttm, ovwBad: f, ovwTtm: !!hit };
}
const ovwBadNote = c => c.ovwBad ? ` For ${esc(c.ovwBad.join(', '))}, the owners' share of profit in the filing does not match its EPS, so total profit is shown here.` : '';
/* ---------- the page ---------- */
Object.assign(V, {
  overview(o, c0, p, n) {
    const c = ovwFix(c0, ovwStore['#' + o.s]), f = checks(o, c), sc = score(o, weights), pr = peersOf(o), D = p?.day || [], NF = MK.nifty, RG = { '1M': [22, 'r1m'], '6M': [126, 'r6m'], '1Y': [250, 'r1y'], '3Y': [157, 'r3y'], '5Y': [999, 'r5y'] }, dat = ovwStore['#' + o.s];
    if (ovwUi.s !== o.s) Object.assign(ovwUi, { s: o.s, val: '', more: false, on: 0 }); ovwNow = null;
    const ks = ratios.map(k => o.fin && LEND[k] || k).filter((k, i, a) => a.indexOf(k) === i), nday = Object.fromEntries(MK.days.map((d, i) => [d, NF.day[i]])), nwk = Object.fromEntries(MK.weeks.map((d, i) => [d, NF.week[i]])), key = d => d.replace(/-/g, '');
    const cutR = r => r === '3Y' || r === '5Y' ? (p?.week || []).slice(-RG[r][0]) : D.slice(-RG[r][0]), nif = r => { const w = cutR(r), m = r === '3Y' || r === '5Y' ? nwk : nday; return w.map(q => m[key(q.d)]); }, nret = r => { const a = nif(r); return a.length > 1 ? (last(a) / a[0] - 1) * 100 : null; };
    const w = cutR(ov.range), up = w.length > 1 && last(w).c >= w[0].c, col = up ? 'var(--up)' : 'var(--red)', H = innerWidth > 860 ? 290 : 240;
    if (w.length > 1) { const nd = nif(ov.range); plot('spark', (e, opt) => { lineChart(e, opt); if (!/[35]Y/.test(ov.range)) ovwMark(e, w); }, ov.nifty ? { labels: w.map(q => q.d), h: H, tag: true, guides: [0], xfmt: w.length < 30 ? day : mon, fmt: v => pct(v), series: [{ name: o.s, color: col, data: w.map(q => (q.c / w[0].c - 1) * 100) }, { name: 'Nifty 50', color: 'var(--mute)', data: nd.map(v => (v / nd[0] - 1) * 100) }] } : { labels: w.map(q => q.d), h: H, area: true, tag: true, xfmt: w.length < 30 ? day : mon, fmt: (v, t) => inr(v, t || v < 100 ? 2 : 0), series: [{ name: 'Close', color: col, data: w.map(q => q.c) }] }); }
    const pros = f.filter(x => x[0] === 'good').slice(0, 4), cons = f.filter(x => x[0] !== 'good').slice(0, 7), li = x => `<li>${esc(x[1])}<br><small style="float:none;margin:0">${esc(x[2])}</small></li>`, val = dat && { p, v: dat.val };
    if (!dat) ovwLoad(o.s).then(() => { if (cur?.o === o && cur.tab === 'overview' && $('#ovw-facts')) ovwFill(); });
    return `<section class="ovw-top"><div>${ovwLead(o, c, n)}<div class="ovw-facts" id="ovw-facts">${ovwFactHtml(o, c, val)}</div>
      <div class="ovw-price">${D.length > 1 ? `<div class="ranges" role="group" aria-label="Chart range">${Object.entries(RG).map(([r, x]) => `<button data-ov="${r}" aria-pressed="${ov.range === r}">${r}<span class="${cls(o[x[1]])}">${pct(o[x[1]])}</span></button>`).join('')}<button data-nif="1" aria-pressed="${ov.nifty}">Nifty 50<span>${ov.nifty ? 'Shown' : 'Compare'}</span></button></div><div id="spark"></div><p class="note" style="margin-top:4px">${/[35]Y/.test(ov.range) ? 'Numbered moves show on the ranges up to 1 year. ' : ''}<a href="${href(o.s, 'chart')}">Full chart with candles and drawing</a></p>` : '<p>No price history yet.</p>'}${D.length > 1 ? `<h3 style="margin:16px 0 4px">Against the Nifty 50</h3><div class="scroll"><table><thead><tr><th class="name">Return</th>${Object.keys(RG).map(r => `<th>${r}</th>`).join('')}</tr></thead><tbody><tr><td class="name">${esc(short(o.n))}</td>${Object.values(RG).map(x => `<td class="${cls(o[x[1]])}">${pct(o[x[1]])}</td>`).join('')}</tr><tr><td class="name">Nifty 50</td>${Object.entries(RG).map(([r, x]) => `<td>${o[x[1]] == null ? '–' : pct(nret(r))}</td>`).join('')}</tr></tbody></table></div><p class="note" style="margin-top:6px">Price change only, without dividends.</p>` : ''}</div></div>
      <div><div class="ovw-ratios"><div class="head"><h3>Key ratios</h3><button class="link" data-edit="1" aria-expanded="${editing}">${editing ? 'Done' : 'Change'}</button></div><div class="ratios">${ks.map(k => ratio(o, k)).join('')}</div>${editing ? `<div style="display:flex;gap:8px;margin-top:12px"><select id="addr" aria-label="Add a ratio"><option value="">Add a ratio</option>${Object.entries(M).filter(([k]) => !ks.includes(k)).map(([k, x]) => `<option value="${k}">${x[0]}</option>`).join('')}</select><button class="btn" data-rdef="1">Reset</button></div>` : ''}${c.ovwTtm ? `<p class="note"><b class="watch">Check these profit ratios.</b> They use the owners' share of profit as filed for ${esc(c.ovwBad.filter(k => c.q[k]).join(', '))}, which does not match the EPS in the same filing.</p>` : ''}</div>
      <div id="ovw-why">${D.length > 1 ? dat ? ovwMovesHtml(o, c, D, dat) : '<h2>Why it moved</h2><p class="mute">Matching moves with filings…</p>' : ''}</div></div></section>
    <section>${ovwStrip(o, c)}</section>
    <section class="half"><div>${ovwQuarter(o, c)}</div><div>${ovwOwners(o, c)}</div></section>
    <section id="ovw-val">${dat ? ovwValHtml(o, c, p, dat) : '<h2>Valuation against its own past</h2><p class="mute">Loading…</p>'}</section>
    <section class="half"><div><h2 style="margin-bottom:12px">Strengths</h2><ul class="list pro">${pros.map(li).join('') || '<li>None found by the automatic checks.</li>'}</ul></div><div><h2 style="margin-bottom:12px">Weak spots</h2><ul class="list con">${cons.map(li).join('') || `<li>${f.length ? 'None found by the automatic checks.' : 'Not enough filed data to check.'}</li>`}</ul></div></section>
    <section class="panel ovw-score"><div><h2>${sc == null ? 'No score' : `Score ${Math.round(sc)}<small> of 100</small>`}</h2><p class="note">${why(o) ? `<b class="watch">${esc(why(o))}</b> ` : 'Ranked against NSE stocks that trade at least Rs 1 crore a day. '}<a href="${href(o.s, 'score')}">See how it is made</a></p></div><div>${Object.entries(PARTS).filter(([k]) => o['x_' + k] != null).map(([k, x]) => bar(x[0], o['x_' + k] ?? '–', o['x_' + k])).join('')}</div></section>
    <section class="half"><div><div class="head"><h2>Similar companies</h2><button class="btn" data-cset="${esc([o.s, ...pr.slice(0, 3).map(x => x.s)].join('|'))}">Compare</button></div><div class="scroll"><table class="ovw-peer"><thead><tr><th class="name">Company</th><th>Market cap</th><th>P/E</th><th>${o.fin ? 'ROE' : 'ROCE'}</th><th>Sales 3Y</th><th>1 year</th></tr></thead><tbody>${[o, ...pr.slice(0, 5)].map(x => `<tr${x === o ? ' class="ovw-me"' : ''}><td class="name">${co(x)}</td>${['mc', 'pe', o.fin ? 'roe' : 'roce', 's3', 'r1y'].map(k => `<td>${cell(x, k)}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="note" style="margin-top:6px">Closest in size within ${esc(pr[0]?.ind === o.ind ? o.ind : o.sec)}. Market cap in Rs crore.</p></div>
      <div><div class="head"><h2>Latest filings</h2><a href="${href(o.s, 'news')}">All filings</a></div><ul class="list ovw-file">${c.ann.slice(0, 6).map(a => `<li><small>${day(a[0])}</small>${link(a[3], a[2])}</li>`).join('') || '<li>No notable filing in the last 75 days.</li>'}</ul></div></section>`;
  }
});
/* Fills the parts that need the extra files without redrawing the whole tab */
function ovwFill(what) {
  const { o, p } = cur, dat = ovwStore['#' + o.s], c = ovwFix(cur.c, dat), D = p?.day || []; if (!dat) return; if (!what && c.ovwBad) return tabBody(); const only = k => !what || what === k;
  if (!what) $('#ovw-facts').innerHTML = ovwFactHtml(o, c, { p, v: dat.val });
  if (only('why') && D.length > 1) $('#ovw-why').innerHTML = ovwMovesHtml(o, c, D, dat);
  if (only('val')) $('#ovw-val').innerHTML = ovwValHtml(o, c, p, dat);
  draw();
}
document.addEventListener('click', e => {
  const g = e.target.closest('[data-ovw-dot]'); if (g) { ovwPick(+g.dataset.ovwDot, true); const l = $(`[data-ovw-li="${g.dataset.ovwDot}"]`); l?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); return; }
  const b = e.target.closest('button'); if (!b || !cur) return; const d = b.dataset;
  if (d.ovwMark) { if (/[35]Y/.test(ov.range)) { ov.range = '1Y'; ovwUi.on = +d.ovwMark; tabBody(); } else ovwPick(+d.ovwMark); $(`[data-ovw-mark="${d.ovwMark}"]`)?.focus({ preventScroll: true }); }
  else if (d.ovwMore) { ovwUi.more = !ovwUi.more; ovwFill('why'); $('[data-ovw-more]')?.focus({ preventScroll: true }); }
  else if (d.ovwVal) { ovwUi.val = d.ovwVal; ovwFill('val'); $(`[data-ovw-val="${d.ovwVal}"]`)?.focus({ preventScroll: true }); }
});
