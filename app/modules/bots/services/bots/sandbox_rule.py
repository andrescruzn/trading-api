# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/bots/services/bots/sandbox_rule.py
#
# REGLA (agentes sandbox, 2026-12-01):
# - Un agente sandbox solo se crea o se inicia si el servidor tiene las
#   claves de la testnet de Binance; sin ellas cada orden fallaría.
# - Quién lo decide: accounts (CheckSandboxService); aquí solo se traduce
#   su código a uno del módulo bots. Si está listo, devuelve el id del
#   exchange (Binance) para la cuenta interna del agente.
# ======================================================================

from __future__ import annotations

from typing import Callable

from app.common.contracts import ServiceResult

# Revisión inyectada desde el provider: el id del exchange o el motivo del bloqueo
SandboxChecker = Callable[[], ServiceResult[int]]

_BOT_CODES: dict[str, str] = {
    "SANDBOX_CREDENTIALS_MISSING": "BOT_SANDBOX_NOT_CONFIGURED",
    "SANDBOX_EXCHANGE_MISSING":    "BOT_SANDBOX_UNAVAILABLE",
}


def check_sandbox(checker: SandboxChecker) -> ServiceResult[int]:
    """El id del exchange si la testnet está lista; si no, el error BOT_SANDBOX_*."""
    result = checker()
    if result.success:
        return result
    code = _BOT_CODES.get(result.error.code, "BOT_SANDBOX_UNAVAILABLE")
    return ServiceResult.fail(code=code, http_status=409)
