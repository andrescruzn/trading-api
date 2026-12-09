# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/strategies/domain/trade_levels.py
#
# PROPÓSITO:
# - Calcular entrada, stop loss y take profit de una operación a partir
#   del ATR (y de la banda media de Bollinger en reversión). Lo usan el
#   agente de IA (M6) y el backtesting (M5): así el backtest mide
#   exactamente los niveles con los que opera el agente.
#
# REGLAS:
# - Largo: SL = entrada − sl_atr × ATR · TP = entrada + tp_atr × ATR.
# - Corto: el espejo (SL arriba, TP abajo).
# - tp_target = "bb_mid": el TP es la banda media (una reversión a la
#   media apunta ahí, no a 3 ATR). Si la banda media no queda del lado
#   de la ganancia, no hay operación.
# - Por defecto 1,5 y 3 ATR → R/R 2:1. El filtro del R/R mínimo lo aplica
#   quien llama (agente y backtest) con `rr_ratio`.
# - Dominio puro: sin FastAPI ni SQLAlchemy.
# ======================================================================

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

DEFAULT_SL_ATR = Decimal("1.5")
DEFAULT_TP_ATR = Decimal("3")

_ZERO = Decimal("0")


@dataclass(frozen=True)
class TradeLevels:
    direction: str          # long | short
    entry: Decimal
    stop_loss: Decimal
    take_profit: Decimal

    @property
    def is_long(self) -> bool:
        return self.direction == "long"

    @property
    def risk_per_unit(self) -> Decimal:
        return abs(self.entry - self.stop_loss)

    @property
    def reward_per_unit(self) -> Decimal:
        return abs(self.take_profit - self.entry)

    @property
    def rr_ratio(self) -> Decimal:
        risk = self.risk_per_unit
        return self.reward_per_unit / risk if risk > _ZERO else _ZERO


def level_feature_keys(params: dict[str, Any] | None) -> set[str]:
    """
    Indicadores que necesitan los niveles, además de los de las reglas: el
    ATR siempre y la banda media si el TP apunta a ella. Sin ellos el
    agente no puede calcular SL/TP y rechazaría todas las operaciones.
    """
    keys = {"atr_14"}
    if (params or {}).get("tp_target") == "bb_mid":
        keys.add("bb_mid")
    return keys


def compute_levels(
    direction: str,
    entry: Decimal,
    features: dict[str, Any],
    params: dict[str, Any] | None = None,
) -> TradeLevels | None:
    """
    Niveles de la operación, o None si no se pueden calcular (sin ATR,
    precios no positivos o TP en banda media del lado equivocado).

    Args:
        direction: long | short.
        entry:     precio de entrada (último cierre o apertura siguiente).
        features:  indicadores de la vela de la señal (atr_14, bb_mid).
        params:    parámetros de la estrategia (sl_atr, tp_atr, tp_target).
    """
    params = params or {}
    atr = _positive_decimal(features.get("atr_14"))
    if atr is None or entry <= _ZERO or direction not in ("long", "short"):
        return None

    sl_atr = _positive_decimal(params.get("sl_atr")) or DEFAULT_SL_ATR
    tp_atr = _positive_decimal(params.get("tp_atr")) or DEFAULT_TP_ATR
    sign = Decimal("1") if direction == "long" else Decimal("-1")

    stop_loss = entry - sign * sl_atr * atr
    if params.get("tp_target") == "bb_mid":
        take_profit = _positive_decimal(features.get("bb_mid"))
        if take_profit is None or (take_profit - entry) * sign <= _ZERO:
            return None
    else:
        take_profit = entry + sign * tp_atr * atr

    if stop_loss <= _ZERO or take_profit <= _ZERO:
        return None
    return TradeLevels(
        direction=direction, entry=entry, stop_loss=stop_loss, take_profit=take_profit
    )


def _positive_decimal(value: object) -> Decimal | None:
    """Decimal finito y > 0, o None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None
