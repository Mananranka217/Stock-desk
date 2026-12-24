/* DATA LAYER. The only file that knows where data comes from.
   Every method reads a saved file from /data today. To go live, keep the names and
   return shapes and point the bodies at your own server. Never put a key in this file. */
const api = {
  _shard: {}, _m: null,
  // Always checks for a newer copy, and tries again if the connection drops
  async _get(u) { for (let k = 0; ; k++) { try { const r = await fetch(u, { cache: 'no-cache' }); if (r.ok) return r; throw new Error(`${u} (${r.status})`); } catch (e) { if (k > 1) throw e; await new Promise(f => setTimeout(f, 700 * (k + 1))); } } },
  async _json(u) { return (await this._get(u)).json(); },
  async market() { return this._m ||= await this._json('data/market.json'); },
  async _csv(u) {
    const r = await this._get(u);
    const rows = []; let row = [], cell = '', q = false; const t = await r.text(), text = new Set(['s', 'n', 'alt', 'sec', 'ind', 'jump']);
    for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { cell += c; i++; } else q = false; } else cell += c; } else if (c === '"') q = true; else if (c === ',') { row.push(cell); cell = ''; } else if (c === '\n') { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; } else cell += c; }
    const k = rows.shift(); return rows.map(v => { const o = {}; k.forEach((n, j) => o[n] = text.has(n) ? v[j] : v[j] === '' ? null : +v[j]); return o; });
  },
  // One row per company. stocks.csv holds filed figures, prices.csv holds everything that moves daily
  async stocks() {
    const [f, p] = await Promise.all([this._csv('data/stocks.csv'), this._csv('data/prices.csv')]), by = Object.fromEntries(p.map(x => [x.s, x]));
    return f.map(x => ({ ...by[x.s], ...x }));
  },
  meta() { return this._json('data/meta.json'); },
  backtest() { return this._json('data/backtest.json').catch(() => null); },
  _hash(s) { let n = 0; for (let i = 0; i < s.length; i++) n += s.charCodeAt(i) * (i + 1); return String(n % 30).padStart(2, '0'); },
  async _part(p, s) { const f = `data/${p}${this._hash(s)}.json`; return (await (this._shard[f] ||= this._json(f).catch(e => { delete this._shard[f]; throw e; })))[s]; },
  // Statements, segments, ownership, deals, filings for one company
  company(s) { return this._part('c', s); },
  // {day:[{d,o,h,l,c,v}] for one year, week:[{d,c}] for five years}
  async prices(s) {
    const m = await this.market(), p = await this._part('p', s); if (!p) return null; const iso = x => `${x.slice(0, 4)}-${x.slice(4, 6)}-${x.slice(6)}`;
    return { early: p.e || [], day: p.d.map((r, i) => r && { d: iso(m.days[p.f + i]), o: r[0], h: r[1], l: r[2], c: r[3], v: r[4] }).filter(Boolean), week: p.w.map((c, i) => ({ d: iso(m.weeks[p.g + i]), c })) };
  },
  // Hand-checked concall notes, where they exist
  async notes(s) { this._n ||= await this._json('data/notes.json').catch(() => ({})); return this._n[s] || null; }
};
