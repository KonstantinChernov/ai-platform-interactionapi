"""Initial schema with all core tables.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-01-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Enable uuid-ossp extension for uuid_generate_v4()
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # Create enum types
    entity_type = postgresql.ENUM("VOICE", "CHAT", name="entity_type", create_type=False)
    entity_type.create(op.get_bind(), checkfirst=True)

    source_type = postgresql.ENUM("ROBOT", "OPERATOR", name="source_type", create_type=False)
    source_type.create(op.get_bind(), checkfirst=True)

    dialog_type = postgresql.ENUM("RASA", "LLM", name="dialog_type", create_type=False)
    dialog_type.create(op.get_bind(), checkfirst=True)

    crm_type = postgresql.ENUM("DELTAM", "GENESYS", name="crm_type", create_type=False)
    crm_type.create(op.get_bind(), checkfirst=True)

    speaker_role = postgresql.ENUM("USER", "BOT", "OPERATOR", name="speaker_role", create_type=False)
    speaker_role.create(op.get_bind(), checkfirst=True)

    # Create project table
    op.create_table(
        "project",
        sa.Column("id", sa.UUID(), server_default=sa.text("uuid_generate_v4()"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("parent_id", sa.UUID(), nullable=True),
        sa.Column("crm", postgresql.ENUM("DELTAM", "GENESYS", name="crm_type", create_type=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["parent_id"], ["project.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_project_parent_id", "project", ["parent_id"])
    op.create_index("ix_project_archived", "project", ["archived"])
    op.create_index("ix_project_name", "project", ["name"])
    op.create_index("ix_project_crm", "project", ["crm"])

    # Create channel table
    op.create_table(
        "channel",
        sa.Column("id", sa.UUID(), server_default=sa.text("uuid_generate_v4()"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("aiph_project", sa.String(length=255), nullable=True),
        sa.Column("mapping", sa.String(length=255), nullable=True),
        sa.Column("agent", sa.String(length=255), nullable=True),
        sa.Column("script", sa.String(length=255), nullable=True),
        sa.Column("is_operator", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_test", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_channel_project_id", "channel", ["project_id"])
    op.create_index("ix_channel_is_active", "channel", ["is_active"])
    op.create_index("ix_channel_project_name", "channel", ["project_id", "name"])

    # Create interaction table
    op.create_table(
        "interaction",
        sa.Column("id", sa.UUID(), server_default=sa.text("uuid_generate_v4()"), nullable=False),
        sa.Column("type", postgresql.ENUM("VOICE", "CHAT", name="entity_type", create_type=False), nullable=False),
        sa.Column("source", postgresql.ENUM("ROBOT", "OPERATOR", name="source_type", create_type=False), nullable=False),
        sa.Column("dialog_type", postgresql.ENUM("RASA", "LLM", name="dialog_type", create_type=False), nullable=True),
        sa.Column("crm_type", postgresql.ENUM("DELTAM", "GENESYS", name="crm_type", create_type=False), nullable=True),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("channel_id", sa.UUID(), nullable=True),
        sa.Column("aiph_call_id", sa.String(length=255), nullable=True),
        sa.Column("aiph_rps_id", sa.String(length=255), nullable=True),
        sa.Column("aiph_rasa_id", sa.String(length=255), nullable=True),
        sa.Column("aiph_scenario_path", sa.String(length=500), nullable=True),
        sa.Column("aiph_channel", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("meta_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("metric_steps", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("events", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("audio_url", sa.String(length=500), nullable=True),
        sa.Column("hangup_reason", sa.String(length=100), nullable=True),
        sa.Column("result_call", sa.Text(), nullable=True),
        sa.Column("duration", sa.Integer(), nullable=True),
        sa.Column("phone_number", sa.String(length=50), nullable=True),
        sa.Column("payload_name", sa.String(length=255), nullable=True),
        sa.Column("is_interrupted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_fallback", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_empty", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_problem", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_error", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("error_type", sa.String(length=100), nullable=True),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("rating", sa.String(length=10), nullable=True),
        sa.Column("feedback", sa.Text(), nullable=True),
        sa.Column("feedback_created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("feedback_updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"]),
        sa.ForeignKeyConstraint(["channel_id"], ["channel.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interaction_project_id", "interaction", ["project_id"])
    op.create_index("ix_interaction_start_time", "interaction", ["start_time"])
    op.create_index("ix_interaction_project_start", "interaction", ["project_id", "start_time"])
    op.create_index("ix_interaction_project_status_start", "interaction", ["project_id", "status", "start_time"])
    op.create_index("ix_interaction_project_phone_start", "interaction", ["project_id", "phone_number", "start_time"])
    op.create_index("ix_interaction_project_channel_start", "interaction", ["project_id", "channel_id", "start_time"])
    op.create_index("ix_interaction_type", "interaction", ["type"])
    op.create_index("ix_interaction_source", "interaction", ["source"])
    op.create_index("ix_interaction_status", "interaction", ["status"])
    op.create_index("ix_interaction_aiph_call_id", "interaction", ["aiph_call_id"])
    op.create_index("ix_interaction_aiph_rps_id", "interaction", ["aiph_rps_id"])
    op.create_index("ix_interaction_aiph_rasa_id", "interaction", ["aiph_rasa_id"])
    op.create_index("ix_interaction_duration", "interaction", ["duration"])
    op.create_index("ix_interaction_hangup_reason", "interaction", ["hangup_reason"])
    op.create_index("ix_interaction_phone_number", "interaction", ["phone_number"])

    # Create message table
    op.create_table(
        "message",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interaction_id", sa.UUID(), nullable=False),
        sa.Column(
            "message_time", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "role",
            postgresql.ENUM("USER", "BOT", "OPERATOR", name="speaker_role", create_type=False),
            nullable=True,
        ),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("meta_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("feedback", sa.Text(), nullable=True),
        sa.Column("rating", sa.String(length=10), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interaction.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_message_interaction_id", "message", ["interaction_id"])
    op.create_index("ix_message_message_time", "message", ["message_time"])
    op.create_index("ix_message_interaction_time", "message", ["interaction_id", "message_time"])

    # Create interaction_quality_control table
    op.create_table(
        "interaction_quality_control",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interaction_id", sa.UUID(), nullable=False),
        sa.Column("reviewer_id", sa.UUID(), nullable=True),
        sa.Column("asr_score", sa.Numeric(), nullable=True),
        sa.Column("asr_comment", sa.Text(), nullable=True),
        sa.Column("asr_select", sa.Numeric(), nullable=True),
        sa.Column("tts_score", sa.Numeric(), nullable=True),
        sa.Column("tts_comment", sa.Text(), nullable=True),
        sa.Column("tts_select", sa.Numeric(), nullable=True),
        sa.Column("tts_error_type", sa.Text(), nullable=True),
        sa.Column("tts_error_comment", sa.Text(), nullable=True),
        sa.Column("tts_variable_handling", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("missing_tts_variables", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("script_score", sa.Numeric(), nullable=True),
        sa.Column("script_comment", sa.Text(), nullable=True),
        sa.Column("script_select", sa.Numeric(), nullable=True),
        sa.Column("script_error_type", sa.Text(), nullable=True),
        sa.Column("script_error_comment", sa.Text(), nullable=True),
        sa.Column("scenario_issue", sa.Boolean(), nullable=True),
        sa.Column("scenario_issue_details", sa.Text(), nullable=True),
        sa.Column("ai_score", sa.Numeric(), nullable=True),
        sa.Column("ai_reasoning", sa.Text(), nullable=True),
        sa.Column("call_result_correct", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_missing_greeting_farewell", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("manual_comments", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interaction.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interaction_qc_interaction_id", "interaction_quality_control", ["interaction_id"])
    op.create_index("ix_interaction_qc_reviewer_id", "interaction_quality_control", ["reviewer_id"])

    # Create deltam_meta table
    op.create_table(
        "deltam_meta",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interaction_id", sa.UUID(), nullable=False),
        sa.Column("loan_id", sa.String(length=255), nullable=True),
        sa.Column("loan_name", sa.String(length=255), nullable=True),
        sa.Column("loan_sum", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interaction.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interaction_id"),
    )
    op.create_index("ix_deltam_meta_interaction_id", "deltam_meta", ["interaction_id"])
    op.create_index("ix_deltam_meta_loan_id", "deltam_meta", ["loan_id"])

    # Create genesys_meta table
    op.create_table(
        "genesys_meta",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interaction_id", sa.UUID(), nullable=False),
        sa.Column("genesys_id", sa.String(length=255), nullable=True),
        sa.Column("genesys_name", sa.String(length=255), nullable=True),
        sa.Column("genesys_campaign", sa.String(length=255), nullable=True),
        sa.Column("genesys_call_uuid", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interaction.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interaction_id"),
    )
    op.create_index("ix_genesys_meta_interaction_id", "genesys_meta", ["interaction_id"])
    op.create_index("ix_genesys_meta_campaign", "genesys_meta", ["genesys_campaign"])
    op.create_index("ix_genesys_meta_call_uuid", "genesys_meta", ["genesys_call_uuid"])
    op.create_index("ix_genesys_meta_genesys_id", "genesys_meta", ["genesys_id"])

    # Create llm_meta table
    op.create_table(
        "llm_meta",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interaction_id", sa.UUID(), nullable=False),
        sa.Column("is_autoban", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_autocensor", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interaction.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interaction_id"),
    )
    op.create_index("ix_llm_meta_interaction_id", "llm_meta", ["interaction_id"])
    op.create_index("ix_llm_meta_is_autoban", "llm_meta", ["is_autoban"])
    op.create_index("ix_llm_meta_is_autocensor", "llm_meta", ["is_autocensor"])

    # Create rasa_meta table
    op.create_table(
        "rasa_meta",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("interaction_id", sa.UUID(), nullable=False),
        sa.Column("rasa_steps", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interaction.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interaction_id"),
    )
    op.create_index("ix_rasa_meta_interaction_id", "rasa_meta", ["interaction_id"])


def downgrade() -> None:
    # Drop tables in reverse order (respecting foreign key dependencies)
    op.drop_table("rasa_meta")
    op.drop_table("llm_meta")
    op.drop_table("genesys_meta")
    op.drop_table("deltam_meta")
    op.drop_table("interaction_quality_control")
    op.drop_table("message")
    op.drop_table("interaction")
    op.drop_table("channel")
    op.drop_table("project")

    # Drop enum types
    op.execute("DROP TYPE IF EXISTS speaker_role")
    op.execute("DROP TYPE IF EXISTS crm_type")
    op.execute("DROP TYPE IF EXISTS dialog_type")
    op.execute("DROP TYPE IF EXISTS source_type")
    op.execute("DROP TYPE IF EXISTS entity_type")

    # Note: We don't drop the uuid-ossp extension as other schemas may depend on it
