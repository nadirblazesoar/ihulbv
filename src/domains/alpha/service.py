"""Pure point-in-time alpha service using only a trailing window."""
from __future__ import annotations
import pandas as pd
from src.domains.alpha import tools
from src.domains.alpha.config import AlphaConfigModel


def technical_cash_flow_signal(bars_asof: pd.DataFrame, cfg: AlphaConfigModel) -> float:
    """Point-in-time Technical Cash Flow (CMF + MFI) with Long/Short and Volatility Sizing."""
    if len(bars_asof) < cfg.lookback + 1:
        return 0.0

    # 1. Chaikin Money Flow: [-1.0, 1.0]
    cmf_val = float(tools.chaikin_money_flow(bars_asof, window=cfg.lookback).iloc[-1])

    # 2. Money Flow Index: [0, 100] -> normalized to [-1.0, 1.0] around 50
    mfi_val = float(tools.money_flow_index(bars_asof, window=min(cfg.lookback, 14)).iloc[-1])
    mfi_norm = (mfi_val - 50.0) / 50.0

    # 3. Trailing Price Momentum: [-1.0, 1.0]
    window = bars_asof.tail(cfg.lookback + 1)
    past = float(window["close"].iloc[0])
    last = float(window["close"].iloc[-1])
    ret = (last - past) / past if past > 0 else 0.0
    mom = float(max(-1.0, min(1.0, ret * 10.0)))

    # Composite score: 50% CMF + 20% MFI + 30% Momentum
    score = 0.5 * cmf_val + 0.2 * mfi_norm + 0.3 * mom

    # 4. Volatility sizing (inverse volatility to reduce portfolio drawdown)
    hist = bars_asof.iloc[:-1]
    if len(hist) >= 5:
        r = hist["close"].pct_change().dropna().tail(20)
        vol = float(r.std()) if len(r) > 1 else 0.01
    else:
        vol = 0.01

    target_vol = 0.01
    vol_scale = float(min(1.5, max(0.5, target_vol / (vol + 1e-6))))

    # Long when score > 0.05, Short when score < -0.05
    return float(max(-1.0, min(1.0, score * vol_scale)))


def fast_alpha_signal(bars_asof: pd.DataFrame, cfg: AlphaConfigModel) -> float:
    """Fast-reacting alpha signal: breakout, reversion, or composite."""
    if len(bars_asof) < cfg.lookback + 1:
        return 0.0

    strategy = getattr(cfg, "strategy", "fast_composite")
    if strategy == "fast_breakout":
        score = tools.fast_breakout(bars_asof, window=cfg.lookback)
    elif strategy == "fast_reversion":
        score = tools.fast_mean_reversion(bars_asof, window=cfg.lookback)
    else:  # fast_composite
        fb = tools.fast_breakout(bars_asof, window=cfg.lookback)
        cmf = float(tools.chaikin_money_flow(bars_asof, window=max(cfg.lookback, 5)).iloc[-1])
        window = bars_asof.tail(cfg.lookback + 1)
        p0 = float(window["close"].iloc[0])
        p1 = float(window["close"].iloc[-1])
        mom = (p1 - p0) / p0 if p0 > 0 else 0.0
        raw = 0.5 * fb + 0.3 * cmf + 0.2 * max(-1.0, min(1.0, mom * 15.0))
        # Deadband to cut excessive churn and survive slippage stress
        score = raw if abs(raw) > 0.15 else 0.0

    hist = bars_asof.iloc[:-1]
    vol = float(hist["close"].pct_change().dropna().tail(10).std()) if len(hist) >= 5 else 0.01
    vol = max(vol, 0.005)
    vol_scale = float(min(1.5, max(0.5, 0.01 / vol)))

    return float(max(-1.0, min(1.0, score * vol_scale)))



def momentum_signal(bars_asof: pd.DataFrame, cfg: AlphaConfigModel) -> float:
    """`bars_asof` is filtered to `ts<=t` by the repository."""
    strat = getattr(cfg, "strategy", "momentum")
    if strat == "cash_flow":
        return technical_cash_flow_signal(bars_asof, cfg)
    if strat.startswith("fast_"):
        return fast_alpha_signal(bars_asof, cfg)

    if len(bars_asof) < cfg.lookback + 1:
        return 0.0
    window = bars_asof.tail(cfg.lookback + 1)
    past = window["close"].iloc[0]
    last = window["close"].iloc[-1]
    if past == 0:
        return 0.0
    ret = (last - past) / past
    return float(max(-1.0, min(1.0, ret * 10)))


