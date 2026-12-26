# Stock desk

> **🚧 Under development.** This is an early version and a lot of it is still being built. Features, figures and file formats will change, some data is missing, and there are known errors. Do not rely on it for investment decisions.

Stock desk is a research app for companies listed on India's National Stock Exchange (NSE). It covers about 2,660 stocks and brings prices, results, ownership, filings and comparisons into one place. There is no sign-up.

[![Get the walkthrough video](docs/video.jpg)](https://github.com/Mananranka217/Stock-desk/raw/main/docs/stock-desk-walkthrough.mp4)

**[Download the walkthrough video](https://github.com/Mananranka217/Stock-desk/raw/main/docs/stock-desk-walkthrough.mp4)** (1 min 24 s, 9 MB), with a voice and captions. It shows closing prices of 24 December 2026.

## What works today

| Section | What it does | Still missing |
|---|---|---|
| **Home and search** | News and events for the stocks you follow, market movers, search that handles typos and short names | Filings and upcoming dates do not update daily yet |
| **All stocks and screener** | Typed queries such as `ROCE > 20 AND (P/E < 25 OR Dividend yield > 3)`, your own ratios, 35 ready-made screens | Balance sheet history starts in FY23 for most companies |
| **Industries** | Whole industries and sectors, then the stocks in them | Some companies sit in an odd industry group |
| **Compare** | Up to five companies on about 100 data points, for any dates you choose | Cash flow and most ratios are yearly only |
| **Company overview** | Key facts, large price moves beside that day's filings, valuation against the past | Filings are matched by date, which does not prove a cause |
| **Chart** | Candles, averages, RSI, zoom, drawing, full screen | Candles cover one year |
| **Financials** | Quarterly and yearly statements, ratio history, growth | Few companies have 10 years on file |
| **Ownership and filings** | Shareholding, funds, insider trades, pledges, call summaries | Full shareholding history for only 63 companies, and stored call transcripts for four |
| **Score** | Six parts, adjustable weights, an open backtest | **It does not pick winners.** See below |
| **Watchlist, alerts, portfolio** | Kept in your browser | No phone or email alerts |

## Snapshots

**Company overview:** key ratios against the industry, and the year's biggest price moves

![Company overview](docs/overview.png)

**Screener:** typed rules, with the matching companies below

![Screener](docs/screener.png)

**Compare:** up to five companies over any dates

![Compare over time](docs/compare.png)

**Industries:** a whole industry first, then its stocks

![Industry page](docs/industry.png)

## Work in progress

- [ ] A licensed or official source for company data
- [ ] Automatic refresh of results, shareholding and filings
- [ ] Longer history for balance sheets, shareholding and candles
- [ ] More call transcripts
- [ ] Better industry groups
- [ ] Better handling of splits, bonus issues and demergers in old prices
- [ ] Live tests of the features that use Claude
- [ ] One command that builds everything from scratch

## Running it

**The data is not in this repository**, so a fresh copy opens and then says the market data did not load. Prices, filings and transcripts belong to their publishers. You need your own files in `app/data/` and `app/xdata/`.

Once you have them:

```bash
cd app
python3 -m http.server 8000
# open http://localhost:8000
```

The app is plain HTML, CSS and JavaScript, with no build step and no framework. "Ask Claude" and call summaries appear only when the app runs inside Claude.

`pipeline/daily_refresh.py` writes the price files, but the company files must already exist:

```bash
pip install requests
python3 pipeline/daily_refresh.py app/data
```

It uses public Yahoo Finance and NSE pages, and stops as soon as either one refuses a request. Check their terms before you run it. The scripts that downloaded filings in bulk are left out on purpose, because NSE blocked that traffic.

The other pipeline scripts still contain fixed folder paths from the original workspace and need editing before they will run elsewhere.

## Folder guide

```
app/                     The app
  core.js                Shared helpers, tables, routing
  calc.js                Ratios, score and automatic checks
  api.js                 Loads the data files
  home.js, screener.js, industry.js, compare.js, datapoints.js,
  overview.js, chart.js, pricechart.js, financials.js,
  ownership.js, scoring.js    One file or more for each section
  css/                   Styles for each section
pipeline/
  daily_refresh.py       Prices, indices, deals and headline filings
  core/build.py          Turns parsed filings into company files
  sections/              Extra data for each section, and the score backtest
tests/                   Tests for each section
docs/                    Screenshots and the video
```

Try the query language tests, which need no data:

```bash
node tests/screener/test_lang.js
```

## How the figures are worked out

- **Profit without one-offs** removes one-time items, assuming 25% tax on them, and profit from businesses sold or split off.
- **Lease debt** is an estimate based on lease payments, because results filings do not give it separately.
- **Merger flags** mark sudden jumps in sales. They mean "may be a merger", not that one happened.
- **Missing figures** show as a dash. They are never filled in.
- **Price history** that jumps like an unadjusted split or demerger is hidden from returns and averages.

## About the score

The backtest rebuilt the score on past dates since 2019, using only what was public then. The best-scoring fifth beat the typical stock 50% of the time, the same as a coin toss, and ended slightly behind the average after costs. Use the score to decide what to read next, not what to buy.

## Disclaimer

This is a personal project for research and learning. It is not investment advice, and it is not connected to NSE, Yahoo Finance, TradingView or any listed company. Figures can be wrong or out of date, so check the original filings.

## Credits

Charts use [Lightweight Charts](https://github.com/tradingview/lightweight-charts) by [TradingView](https://www.tradingview.com/), under the Apache 2.0 licence. A copy of the licence is in `app/lib/`.

No licence has been chosen for the rest of this code yet.
