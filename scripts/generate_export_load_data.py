"""Generate many interactions + messages for local export (/interactions/export/dialogs) load testing.

Each XLSX row corresponds to one message. Default: 1_000_000 messages under a new project/channel.

Usage (from repository root so package ``app`` resolves):

  poetry run python scripts/generate_export_load_data.py

  DATABASE_URL=postgresql+asyncpg://... poetry run python scripts/generate_export_load_data.py --total-messages 10000

At the end the script prints project_id — use ?project_id=<uuid> when calling export.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import argparse
import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import settings
from app.infra.db.models.channel import Channel
from app.infra.db.models.enums import DialogType, EntityType, SourceType, SpeakerRole
from app.infra.db.models.interaction import Interaction
from app.infra.db.models.message import Message
from app.infra.db.models.project import Project

logger = logging.getLogger(__name__)


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Insert load-test data for export dialogs endpoint.")
    p.add_argument(
        "--database-url",
        default=None,
        help="Override async DB URL (default: settings.database_url)",
    )
    p.add_argument(
        "--total-messages",
        type=int,
        default=1_000_000,
        help="Total message rows to create (export row count). Default: 1000000",
    )
    p.add_argument(
        "--messages-per-interaction",
        type=int,
        default=200,
        help="Messages per interaction (also sets interaction.dialog_length). Default: 200",
    )
    p.add_argument(
        "--insert-batch",
        type=int,
        default=2000,
        help="Rows per INSERT batch for messages. Default: 2000",
    )
    p.add_argument(
        "--project-name-prefix",
        default="export_load_test",
        help="Project and channel names include this prefix + short uuid",
    )
    p.add_argument("--verbose", action="store_true", help="DEBUG logging")
    return p.parse_args()


async def _run(args: argparse.Namespace) -> UUID:
    total = args.total_messages
    per_inter = args.messages_per_interaction
    batch = args.insert_batch
    if total < 1:
        raise SystemExit("--total-messages must be >= 1")
    if per_inter < 1:
        raise SystemExit("--messages-per-interaction must be >= 1")
    if batch < 1:
        raise SystemExit("--insert-batch must be >= 1")

    url = args.database_url or settings.database_url
    engine = create_async_engine(url, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    tag = uuid.uuid4().hex[:8]
    project_name = f"{args.project_name_prefix}_{tag}"
    channel_name = f"{args.project_name_prefix}_ch_{tag}"

    project_id = uuid.uuid4()
    channel_id = uuid.uuid4()
    base_start = datetime.now(tz=UTC)

    async with factory() as session:
        await session.execute(
            insert(Project).values(
                id=project_id,
                name=project_name,
                description="Load test data for export dialogs",
                archived=False,
                dialog_type=DialogType.LLM,
            )
        )
        await session.execute(
            insert(Channel).values(
                id=channel_id,
                name=channel_name,
                project_id=project_id,
                is_operator=False,
                is_test=True,
                is_active=True,
            )
        )
        await session.commit()

    created_messages = 0
    interaction_idx = 0

    while created_messages < total:
        interaction_idx += 1
        remaining = total - created_messages
        n_msgs = min(per_inter, remaining)
        interaction_id = uuid.uuid4()
        inter_start = base_start - timedelta(seconds=interaction_idx)

        async with factory() as session:
            await session.execute(
                insert(Interaction).values(
                    id=interaction_id,
                    type=EntityType.CHAT,
                    source=SourceType.ROBOT,
                    project_id=project_id,
                    channel_id=channel_id,
                    status="completed",
                    meta_data={"user_id": f"load_user_{tag}"},
                    start_time=inter_start,
                    end_time=inter_start + timedelta(minutes=5),
                    phone_number=f"+1555{interaction_idx % 10_000_000:07d}",
                    is_empty=False,
                    dialog_length=n_msgs,
                )
            )
            await session.commit()

        msg_time = inter_start
        pending: list[dict[str, Any]] = []

        for m in range(n_msgs):
            msg_time = msg_time + timedelta(milliseconds=50)
            role = SpeakerRole.USER if m % 2 == 0 else SpeakerRole.BOT
            pending.append(
                {
                    "interaction_id": interaction_id,
                    "message_time": msg_time,
                    "role": role,
                    "content": f"load msg {created_messages + m + 1}",
                    "meta_data": None,
                    "feedback": None,
                    "rating": None,
                }
            )
            if len(pending) >= batch:
                async with factory() as session:
                    await session.execute(insert(Message), pending)
                    await session.commit()
                pending.clear()

        if pending:
            async with factory() as session:
                await session.execute(insert(Message), pending)
                await session.commit()
            pending.clear()

        created_messages += n_msgs
        if interaction_idx % 100 == 0 or created_messages >= total:
            logger.info("interactions=%s messages=%s/%s", interaction_idx, created_messages, total)

    await engine.dispose()
    return project_id


def main() -> None:
    args = _parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    try:
        pid = asyncio.run(_run(args))
    except KeyboardInterrupt:
        logger.error("Interrupted")
        sys.exit(130)
    print(f"Done. project_id={pid}")
    print(f"Export: GET .../interactions/export/dialogs?project_id={pid}")


if __name__ == "__main__":
    main()
