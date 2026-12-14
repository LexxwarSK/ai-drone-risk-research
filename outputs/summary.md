# Results summary

Data through 2026-12-14.

- Portfolio (illustrative weights, $100,000): 1-day 99% historical VaR 7.0% ($7,037); CVaR 7.8%; normal VaR 6.2%; Student-t Monte Carlo VaR 7.0%.
- VaR backtest (99%): 22 exceptions vs 7.8 expected over 775 days; Kupiec p-value 0.00 -> model rejected (5% test).
- Volatility-adaptive models: historical 22 breaches (fail); ewma 11 breaches (pass); garch 13 breaches (fail); garch_fhs 14 breaches (fail) at 99%. Pass = Kupiec and Christoffersen independence p >= 0.05. Portfolio GARCH persistence 0.999.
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

## VaR model comparison (out-of-sample backtest)

|                      |   exceptions |   expected |   p_kupiec |   p_independence |   p_conditional_coverage |   avg_VaR | verdict   |
|:---------------------|-------------:|-----------:|-----------:|-----------------:|-------------------------:|----------:|:----------|
| (0.95, 'historical') |           53 |     38.750 |      0.026 |            0.030 |                    0.008 |     0.039 | fail      |
| (0.95, 'ewma')       |           38 |     38.750 |      0.901 |            0.009 |                    0.034 |     0.045 | fail      |
| (0.95, 'garch')      |           39 |     38.750 |      0.967 |            0.174 |                    0.396 |     0.042 | pass      |
| (0.95, 'garch_fhs')  |           55 |     38.750 |      0.012 |            0.046 |                    0.006 |     0.038 | fail      |
| (0.99, 'historical') |           22 |      7.750 |      0.000 |            0.022 |                    0.000 |     0.057 | fail      |
| (0.99, 'ewma')       |           11 |      7.750 |      0.270 |            0.142 |                    0.185 |     0.064 | pass      |
| (0.99, 'garch')      |           13 |      7.750 |      0.084 |            0.016 |                    0.012 |     0.060 | fail      |
| (0.99, 'garch_fhs')  |           14 |      7.750 |      0.043 |            0.022 |                    0.009 |     0.058 | fail      |

## Scenario valuation (implied price per share)

| ticker   | currency   |   price |   current_EV_sales |   Bear_price |   Base_price |   Bull_price |
|:---------|:-----------|--------:|-------------------:|-------------:|-------------:|-------------:|
| AVAV     | USD        |  135.74 |               3.21 |        69.82 |       126.74 |       188.04 |
| KTOS     | USD        |   33.09 |               2.33 |        21.01 |        35.00 |        50.41 |
| PARRO.PA | EUR        |    8.17 |               2.16 |         4.11 |         7.60 |        12.22 |
| ALDRV.PA | EUR        |    0.16 |               1.62 |         0.04 |         0.10 |         0.22 |