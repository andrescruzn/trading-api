"""m07 modo sandbox

Revision ID: 3ab876777d1b
Revises: 20c09f2944b4
Create Date: 2026-12-02 00:42:58.331218+00:00

MOTIVO:
- M7: tercer tipo de agente, **sandbox**, que convive con los reales y los
  demo. Sus órdenes van a la testnet de Binance con las claves
  BINANCE_TESTNET_* (reemplaza al interruptor global LIVE_USE_SANDBOX, que
  mandaba todos los reales a la testnet).
  - `bots.mode` admite `sandbox` (CHECK `chk_bots_mode`) y documenta sus
    valores en el comentario de la columna.
  - `accounts.mode` admite `sandbox` (CHECK `chk_accounts_mode`): cada
    agente sandbox tiene su cuenta interna con su monto, como el demo.
- Autogenerate no detecta cambios en un CHECK de una tabla existente: se
  reemplazan a mano.
- downgrade: restaura los CHECK anteriores y quita el comentario. Si quedan
  agentes o cuentas `sandbox`, se detiene sin tocar nada (borrarlos se
  llevaría sus señales y órdenes): hay que eliminarlos antes a mano.
"""

from __future__ import annotations

from typing import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = '3ab876777d1b'
down_revision: str | Sequence[str] | None = '20c09f2944b4'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_BOTS_CHECK = 'chk_bots_mode'
_ACCOUNTS_CHECK = 'chk_accounts_mode'
_NEW = "`mode` IN ('paper', 'sandbox', 'live')"
_OLD = "`mode` IN ('paper', 'live')"
_MODE_COMMENT = 'live (real, billetera de Binance) | sandbox (testnet de Binance) | paper (demo)'


def upgrade() -> None:
    op.drop_constraint(_BOTS_CHECK, 'bots', type_='check')
    op.create_check_constraint(_BOTS_CHECK, 'bots', _NEW)

    op.drop_constraint(_ACCOUNTS_CHECK, 'accounts', type_='check')
    op.create_check_constraint(_ACCOUNTS_CHECK, 'accounts', _NEW)

    op.alter_column('bots', 'mode',
               existing_type=mysql.VARCHAR(length=8),
               comment=_MODE_COMMENT,
               existing_nullable=False)


def downgrade() -> None:
    bind = op.get_bind()
    sandbox_bots = bind.execute(
        sa.text("SELECT COUNT(*) FROM bots WHERE mode = 'sandbox'")
    ).scalar()
    sandbox_accounts = bind.execute(
        sa.text("SELECT COUNT(*) FROM accounts WHERE mode = 'sandbox'")
    ).scalar()
    if sandbox_bots or sandbox_accounts:
        raise RuntimeError(
            f"Hay {sandbox_bots} agentes y {sandbox_accounts} cuentas en modo sandbox. "
            "Elimínalos antes de deshacer esta migración (el CHECK anterior no los admite)."
        )

    op.alter_column('bots', 'mode',
               existing_type=mysql.VARCHAR(length=8),
               comment=None,
               existing_comment=_MODE_COMMENT,
               existing_nullable=False)

    op.drop_constraint(_ACCOUNTS_CHECK, 'accounts', type_='check')
    op.create_check_constraint(_ACCOUNTS_CHECK, 'accounts', _OLD)

    op.drop_constraint(_BOTS_CHECK, 'bots', type_='check')
    op.create_check_constraint(_BOTS_CHECK, 'bots', _OLD)
