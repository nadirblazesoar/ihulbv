# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Automated Fast-Reacting Alpha Discovery Loop.

Iterates over short-horizon alpha candidates (lookback 2-8), evaluates
them under purged walk-forward cross validation with Deflated Sharpe penalty,
and produces a ranked discovery leaderboard.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
import pandas as pd

from evals.gate import (
    CANDIDATE_LOOKBACKS,
    _sharpe_ann,
    _sharpe_d,
    _max_dd,
    purged_embargo_splits,
    deflated_sharpe,
    return_moments,
    panel_backtest,
    SHARPE_MIN,
    DSR_MIN,
    STRESS_MIN,
    STRESS_X5_FLOOR,
    DD_MAX,
)
from src.domains.data.repo import UniverseRepo
from src.domains.data.service import apply_splits
from src.domains.data.synthetic import make_synthetic_market
from src.providers.market import RegimeCostModel
from src.providers.telemetry import Telemetry

FAST_STRATEGIES = ["fast_breakout", "fast_reversion", "fast_composite"]
FAST_LOOKBACKS = [2, 3, 5, 8]


def evaluate_candidate(panel, universe, cost, dates, splits, strat: str, lb: int,
                       total_candidates: int) -> dict:
    """Evaluate a single fast alpha candidate across purged OOS folds and stress tests."""
    rets_1x = panel_backtest(panel, universe, lb, cost, 1.0, strategy=strat)[0]["equity"].pct_change().fillna(0).tolist()
    
    oos = []
    for train, test in splits:
        oos.extend(rets_1x[i] for i in test)
        
    sharpe_oos = _sharpe_ann(oos)
    max_dd = _max_dd(oos)
    sr_d, skew, kurt = return_moments(oos)
    
    # Deflated Sharpe with K trials penalty
    dsr = deflated_sharpe(sr_d, len(oos), skew, kurt, 0.0004, total_candidates)
    
    # Slippage stress tests
    rets_2x = panel_backtest(panel, universe, lb, cost, 2.0, strategy=strat)[0]["equity"].pct_change().fillna(0).tolist()
    oos_2x = [rets_2x[i] for train, test in splits for i in test]
    stress_x2 = _sharpe_ann(oos_2x)
    
    rets_5x = panel_backtest(panel, universe, lb, cost, 5.0, strategy=strat)[0]["equity"].pct_change().fillna(0).tolist()
    oos_5x = [rets_5x[i] for train, test in splits for i in test]
    stress_x5 = _sharpe_ann(oos_5x)
    
    passed = (
        sharpe_oos > SHARPE_MIN
        and dsr > DSR_MIN
        and stress_x2 > STRESS_MIN
        and stress_x5 > STRESS_X5_FLOOR
        and max_dd > DD_MAX
    )
    
    return {
        "strategy": strat,
        "lookback": lb,
        "sharpe_oos": round(sharpe_oos, 4),
        "dsr": round(dsr, 5),
        "stress_x2": round(stress_x2, 4),
        "stress_x5": round(stress_x5, 4),
        "max_dd": round(max_dd, 6),
        "verdict": "PASS" if passed else "FAIL",
    }


def run_discovery_loop(seed: int = 42, top_n: int = 5) -> list[dict]:
    tel = Telemetry()
    mkt = make_synthetic_market(seed)
    panel = apply_splits(mkt.panel, mkt.splits)
    universe = UniverseRepo(mkt.listings)
    cost = RegimeCostModel()
    dates = sorted(panel["ts"].unique())
    
    max_lb = max(FAST_LOOKBACKS)
    splits = purged_embargo_splits(len(dates), 3, max_lb + 1, 5)
    total_candidates = len(FAST_STRATEGIES) * len(FAST_LOOKBACKS)
    
    results = []
    print(f"=== Fast Alpha Discovery Loop (Seed={seed}, Candidates={total_candidates}) ===")
    print(f"{'Strategy':<18} {'Lookback':<9} {'Sharpe OOS':<12} {'DSR':<10} {'Stress 2x':<11} {'Max DD':<11} {'Verdict'}")
    print("-" * 80)
    
    for strat in FAST_STRATEGIES:
        for lb in FAST_LOOKBACKS:
            res = evaluate_candidate(panel, universe, cost, dates, splits, strat, lb, total_candidates)
            results.append(res)
            print(f"{res['strategy']:<18} {res['lookback']:<9} {res['sharpe_oos']:<12} {res['dsr']:<10} {res['stress_x2']:<11} {res['max_dd']:<11} {res['verdict']}")
            tel.metric("discovery.sharpe", res["sharpe_oos"], strategy=strat, lb=str(lb))
            
    # Sort leaderboard by Sharpe OOS descending
    ranked = sorted(results, key=lambda x: (x["verdict"] == "PASS", x["sharpe_oos"], -abs(x["max_dd"])), reverse=True)
    
    out_dir = Path("runs") / os.environ.get("QUANT_RUN_ID", "local")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "fast_alpha_leaderboard.json", "w") as f:
        json.dump(ranked, f, indent=2)
        
    return ranked[:top_n]


def main():
    p = argparse.ArgumentParser(description="Run Fast Alpha Discovery Loop")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--top-n", type=int, default=5)
    args = p.parse_args()
    top = run_discovery_loop(seed=args.seed, top_n=args.top_n)
    print("\n=== Top Promoted Fast Alphas ===")
    print(json.dumps(top, indent=2))


if __name__ == "__main__":
    main()
