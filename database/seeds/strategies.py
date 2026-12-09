# -*- coding: utf-8 -*-

# ======================================================================
# database/seeds/strategies.py
#
# PROPÓSITO:
# - 12 estrategias de ejemplo del Módulo 5 para desarrollo y pruebas.
#
# NOTAS:
# - Una corrección es una versión nueva, no un cambio de la anterior:
#   `get_or_create` nunca actualiza, y los agentes que ya usan la vieja
#   siguen igual. Así llegaron RSI Mean Reversion y Bollinger Band
#   Reversion 1.1.0.
# - `bb_bandwidth` es el ancho de las bandas en % del precio medio
#   (pandas-ta BBB): comparable entre activos con precios muy distintos,
#   a diferencia de `atr_14`, que está en unidades de precio.
# - Clave natural: (name, version), igual que uq_strategies_name_version.
# - `regime_required` declara en qué régimen opera cada estrategia
#   (regla de negocio del filtro de régimen); None = sin restricción.
# - `direction`: long (compra) o short (venta en corto, solo perpetuos
#   como BTC/USDT:USDT). Sin declarar: short si el régimen es trend_down.
# - Niveles (strategies/domain/trade_levels.py, los mismos en el agente y
#   el backtest): SL a `sl_atr` ATR y TP a `tp_atr` ATR (1,5 / 3 por
#   defecto); `tp_target: "bb_mid"` pone el TP en la banda media.
# - Versiones del 2026-12-09 (EMA Trend Follower 3.0.0, Bearish EMA
#   Follower 2.0.0, Bollinger Band Reversion 1.2.0): usan indicadores
#   relativos (`atr_pct`, `dist_ema20_atr`) en vez de umbrales absolutos,
#   entran en el retroceso a la EMA20 en vez de cuando "todo ya subió", y
#   filtran volatilidad mínima para que la comisión no se coma el
#   recorrido. Las viejas quedan para los agentes que ya las usan.
# ======================================================================

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.modules.strategies.infrastructure.strategy_model import StrategyModel
from database.seeds._helpers import SeedStats, get_or_create


def _rule(indicator: str, operator: str, value: Any) -> dict[str, Any]:
    return {"indicator": indicator, "operator": operator, "value": value}


