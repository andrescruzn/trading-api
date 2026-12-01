# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/fund/services/wallet_context.py
#
# PROPÓSITO:
# - Resolver la billetera de la plataforma (M4) para los casos de uso del
#   fondo: qué cuenta es y en qué moneda se lleva. Desde el 2026-10-26 es
#   siempre la billetera live de Binance (se asegura al resolver), así que
#   `is_live` es siempre verdadero; las ramas "paper" del fondo quedaron de
#   cuando la billetera podía ser una cuenta de práctica.
# - Excepción: con LIVE_USE_SANDBOX (testnet de Binance) `is_live` es
#   falso. La testnet no tiene los endpoints de depósitos, monedas,
#   direcciones ni retiros, así que el fondo vuelve a esas ramas de
#   práctica: redes y direcciones a mano, depósitos y retiros confirmados
#   por un super admin. Las órdenes de los agentes siguen yendo a la testnet.
# ======================================================================

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.modules.accounts.domain.account_entity import Account
from app.modules.accounts.domain.account_repository import AccountRepository
from app.modules.accounts.domain.platform_wallet_repository import PlatformWalletRepository


@dataclass(frozen=True)
class WalletContext:
    account: Account
    asset: str
    # Testnet: el exchange no responde depósitos ni retiros (ver cabecera)
    sandbox: bool = False

    @property
    def is_live(self) -> bool:
        return self.account.mode == "live" and not self.sandbox


class WalletContextResolver:
    """Billetera configurada y activa, o el código de error para el servicio."""

    def __init__(
        self,
        wallet_repo: PlatformWalletRepository,
        account_repo: AccountRepository,
        ensure_wallet: Callable[[], Account | None],
        sandbox: bool = False,
    ):
        self._wallet_repo = wallet_repo
        self._account_repo = account_repo
        self._ensure_wallet = ensure_wallet
        self._sandbox = sandbox

    def resolve(self) -> tuple[WalletContext | None, str | None]:
        self._ensure_wallet()
        wallet = self._wallet_repo.get()
        if wallet is None:
            return None, "FUND_WALLET_NOT_CONFIGURED"
        account = self._account_repo.get_by_id(wallet.account_id)
        if account is None or not account.is_active():
            return None, "FUND_WALLET_UNAVAILABLE"
        context = WalletContext(
            account=account, asset=wallet.base_asset.upper(), sandbox=self._sandbox
        )
        return context, None
