# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/strategies/domain/backtest.py
#
# Motor de backtesting SIN IA: simula una estrategia vela a vela sobre
# historia con indicadores ya calculados. Mide si las REGLAS tienen
# ventaja (edge); no simula las decisiones del LLM.
#
# REGLAS DE LA SIMULACIÓN:
# - Señal al CIERRE de una vela: régimen requerido + todas las reglas
#   (strategies/domain/rule_evaluation.py, la misma de la IA) y ATR > 0.
# - Entrada en la APERTURA de la vela siguiente (sin mirar el futuro).
# - Dirección de la estrategia: largo o corto. Los cortos solo en
#   perpetuos (`allow_short`); en spot una estrategia corta no abre nada.
# - Niveles con strategies/domain/trade_levels.py, los mismos del agente
#   (1,5 / 3 ATR por defecto, o TP en la banda media). Si el R/R no llega
#   al mínimo, la operación no se abre (el agente la rechazaría).
# - Tamaño: capital × risk_pct / |entrada − SL|, sin pasar del capital
#   disponible (sin apalancamiento, 1x).
# - Salida: si la vela toca el SL sale en el SL (o en la apertura si abrió
#   más allá: hueco de precio); si toca el TP sale en el TP. Si toca los
#   dos en la misma vela gana el SL (peor caso, igual que la app).
# - Comisión `fee_pct` por lado sobre el monto operado.
# - Una sola posición a la vez; al final, la abierta se cierra al último
#   cierre para no dejar resultado sin contar.
# ======================================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.modules.strategies.domain.rule_evaluation import rules_pass
from app.modules.strategies.domain.trade_levels import compute_levels

_ZERO = Decimal("0")


@dataclass(frozen=True)
class BacktestBar:
    ts: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    features: dict | None  # None si la vela no tiene indicadores completos


@dataclass(frozen=True)
class BacktestConfig:
    initial_capital: Decimal = Decimal("10000")
    risk_pct: Decimal = Decimal("0.01")
    sl_atr: Decimal = Decimal("1.5")
    tp_atr: Decimal = Decimal("3")
    fee_pct: Decimal = Decimal("0.001")
    min_rr: Decimal = Decimal("2")
    tp_target: str | None = None    # None/"atr" o "bb_mid"
    allow_short: bool = False       # solo perpetuos


@dataclass
class BacktestTrade:
    entry_ts: datetime
    entry_price: Decimal
    qty: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    exit_ts: datetime | None = None
    exit_price: Decimal | None = None
    exit_reason: str | None = None  # stop_loss | take_profit | end
    fees: Decimal = _ZERO
    side: str = "long"              # long | short

    @property
    def is_long(self) -> bool:
        return self.side == "long"

    @property
    def pnl(self) -> Decimal:
        """Resultado neto (después de comisiones); en corto gana si baja."""
        if self.exit_price is None:
            return _ZERO
        sign = Decimal("1") if self.is_long else Decimal("-1")
        return (self.exit_price - self.entry_price) * self.qty * sign - self.fees

    @property
    def return_pct(self) -> Decimal:
        cost = self.entry_price * self.qty
        return self.pnl / cost if cost > _ZERO else _ZERO


@dataclass
class BacktestResult:
    trades: list[BacktestTrade] = field(default_factory=list)
    final_capital: Decimal = _ZERO
    bars: int = 0
    signals: int = 0            # velas que cumplieron régimen + reglas
    skipped_in_position: int = 0
    skipped_levels: int = 0     # señales sin niveles válidos o con R/R bajo
    buy_and_hold_pct: Decimal | None = None
    equity_curve: list[tuple[datetime, Decimal]] = field(default_factory=list)


