"""Unit tests for the risk engine. Run:  python -m pytest -q"""
import numpy as np
import pandas as pd
import pytest
from scipy import stats

from src import risk, var_models


@pytest.fixture
def normal_returns():
    rng = np.random.default_rng(0)
    return pd.Series(rng.normal(0, 0.01, 200_000))


def test_historical_var_matches_normal_quantile(normal_returns):
    expected = -stats.norm.ppf(0.01) * 0.01
    assert risk.var_historical(normal_returns, 0.99) == pytest.approx(expected, rel=0.02)
    assert risk.var_parametric(normal_returns, 0.99) == pytest.approx(expected, rel=0.01)


def test_cvar_exceeds_var(normal_returns):
    assert risk.cvar_historical(normal_returns, 0.99) > risk.var_historical(normal_returns, 0.99)


def test_kupiec_accepts_correct_rate_and_rejects_bad_rate():
    assert risk.kupiec_pof(10, 1000, 0.99)["p_value"] > 0.9
    assert risk.kupiec_pof(30, 1000, 0.99)["p_value"] < 0.001


def test_christoffersen_detects_clustering():
    spread = np.zeros(1000, dtype=int)
    spread[::100] = 1                      # 10 isolated breaches
    clustered = np.zeros(1000, dtype=int)
    clustered[500:510] = 1                 # 10 breaches in a row
    assert var_models.christoffersen(spread, 0.99)["p_independence"] > 0.5
    assert var_models.christoffersen(clustered, 0.99)["p_independence"] < 0.001


def test_max_drawdown():
    prices = pd.Series([100, 120, 60, 90, 130])
    assert risk.max_drawdown(prices) == pytest.approx(-0.5)


def test_component_var_sums_to_portfolio_var():
    rng = np.random.default_rng(1)
    rets = pd.DataFrame(rng.multivariate_normal([0, 0, 0], [[4, 1, 0], [1, 2, 0.5], [0, 0.5, 1]], 5000) / 100,
                        columns=["a", "b", "c"])
    w = np.array([0.5, 0.3, 0.2])
    rc = risk.risk_contribution(rets, w, 0.99)
    port_sd = np.sqrt(w @ rets.cov().values @ w)
    assert rc["component_VaR_pct"].sum() == pytest.approx(stats.norm.ppf(0.99) * port_sd)
    assert rc["share_of_risk"].sum() == pytest.approx(1.0)


def test_garch_recovers_simulated_parameters():
    rng = np.random.default_rng(3)
    omega, alpha, beta = 2e-6, 0.08, 0.90
    n = 6000
    r = np.empty(n)
    s2 = omega / (1 - alpha - beta)
    for t in range(n):
        r[t] = np.sqrt(s2) * rng.standard_normal()
        s2 = omega + alpha * r[t] ** 2 + beta * s2
    fit = var_models.fit_garch(r)
    assert fit["alpha"] == pytest.approx(alpha, abs=0.03)
    assert fit["beta"] == pytest.approx(beta, abs=0.04)


def test_ewma_variance_follows_shock():
    r = np.r_[np.full(50, 0.01), 0.10]
    s2 = var_models.ewma_variance(r, lam=0.94)
    assert s2[-1] > 5 * s2[-2]


def test_hypothetical_stress_is_weighted_sum():
    shocks = {"x": {t: -0.10 for t in risk.STOCKS} | {"fx": 0.0}}
    out = risk.hypothetical_stress(shocks)
    assert out["portfolio_return"].iloc[0] == pytest.approx(-0.10)
