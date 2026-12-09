# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/orders/services/orders/create_order_service.py
#
# Crea y ejecuta una orden de trading — lógica central del Módulo 8.
#
# FLUJO COMPLETO:
#   1. Validar bot (existe, es del usuario, está running)
#   2. Validar parámetros de la orden (side, type, qty, price)
#   3. Validar la señal vinculada (del mismo bot, aprobada, misma dirección
#      y sin otra orden activa)
#   4. Precio de referencia e intención: la orden ABRE/aumenta posición o
#      la REDUCE. Spot: no se vende más de lo que hay. Perpetuo: una venta
#      estando flat abre un corto; ninguna orden voltea de lado.
#   5. RiskGate: kill switch, notional máximo, drawdown (solo si abre)
#   5b. Orden que reduce una posición con SL nativo (live): cancelarlo primero
#   6. Persistir la Order (status="new") con su client_order_id y COMMIT:
#      la intención queda registrada antes de hablar con el exchange
#   7. Ejecutar (paper o live) y registrar el resultado REAL:
#      filled / partially_filled → Fill + Position; sent → solo la orden;
#      rechazo → rejected; sin respuesta → sent + needs_reconciliation
#   8. Commit y hook de alertas
#   9. Protección (opcional, órdenes a mercado que abren posición; también
#      la de las señales): SL/TP en la posición y, en live, el SL como
#      orden nativa. Si no se ejecutó al instante (sent / sin respuesta),
#      queda pendiente en `meta.protection` y la aplica la reconciliación.
#
# DECISIÓN DE DISEÑO — Persistir antes de enviar:
#   Si se revierte la orden cuando la llamada al exchange falla por red,
#   puede quedar una orden viva en el exchange que el sistema no conoce.
#   Por eso la orden se confirma primero y luego se actualiza con lo que
#   responda el exchange; los rechazos quedan como historial auditable.
# ======================================================================

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from app.common.contracts import ServiceResult
from app.common.utils.datetime_utils import utc_now
from app.modules.accounts.domain.account_repository import AccountRepository
from app.modules.bots.domain.bot_entity import Bot
from app.modules.bots.domain.bot_repository import BotRepository
from app.modules.bots.domain.signal_repository import SignalRepository
from app.modules.market.domain.ccxt_exchanges import is_perpetual
from app.modules.bots.services.bots.bot_access import find_accessible_bot
from app.modules.market.domain.candle_repository import CandleRepository
from app.modules.market.domain.symbol_repository import SymbolRepository
from app.modules.orders.domain.fill_repository import FillRepository
from app.modules.orders.domain.order_entity import Order
from app.modules.orders.domain.order_repository import OrderRepository
from app.modules.orders.domain.position_repository import PositionRepository
from app.modules.orders.execution.executor_interface import (
    ExecutionUncertainError,
    ExecutorInterface,
)
from app.modules.orders.execution.live_executor import LiveExecutor
from app.modules.orders.execution.paper_executor import PaperExecutor
from app.modules.orders.services.orders.position_updater import apply_fill
from app.modules.orders.services.risk.risk_gate_service import RiskGateService

if TYPE_CHECKING:
    from app.modules.alerts.services.evaluation.evaluate_alerts_service import EvaluateAlertsService
    from app.modules.orders.services.execution.native_stop_service import NativeStopService


def _protection_meta(stop_loss: Decimal | None, take_profit: Decimal | None) -> dict:
    """Protección pendiente guardada en la orden (JSON: decimales como texto)."""
    return {
        "stop_loss": str(stop_loss) if stop_loss is not None else None,
        "take_profit": str(take_profit) if take_profit is not None else None,
    }


