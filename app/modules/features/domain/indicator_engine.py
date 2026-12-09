# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/features/domain/indicator_engine.py
#
# Cálculo de indicadores y régimen sobre velas en memoria, sin BD.
# Lo usan:
# - CalculateFeaturesService: calcula y guarda en `candle_features`.
# - El backtesting de M5: calcula sobre historia traída del exchange sin
#   guardarla (la retención del scheduler solo deja unas 500 velas).
#
# Indicadores (pandas-ta): RSI(14), EMA(20/50/200), MACD(12,26,9),
# ATR(14), Bollinger(20,2), volumen relativo y régimen. Derivados
# relativos (comparables entre activos con precios muy distintos):
# `atr_pct` (ATR en % del cierre) y `dist_ema20_atr` (distancia del
# cierre a la EMA20 medida en ATRs, con signo).
# ======================================================================

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Protocol

import pandas as pd
import pandas_ta as ta  # noqa: F401  (registra el accessor `df.ta`)

from app.modules.features.domain.indicator_catalog import INDICATOR_GROUPS

# Número mínimo de velas para calcular EMA(200) con margen
MIN_CANDLES = 220

# Clave de salida → columna que genera pandas-ta
_OUTPUT_COLUMNS: dict[str, str] = {
    "rsi_14": "RSI_14",
    "ema_20": "EMA_20",
    "ema_50": "EMA_50",
    "ema_200": "EMA_200",
    "macd": "MACD_12_26_9",
    "macd_signal": "MACDs_12_26_9",
    "macd_hist": "MACDh_12_26_9",
    "atr_14": "ATRr_14",
    "atr_pct": "atr_pct",
    "dist_ema20_atr": "dist_ema20_atr",
    "bb_upper": "BBU_20_2.0_2.0",
    "bb_mid": "BBM_20_2.0_2.0",
    "bb_lower": "BBL_20_2.0_2.0",
    "bb_bandwidth": "BBB_20_2.0_2.0",
    "vol_rel": "vol_rel",
}

# Columna que debe existir sin NaN, por grupo, para considerar la fila válida
_REQUIRED_BY_GROUP: dict[str, tuple[str, ...]] = {
    "rsi": ("RSI_14",),
    "ema": ("EMA_20", "EMA_50", "EMA_200"),
    "atr": ("ATRr_14",),
}

# Régimen: pendiente de la EMA50 en N velas, ventana de estructura y
# velas a cada lado para confirmar un pivote (máximo/mínimo de swing)
_REGIME_SLOPE_BARS = 10
# La EMA50 debe moverse al menos esto (en ATRs) en esas velas: sin este
# mínimo, la deriva de un mercado plano contaba como tendencia
_REGIME_MIN_SLOPE_ATR = 0.5
_REGIME_WINDOW = 50
_PIVOT_SIDE = 2


class OhlcvBar(Protocol):
    ts: datetime
    open: Any
    high: Any
    low: Any
    close: Any
    volume: Any


def compute_feature_rows(
    candles: list[OhlcvBar], groups: list[str]
) -> list[tuple[datetime, dict]]:
    """
    Indicadores de los `groups` (y el régimen, siempre) para cada vela con
    datos completos. Las velas deben venir de la más antigua a la más nueva.
    """
    output_keys = [key for group in groups for key in INDICATOR_GROUPS[group]]

    df = pd.DataFrame([{
        "ts": c.ts,
        "open": float(c.open),
        "high": float(c.high),
        "low": float(c.low),
        "close": float(c.close),
        "volume": float(c.volume),
    } for c in candles])
    df.set_index("ts", inplace=True)

    df.ta.rsi(length=14, append=True)
    df.ta.ema(length=20, append=True)
    df.ta.ema(length=50, append=True)
    df.ta.ema(length=200, append=True)
    df.ta.macd(fast=12, slow=26, signal=9, append=True)
    df.ta.atr(length=14, append=True)
    df.ta.bbands(length=20, std=2, append=True)

    # Volumen relativo: vol / media_móvil_vol_20
    df["vol_rel"] = df["volume"] / df["volume"].rolling(20).mean()

    # Derivados relativos: ATR en % del precio y distancia a la EMA20 en ATRs
    atr = df["ATRr_14"].where(df["ATRr_14"] > 0)
    df["atr_pct"] = atr / df["close"] * 100
    df["dist_ema20_atr"] = (df["close"] - df["EMA_20"]) / atr

    df["regime"] = _detect_regimes(df)

    required_cols = [col for group in groups for col in _REQUIRED_BY_GROUP.get(group, ())]
    df_valid = df.dropna(subset=required_cols) if required_cols else df

    rows: list[tuple[datetime, dict]] = []
    for ts, row in df_valid.iterrows():
        features: dict = {key: _safe_float(row.get(_OUTPUT_COLUMNS[key])) for key in output_keys}
        features["regime"] = row.get("regime", "sideways")
        rows.append((ts, features))
    return rows