STRATEGIES: list[dict[str, Any]] = [
    # ─── Trend Following ──────────────────────────────────────────────
    {
        "name": "EMA Trend Follower",
        "version": "1.0.0",
        "description": "Sigue tendencias alcistas usando cruce de EMAs y confirmación de régimen.",
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": "trend_up",
            "timeframe_code": "1h",
            "risk_pct": 0.01,
            "rules": [
                _rule("ema_20", "gt", "ema_50"),
                _rule("ema_50", "gt", "ema_200"),
                _rule("rsi_14", "gt", 50),
                _rule("macd", "gt", 0),
            ],
        },
    },
    {
        "name": "EMA Trend Follower",
        "version": "2.0.0",
        "description": "Versión mejorada: añade filtro ATR para evitar rangos de baja volatilidad.",
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": "trend_up",
            "timeframe_code": "4h",
            "risk_pct": 0.01,
            "rules": [
                _rule("ema_20", "gt", "ema_50"),
                _rule("ema_50", "gt", "ema_200"),
                _rule("rsi_14", "gt", 55),
                _rule("atr_14", "gt", 0.005),
                _rule("vol_rel", "gt", 1.2),
            ],
        },
    },
    {
        "name": "Bearish EMA Follower",
        "version": "1.0.0",
        "description": "Estrategia bajista: opera en tendencias descendentes con confirmación de EMAs.",
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": "trend_down",
            "timeframe_code": "1h",
            "risk_pct": 0.01,
            "rules": [
                _rule("ema_20", "lt", "ema_50"),
                _rule("ema_50", "lt", "ema_200"),
                _rule("rsi_14", "lt", 45),
                _rule("macd", "lt", 0),
            ],
        },
    },
    # ─── Mean Reversion ───────────────────────────────────────────────
    {
        "name": "RSI Mean Reversion",
        "version": "1.0.0",
        "description": "Compra cuando el precio está sobrevendido en mercados laterales (RSI < 30).",
        "parameters": {
            "strategy_type": "mean_reversion",
            "regime_required": "sideways",
            "timeframe_code": "15m",
            "risk_pct": 0.005,
            "rules": [
                _rule("rsi_14", "lt", 30),
                _rule("bb_lower", "gt", 0),
                _rule("vol_rel", "lt", 1.5),
            ],
        },
    },
    {
        "name": "Bollinger Band Reversion",
        "version": "1.0.0",
        "description": "Opera rebotes en las bandas de Bollinger durante mercados en rango lateral.",
        "parameters": {
            "strategy_type": "mean_reversion",
            "regime_required": "sideways",
            "timeframe_code": "1h",
            "risk_pct": 0.008,
            "rules": [
                _rule("rsi_14", "lt", 35),
                _rule("rsi_14", "gt", 20),
                _rule("macd", "gt", -0.001),
                _rule("vol_rel", "lt", 2.0),
            ],
        },
    },
    {
        "name": "RSI Mean Reversion",
        "version": "1.1.0",
        "description": (
            "Compra sobreventa (RSI < 30) en rangos laterales con bandas estrechas: "
            "si las bandas se abren, es una ruptura y no un rebote."
        ),
        "parameters": {
            "strategy_type": "mean_reversion",
            "regime_required": "sideways",
            "timeframe_code": "15m",
            "risk_pct": 0.005,
            "rules": [
                _rule("rsi_14", "lt", 30),
                _rule("bb_bandwidth", "lt", 3),
                _rule("vol_rel", "lt", 1.5),
            ],
        },
    },
    {
        "name": "Bollinger Band Reversion",
        "version": "1.1.0",
        "description": (
            "Rebotes dentro de un rango con bandas de Bollinger de ancho moderado: "
            "ni tan estrechas que no dejen recorrido ni tan anchas que indiquen ruptura."
        ),
        "parameters": {
            "strategy_type": "mean_reversion",
            "regime_required": "sideways",
            "timeframe_code": "1h",
            "risk_pct": 0.008,
            "rules": [
                _rule("rsi_14", "lt", 35),
                _rule("rsi_14", "gt", 20),
                _rule("bb_bandwidth", "gt", 1),
                _rule("bb_bandwidth", "lt", 5),
                _rule("vol_rel", "lt", 2.0),
            ],
        },
    },
    # ─── Metales y TradFi ─────────────────────────────────────────────
    {
        "name": "Tendencia Metales",
        "version": "1.0.0",
        "description": (
            "Sigue tendencias alcistas largas en oro, plata y otros activos TradFi (4h). "
            "Sin filtros de volumen ni ATR absoluto, que no comparan bien entre activos."
        ),
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": "trend_up",
            "timeframe_code": "4h",
            "risk_pct": 0.01,
            "rules": [
                _rule("ema_20", "gt", "ema_50"),
                _rule("ema_50", "gt", "ema_200"),
                _rule("rsi_14", "gt", 50),
                _rule("rsi_14", "lt", 70),
                _rule("macd_hist", "gt", 0),
            ],
        },
    },
    # ─── Versiones 2026-12-09: niveles compartidos y cortos ───────────
    {
        "name": "EMA Trend Follower",
        "version": "3.0.0",
        "description": (
            "Compra el retroceso a la EMA20 dentro de una tendencia alcista: "
            "entra cerca de la media y no después de un tramo ya extendido."
        ),
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": "trend_up",
            "direction": "long",
            "timeframe_code": "4h",
            "risk_pct": 0.01,
            "sl_atr": 1.5,
            "tp_atr": 3,
            "rules": [
                _rule("ema_20", "gt", "ema_50"),
                _rule("rsi_14", "gt", 40),
                _rule("rsi_14", "lt", 60),
                _rule("dist_ema20_atr", "gt", -0.5),
                _rule("dist_ema20_atr", "lt", 1),
                _rule("atr_pct", "gt", 0.5),
            ],
        },
    },
    {
        "name": "Bearish EMA Follower",
        "version": "2.0.0",
        "description": (
            "Vende en corto el rebote a la EMA20 dentro de una tendencia bajista. "
            "Solo en perpetuos (por ejemplo BTC/USDT:USDT), a 1x."
        ),
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": "trend_down",
            "direction": "short",
            "timeframe_code": "4h",
            "risk_pct": 0.01,
            "sl_atr": 1.5,
            "tp_atr": 3,
            "rules": [
                _rule("ema_20", "lt", "ema_50"),
                _rule("rsi_14", "gt", 40),
                _rule("rsi_14", "lt", 60),
                _rule("dist_ema20_atr", "gt", -1),
                _rule("dist_ema20_atr", "lt", 0.5),
                _rule("atr_pct", "gt", 0.5),
            ],
        },
    },
    {
        "name": "Bollinger Band Reversion",
        "version": "1.2.0",
        "description": (
            "Compra la sobreventa en un rango lateral con objetivo en la banda media. "
            "Solo opera si la banda media queda al menos al doble de distancia que el stop."
        ),
        "parameters": {
            "strategy_type": "mean_reversion",
            "regime_required": "sideways",
            "direction": "long",
            "timeframe_code": "1h",
            "risk_pct": 0.008,
            "sl_atr": 1,
            "tp_target": "bb_mid",
            "rules": [
                _rule("rsi_14", "lt", 32),
                _rule("vol_rel", "lt", 2.0),
                _rule("atr_pct", "gt", 0.4),
            ],
        },
    },
    # ─── Sin restricción de régimen ───────────────────────────────────
    {
        "name": "MACD Crossover",
        "version": "1.0.0",
        "description": "Estrategia universal basada en cruce del MACD. Sin restricción de régimen.",
        "parameters": {
            "strategy_type": "trend_following",
            "regime_required": None,
            "timeframe_code": "4h",
            "risk_pct": 0.01,
            "rules": [
                _rule("macd", "gt", 0),
                _rule("macd_hist", "gt", 0),
                _rule("rsi_14", "gt", 45),
                _rule("rsi_14", "lt", 70),
            ],
        },
    },
]


def run(session: Session) -> SeedStats:
    stats = SeedStats()

    for strategy in STRATEGIES:
        get_or_create(
            session,
            StrategyModel,
            lookup={"name": strategy["name"], "version": strategy["version"]},
            values={
                "description": strategy["description"],
                "parameters": strategy["parameters"],
            },
            stats=stats,
        )

    return stats
