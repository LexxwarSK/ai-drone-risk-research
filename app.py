"""Interactive risk dashboard.  Run:  streamlit run app.py"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import (BENCHMARKS, DATA_DIR, OUTPUT_DIR, PORTFOLIO_VALUE_USD, STOCKS,
                    STRESS_SCENARIOS, VAR_BACKTEST_WINDOW)
from src import risk, valuation

st.set_page_config(page_title="AI Drone Equity Risk Monitor", layout="wide")

NAMES = {**{t: m["name"] for t, m in STOCKS.items()}, **BENCHMARKS}


@st.cache_data
def load():
    prices = risk.load_prices(DATA_DIR)
    volumes = pd.read_csv(DATA_DIR / "volumes.csv", index_col=0, parse_dates=True)
    return prices, volumes


if not (DATA_DIR / "prices.csv").exists():
    st.error("No data yet. Run `python -m src.fetch_data` first.")
    st.stop()

prices, volumes = load()
st.title("AI Drone Equities: US vs Europe - Risk Monitor")
if (DATA_DIR / "DEMO_DATA").exists():
    st.warning("Showing synthetic DEMO data. Run `python -m src.fetch_data` for live market data.")
st.caption(f"Data through {prices.index.max():%Y-%m-%d}. Not investment advice.")

# ---- sidebar ----
st.sidebar.header("Settings")
start = st.sidebar.date_input("Start date", prices.index.min().date(),
                              min_value=prices.index.min().date(), max_value=prices.index.max().date())
level = st.sidebar.select_slider("VaR confidence", options=[0.90, 0.95, 0.975, 0.99], value=0.99)
view = prices[prices.index >= pd.Timestamp(start)]

tab_perf, tab_risk, tab_stress, tab_val = st.tabs(
    ["Performance", "Value at Risk", "Stress & liquidity", "Valuation scenarios"])

with tab_perf:
    cols = list(STOCKS) + list(BENCHMARKS)
    norm = view[cols].dropna()
    norm = (norm / norm.iloc[0] * 100).rename(columns=NAMES)
    st.plotly_chart(px.line(norm, log_y=True, labels={"value": "Indexed to 100", "variable": ""},
                            title="Performance vs benchmarks (log scale)"), width="stretch")
    perf = risk.performance_table(view, f"{view.index.max().year}-01-01")
    st.dataframe(perf.style.format({c: "{:.1%}" for c in ["YTD", "CAGR", "ann_vol", "max_drawdown"]}
                                   | {c: "{:.2f}" for c in ["sharpe", "sortino", "beta_vs_local_index",
                                                            "skew", "excess_kurtosis", "last_price"]}),
                 width="stretch")
    dd = risk.drawdown_series(view[list(STOCKS)]).rename(columns=NAMES) * 100
    st.plotly_chart(px.area(dd, labels={"value": "Drawdown, %", "variable": ""}, title="Drawdowns"),
                    width="stretch")
    corr = risk.correlation_matrix(view).rename(index=NAMES, columns=NAMES)
    st.plotly_chart(px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                              title="Correlation of daily returns"), width="stretch")

with tab_risk:
    asset_rets, port_r, w = risk.portfolio_returns(view)
    r = port_r.dropna()
    c1, c2, c3, c4 = st.columns(4)
    hist = risk.var_historical(r, level)
    c1.metric(f"Historical VaR {level:.1%}", f"{hist:.2%}", f"${hist * PORTFOLIO_VALUE_USD:,.0f}", delta_color="off")
    c2.metric("CVaR (expected shortfall)", f"{risk.cvar_historical(r, level):.2%}")
    c3.metric("Normal VaR", f"{risk.var_parametric(r, level):.2%}")
    c4.metric("Student-t Monte Carlo VaR", f"{risk.var_monte_carlo(asset_rets, w, level):.2%}")
    st.caption(f"One-day horizon, ${PORTFOLIO_VALUE_USD:,.0f} illustrative portfolio in USD "
               "(EUR positions converted, so FX risk is included).")

    bt, res = risk.backtest_var(port_r, level, VAR_BACKTEST_WINDOW)
    fig = go.Figure()
    fig.add_scatter(x=bt.index, y=bt["return"] * 100, mode="lines", name="Daily return", line=dict(width=1))
    fig.add_scatter(x=bt.index, y=-bt["VaR"] * 100, mode="lines", name="-VaR")
    exc = bt[bt["exception"]]
    fig.add_scatter(x=exc.index, y=exc["return"] * 100, mode="markers", name="Exceptions")
    fig.update_layout(title=f"VaR backtest: {res['exceptions']} exceptions vs {res['expected']:.1f} expected "
                            f"(Kupiec p = {res['p_value']:.2f}, {res['verdict']})", yaxis_title="%")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Fixing the model: volatility-adaptive VaR")
    cmp_path = OUTPUT_DIR / "var_model_comparison.csv"
    if cmp_path.exists():
        cmp = pd.read_csv(cmp_path)
        st.markdown("The fixed-window historical model breaches far too often because it reacts slowly "
                    "when volatility jumps. EWMA and GARCH re-scale risk to current volatility. "
                    "A model passes when both the Kupiec (breach count) and Christoffersen "
                    "(no clustering) tests have p >= 0.05. Full sample, recomputed by `python -m src.report`.")
        st.dataframe(cmp.style.format({"level": "{:.0%}", "expected": "{:.1f}", "exception_rate": "{:.2%}",
                                       "p_kupiec": "{:.3f}", "p_independence": "{:.3f}",
                                       "p_conditional_coverage": "{:.3f}", "avg_VaR": "{:.2%}"}),
                     hide_index=True, width="stretch")
        chart = OUTPUT_DIR / "charts" / "var_model_comparison.png"
        if chart.exists():
            st.image(str(chart))
    else:
        st.info("Run `python -m src.report` to compute the model comparison.")

    rc = risk.risk_contribution(asset_rets, w, level).rename(index=NAMES)
    rc_long = rc[["weight", "share_of_risk"]].rename(
        columns={"weight": "Capital weight", "share_of_risk": "Share of VaR"}).reset_index(names="Position")
    st.plotly_chart(px.bar(rc_long.melt(id_vars="Position"), x="Position", y="value", color="variable",
                           barmode="group", labels={"value": "Share", "variable": ""},
                           title="Capital allocation vs risk allocation"), width="stretch")

with tab_stress:
    st.subheader("Hypothetical scenarios")
    hypo = risk.hypothetical_stress(STRESS_SCENARIOS)
    st.dataframe(hypo.style.format({"portfolio_return": "{:.1%}", "pnl_usd": "${:,.0f}"}),
                 hide_index=True, width="stretch")
    st.subheader("Worst historical windows")
    st.dataframe(risk.historical_stress(risk.portfolio_returns(view)[1].dropna())
                 .style.format({"worst_return": "{:.1%}", "loss_usd": "${:,.0f}"}),
                 hide_index=True, width="stretch")
    st.subheader("Liquidity")
    liq = risk.liquidity_table(view, volumes)
    liq["max_position_1day_usd"] = risk.max_position_for_days(liq, 1)
    st.dataframe(liq.rename(index=NAMES).style.format("{:,.1f}"), width="stretch")
    st.caption("Days to liquidate assume trading at most 20% of median daily volume (60 days).")

with tab_val:
    st.subheader("Implied share price under EV/Sales scenarios")
    val = valuation.scenario_valuation(prices.ffill().iloc[-1]).rename(index=NAMES)
    fmt = {c: "{:.1%}" for c in val.columns if c.endswith("upside")}
    fmt |= {c: "{:.2f}" for c in val.columns if c.endswith("price") or c == "current_EV_sales"}
    st.dataframe(val.style.format(fmt), width="stretch")
    st.caption("Inputs (revenue base, net debt, shares, multiples) are set in config.py. "
               "Review them before drawing conclusions.")

if (OUTPUT_DIR / "summary.md").exists():
    with st.expander("Static report summary (outputs/summary.md)"):
        st.markdown((OUTPUT_DIR / "summary.md").read_text())
