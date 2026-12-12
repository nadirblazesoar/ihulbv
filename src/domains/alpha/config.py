# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations
from pydantic import BaseModel


class AlphaConfigModel(BaseModel):
    lookback: int = 20
    seed: int = 42
    strategy: str = "momentum"
