# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Run the demo backtest with agent-readable output."""
from __future__ import annotations
import argparse, json
from src.wiring import build_demo_run
from src.domains.backtest.reports import summarize

p = argparse.ArgumentParser()
p.add_argument("--seed", type=int, default=42)
p.add_argument("--strategy", type=str, default="momentum", choices=["momentum", "cash_flow"])
a = p.parse_args()
res = build_demo_run(seed=a.seed, strategy=a.strategy)
print(json.dumps(summarize(res), indent=2, default=str))

