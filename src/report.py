"""Run the full analysis and write tables, charts and a summary to outputs/.

Usage:
    python -m src.report
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import (BENCHMARKS, CHART_DIR, DATA_DIR, OUTPUT_DIR, PORTFOLIO_VALUE_USD,
                    STOCKS, STRESS_SCENARIOS, VAR_BACKTEST_WINDOW, VAR_LEVELS)
from src import risk, valuation, var_models

COLORS = {"AVAV": "#1f5fa8", "KTOS": "#5b9bd5", "PARRO.PA": "#c0504d", "ALDRV.PA": "#e8a09e",
          "^GSPC": "#404040", "^STOXX": "#909090"}


def label(t: str) -> str:
    return STOCKS.get(t, {}).get("name") or BENCHMARKS.get(t, t)


def style(ax, title: str):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def chart_performance(prices: pd.DataFrame):
    cols = list(STOCKS) + list(BENCHMARKS)
    norm = prices[cols].dropna() / prices[cols].dropna().iloc[0] * 100
    fig, ax = plt.subplots(figsize=(10, 5))
    for t in cols:
        ls = "--" if t in BENCHMARKS else "-"
        ax.plot(norm.index, norm[t], ls, color=COLORS[t], label=label(t), lw=1.6)
    ax.set_yscale("log")
    ax.set_ylabel("Indexed to 100 (log scale)")
    style(ax, "Total price performance vs benchmarks")
    ax.legend(frameon=False, ncol=3)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "performance.png", dpi=150)
    plt.close(fig)


def chart_drawdowns(prices: pd.DataFrame):
    dd = risk.drawdown_series(prices[list(STOCKS)])
    fig, ax = plt.subplots(figsize=(10, 4))
    for t in STOCKS:
        ax.plot(dd.index, dd[t] * 100, color=COLORS[t], label=label(t), lw=1.4)
    ax.set_ylabel("Drawdown from peak, %")
    style(ax, "Drawdowns")
    ax.legend(frameon=False, ncol=4)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "drawdowns.png", dpi=150)
    plt.close(fig)


def chart_rolling_vol(prices: pd.DataFrame):
    rv = risk.rolling_volatility(prices[list(STOCKS) + list(BENCHMARKS)])
    fig, ax = plt.subplots(figsize=(10, 4))
    for t in rv.columns:
        ax.plot(rv.index, rv[t] * 100, "--" if t in BENCHMARKS else "-", color=COLORS[t], label=label(t), lw=1.3)
    ax.set_ylabel("Annualised volatility, % (63-day)")
    style(ax, "Rolling volatility")
    ax.legend(frameon=False, ncol=3)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "rolling_volatility.png", dpi=150)
    plt.close(fig)


def chart_correlation(corr: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    names = [label(t) for t in corr.columns]
    ax.set_xticks(range(len(names)), names, rotation=45, ha="right")
    ax.set_yticks(range(len(names)), names)
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Daily return correlation", loc="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "correlation.png", dpi=150)
    plt.close(fig)


def chart_var_backtest(bt: pd.DataFrame, level: float):
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(bt.index, bt["return"] * 100, color="#909090", lw=0.7, label="Daily portfolio return")
    ax.plot(bt.index, -bt["VaR"] * 100, color="#c0504d", lw=1.4, label=f"-VaR {level:.0%}")
    exc = bt[bt["exception"]]
    ax.scatter(exc.index, exc["return"] * 100, color="#c0504d", s=14, zorder=3, label="Exceptions")
    ax.set_ylabel("%")
    style(ax, f"Rolling historical VaR backtest ({VAR_BACKTEST_WINDOW}-day window)")
    ax.legend(frameon=False, ncol=3)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "var_backtest.png", dpi=150)
    plt.close(fig)


def chart_risk_contribution(rc: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 3.5))
    names = [label(t) for t in rc.index]
    x = np.arange(len(names))
    ax.bar(x - 0.2, rc["weight"] * 100, 0.4, color="#bfbfbf", label="Capital weight")
    ax.bar(x + 0.2, rc["share_of_risk"] * 100, 0.4, color="#1f5fa8", label="Share of portfolio VaR")
    ax.set_xticks(x, names)
    ax.set_ylabel("%")
    style(ax, "Capital vs risk allocation")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "risk_contribution.png", dpi=150)
    plt.close(fig)


MODEL_STYLE = {"historical": ("Historical (250d)", "#c0504d"), "ewma": ("EWMA (lambda 0.94)", "#1f5fa8"),
               "garch": ("GARCH(1,1)", "#5b9bd5"), "garch_fhs": ("GARCH filtered HS", "#e8a09e")}


def chart_model_comparison(fc: pd.DataFrame, tbl: pd.DataFrame, level: float):
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw={"width_ratios": [3, 1]})
    ax.plot(fc.index, fc["return"] * 100, color="#bfbfbf", lw=0.7, label="Daily portfolio return")
    for m in ["historical", "ewma"]:
        name, color = MODEL_STYLE[m]
        ax.plot(fc.index, -fc[m] * 100, color=color, lw=1.4, label=f"-VaR {name}")
    ax.set_ylabel("%")
    style(ax, f"{level:.0%} one-day VaR: fixed window vs volatility-adaptive")
    ax.legend(frameon=False, ncol=3, fontsize=8)
    names = [MODEL_STYLE[m][0] for m in tbl.index]
    colors = [MODEL_STYLE[m][1] for m in tbl.index]
    ax2.barh(names, tbl["exceptions"], color=colors)
    ax2.axvline(tbl["expected"].iloc[0], color="#404040", ls="--", lw=1)
    ax2.text(tbl["expected"].iloc[0], len(tbl) - 0.45, " expected", fontsize=8, va="bottom")
    ax2.invert_yaxis()
    style(ax2, "Breaches")
    ax2.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "var_model_comparison.png", dpi=150)
    plt.close(fig)


def pct(x: float) -> str:
    return f"{x:.1%}"


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    prices = risk.load_prices(DATA_DIR)
    volumes = pd.read_csv(DATA_DIR / "volumes.csv", index_col=0, parse_dates=True)
    demo = (DATA_DIR / "DEMO_DATA").exists()
    ytd_start = f"{prices.index.max().year}-01-01"

    perf = risk.performance_table(prices, ytd_start)
    corr = risk.correlation_matrix(prices)
    asset_rets, port_r, w = risk.portfolio_returns(prices)

    var_tbl = risk.var_table(pd.concat([asset_rets, port_r.rename("PORTFOLIO")], axis=1), VAR_LEVELS)
    mc = {lvl: risk.var_monte_carlo(asset_rets, w, lvl) for lvl in VAR_LEVELS}
    var_tbl.loc[var_tbl["series"] == "PORTFOLIO", "VaR_monte_carlo_t"] = var_tbl.loc[
        var_tbl["series"] == "PORTFOLIO", "level"].map(mc)

    backtests = {}
    for lvl in VAR_LEVELS:
        bt_df, bt_res = risk.backtest_var(port_r, lvl, VAR_BACKTEST_WINDOW)
        backtests[lvl] = bt_res
        if lvl == VAR_LEVELS[-1]:
            chart_var_backtest(bt_df, lvl)
    model_cmp, forecasts = {}, {}
    for lvl in VAR_LEVELS:
        model_cmp[lvl], forecasts[lvl] = var_models.compare_models(port_r, lvl, VAR_BACKTEST_WINDOW)
    model_tbl = pd.concat(model_cmp, names=["level"])
    chart_model_comparison(forecasts[VAR_LEVELS[-1]], model_cmp[VAR_LEVELS[-1]], VAR_LEVELS[-1])
    garch_params = pd.Series(var_models.fit_garch(port_r.dropna().values))

    rc = risk.risk_contribution(asset_rets, w, VAR_LEVELS[-1])
    liq = risk.liquidity_table(prices, volumes)
    liq["max_position_1day_usd"] = risk.max_position_for_days(liq, 1)
    hist_stress = risk.historical_stress(port_r)
    hypo_stress = risk.hypothetical_stress(STRESS_SCENARIOS)
    val = valuation.scenario_valuation(prices.ffill().iloc[-1])

    for name, df in {"performance": perf, "correlation": corr, "var": var_tbl, "risk_contribution": rc,
                     "liquidity": liq, "stress_historical": hist_stress, "stress_hypothetical": hypo_stress,
                     "valuation_scenarios": val, "var_model_comparison": model_tbl,
                     "garch_params": garch_params,
                     "var_backtest": pd.DataFrame(backtests).T}.items():
        df.to_csv(OUTPUT_DIR / f"{name}.csv")

    chart_performance(prices)
    chart_drawdowns(prices)
    chart_rolling_vol(prices)
    chart_correlation(corr)
    chart_risk_contribution(rc)

    # ----- summary -----
    lvl = VAR_LEVELS[-1]
    pv = var_tbl[(var_tbl.series == "PORTFOLIO") & (var_tbl.level == lvl)].iloc[0]
    top_risk = rc["share_of_risk"].idxmax()
    worst_hypo = hypo_stress.iloc[0]
    illiquid = liq["days_to_liquidate"].idxmax()
    bt = backtests[lvl]
    lines = [
        "# Results summary",
        "",
        "**DEMO DATA - synthetic numbers for testing only.**" if demo else
        f"Data through {prices.index.max():%Y-%m-%d}.",
        "",
        f"- Portfolio (illustrative weights, ${PORTFOLIO_VALUE_USD:,.0f}): 1-day {lvl:.0%} historical VaR "
        f"{pct(pv.VaR_historical)} (${pv.VaR_historical * PORTFOLIO_VALUE_USD:,.0f}); "
        f"CVaR {pct(pv.CVaR_historical)}; normal VaR {pct(pv.VaR_parametric)}; "
        f"Student-t Monte Carlo VaR {pct(pv.VaR_monte_carlo_t)}.",
        f"- VaR backtest ({lvl:.0%}): {bt['exceptions']} exceptions vs {bt['expected']:.1f} expected "
        f"over {bt['observations']} days; Kupiec p-value {bt['p_value']:.2f} -> {bt['verdict']}.",
        "- Volatility-adaptive models: "
        + "; ".join(f"{m} {r.exceptions} breaches ({r.verdict})" for m, r in model_cmp[lvl].iterrows())
        + f" at {lvl:.0%}. Pass = Kupiec and Christoffersen independence p >= 0.05. "
        f"Portfolio GARCH persistence {garch_params['persistence']:.3f}.",
        f"- Largest risk contributor: {label(top_risk)} - {pct(rc.loc[top_risk, 'share_of_risk'])} of VaR "
        f"on {pct(rc.loc[top_risk, 'weight'])} of capital.",
        f"- Worst hypothetical stress: '{worst_hypo.scenario}' -> {pct(worst_hypo.portfolio_return)} "
        f"(${worst_hypo.pnl_usd:,.0f}).",
        f"- Least liquid position: {label(illiquid)} - {liq.loc[illiquid, 'days_to_liquidate']:.1f} days to exit "
        f"at {int(risk.LIQUIDITY_PARTICIPATION * 100)}% of daily volume.",
        "",
        "## Performance",
        "",
        perf[["name", "YTD", "CAGR", "ann_vol", "sharpe", "max_drawdown", "beta_vs_local_index"]]
        .to_markdown(floatfmt=".2f"),
        "",
        "## VaR model comparison (out-of-sample backtest)",
        "",
        model_tbl[["exceptions", "expected", "p_kupiec", "p_independence", "p_conditional_coverage",
                   "avg_VaR", "verdict"]].to_markdown(floatfmt=".3f"),
        "",
        "## Scenario valuation (implied price per share)",
        "",
        val[["currency", "price", "current_EV_sales", "Bear_price", "Base_price", "Bull_price"]]
        .to_markdown(floatfmt=".2f"),
    ]
    (OUTPUT_DIR / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines[:9]))
    print(f"\nTables and charts written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