def run_backtest(
    bars: list[BacktestBar],
    rules: list[dict],
    regime_required: str | None,
    config: BacktestConfig,
    direction: str = "long",
) -> BacktestResult:
    """Simula la estrategia sobre `bars` (de la más antigua a la más nueva)."""
    result = BacktestResult(final_capital=config.initial_capital, bars=len(bars))
    capital = config.initial_capital
    open_trade: BacktestTrade | None = None

    for i, bar in enumerate(bars):
        # 1) Gestionar la posición abierta con el rango de esta vela
        if open_trade is not None and bar.ts >= open_trade.entry_ts:
            exit_price, reason = _check_exit(open_trade, bar)
            if exit_price is not None:
                capital = _close(open_trade, bar.ts, exit_price, reason, capital, config, result)
                open_trade = None

        # 2) Señal al cierre → entrada en la apertura de la siguiente
        if not _signal(bar, rules, regime_required, direction, config):
            continue
        result.signals += 1
        if open_trade is not None:
            result.skipped_in_position += 1
            continue
        if i + 1 >= len(bars):
            break
        open_trade = _open(bars[i + 1], bar.features, capital, config, direction)
        if open_trade is None:
            result.skipped_levels += 1

    # 3) Lo que quede abierto se cierra al último cierre
    if open_trade is not None and bars:
        last = bars[-1]
        capital = _close(open_trade, last.ts, last.close, "end", capital, config, result)

    result.final_capital = capital
    if bars and bars[0].open > _ZERO:
        result.buy_and_hold_pct = (bars[-1].close - bars[0].open) / bars[0].open
    return result


def _signal(
    bar: BacktestBar,
    rules: list[dict],
    regime_required: str | None,
    direction: str,
    config: BacktestConfig,
) -> bool:
    features = bar.features
    if not features:
        return False
    # Un corto solo se abre en perpetuos
    if direction == "short" and not config.allow_short:
        return False
    regime = features.get("regime")
    if regime_required is not None and regime != regime_required:
        return False
    atr = features.get("atr_14")
    if atr is None or float(atr) <= 0:
        return False
    return rules_pass(rules, features)


def _open(
    bar: BacktestBar,
    signal_features: dict,
    capital: Decimal,
    config: BacktestConfig,
    direction: str,
) -> BacktestTrade | None:
    levels = compute_levels(
        direction,
        bar.open,
        signal_features,
        {"sl_atr": config.sl_atr, "tp_atr": config.tp_atr, "tp_target": config.tp_target},
    )
    if levels is None or levels.rr_ratio < config.min_rr:
        return None
    entry = levels.entry
    qty = capital * config.risk_pct / levels.risk_per_unit
    # Sin apalancamiento: no se opera más de lo que hay (con comisión)
    max_qty = capital / (entry * (Decimal("1") + config.fee_pct))
    qty = min(qty, max_qty)
    if qty <= _ZERO:
        return None
    return BacktestTrade(
        entry_ts=bar.ts,
        entry_price=entry,
        qty=qty,
        stop_loss=levels.stop_loss,
        take_profit=levels.take_profit,
        fees=entry * qty * config.fee_pct,
        side=direction,
    )


def _check_exit(trade: BacktestTrade, bar: BacktestBar) -> tuple[Decimal | None, str | None]:
    # La vela de entrada cuenta entera (se entró en su apertura); en las
    # siguientes, un hueco de apertura más allá del nivel sale en la apertura.
    gap_allowed = bar.ts != trade.entry_ts
    if trade.is_long:
        if bar.low <= trade.stop_loss:
            price = bar.open if gap_allowed and bar.open < trade.stop_loss else trade.stop_loss
            return price, "stop_loss"
        if bar.high >= trade.take_profit:
            price = bar.open if gap_allowed and bar.open > trade.take_profit else trade.take_profit
            return price, "take_profit"
        return None, None
    # Corto: el SL está arriba y el TP abajo
    if bar.high >= trade.stop_loss:
        price = bar.open if gap_allowed and bar.open > trade.stop_loss else trade.stop_loss
        return price, "stop_loss"
    if bar.low <= trade.take_profit:
        price = bar.open if gap_allowed and bar.open < trade.take_profit else trade.take_profit
        return price, "take_profit"
    return None, None


def _close(
    trade: BacktestTrade,
    ts: datetime,
    price: Decimal,
    reason: str,
    capital: Decimal,
    config: BacktestConfig,
    result: BacktestResult,
) -> Decimal:
    trade.exit_ts = ts
    trade.exit_price = price
    trade.exit_reason = reason
    trade.fees += price * trade.qty * config.fee_pct
    result.trades.append(trade)
    capital += trade.pnl
    result.equity_curve.append((ts, capital))
    return capital
