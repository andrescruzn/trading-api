# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/accounts/services/wallet/check_sandbox_service.py
#
# CASO DE USO:
# - Confirmar que se puede operar en la testnet de Binance antes de crear
#   o iniciar un agente sandbox (lo usa el módulo bots).
#
# REGLAS:
# - Hacen falta las claves de testnet en el `.env`
#   (BINANCE_TESTNET_API_KEY / BINANCE_TESTNET_API_SECRET).
# - Binance debe estar en el catálogo `exchanges`: la cuenta interna del
#   agente sandbox lo necesita para armar el cliente ccxt.
# - No llama a Binance. Devuelve el id del exchange para la cuenta.
# ======================================================================

from __future__ import annotations

from app.common.contracts import ServiceResult
from app.modules.market.domain.ccxt_exchanges import PLATFORM_EXCHANGE_NAME
from app.modules.market.domain.exchange_repository import ExchangeRepository


class CheckSandboxService:
    """
    Revisa si un agente sandbox puede operar en la testnet.

    Errores (409, todos):
    - SANDBOX_CREDENTIALS_MISSING: faltan las claves de testnet en el `.env`.
    - SANDBOX_EXCHANGE_MISSING: Binance no está en el catálogo de exchanges.
    """

    def __init__(self, *, exchange_repo: ExchangeRepository, credentials_configured: bool):
        self._exchange_repo = exchange_repo
        self._credentials_configured = credentials_configured

    def check(self) -> ServiceResult[int]:
        if not self._credentials_configured:
            return ServiceResult.fail(code="SANDBOX_CREDENTIALS_MISSING", http_status=409)
        exchange = self._exchange_repo.get_by_name(PLATFORM_EXCHANGE_NAME)
        if exchange is None:
            return ServiceResult.fail(code="SANDBOX_EXCHANGE_MISSING", http_status=409)
        return ServiceResult.ok(data=int(exchange.id))