class CreateOrderService:
    """
    Crea y ejecuta una orden de trading.

    Reglas de negocio:
    - El bot debe ser del usuario (owner_id) y estar en estado 'running'.
    - side debe ser 'buy' o 'sell' (no 'hold' — hold = no operar).
    - type 'limit' y 'stop_limit' requieren price > 0.
    - type 'stop' y 'stop_limit' requieren stop_price > 0.
    - qty debe ser > 0. En spot no hay cortos: no se vende más de la posición.
      En perpetuos (1x) una venta estando flat abre un corto; ninguna
      orden voltea la posición de lado (ORDER_NO_FLIP).
    - signal_id, si viene: señal del mismo bot, aprobada, con la misma
      dirección y sin otra orden activa (una señal = una orden).
    - Toda orden pasa por el RiskGate antes de ejecutarse.
    - Protección manual (stop_loss / take_profit): solo órdenes a mercado
      que abren o aumentan posición (una límite no se sabe cuándo se
      ejecuta); largo SL < precio < TP, corto TP < precio < SL; R/R ≥
      `min_rr_ratio` si vienen los dos, y no sobre una posición que ya tiene
      SL nativo (cubriría solo la cantidad anterior).
    """

    def __init__(
        self,
        order_repo: OrderRepository,
        fill_repo: FillRepository,
        position_repo: PositionRepository,
        bot_repo: BotRepository,
        account_repo: AccountRepository,
        signal_repo: SignalRepository,
        symbol_repo: SymbolRepository,
        candle_repo: CandleRepository,
        risk_gate: RiskGateService,
        paper_executor: PaperExecutor,
        live_executor: LiveExecutor,
        evaluate_alerts: "EvaluateAlertsService | None" = None,
        native_stop: "NativeStopService | None" = None,
        place_native_stop: bool = False,
        min_rr_ratio: Decimal = Decimal("2"),
    ):
        self._native_stop = native_stop
        self._place_native_stop = place_native_stop
        self._min_rr_ratio = min_rr_ratio
        self._order_repo = order_repo
        self._fill_repo = fill_repo
        self._position_repo = position_repo
        self._bot_repo = bot_repo
        self._account_repo = account_repo
        self._signal_repo = signal_repo
        self._symbol_repo = symbol_repo
        self._candle_repo = candle_repo
        self._risk_gate = risk_gate
        self._paper_executor = paper_executor
        self._live_executor = live_executor
        self._evaluate_alerts = evaluate_alerts

    def create(
        self,
        bot_id: int,
        side: str,
        order_type: str,
        qty: Decimal,
        price: Decimal | None = None,
        stop_price: Decimal | None = None,
        time_in_force: str | None = None,
        signal_id: int | None = None,
        owner_id: int | None = None,
        require_running: bool = True,
        reason: str | None = None,
        stop_loss: Decimal | None = None,
        take_profit: Decimal | None = None,
    ) -> ServiceResult[Order]:
        """
        Args:
            require_running: False solo para cerrar por stop loss / take profit:
                             la protección actúa aunque el agente esté pausado
                             o detenido (el kill switch global sigue aplicando).
            reason:          origen de la orden para el historial (`meta.reason`):
                             manual, signal, stop_loss, take_profit.
            stop_loss / take_profit: protección manual de la posición (solo
                             órdenes a mercado que abren). Las señales la
                             ponen aparte.
        """

        # ------------------------------------------------------------------
        # 1. Cargar y validar el bot (un usuario solo opera los suyos)
        # ------------------------------------------------------------------
        bot = find_accessible_bot(self._bot_repo, self._account_repo, bot_id, owner_id)
        if bot is None:
            return ServiceResult.fail(code="BOT_NOT_FOUND", http_status=404)

        if require_running and bot.status != "running":
            return ServiceResult.fail(
                code="BOT_NOT_RUNNING",
                http_status=409,
                meta={"status": bot.status},
            )

        # ------------------------------------------------------------------
        # 2. Validar parámetros de la orden
        # ------------------------------------------------------------------
        if side not in Order.VALID_SIDES:
            return ServiceResult.fail(
                code="ORDER_INVALID_SIDE",
                http_status=422,
                meta={"side": side},
            )

        if order_type not in Order.VALID_TYPES:
            return ServiceResult.fail(
                code="ORDER_INVALID_TYPE",
                http_status=422,
                meta={"type": order_type},
            )

        if qty <= Decimal("0"):
            return ServiceResult.fail(code="ORDER_INVALID_QTY", http_status=422)

        # Las órdenes limit y stop_limit requieren price
        if order_type in ("limit", "stop_limit") and (price is None or price <= Decimal("0")):
            return ServiceResult.fail(
                code="ORDER_PRICE_REQUIRED",
                http_status=422,
                meta={"type": order_type},
            )

        # Las órdenes stop y stop_limit requieren stop_price
        if order_type in ("stop", "stop_limit") and (stop_price is None or stop_price <= Decimal("0")):
            return ServiceResult.fail(
                code="ORDER_STOP_PRICE_REQUIRED",
                http_status=422,
                meta={"type": order_type},
            )

        # ------------------------------------------------------------------
        # 3. Señal vinculada
        # ------------------------------------------------------------------
        if signal_id is not None:
            signal_check = self._check_signal(signal_id, bot_id, side)
            if not signal_check.success:
                return signal_check

        # ------------------------------------------------------------------
        # 4. Símbolo, precio de referencia e intención (abre o reduce)
        # ------------------------------------------------------------------
        symbol = self._symbol_repo.get_by_id(bot.symbol_id)
        if symbol is None:
            return ServiceResult.fail(code="SYMBOL_NOT_FOUND", http_status=404)

        reference_price = price or stop_price or self._last_close(bot)
        if reference_price is None:
            return ServiceResult.fail(code="ORDER_NO_MARKET_PRICE", http_status=422)

        position = self._position_repo.get_by_bot_and_symbol(
            bot_id=bot_id,
            symbol_id=bot.symbol_id,
        )
        perpetual = is_perpetual(symbol.symbol)
        held = position.qty if position is not None else Decimal("0")
        intent = self._intent(side, qty, held, perpetual)
        if not intent.success:
            return intent
        opens = intent.data

        wants_protection = stop_loss is not None or take_profit is not None
        if wants_protection:
            protection_check = self._check_protection(
                side, order_type, reference_price, stop_loss, take_profit, position, opens
            )
            if not protection_check.success:
                return protection_check

        # ------------------------------------------------------------------
        # 5. Salvaguardas del servidor
        # ------------------------------------------------------------------
        gate = self._risk_gate.check(
            bot=bot, side=side, qty=qty, reference_price=reference_price, opens=opens
        )
        if not gate.success:
            return ServiceResult.fail(
                code=gate.error.code,
                http_status=gate.error.http_status,
                meta=gate.error.meta,
            )

        # ------------------------------------------------------------------
        # 5b. Un SL nativo vivo cerraría otra vez la misma posición: se
        #     cancela antes de cualquier orden que la reduzca
        # ------------------------------------------------------------------
        if (
            not opens
            and position is not None
            and position.has_native_stop()
            and self._native_stop is not None
        ):
            canceled = self._native_stop.cancel(bot, position)
            if not canceled.success:
                return ServiceResult.fail(
                    code=canceled.error.code,
                    http_status=canceled.error.http_status,
                )

        # ------------------------------------------------------------------
        # 6. Persistir la intención antes de hablar con el exchange
        # ------------------------------------------------------------------
        order = self._order_repo.create(
            Order(
                id=0,
                bot_id=bot_id,
                signal_id=signal_id,
                side=side,
                type=order_type,
                qty=qty,
                status="new",
                price=price,
                stop_price=stop_price,
                time_in_force=time_in_force,
                # Guardamos el símbolo en meta para que LiveExecutor pueda usarlo
                meta={
                    "symbol": symbol.symbol,
                    "mode": bot.mode,
                    "reason": reason or ("signal" if signal_id else "manual"),
                    # Para validar mínimos y margen en live sin pedir otro precio
                    "reference_price": str(reference_price),
                    # Solo reduce la posición (reduceOnly en perpetuos live)
                    "reduce_only": not opens,
                },
                ts=utc_now(),
            )
        )
        order.client_order_id = Order.build_client_order_id(order.id)
        order = self._order_repo.update(order)
        self._order_repo.commit()

        # ------------------------------------------------------------------
        # 7. Ejecutar (patrón Strategy) y registrar el resultado real
        # ------------------------------------------------------------------
        executor: ExecutorInterface = (
            self._paper_executor if bot.mode == "paper" else self._live_executor
        )

        try:
            result = executor.execute(order, bot)
        except ExecutionUncertainError as exc:
            order.status = "sent"
            order.meta = {**order.meta, "needs_reconciliation": True, "error": str(exc)}
            if wants_protection:
                order.meta = {**order.meta, "protection": _protection_meta(stop_loss, take_profit)}
            self._order_repo.update(order)
            self._order_repo.commit()
            return ServiceResult.fail(
                code="ORDER_EXECUTION_UNCERTAIN",
                http_status=502,
                meta={"order_id": order.id},
            )
        except RuntimeError as exc:
            order.status = "rejected"
            order.meta = {**order.meta, "error": str(exc)}
            order = self._order_repo.update(order)
            self._order_repo.commit()
            self._fire_order_alerts(order, bot_id)
            return ServiceResult.fail(
                code="ORDER_EXECUTION_FAILED",
                http_status=502,
                meta={"order_id": order.id},
            )

        order.status = result.status
        order.exchange_order_id = result.exchange_order_id

        if result.fill is not None:
            fill = result.fill
            fill.order_id = order.id
            fill = self._fill_repo.create(fill)
            if order.exchange_order_id is None:
                order.exchange_order_id = fill.exchange_trade_id
            position = apply_fill(
                self._position_repo,
                bot=bot,
                position=position,
                fill_qty=fill.qty,
                fill_price=fill.price,
                side=side,
                allow_short=perpetual,
            )
        elif wants_protection:
            # Sin ejecución todavía: la reconciliación aplica la protección
            # cuando registre el fill
            order.meta = {**order.meta, "protection": _protection_meta(stop_loss, take_profit)}

        order = self._order_repo.update(order)

        # ------------------------------------------------------------------
        # 8. Commit — confirma estado + fill + position en la BD
        # ------------------------------------------------------------------
        self._order_repo.commit()
        self._fire_order_alerts(order, bot_id)

        # ------------------------------------------------------------------
        # 9. Protección de la posición abierta por esta orden
        # ------------------------------------------------------------------
        if (
            wants_protection
            and result.fill is not None
            and position is not None
            and not position.is_flat()
        ):
            self._protect(bot, position, stop_loss, take_profit, signal_id)

        return ServiceResult.ok(data=order)

    # ------------------------------------------------------------------
    # Helpers privados
    # ------------------------------------------------------------------

    def _check_signal(self, signal_id: int, bot_id: int, side: str) -> ServiceResult[None]:
        signal = self._signal_repo.get_by_id(signal_id)
        if signal is None or signal.bot_id != bot_id:
            return ServiceResult.fail(code="SIGNAL_NOT_FOUND", http_status=404)

        if not signal.approved or signal.action != side:
            return ServiceResult.fail(
                code="ORDER_SIGNAL_MISMATCH",
                http_status=422,
                meta={"signal_action": signal.action, "approved": signal.approved},
            )

        if self._order_repo.has_active_order_for_signal(signal_id):
            return ServiceResult.fail(code="ORDER_SIGNAL_ALREADY_USED", http_status=409)

        return ServiceResult.ok(data=None)

    @staticmethod
    def _intent(
        side: str, qty: Decimal, held: Decimal, perpetual: bool
    ) -> ServiceResult[bool]:
        """
        True si la orden abre o aumenta la posición; False si la reduce.

        - Spot: una venta nunca pasa de lo que hay (ORDER_SELL_EXCEEDS_POSITION).
        - Perpetuo: una venta estando flat abre un corto; una orden que
          reduce no puede pasar de la posición (sin volteo, ORDER_NO_FLIP).
        """
        increases = held == Decimal("0") or (held > 0) == (side == "buy")
        if not perpetual and side == "sell" and qty > held:
            return ServiceResult.fail(
                code="ORDER_SELL_EXCEEDS_POSITION",
                http_status=422,
                meta={"held": str(held)},
            )
        if not increases and qty > abs(held):
            return ServiceResult.fail(
                code="ORDER_NO_FLIP",
                http_status=422,
                meta={"held": str(abs(held))},
            )
        return ServiceResult.ok(data=increases)

    def _check_protection(
        self,
        side: str,
        order_type: str,
        reference_price: Decimal,
        stop_loss: Decimal | None,
        take_profit: Decimal | None,
        position,
        opens: bool,
    ) -> ServiceResult[None]:
        if not opens or order_type != "market":
            return ServiceResult.fail(code="ORDER_PROTECTION_MARKET_BUY_ONLY", http_status=422)
        # Largo: SL abajo y TP arriba; corto (venta en perpetuo): el espejo
        sign = Decimal("1") if side == "buy" else Decimal("-1")
        if stop_loss is not None and (reference_price - stop_loss) * sign <= 0:
            return ServiceResult.fail(
                code="ORDER_INVALID_STOP_LOSS",
                http_status=422,
                meta={"price": str(reference_price)},
            )
        if take_profit is not None and (take_profit - reference_price) * sign <= 0:
            return ServiceResult.fail(
                code="ORDER_INVALID_TAKE_PROFIT",
                http_status=422,
                meta={"price": str(reference_price)},
            )
        if stop_loss is not None and take_profit is not None:
            ratio = abs(take_profit - reference_price) / abs(reference_price - stop_loss)
            if ratio < self._min_rr_ratio:
                return ServiceResult.fail(
                    code="ORDER_PROTECTION_RR_TOO_LOW",
                    http_status=422,
                    meta={"ratio": f"{ratio:.2f}", "min": str(self._min_rr_ratio)},
                )
        if position is not None and position.has_native_stop():
            return ServiceResult.fail(code="ORDER_NATIVE_STOP_ACTIVE", http_status=409)
        return ServiceResult.ok(data=None)

    def _protect(
        self,
        bot: Bot,
        position,
        stop_loss: Decimal | None,
        take_profit: Decimal | None,
        signal_id: int | None = None,
    ) -> None:
        """
        Guarda SL/TP en la posición (los vigila el scheduler) y, en live,
        deja el SL como orden nativa. Un fallo aquí no deshace la compra: la
        orden ya está confirmada y el scheduler sigue de respaldo.

        Solo cambia el nivel que se pide: comprar más con solo TP no borra el
        SL que ya tenía la posición (p. ej. el de la señal que la abrió).
        """
        position.set_protection(
            stop_loss if stop_loss is not None else position.stop_loss,
            take_profit if take_profit is not None else position.take_profit,
            signal_id=signal_id or position.signal_id,
        )
        self._position_repo.update(position)
        self._position_repo.commit()

        if (
            stop_loss is not None
            and bot.uses_exchange()
            and self._place_native_stop
            and self._native_stop is not None
        ):
            self._native_stop.place(bot, position, stop_loss)

    def _last_close(self, bot: Bot) -> Decimal | None:
        candles = self._candle_repo.list_candles(
            symbol_id=bot.symbol_id,
            timeframe_id=bot.timeframe_id,
            limit=1,
        )
        return candles[0].close if candles else None

    def _fire_order_alerts(self, order: Order, bot_id: int) -> None:
        """Hook de alertas (fire-and-forget — nunca bloquea la operación)."""
        if self._evaluate_alerts is None:
            return
        try:
            self._evaluate_alerts.evaluate_order_alerts(order=order, bot_id=bot_id)
        except Exception:
            pass
