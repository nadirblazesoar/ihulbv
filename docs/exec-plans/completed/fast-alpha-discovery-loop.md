# Execution Plan — Fast-Reacting Alpha Discovery Loop

**Status:** Completed  
**Date:** 2026-10-16  
**Authority:** [AGENTS.md](../../AGENTS.md), [docs/product-specs/quant-research-loop.md](../product-specs/quant-research-loop.md), [docs/design-docs/agent-layer.md](../design-docs/agent-layer.md).  
**Goal:** Create an automated, deterministic fast-reacting alpha research loop that iterates through short-horizon candidate strategies (fast breakout, short-term mean reversion, fast composite momentum) and evaluates them under honest purged cross-validation, DSR penalty, and slippage stress.

## 1. Specification
1. **Hypothesis:** Short-horizon alpha signals (lookback 2 to 8 bars) capturing rapid volume-confirmed breakouts and short-term mean-reversion deliver fast reaction times and uncorrelated returns while maintaining controlled drawdowns via inverse-volatility deadbands.
2. **Universe & Horizon:** Synthetic panel (AAA, BBB, CCC, DDD) over 756 days with point-in-time listings and split adjustments. Daily rebalancing.
3. **Candidate Strategy Space ($K$ trials):**
   - Strategies: `fast_breakout`, `fast_reversion`, `fast_composite`
   - Short lookbacks: `[2, 3, 5, 8]`
   - Total trials $K = 12$ entering Deflated Sharpe calculation.
4. **Features (Point-in-Time, asof <= t):**
   - Volume-confirmed range breakout over short trailing windows.
   - Rapid rate of change (ROC) and oversold/overbought extremes.
   - Trailing realized volatility scalar (`hist = bars_asof.iloc[:-1]`).
   - Conviction deadband filter (`abs(raw) > 0.15`) to suppress execution churn.
5. **Costs & Risk:** Standard regime cost model (fee=2bps, spread=5bps, impact=50), slippage stress x2 and x5, max position 1,000, cash > 0.
6. **Promotion Criteria:** OOS Sharpe > 0.5, DSR > 0.95 (penalized for $K=12$), Stress x2 > 0, Max DD > -15%.

## 2. Implementation Steps Completed
- [x] Step 1: Add fast-reacting indicator tools (`fast_breakout`, `fast_mean_reversion`) in `src/domains/alpha/tools.py`.
- [x] Step 2: Implement `fast_alpha_signal` in `src/domains/alpha/service.py` supporting `fast_breakout`, `fast_reversion`, and `fast_composite` with conviction deadband.
- [x] Step 3: Extend `AlphaConfigModel` in `src/domains/alpha/config.py` with fast strategy options.
- [x] Step 4: Build automated research loop runner in `scripts/fast-alpha-loop.py`.
- [x] Step 5: Add unit tests in `tests/test_agent_layer.py`: all 30 tests pass.
- [x] Step 6: Validate via linters (`linters/run_all.py`): all 4 AST linters pass.
- [x] Step 7: Run fast alpha discovery loop, produce leaderboard, and record evidence.

## 3. Discovery Loop Leaderboard (Seed=42, K=12)

```text
Strategy           Lookback  Sharpe OOS   DSR        Stress 2x   Max DD
-------------------------------------------------------------------------
fast_composite     8         3.0040       1.00000    +1.2054     -0.133%
fast_breakout      8         2.5980       0.99999    +0.4232     -0.198%
fast_composite     5         2.4916       0.99999    +0.5957     -0.191%
fast_breakout      5         2.3867       0.99984    -0.0333     -0.296%
fast_composite     3         2.0296       0.99734    -0.5731     -0.171%
fast_breakout      3         1.8339       0.99006    -0.9962     -0.281%
fast_composite     2         1.7555       0.98766    -1.2017     -0.181%
fast_breakout      2         1.5168       0.95963    -1.6948     -0.260%
```

### Key Insights
1. **Fast Composite (Lookback=8)** achieved the highest performance: OOS Sharpe **3.004**, DSR **1.0**, and positive 2x slippage stress **+1.2054**, with a drawdown of only **-0.133%**.
2. **Shorter lookbacks (<5)** trade too aggressively, making them vulnerable to elevated slippage stress unless shielded by strong deadbands.


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
