# AI Drone Equities: US vs Europe - Risk & Valuation Analysis

Market risk and valuation analysis of four listed drone and defense-technology companies, comparing large US defense platforms with smaller European niche players.

| Region | Company | Ticker | Benchmark |
| --- | --- | --- | --- |
| US | AeroVironment | AVAV | S&P 500 |
| US | Kratos Defense & Security Solutions | KTOS | S&P 500 |
| Europe | Parrot | PARRO.PA | STOXX Europe 600 |
| Europe | Drone Volt | ALDRV.PA | STOXX Europe 600 |

**Live dashboard:** [AI Drone Equity Risk Monitor](https://ai-drone-risk-research-ps2h2di59adrc7pqfmhgz6.streamlit.app/)
**Research article:** [Algorithms Over Airspace: US vs Europe AI Drones (Medium)](https://medium.com/@slavakos1001/algorithms-over-airspace-us-vs-europe-ai-drones-07c373ed8fa0)

## Key questions

1. How much market risk does a thematic AI-drone sleeve carry, and is a simple VaR model adequate for it?
2. Which positions dominate portfolio risk relative to their capital weight?
3. How would the sleeve behave under budget, sell-off, FX and supply-chain shocks?
4. Can positions in the small European names be exited quickly?
5. What do current prices imply under bear, base and bull valuation scenarios?

## Results

See [`outputs/summary.md`](outputs/summary.md) (regenerated on every run) and the charts in `outputs/charts/`.

Headline findings, data through 14 December 2026:

- **Record order books did not protect the shares.** In 2026 AeroVironment fell 44% and Kratos 56%, against +4% for the S&P 500. Both carry a beta of about 1.3 and annualised volatility above 50%, so they behave as high-beta growth assets, not defensive ones.
- **A standard historical VaR model fails on this sleeve.** Over 775 trading days the 99% one-day VaR was breached 22 times against 7.8 expected, and the Kupiec test rejects the model (p < 0.01). Volatility rose faster than a 250-day window could adapt, so the model understated risk through the 2025-2026 regime shift.
- **Volatility-adaptive models fix most of the problem, but no model passes everywhere.** Re-scaling risk to current volatility cut 99% breaches from 22 to 11 with EWMA, which passes the Kupiec, Christoffersen independence and conditional coverage tests. At 95%, GARCH(1,1) is the only model that passes both tests. The fitted GARCH persistence is about 0.999, close to the integrated case that EWMA assumes, which explains why the simpler EWMA works as well as GARCH here. Takeaway: for this sleeve I would use EWMA at 99% for limits and monitor breach clustering, rather than trust a fixed-window historical VaR.
- **Risk is more concentrated than capital.** AeroVironment holds 45% of the capital but contributes about 55% of portfolio VaR.
- **Tail losses are large.** The worst 20-day loss was 32% (February 2026), and the hypothetical growth sell-off scenario costs 31%.
- **Liquidity limits position size in Europe, not in the US.** At 20% of daily volume, about $25,000 of Drone Volt and $62,000 of Parrot can be sold in one day, against more than $29 million for each US name.
- **Drone Volt is close to uncorrelated with its index** (beta about 0), so its risk is almost entirely company-specific; its annualised volatility exceeds 110%.

![Performance](outputs/charts/performance.png)
![VaR backtest](outputs/charts/var_backtest.png)
![VaR model comparison](outputs/charts/var_model_comparison.png)
![Risk contribution](outputs/charts/risk_contribution.png)

## Methods

| Area | What is computed |
| --- | --- |
| Performance | CAGR, YTD, annualised volatility, Sharpe, Sortino, max drawdown, skew, excess kurtosis |
| Market risk | Beta to local index, rolling 63-day volatility, correlation matrix |
| Value at Risk | Historical, parametric (normal), Cornish-Fisher, and Student-t Monte Carlo VaR; historical CVaR |
| Model validation | Out-of-sample one-day VaR backtests for historical simulation, EWMA (lambda 0.94), GARCH(1,1) fitted by quasi-maximum likelihood (own implementation) and GARCH filtered historical simulation; Kupiec unconditional coverage, Christoffersen independence and conditional coverage tests |
| Risk attribution | Parametric component VaR: share of risk vs share of capital |
| FX risk | EUR positions converted to USD, so portfolio risk includes EUR/USD |
| Liquidity | Days to liquidate at 20% of median daily traded value; max position exitable in one day |
| Stress testing | Worst historical 1/5/20-day windows and five hypothetical scenarios |
| Valuation | Implied share price under bear/base/bull EV/Sales and revenue assumptions |

The portfolio uses illustrative weights (AVAV 45%, KTOS 30%, Parrot 20%, Drone Volt 5%, USD 100,000). All assumptions live in [`config.py`](config.py).

## Data

- **Prices, volumes, indices, EUR/USD:** Yahoo Finance via `yfinance` (adjusted for splits and dividends).
- **US fundamentals:** SEC EDGAR XBRL `companyfacts` API (quarterly revenue).
- **European fundamentals:** company press releases, compiled in [`data/fundamentals_eu.csv`](data/fundamentals_eu.csv) with a source link per row.
- **Valuation inputs:** company guidance and balance sheets, set in `config.py`.

Daily moves above 50% are flagged in `data/data_quality_flags.csv` for review (often reverse splits or bad ticks).

## How to run

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# set SEC_USER_AGENT in config.py to your name and email (SEC requirement)
python -m src.fetch_data           # download live data (or --demo for synthetic data)
python -m src.report               # tables + charts in outputs/
python -m pytest -q                # unit tests for the risk engine
streamlit run app.py               # interactive dashboard
```

## Project structure

```
config.py              universe, portfolio, scenarios, valuation inputs
src/fetch_data.py      Yahoo Finance + SEC EDGAR download, data-quality checks, demo data
src/risk.py            performance, VaR/CVaR, backtesting, attribution, liquidity, stress tests
src/var_models.py      EWMA, GARCH(1,1), filtered HS VaR; Christoffersen tests
src/valuation.py       scenario valuation, reverse DCF helper
tests/                 unit tests (pytest)
src/report.py          runs everything, writes outputs/ and charts
app.py                 Streamlit dashboard
data/                  raw data (CSV)
outputs/               results tables, charts, summary.md
```

## Limitations

- One-day VaR on a short history; tail estimates at 99% rest on few observations.
- Parametric component VaR assumes normality; it is used for attribution, not for the risk number itself.
- Hypothetical stress shocks are judgement-based, not estimated.
- Only four standard VaR models were compared, all specified before looking at results. Trying many more variants until one passes would overfit the backtest.
- GARCH is refitted every 21 trading days on an expanding window; its fitted persistence sits at the 0.999 bound.
- Cornish-Fisher VaR is reported as unavailable when extreme skew and kurtosis make the expansion invalid (Drone Volt at 95%).
- Drone Volt's large daily jumps in February 2023 and March 2025 were checked against traded volume and are genuine moves, not data errors.
- Valuation inputs (revenue anchors, net debt, multiples) are simplified and must be updated with each reporting period.
- Small European names are thinly traded, so historical prices may understate true liquidity risk.

## Disclaimer

For educational and portfolio purposes only. Not investment advice.
