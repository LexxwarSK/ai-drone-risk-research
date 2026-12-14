"""Risk analytics: performance, VaR/CVaR, VaR backtesting, risk contribution, liquidity, stress tests."""
import numpy as np
import pandas as pd
from scipy import stats

from config import (BENCHMARKS, FX_TICKER, LIQUIDITY_PARTICIPATION, PORTFOLIO_VALUE_USD,
                    PORTFOLIO_WEIGHTS, RISK_FREE_RATE, STOCKS, TRADING_DAYS)


# ---------- data preparation ----------

def load_prices(data_dir) -> pd.DataFrame:
    return pd.read_csv(data_dir / "prices.csv", index_col=0, parse_dates=True).sort_index()


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change(fill_method=None)


def usd_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Convert EUR-listed stocks to USD so a US investor's portfolio risk includes FX risk."""
    # US and EU exchanges have different holidays: carry the last close forward (max 5 days)
    # so a holiday on one side does not delete the other side's return.
    prices = prices.ffill(limit=5)
    fx = prices[FX_TICKER]
    out = prices[list(STOCKS)].copy()
    for t, meta in STOCKS.items():
        if meta["currency"] == "EUR":
            out[t] = prices[t] * fx
    return out


# ---------- performance ----------

def max_drawdown(prices: pd.Series) -> float:
    s = prices.dropna()
    return float((s / s.cummax() - 1).min())


def drawdown_series(prices: pd.DataFrame) -> pd.DataFrame:
    return prices / prices.cummax() - 1


def beta(asset: pd.Series, bench: pd.Series) -> float:
    df = pd.concat([asset, bench], axis=1).dropna()
    if len(df) < 30:
        return np.nan
    cov = np.cov(df.iloc[:, 0], df.iloc[:, 1])
    return float(cov[0, 1] / cov[1, 1])


