# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Honest-eval CLI. Rust is preferred when its release binary is available."""
from __future__ import annotations
import argparse, json
from evals.gate import BACKENDS, run_gate

p = argparse.ArgumentParser()
p.add_argument("--seed", type=int, default=42)
p.add_argument("--backend", choices=BACKENDS, default="auto")
p.add_argument("--strategy", type=str, default="momentum", choices=["momentum", "cash_flow"])
a = p.parse_args()
print(json.dumps(run_gate(seed=a.seed, backend=a.backend, strategy=a.strategy), indent=2, default=str))

