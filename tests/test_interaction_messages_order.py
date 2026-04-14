"""Tests for Interaction.messages ordering (message_time, then id)."""


def _import_models_for_mapper_config() -> None:
    """Import ORM modules so Interaction mapper configures (same idea as alembic/env.py)."""
    from app.infra.db.models.channel import Channel as Channel  # noqa: F401
    from app.infra.db.models.deltam_meta import DeltamMeta as DeltamMeta  # noqa: F401
    from app.infra.db.models.genesys_meta import GenesysMeta as GenesysMeta  # noqa: F401
    from app.infra.db.models.interaction import Interaction as Interaction  # noqa: F401
    from app.infra.db.models.llm_meta import LlmMeta as LlmMeta  # noqa: F401
    from app.infra.db.models.message import Message as Message  # noqa: F401
    from app.infra.db.models.project import Project as Project  # noqa: F401
    from app.infra.db.models.quality_control import InteractionQualityControl as InteractionQualityControl  # noqa: F401
    from app.infra.db.models.rasa_meta import RasaMeta as RasaMeta  # noqa: F401


def test_interaction_messages_relationship_orders_by_message_time_then_id() -> None:
    """Detail/export paths load messages in timeline order with deterministic ties."""
    _import_models_for_mapper_config()

    from sqlalchemy.orm import class_mapper

    from app.infra.db.models.interaction import Interaction
    from app.infra.db.models.message import Message

    mapper = class_mapper(Interaction)
    prop = mapper.relationships["messages"]
    order_by = prop.order_by
    assert isinstance(order_by, tuple)
    assert order_by == (Message.message_time, Message.id)  # type: ignore[comparison-overlap]
