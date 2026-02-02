"""SQLAlchemy declarative base for ORM models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass


# Import all models so Alembic can detect them via Base.metadata
# These imports must be after Base definition to avoid circular imports
from app.infra.db.models.channel import Channel as Channel  # noqa: E402
from app.infra.db.models.deltam_meta import DeltamMeta as DeltamMeta  # noqa: E402
from app.infra.db.models.genesys_meta import GenesysMeta as GenesysMeta  # noqa: E402
from app.infra.db.models.interaction import Interaction as Interaction  # noqa: E402
from app.infra.db.models.llm_meta import LlmMeta as LlmMeta  # noqa: E402
from app.infra.db.models.message import Message as Message  # noqa: E402
from app.infra.db.models.project import Project as Project  # noqa: E402
from app.infra.db.models.quality_control import InteractionQualityControl as InteractionQualityControl  # noqa: E402
from app.infra.db.models.rasa_meta import RasaMeta as RasaMeta  # noqa: E402
