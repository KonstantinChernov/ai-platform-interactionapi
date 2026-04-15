"""Add feedback_options reference table and seed predefined labels.

Revision ID: 022_feedback_options
Revises: 021_add_message_rating_idx
Create Date: 2026-04-15
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "022_feedback_options"
down_revision: str | None = "021_add_message_rating_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_FEEDBACK_SEED: list[tuple[str, str, str]] = [
    ("normal.1", "Ответ не по теме", "Mavzuga aloqador bo'lmagan javob"),
    ("normal.2", "Непонятный ответ", "Tushunarsiz javob"),
    ("normal.3", "Неверная информация", "Noto'g'ri ma'lumot"),
    ("normal.4", "Не работает ссылка", "Havola ishlamayapti"),
    ("voice.1", "Голос, как у робота", "Ovoz robotnikidek"),
    ("voice.2", "Неправильная интонация", "Noto'g'ri intonatsiya"),
    ("voice.3", "Неверное произношение", "Noto'g'ri talaffuz"),
]


def upgrade() -> None:
    op.create_table(
        "feedback_options",
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("ru", sa.Text(), nullable=False),
        sa.Column("uz", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("code"),
    )

    feedback_options = sa.table(
        "feedback_options",
        sa.column("code", sa.String(length=64)),
        sa.column("ru", sa.Text()),
        sa.column("uz", sa.Text()),
    )
    op.bulk_insert(
        feedback_options,
        [{"code": c, "ru": r, "uz": u} for c, r, u in _FEEDBACK_SEED],
    )


def downgrade() -> None:
    op.drop_table("feedback_options")
