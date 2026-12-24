/* START. Loads the data, then draws the first screen. Must be the last script. */
(async () => {
  try { [MK, S, META, BT] = await Promise.all([api.market(), api.stocks(), api.meta().catch(() => ({})), api.backtest()]); derive(S); } catch (e) { view.innerHTML = `<h1>The market data did not load</h1><p style="margin:10px 0 16px">Check your connection, then try again.</p><button class="btn go" id="again">Try again</button><p class="note" style="margin-top:14px">${esc(e.message)}</p>`; $('#again').onclick = () => location.reload(); return; }
  S.forEach(o => { BY[o.s] = o; SLUG[slug(o.s)] = o; }); if (META.built) $('#foot').textContent += ` Company filings were last loaded on ${day(META.built)}.`; rescore(); strip(); measure(); finder($('#find'), 'Search stocks'); await render(); ro.observe(view);
  const again = () => cur?.tab === 'chart' && tabBody(); matchMedia('(prefers-color-scheme:dark)').addEventListener('change', again); new MutationObserver(again).observe(document.documentElement, { attributeFilter: ['data-theme'] });
  const use = window.claude?.use; if (!use) return;
  use('downloads').then(d => { downloads = d; if (d && (cur || location.hash === '#screener')) render(); }).catch(() => {});
  use('sample').then(s => { sample = s; if (s) cur ? cur.tab === 'news' && tabBody() : location.hash === '#screener' && render(); }).catch(() => {});
})();
