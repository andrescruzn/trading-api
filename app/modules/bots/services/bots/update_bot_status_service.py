# -*- coding: utf-8 -*-

# ======================================================================
# app/modules/bots/services/bots/update_bot_status_service.py
#
# Gestiona las transiciones de estado de un bot (start/pause/stop/error).
# ======================================================================

from __future__ import annotations


from app.common.contracts import ServiceResult
from app.modules.accounts.domain.account_repository import AccountRepository
from app.modules.bots.domain.bot_entity import Bot
from app.common.utils import utc_now
from app.modules.bots.domain.bot_history import BOT_STATUS_CHANGED, status_change_data
from app.modules.bots.domain.bot_history_repository import BotHistoryRepository
from app.modules.bots.domain.bot_repository import BotRepository
from app.modules.bots.services.bots.bot_access import find_accessible_bot
from app.modules.bots.services.bots.live_wallet_rule import LiveWalletChecker, check_live_wallet
from app.modules.bots.services.bots.sandbox_rule import SandboxChecker, check_sandbox


class UpdateBotStatusService:
    """
    Cambia el estado de un bot respetando las transiciones válidas.

    Transiciones permitidas (definidas en BotEntity):
        stopped  → running
        running  → paused, stopped, error
        paused   → running, stopped
        error    → stopped

    Efectos colaterales:
    - Al pasar a 'running'  → se registra started_at con timestamp UTC.
    - Al pasar a 'stopped'  → se registra stopped_at con timestamp UTC.
    - Al pasar a 'paused'   → no se modifica started_at ni stopped_at.
    - Al pasar a 'error'    → no se modifica started_at ni stopped_at.
    - Queda en el historial quién lo cambió (BOT_STATUS_CHANGED), en el
      mismo commit.
    - Un agente real solo pasa a 'running' (iniciar o reanudar) si la
      billetera de Binance está lista (live_wallet_rule.py). Pausar o
      detener nunca se bloquea.
    - Un agente sandbox solo pasa a 'running' si el servidor tiene las
      claves de la testnet (sandbox_rule.py).
    """

    def __init__(
        self,
        repo: BotRepository,
        account_repo: AccountRepository,
        history_repo: BotHistoryRepository,
        check_live_wallet: LiveWalletChecker,
        check_sandbox: SandboxChecker,
    ):
        self._repo = repo
        self._account_repo = account_repo
        self._history_repo = history_repo
        self._check_live_wallet = check_live_wallet
        self._check_sandbox = check_sandbox

    def transition(
        self,
        bot_id: int,
        new_status: str,
        owner_id: int | None = None,
        actor_user_id: int | None = None,
    ) -> ServiceResult[Bot]:
        """
        `owner_id=None` = sin restricción de propiedad (admin).
        `actor_user_id`: quién pulsa (para el historial).
        """
        bot = find_accessible_bot(self._repo, self._account_repo, bot_id, owner_id)
        if bot is None:
            return ServiceResult.fail(code="BOT_NOT_FOUND", http_status=404)

        if new_status not in Bot.VALID_STATUSES:
            return ServiceResult.fail(code="BOT_INVALID_STATUS", http_status=422)

        if not bot.can_transition_to(new_status):
            return ServiceResult.fail(
                code="BOT_INVALID_TRANSITION",
                http_status=409,
                meta={"current": bot.status, "requested": new_status},
            )

        if new_status == "running" and bot.mode == "live":
            wallet_check = check_live_wallet(self._check_live_wallet)
            if not wallet_check.success:
                return wallet_check

        if new_status == "running" and bot.mode == "sandbox":
            sandbox_check = check_sandbox(self._check_sandbox)
            if not sandbox_check.success:
                return sandbox_check

        now = utc_now()

        if new_status == "running":
            bot.started_at = now
        elif new_status == "stopped":
            bot.stopped_at = now

        old_status = bot.status
        bot.status = new_status

        updated = self._repo.update(bot)
        self._history_repo.record(
            bot_id=bot.id,
            event_type=BOT_STATUS_CHANGED,
            user_id=actor_user_id,
            data=status_change_data(old_status, new_status),
        )
        self._repo.commit()
        return ServiceResult.ok(data=updated)
