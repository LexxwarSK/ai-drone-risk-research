"""Scenario valuation: implied share price from EV/Sales multiples under bear/base/bull cases."""
import pandas as pd

from config import SCENARIOS, VALUATION_INPUTS


def scenario_valuation(last_prices: pd.Series) -> pd.DataFrame:
    rows = []
    for t, inp in VALUATION_INPUTS.items():
        price = float(last_prices[t])
        market_cap = price * inp["shares_m"]
        current_ev = market_cap + inp["net_debt"]
        row = {"ticker": t, "currency": inp["currency"], "price": price,
               "current_EV_sales": current_ev / inp["revenue_base"], "revenue_basis": inp["period"]}
        for name, sc in SCENARIOS.items():
            revenue = inp["revenue_base"] * (1 + sc["revenue_change"])
            equity = sc["ev_sales"][t] * revenue - inp["net_debt"]
            implied = max(equity, 0) / inp["shares_m"]
            row[f"{name}_price"] = implied
            row[f"{name}_upside"] = implied / price - 1
        rows.append(row)
    return pd.DataFrame(rows).set_index("ticker")


def reverse_dcf_growth(ev: float, fcf_margin: float, revenue: float, wacc: float = 0.10,
                       terminal_growth: float = 0.03, years: int = 10) -> float:
    """Revenue CAGR the market price implies, given a steady-state FCF margin (bisection)."""
    def value(g: float) -> float:
        total, rev = 0.0, revenue
        for yr in range(1, years + 1):
            rev *= 1 + g
            total += rev * fcf_margin / (1 + wacc) ** yr
        terminal = rev * (1 + terminal_growth) * fcf_margin / (wacc - terminal_growth)
        return total + terminal / (1 + wacc) ** years

    lo, hi = -0.5, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if value(mid) < ev:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
