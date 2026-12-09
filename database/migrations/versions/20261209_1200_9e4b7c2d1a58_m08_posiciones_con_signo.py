"""m08 posiciones con signo

Revision ID: 9e4b7c2d1a58
Revises: 3ab876777d1b
Create Date: 2026-12-09 12:00:00.000000+00:00

MOTIVO:
- M8: ventas en corto en perpetuos (1x, modo one-way). La posición neta de
  un agente en un símbolo pasa a llevar signo: `positions.qty` < 0 es un
  corto. Se quita el CHECK `chk_positions_qty` (`qty >= 0`) y se documenta
  el signo en el comentario de la columna.
- Autogenerate no detecta un CHECK quitado de una tabla existente: la
  revisión se escribió a mano.
- downgrade: si hay posiciones en corto abiertas, se detiene sin tocar nada
  (habría que cerrarlas antes); si no, restaura el CHECK y quita el
  comentario.
"""

from __future__ import annotations

from typing import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = '9e4b7c2d1a58'
down_revision: str | Sequence[str] | None = '3ab876777d1b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CHECK = 'chk_positions_qty'
_QTY_COMMENT = 'Con signo: > 0 largo, < 0 corto (perpetuos), 0 flat'


def upgrade() -> None:
    op.drop_constraint(_CHECK, 'positions', type_='check')
    op.alter_column('positions', 'qty',
               existing_type=mysql.DECIMAL(precision=30, scale=12),
               existing_nullable=False,
               existing_server_default=sa.text("'0.000000000000'"),
               comment=_QTY_COMMENT)


def downgrade() -> None:
    bind = op.get_bind()
    shorts = bind.execute(sa.text("SELECT COUNT(*) FROM positions WHERE qty < 0")).scalar()
    if shorts:
        raise RuntimeError(
            f"Hay {shorts} posiciones en corto abiertas: ciérralas antes de volver a "
            "posiciones solo largas."
        )
    op.alter_column('positions', 'qty',
               existing_type=mysql.DECIMAL(precision=30, scale=12),
               existing_nullable=False,
               existing_server_default=sa.text("'0.000000000000'"),
               comment=None,
               existing_comment=_QTY_COMMENT)
    op.create_check_constraint(_CHECK, 'positions', '`qty` >= 0')
