"""Project configuration: universe, benchmarks, portfolio and fundamentals snapshot."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
CHART_DIR = OUTPUT_DIR / "charts"

START_DATE = "2023-01-01"

# ticker -> metadata
STOCKS = {
    "AVAV": {"name": "AeroVironment", "region": "US", "currency": "USD", "benchmark": "^GSPC"},
    "KTOS": {"name": "Kratos", "region": "US", "currency": "USD", "benchmark": "^GSPC"},
    "PARRO.PA": {"name": "Parrot", "region": "EU", "currency": "EUR", "benchmark": "^STOXX"},
    "ALDRV.PA": {"name": "Drone Volt", "region": "EU", "currency": "EUR", "benchmark": "^STOXX"},
}
BENCHMARKS = {"^GSPC": "S&P 500", "^STOXX": "STOXX Europe 600"}
FX_TICKER = "EURUSD=X"  # USD per 1 EUR

# SEC EDGAR CIKs for the US names (used for quarterly fundamentals)
SEC_CIK = {"AVAV": 1368622, "KTOS": 1069258}
# SEC asks automated clients to identify themselves. Put your own name and email here.
SEC_USER_AGENT = "Viacheslav Kosianchuk aghanimuser@gmail.com"

# Illustrative thematic sleeve from the research article (weights sum to 1)
PORTFOLIO_WEIGHTS = {"AVAV": 0.45, "KTOS": 0.30, "PARRO.PA": 0.20, "ALDRV.PA": 0.05}
PORTFOLIO_VALUE_USD = 100_000

RISK_FREE_RATE = 0.04      # annual, used for Sharpe / Sortino
TRADING_DAYS = 252
VAR_LEVELS = (0.95, 0.99)
VAR_BACKTEST_WINDOW = 250  # rolling estimation window (days)
LIQUIDITY_PARTICIPATION = 0.20  # max share of daily volume we would trade

# Fundamentals snapshot (millions, reporting currency) taken from company releases.
# Update before publishing. Sources are listed in data/fundamentals_eu.csv and the README.
VALUATION_INPUTS = {
    # revenue_base: next-12-month revenue anchor; net_debt: debt minus cash & investments
    "AVAV": {"currency": "USD", "shares_m": 50.82, "net_debt": 234.0, "revenue_base": 2225.0,
             "period": "FY2027 guidance midpoint (to Apr-2027)"},
    "KTOS": {"currency": "USD", "shares_m": 188.27, "net_debt": -1214.0, "revenue_base": 2150.0,
             "period": "CY2027 guidance midpoint"},
    "PARRO.PA": {"currency": "EUR", "shares_m": 30.94, "net_debt": -15.0, "revenue_base": 110.0,
                 "period": "FY2026 guidance (net cash is an estimate - verify)"},
    "ALDRV.PA": {"currency": "EUR", "shares_m": 92.0, "net_debt": 0.0, "revenue_base": 9.0,
                 "period": "FY2026 run-rate estimate (verify shares and net debt)"},
}

# EV/Sales multiples and revenue change vs base for each scenario
SCENARIOS = {
    "Bear": {"revenue_change": -0.15, "ev_sales": {"AVAV": 2.0, "KTOS": 1.5, "PARRO.PA": 1.2, "ALDRV.PA": 0.5}},
    "Base": {"revenue_change": 0.00, "ev_sales": {"AVAV": 3.0, "KTOS": 2.5, "PARRO.PA": 2.0, "ALDRV.PA": 1.0}},
    "Bull": {"revenue_change": 0.10, "ev_sales": {"AVAV": 4.0, "KTOS": 3.5, "PARRO.PA": 3.0, "ALDRV.PA": 2.0}},
}

# Hypothetical stress scenarios: instantaneous price shocks in local currency
STRESS_SCENARIOS = {
    "US budget delay (CR extended)": {"AVAV": -0.25, "KTOS": -0.30, "PARRO.PA": -0.05, "ALDRV.PA": -0.05, "fx": 0.0},
    "Growth / tech sell-off": {"AVAV": -0.30, "KTOS": -0.35, "PARRO.PA": -0.25, "ALDRV.PA": -0.40, "fx": 0.0},
    "EU defense procurement wave": {"AVAV": 0.00, "KTOS": 0.00, "PARRO.PA": 0.25, "ALDRV.PA": 0.40, "fx": 0.02},
    "Chip export controls": {"AVAV": -0.20, "KTOS": -0.15, "PARRO.PA": -0.20, "ALDRV.PA": -0.25, "fx": 0.0},
    "Euro -10% vs USD": {"AVAV": 0.00, "KTOS": 0.00, "PARRO.PA": 0.00, "ALDRV.PA": 0.00, "fx": -0.10},
}