def _safe_float(value) -> float | None:
    """Convierte a float; None si es NaN o no numérico."""
    try:
        v = float(value)
        return None if math.isnan(v) else round(v, 8)
    except (TypeError, ValueError):
        return None


def _detect_regimes(df: pd.DataFrame) -> list[str]:
    """
    Régimen de cada vela con datos hasta esa vela (incluida): la decisión se
    toma al CIERRE y la entrada es en la vela siguiente, así que no mira el
    futuro.

    - trend_up:   EMA50 subiendo al menos 0,5 ATR en las últimas 10 velas,
                  cierre sobre la EMA200 y la estructura de swings no es
                  bajista (LH + LL).
    - trend_down: el espejo.
    - sideways:   cualquier otro caso (o sin EMA200 todavía).

    Antes se usaban solo los 2 últimos pivotes de 3 velas en 20 velas: daba
    `trend_up` con las EMAs en orden bajista. La pendiente y la EMA200 fijan
    la dirección; la estructura solo veta cuando la contradice.
    """
    highs = df["high"].to_numpy()
    lows = df["low"].to_numpy()
    closes = df["close"].to_numpy()
    ema50 = df["EMA_50"].to_numpy()
    ema200 = df["EMA_200"].to_numpy()
    atrs = df["ATRr_14"].to_numpy()

    # Pivote en j: extremo estricto frente a _PIVOT_SIDE velas a cada lado.
    # Se confirma _PIVOT_SIDE velas después (solo se usa desde ese momento).
    pivot_high = [False] * len(df)
    pivot_low = [False] * len(df)
    for j in range(_PIVOT_SIDE, len(df) - _PIVOT_SIDE):
        neighbors = [k for k in range(j - _PIVOT_SIDE, j + _PIVOT_SIDE + 1) if k != j]
        pivot_high[j] = all(highs[j] > highs[k] for k in neighbors)
        pivot_low[j] = all(lows[j] < lows[k] for k in neighbors)

    regimes: list[str] = []
    for i in range(len(df)):
        regimes.append(
            _regime_at(i, highs, lows, closes, ema50, ema200, atrs, pivot_high, pivot_low)
        )
    return regimes


def _regime_at(i, highs, lows, closes, ema50, ema200, atrs, pivot_high, pivot_low) -> str:
    try:
        if i < _REGIME_SLOPE_BARS:
            return "sideways"
        e50_now, e50_before, e200, atr = (
            ema50[i], ema50[i - _REGIME_SLOPE_BARS], ema200[i], atrs[i]
        )
        if any(math.isnan(v) for v in (e50_now, e50_before, e200, atr)) or atr <= 0:
            return "sideways"
        slope = (e50_now - e50_before) / atr

        # Pivotes ya confirmados dentro de la ventana
        last_confirmed = i - _PIVOT_SIDE
        first = max(0, i - _REGIME_WINDOW)
        swing_highs = [highs[j] for j in range(first, last_confirmed + 1) if pivot_high[j]]
        swing_lows = [lows[j] for j in range(first, last_confirmed + 1) if pivot_low[j]]

        bullish = bearish = False
        if len(swing_highs) >= 2 and len(swing_lows) >= 2:
            hh, hl = swing_highs[-1] > swing_highs[-2], swing_lows[-1] > swing_lows[-2]
            lh, ll = swing_highs[-1] < swing_highs[-2], swing_lows[-1] < swing_lows[-2]
            bullish, bearish = hh and hl, lh and ll

        if slope >= _REGIME_MIN_SLOPE_ATR and closes[i] > e200 and not bearish:
            return "trend_up"
        if slope <= -_REGIME_MIN_SLOPE_ATR and closes[i] < e200 and not bullish:
            return "trend_down"
        return "sideways"
    except Exception:
        return "sideways"
