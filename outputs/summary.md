# Results summary

Data through 2026-12-14.

- Portfolio (illustrative weights, $100,000): 1-day 99% historical VaR 7.0% ($7,037); CVaR 7.8%; normal VaR 6.2%; Student-t Monte Carlo VaR 7.0%.
- VaR backtest (99%): 22 exceptions vs 7.8 expected over 775 days; Kupiec p-value 0.00 -> model rejected (5% test).
- Largest risk contributor: AeroVironment - 54.5% of VaR on 45.0% of capital.
- Worst hypothetical stress: 'Growth / tech sell-off' -> -31.0% ($-31,000).
- Least liquid position: Parrot - 0.3 days to exit at 20% of daily volume.

## Performance

| ticker   | name             |   YTD |   CAGR |   ann_vol |   sharpe |   max_drawdown |   beta_vs_local_index |
|:---------|:-----------------|------:|-------:|----------:|---------:|---------------:|----------------------:|
| AVAV     | AeroVironment    | -0.44 |   0.13 |      0.62 |     0.43 |          -0.79 |                  1.30 |
| KTOS     | Kratos           | -0.56 |   0.36 |      0.54 |     0.76 |          -0.79 |                  1.29 |
| PARRO.PA | Parrot           |  0.10 |   0.17 |      0.71 |     0.51 |          -0.67 |                  0.61 |
| ALDRV.PA | Drone Volt       | -0.77 |  -0.36 |      1.12 |     0.03 |          -0.96 |                  0.02 |
| ^GSPC    | S&P 500          |  0.04 |   0.17 |      0.15 |     0.85 |          -0.19 |                  1.00 |
| ^STOXX   | STOXX Europe 600 |  0.09 |   0.11 |      0.12 |     0.55 |          -0.17 |                  1.00 |

## Scenario valuation (implied price per share)

| ticker   | currency   |   price |   current_EV_sales |   Bear_price |   Base_price |   Bull_price |
|:---------|:-----------|--------:|-------------------:|-------------:|-------------:|-------------:|
| AVAV     | USD        |  135.74 |               3.21 |        69.82 |       126.74 |       188.04 |
| KTOS     | USD        |   33.09 |               2.33 |        21.01 |        35.00 |        50.41 |
| PARRO.PA | EUR        |    8.17 |               2.16 |         4.11 |         7.60 |        12.22 |
| ALDRV.PA | EUR        |    0.16 |               1.62 |         0.04 |         0.10 |         0.22 |