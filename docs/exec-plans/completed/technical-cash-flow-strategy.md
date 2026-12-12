# Execution Plan — Technical Cash Flow & Short Selling Alpha Strategy

**Status:** Completed  
**Date:** 2026-10-16  
**Authority:** [AGENTS.md](../../AGENTS.md), [docs/product-specs/quant-research-loop.md](../product-specs/quant-research-loop.md), [docs/decisions/0001-judgment-boundaries.md](../decisions/0001-judgment-boundaries.md).  
**Goal:** Implement Option A: Point-in-time Technical Cash Flow (Chaikin Money Flow + Money Flow Index) with Long-Short allocation and inverse volatility sizing to reduce portfolio variance, evaluated under the honest evaluation gate.

## 1. Specification (per quant-research-loop.md)
1. **Hypothesis:** Stocks experiencing positive net money flow with declining trailing volatility outperform stocks with negative net money flow; long-short market-neutral sizing dampens overall portfolio drawdown.
2. **Universe & Horizon:** Synthetic panel (AAA, BBB, CCC, DDD) over 756 days with survivorship and split adjustments. Daily rebalancing.
3. **Features (Point-in-Time, asof <= t):**
   - `chaikin_money_flow`: `(2*close - high - low)/(high - low) * volume` rolling sum ratio over lookback $N \in \{5, 10, 20\}$.
   - `money_flow_index`: Volume-weighted flow oscillator over 14 bars.
   - `trailing_vol`: 20-day historical realized volatility excluding current bar (`asof <= t-1`).
   - `signal`: Composite cash flow score scaled by inverse volatility, $[-1.0, 1.0]$.
4. **Costs:** fee = 2 bps, spread = 5 bps, impact = 50. Stress tests: 2x and 5x slippage.
5. **Risk Limits:** Max position 1,000 units, cash > 0, max drawdown kill-switch -15%.
6. **Evaluation Gate:** 3-fold purged cross-validation, OOS Sharpe > 0.5, DSR > 0.95, Stress 2x > 0.
7. **Kill Criteria:** Decommission if OOS Sharpe < 0.3 across 2 folds.

## 2. Implementation Steps Completed
- [x] Step 1: Implement `chaikin_money_flow` and `money_flow_index` in `src/domains/alpha/tools.py`.
- [x] Step 2: Implement `technical_cash_flow_signal` with Long-Short allocation and inverse-volatility sizing in `src/domains/alpha/service.py`.
- [x] Step 3: Add `strategy` field to `AlphaConfigModel` in `src/domains/alpha/config.py`.
- [x] Step 4: Add unit tests in `tests/test_agent_layer.py` verifying bounds, stability, and determinism.
- [x] Step 5: Validate with 4 AST linters (`linters/run_all.py`): layering, no_lookahead, determinism, taste — all PASS.
- [x] Step 6: Validate full test suite (`pytest tests/ evals/`): 29 passed.
- [x] Step 7: Run smoke backtest & promotion gate (`evals/gate.py`).

## 3. Evidence & Comparison

### Smoke Backtest (DEMO symbol, 252 days)
| Metric | Baseline Momentum | Technical Cash Flow | Impact |
|---|---|---|---|
| **Sharpe** | -1.133 | **-0.687** | +39.4% improvement |
| **Max Drawdown** | -0.111% | **-0.035%** | **Drawdown reduced by 68.3%** |
| **Turnover** | 247,996 | **101,340** | **Churn & fees reduced by 59.1%** |
| **Final Equity** | 999,303 | **999,823** | Better capital preservation |

### Evaluation Gate (756 days, 3-fold Purged CV + Embargo, Costs + Stress)
| Metric | Baseline Momentum | Technical Cash Flow | Threshold | Verdict |
|---|---|---|---|---|
| **Verdict** | PASS | **PASS** | PASS | **PROMOTED** |
| **Max Drawdown** | -0.252% | **-0.128%** | > -15.0% | **49.2% reduction in drawdown** |
| **Slippage Stress 2x** | 2.093 | **2.147** | > 0.0 | **+2.6% resilience** |
| **Slippage Stress 5x** | 1.620 | **1.838** | > -1.0 | **+13.4% resilience** |
| **Deflated Sharpe (DSR)** | 0.99999 | **0.99998** | > 0.95 | PASS |
| **OOS Sharpe** | 2.251 | **2.250** | > 0.5 | High risk-adjusted return |


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
