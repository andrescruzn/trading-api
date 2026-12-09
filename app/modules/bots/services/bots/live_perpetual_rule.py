# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/bots/services/bots/live_perpetual_rule.py
#
# REGLA (perpetuos en el exchange, 2026-10-26; sandbox desde 2026-12-01):
# - Un solo agente por símbolo perpetuo en la misma cuenta de Binance.
#   Binance suma en UNA posición todo lo que se opera en un símbolo de
#   futuros y cobra el funding a esa posición: con dos agentes, la venta de
#   uno cerraría lo del otro y el funding no se podría repartir.
# - Se compara por modo: todos los reales comparten la billetera de
#   producción y todos los sandbox la cuenta de la testnet (aunque cada
#   sandbox tenga su cuenta interna en la BD).
# - Cuenta cualquier estado (detenido incluido): un agente detenido puede
#   seguir teniendo una posición abierta en el exchange.
# ======================================================================

from __future__ import annotations

from app.modules.bots.domain.bot_repository import BotCriteria, BotRepository


def perpetual_taken_by_other(
    repo: BotRepository, *, mode: str, symbol_id: int, bot_id: int | None = None
) -> bool:
    """True si otro agente del mismo modo (live o sandbox) ya opera ese perpetuo."""
    return any(
        other.symbol_id == symbol_id and other.id != bot_id
        for other in repo.search(BotCriteria(mode=mode))
    )