def performance_table(prices: pd.DataFrame, ytd_start: str | None = None) -> pd.DataFrame:
    # each series on its own trading calendar
    rets = {t: prices[t].dropna().pct_change().dropna() for t in prices.columns}
    rf_daily = RISK_FREE_RATE / TRADING_DAYS
    rows = []
    for t in list(STOCKS) + list(BENCHMARKS):
        r = rets[t]
        p = prices[t].dropna()
        years = len(r) / TRADING_DAYS
        cagr = (p.iloc[-1] / p.iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan
        vol = r.std() * np.sqrt(TRADING_DAYS)
        downside = r[r < 0].std() * np.sqrt(TRADING_DAYS)
        excess = r.mean() - rf_daily
        row = {
            "ticker": t,
            "name": STOCKS.get(t, {}).get("name", BENCHMARKS.get(t)),
            "last_price": p.iloc[-1],
            "CAGR": cagr,
            "ann_vol": vol,
            "sharpe": excess / r.std() * np.sqrt(TRADING_DAYS),
            "sortino": excess * TRADING_DAYS / downside if downside else np.nan,
            "max_drawdown": max_drawdown(p),
            "skew": stats.skew(r),
            "excess_kurtosis": stats.kurtosis(r),
        }
        if ytd_start:
            p_ytd = p[p.index < ytd_start]
            row["YTD"] = p.iloc[-1] / p_ytd.iloc[-1] - 1 if len(p_ytd) else np.nan
        bench = STOCKS.get(t, {}).get("benchmark")
        row["beta_vs_local_index"] = beta(r, rets[bench]) if bench else 1.0
        rows.append(row)
    return pd.DataFrame(rows).set_index("ticker")


def rolling_volatility(prices: pd.DataFrame, window: int = 63) -> pd.DataFrame:
    return pd.DataFrame({t: prices[t].dropna().pct_change().rolling(window).std() * np.sqrt(TRADING_DAYS)
                         for t in prices.columns})


# ---------- Value at Risk ----------

def var_historical(r: pd.Series, level: float) -> float:
    return float(-np.nanpercentile(r, (1 - level) * 100))


def cvar_historical(r: pd.Series, level: float) -> float:
    cutoff = -var_historical(r, level)
    tail = r[r <= cutoff]
    return float(-tail.mean())


def var_parametric(r: pd.Series, level: float) -> float:
    """Normal (variance-covariance) VaR. Understates risk when returns are fat-tailed."""
    return float(-(r.mean() + stats.norm.ppf(1 - level) * r.std()))


def var_cornish_fisher(r: pd.Series, level: float) -> float:
    """Modified VaR adjusting the normal quantile for skewness and kurtosis."""
    z = stats.norm.ppf(1 - level)
    s, k = stats.skew(r), stats.kurtosis(r)
    z_cf = z + (z**2 - 1) * s / 6 + (z**3 - 3 * z) * k / 24 - (2 * z**3 - 5 * z) * s**2 / 36
    var = float(-(r.mean() + z_cf * r.std()))
    # With very high skew/kurtosis the expansion stops being monotonic and can give nonsense
    # (e.g. a negative VaR). Report it as unavailable rather than a misleading number.
    return var if var > 0 else np.nan


def var_monte_carlo(returns: pd.DataFrame, weights: np.ndarray, level: float,
                    n_sims: int = 100_000, seed: int = 42) -> float:
    """Portfolio VaR from a multivariate Student-t (df=4) fit to the covariance matrix."""
    rng = np.random.default_rng(seed)
    mu, cov = returns.mean().values, returns.cov().values
    dof = 4
    z = rng.multivariate_normal(np.zeros(len(mu)), cov * (dof - 2) / dof, size=n_sims)
    chi = rng.chisquare(dof, size=(n_sims, 1))
    sims = mu + z / np.sqrt(chi / dof)
    port = sims @ weights
    return float(-np.percentile(port, (1 - level) * 100))


def var_table(returns: pd.DataFrame, levels) -> pd.DataFrame:
    rows = []
    for col in returns.columns:
        r = returns[col].dropna()
        for lvl in levels:
            rows.append({"series": col, "level": lvl,
                         "VaR_historical": var_historical(r, lvl),
                         "VaR_parametric": var_parametric(r, lvl),
                         "VaR_cornish_fisher": var_cornish_fisher(r, lvl),
                         "CVaR_historical": cvar_historical(r, lvl)})
    return pd.DataFrame(rows)


def kupiec_pof(exceptions: int, n: int, level: float) -> dict:
    """Kupiec proportion-of-failures test: is the exception rate consistent with the VaR level?"""
    p = 1 - level
    x = exceptions
    if n == 0:
        return {"exceptions": 0, "observations": 0, "expected": 0, "LR": np.nan, "p_value": np.nan}
    phat = x / n
    ll_null = (n - x) * np.log(1 - p) + x * np.log(p)
    ll_alt = ((n - x) * np.log(1 - phat) if phat < 1 else 0) + (x * np.log(phat) if x > 0 else 0)
    lr = -2 * (ll_null - ll_alt)
    return {"exceptions": x, "observations": n, "expected": n * p,
            "LR": lr, "p_value": float(1 - stats.chi2.cdf(lr, df=1))}


def backtest_var(r: pd.Series, level: float, window: int) -> tuple[pd.DataFrame, dict]:
    """Rolling one-day historical VaR estimated on the previous `window` days, compared to next-day loss."""
    r = r.dropna()
    var_est = -r.rolling(window).quantile(1 - level).shift(1)
    df = pd.DataFrame({"return": r, "VaR": var_est}).dropna()
    df["exception"] = -df["return"] > df["VaR"]
    result = kupiec_pof(int(df["exception"].sum()), len(df), level)
    result["verdict"] = "model OK (5% test)" if result["p_value"] >= 0.05 else "model rejected (5% test)"
    return df, result


# ---------- portfolio ----------

def portfolio_returns(prices: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, np.ndarray]:
    asset_rets = simple_returns(usd_prices(prices)).dropna()
    w = np.array([PORTFOLIO_WEIGHTS[t] for t in asset_rets.columns])
    return asset_rets, asset_rets @ w, w


def risk_contribution(asset_rets: pd.DataFrame, w: np.ndarray, level: float) -> pd.DataFrame:
    """Component VaR (parametric): how much of portfolio risk each position contributes."""
    cov = asset_rets.cov().values
    port_sd = np.sqrt(w @ cov @ w)
    z = stats.norm.ppf(level)
    marginal = cov @ w / port_sd
    component = w * marginal * z
    total = component.sum()
    return pd.DataFrame({
        "weight": w,
        "component_VaR_pct": component,
        "share_of_risk": component / total,
    }, index=asset_rets.columns)


def correlation_matrix(prices: pd.DataFrame) -> pd.DataFrame:
    cols = list(STOCKS) + list(BENCHMARKS)
    return simple_returns(prices[cols].ffill(limit=5)).corr()


# ---------- liquidity ----------

def liquidity_table(prices: pd.DataFrame, volumes: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    fx_last = prices[FX_TICKER].ffill().iloc[-1]
    rows = []
    for t, meta in STOCKS.items():
        adv_shares = volumes[t].tail(window).median()
        px = prices[t].dropna().iloc[-1]
        adv_value = adv_shares * px * (fx_last if meta["currency"] == "EUR" else 1.0)
        position = PORTFOLIO_WEIGHTS[t] * PORTFOLIO_VALUE_USD
        tradable_per_day = adv_value * LIQUIDITY_PARTICIPATION
        rows.append({"ticker": t, "median_daily_value_usd": adv_value,
                     "position_usd": position,
                     "days_to_liquidate": position / tradable_per_day if tradable_per_day else np.inf})
    return pd.DataFrame(rows).set_index("ticker")


def max_position_for_days(liq: pd.DataFrame, days: float = 1.0) -> pd.Series:
    """Largest position (USD) that can be exited within `days` at the participation limit."""
    return liq["median_daily_value_usd"] * LIQUIDITY_PARTICIPATION * days


# ---------- stress testing ----------

def historical_stress(port_r: pd.Series, horizons=(1, 5, 20)) -> pd.DataFrame:
    rows = []
    wealth = (1 + port_r).cumprod()
    for h in horizons:
        window_ret = wealth / wealth.shift(h) - 1
        worst_end = window_ret.idxmin()
        rows.append({"horizon_days": h, "worst_return": float(window_ret.min()),
                     "window_end": worst_end.date(),
                     "loss_usd": float(-window_ret.min() * PORTFOLIO_VALUE_USD)})
    return pd.DataFrame(rows)


def hypothetical_stress(scenarios: dict) -> pd.DataFrame:
    rows = []
    for name, shocks in scenarios.items():
        fx = shocks.get("fx", 0.0)
        pnl = 0.0
        for t, w in PORTFOLIO_WEIGHTS.items():
            local = shocks.get(t, 0.0)
            usd_ret = (1 + local) * (1 + fx) - 1 if STOCKS[t]["currency"] == "EUR" else local
            pnl += w * usd_ret
        rows.append({"scenario": name, "portfolio_return": pnl, "pnl_usd": pnl * PORTFOLIO_VALUE_USD})
    return pd.DataFrame(rows).sort_values("portfolio_return")
