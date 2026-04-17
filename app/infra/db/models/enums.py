"""Database enum types for the application."""

import enum


class EntityType(str, enum.Enum):
    """Type of interaction entity."""

    VOICE = "VOICE"
    CHAT = "CHAT"


class SourceType(str, enum.Enum):
    """Source type of the interaction."""

    ROBOT = "ROBOT"
    OPERATOR = "OPERATOR"


class DialogType(str, enum.Enum):
    """Dialog engine type."""

    RASA = "RASA"
    LLM = "LLM"


class LanguageType(str, enum.Enum):
    """Language of the interaction."""

    RU = "RU"
    UZ = "UZ"


class CrmType(str, enum.Enum):
    """CRM system type."""

    DELTAM = "DELTAM"
    GENESYS = "GENESYS"


class SpeakerRole(str, enum.Enum):
    """Role of the message speaker."""

    USER = "USER"
    BOT = "BOT"
    OPERATOR = "OPERATOR"
    SYSTEM = "SYSTEM"


class GlobalUserRole(str, enum.Enum):
    """Global user role in the system."""

    ADMIN = "ADMIN"
    USER = "USER"
    VIEWER = "VIEWER"


class ProjectRole(str, enum.Enum):
    """User role within a project."""

    OWNER = "OWNER"
    EDITOR = "EDITOR"
    VIEWER = "VIEWER"
