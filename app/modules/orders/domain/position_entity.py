# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/orders/domain/position_entity.py
#
# Entidad de dominio: Position.
# Representa la posición abierta actual de un bot en un símbolo.
# Registra la cantidad acumulada CON SIGNO (negativa = corto en un
# perpetuo), el precio promedio de entrada (weighted average price) y el
# P&L realizado acumulado.
# ======================================================================

from __future__ import annotations

from datetime import datetime
from decimal import Decimal


class Position:
    """
    Entidad de dominio: Position.

    Una posición es el resultado acumulado de todas las órdenes ejecutadas
    por un bot sobre un símbolo específico.

    Campos clave:
    - qty         : cantidad con signo: > 0 largo, < 0 corto (solo
                    perpetuos, modo one-way de Binance), 0 = flat
    - avg_price   : precio promedio de entrada ponderado por cantidad
    - realized_pnl: ganancia/pérdida acumulada de operaciones ya cerradas

    Reglas de negocio:
    - qty = 0 significa posición cerrada (flat)
    - avg_price se recalcula cada vez que la posición aumenta (WAP)
    - realized_pnl se acumula cada vez que la posición se reduce
    - Sin volteo: un fill que cruzaría de largo a corto (o al revés) se
      queda en flat; el exceso no abre la posición contraria. Abrir un
      corto solo se permite estando flat y con `allow_short` (perpetuos).

    Protección (stop loss / take profit de la señal que la abrió):
    - Si la posición la abrió una señal aprobada, guarda su SL/TP y el
      scheduler la cierra a mercado cuando una vela los toca.
    - Al quedar flat se borra la protección.
    """

    def __init__(
        self,
        id: int,
        bot_id: int,
        symbol_id: int,
        qty: Decimal = Decimal("0"),
        avg_price: Decimal = Decimal("0"),
        realized_pnl: Decimal = Decimal("0"),
        updated_at: datetime | None = None,
        stop_loss: Decimal | None = None,
        take_profit: Decimal | None = None,
        signal_id: int | None = None,
        sl_order_id: int | None = None,
    ):
        self.id = id
        self.bot_id = bot_id
        self.symbol_id = symbol_id
        self.qty = qty
        self.avg_price = avg_price
        self.realized_pnl = realized_pnl
        self.updated_at = updated_at
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.signal_id = signal_id
        # Orden stop nativa en el exchange (live); None = la vigila el scheduler
        self.sl_order_id = sl_order_id

    # ------------------------------------------------------------------
    # Cálculos financieros
    # ------------------------------------------------------------------

    def unrealized_pnl(self, current_price: Decimal) -> Decimal:
        """
        P&L no realizado = (precio_actual - avg_price) × qty (con signo).

        En un corto (qty < 0) gana cuando el precio baja. Retorna 0 si la
        posición está cerrada.
        """
        if self.qty == Decimal("0"):
            return Decimal("0")
        return (current_price - self.avg_price) * self.qty

    @property
    def direction(self) -> str | None:
        """long | short | None (flat)."""
        if self.qty > 0:
            return "long"
        if self.qty < 0:
            return "short"
        return None

    @property
    def size(self) -> Decimal:
        """Cantidad sin signo."""
        return abs(self.qty)

    def closing_side(self) -> str | None:
        """Lado de la orden que cierra la posición: sell en largo, buy en corto."""
        if self.qty > 0:
            return "sell"
        if self.qty < 0:
            return "buy"
        return None

    def apply_fill(
        self,
        side: str,
        fill_qty: Decimal,
        fill_price: Decimal,
        allow_short: bool = False,
    ) -> None:
        """
        Aplica una ejecución con su lado.

        - Si va en la dirección de la posición (o esta está flat), la
          aumenta y recalcula el WAP:
            nuevo_avg = (|qty| × avg + fill_qty × fill_price) / (|qty| + fill_qty)
        - Si va en contra, la reduce y acumula el P&L realizado:
            pnl = (fill_price − avg) × qty_cerrada × signo_de_la_posición
          Al llegar a 0 se borran el precio promedio y la protección. El
          exceso no abre la posición contraria (sin volteo).
        - Una venta estando flat abre un corto solo con `allow_short`
          (perpetuos); en spot se ignora, como antes.
        """
        if fill_qty <= Decimal("0"):
            return
        delta_sign = Decimal("1") if side == "buy" else Decimal("-1")

        reduces = self.qty != Decimal("0") and (self.qty > 0) != (delta_sign > 0)
        if reduces:
            closed = min(fill_qty, abs(self.qty))
            position_sign = Decimal("1") if self.qty > 0 else Decimal("-1")
            self.realized_pnl += (fill_price - self.avg_price) * closed * position_sign
            self.qty += delta_sign * closed
            if self.qty == Decimal("0"):
                self.avg_price = Decimal("0")
                self.clear_protection()
            return

        if self.qty == Decimal("0") and delta_sign < 0 and not allow_short:
            return  # spot: no se vende lo que no se tiene

        size = abs(self.qty)
        self.avg_price = (size * self.avg_price + fill_qty * fill_price) / (size + fill_qty)
        self.qty += delta_sign * fill_qty

    def apply_buy_fill(self, fill_qty: Decimal, fill_price: Decimal) -> None:
        """Compra ejecutada (abre/aumenta un largo o reduce un corto)."""
        self.apply_fill("buy", fill_qty, fill_price)

    def apply_sell_fill(
        self, fill_qty: Decimal, fill_price: Decimal, allow_short: bool = False
    ) -> None:
        """Venta ejecutada (reduce un largo, o abre/aumenta un corto en perpetuos)."""
        self.apply_fill("sell", fill_qty, fill_price, allow_short=allow_short)

    def set_protection(
        self,
        stop_loss: Decimal | None,
        take_profit: Decimal | None,
        signal_id: int | None,
    ) -> None:
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.signal_id = signal_id

    def clear_protection(self) -> None:
        self.stop_loss = None
        self.take_profit = None
        self.signal_id = None
        self.sl_order_id = None

    def has_native_stop(self) -> bool:
        return self.sl_order_id is not None

    def protection_hit(self, low: Decimal, high: Decimal) -> str | None:
        """
        Qué nivel tocó la vela: "stop_loss", "take_profit" o None.
        Largo: SL abajo (low ≤ SL), TP arriba (high ≥ TP). Corto: el espejo.

        Si la misma vela toca los dos, gana el stop loss: sin datos intravela
        no se sabe cuál llegó primero y se asume el peor caso.
        """
        if self.is_flat():
            return None
        if self.qty > 0:
            if self.stop_loss is not None and low <= self.stop_loss:
                return "stop_loss"
            if self.take_profit is not None and high >= self.take_profit:
                return "take_profit"
            return None
        if self.stop_loss is not None and high >= self.stop_loss:
            return "stop_loss"
        if self.take_profit is not None and low <= self.take_profit:
            return "take_profit"
        return None

    def is_flat(self) -> bool:
        """Retorna True si la posición está cerrada (sin activo en cartera)."""
        return self.qty == Decimal("0")
