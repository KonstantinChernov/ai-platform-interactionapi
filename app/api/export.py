"""Export API endpoints for dialog data."""

import asyncio
import tempfile
from collections.abc import AsyncGenerator
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from app.api.deps import DbSession
from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType
from app.schemas.common import ErrorResponse
from app.services.export import ExportService

router = APIRouter(prefix="/interactions/export", tags=["Export"])


def _close_spooled_xlsx(f: tempfile.SpooledTemporaryFile[bytes]) -> None:
    if not f.closed:
        f.close()


@router.get(
    "/dialogs",
    responses={
        200: {
            "description": "XLSX file with exported dialog data",
            "content": {
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
        },
        400: {"description": "Validation error", "model": ErrorResponse},
        500: {"description": "Internal server error", "model": ErrorResponse},
    },
    summary="Export Dialogs",
    description="Export dialog data (interactions and messages) to an XLSX file with standard filters.",
)
async def export_dialogs(
    db: DbSession,
    project_id: UUID | None = Query(default=None, description="Filter by project ID"),
    dialog_type: DialogType | None = Query(default=None, description="Filter by dialog type (RASA/LLM)"),
    channel_id: UUID | None = Query(default=None, description="Filter by channel ID"),
    start_date: datetime | None = Query(default=None, description="Filter by start_time >= start_date"),
    end_date: datetime | None = Query(default=None, description="Filter by start_time <= end_date"),
    phone_number: str | None = Query(
        default=None,
        max_length=50,
        description="Filter by phone number (partial freetext search, case-insensitive)",
    ),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    result_call: list[str] | None = Query(
        default=None, description="Filter by result_call (multi-select, exact match)"
    ),
    is_autoban: bool | None = Query(default=None, description="Filter by autoban flag (LLM only)"),
    is_autocensor: bool | None = Query(default=None, description="Filter by autocensor flag (LLM only)"),
    language: LanguageType | None = Query(default=None, description="Filter by language (RU/UZ)"),
    dialog_length: int | None = Query(default=None, ge=0, description="Filter by exact dialog_length value"),
    dialog_length_min: int | None = Query(
        default=None, ge=0, description="Filter by minimum dialog_length (phrase count)"
    ),
    dialog_length_max: int | None = Query(
        default=None, ge=0, description="Filter by maximum dialog_length (phrase count)"
    ),
    duration_min: int | None = Query(default=None, ge=0, description="Filter by minimum duration (seconds)"),
    duration_max: int | None = Query(default=None, ge=0, description="Filter by maximum duration (seconds)"),
    is_rag: bool | None = Query(default=None, description="Filter by RAG flag (LLM only)"),
    is_transfered_to_operator: bool | None = Query(default=None, description="Filter by transferred to operator flag"),
    channel_name: list[str] | None = Query(
        default=None,
        description="Filter by channel name (multi-select, exact match against channel.name)",
    ),
    tools_used: list[str] | None = Query(
        default=None,
        description="Filter by tools used (multi-select, interactions using ANY of the specified tools)",
    ),
    feedback: list[str] | None = Query(
        default=None,
        description="Filter by predefined feedback codes (multi-select); matches ru/uz text per code",
    ),
    feedback_other: bool = Query(
        default=False,
        description="When true, include rows where feedback is outside predefined options (OR with code filter)",
    ),
    message_content_search: str | None = Query(
        default=None, description="Search interactions by message content (case-insensitive partial match)"
    ),
    aiph_scenario_path: str | None = Query(
        default=None, max_length=500, description="Filter by scenario path (exact match)"
    ),
    hangup_reason: str | None = Query(
        default=None, max_length=100, description="Filter by hang up reason (User/Robot)"
    ),
    rating: str | None = Query(
        default=None,
        max_length=10,
        description="Filter by interaction.rating (interaction-level freetext, exact match; not message LIKE/DISLIKE)",
    ),
    tts_score: list[int] | None = Query(
        default=None, description="Filter by TTS score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    asr_score: list[int] | None = Query(
        default=None, description="Filter by ASR score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    script_score: list[int] | None = Query(
        default=None, description="Filter by Script score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    ai_score: list[int] | None = Query(
        default=None, description="Filter by AI score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    reviewer_id: UUID | None = Query(default=None, description="Filter by annotator/reviewer ID"),
    type: EntityType | None = Query(default=None, description="Filter by entity type (VOICE/CHAT)"),
    is_empty: bool = Query(
        default=False,
        description="When false (default), exclude empty dialogs. When true, return all including empty ones.",
    ),
) -> StreamingResponse:
    """Export dialog data to XLSX."""
    service = ExportService(db)
    xlsx_file = await service.export_dialogs_xlsx(
        dialog_type=dialog_type,
        project_id=project_id,
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        phone_number=phone_number,
        status=status,
        source=source,
        result_call=result_call,
        is_autoban=is_autoban,
        is_autocensor=is_autocensor,
        language=language,
        dialog_length=dialog_length,
        dialog_length_min=dialog_length_min,
        dialog_length_max=dialog_length_max,
        duration_min=duration_min,
        duration_max=duration_max,
        is_rag=is_rag,
        is_transfered_to_operator=is_transfered_to_operator,
        channel_name=channel_name,
        tools_used=tools_used,
        feedback=feedback,
        feedback_other=feedback_other,
        message_content_search=message_content_search,
        aiph_scenario_path=aiph_scenario_path,
        hangup_reason=hangup_reason,
        rating=rating,
        tts_score=tts_score,
        asr_score=asr_score,
        script_score=script_score,
        ai_score=ai_score,
        reviewer_id=reviewer_id,
        type=type,
        is_empty=is_empty,
    )

    async def xlsx_chunks() -> AsyncGenerator[bytes, None]:
        try:
            while True:
                chunk = await asyncio.to_thread(xlsx_file.read, 65536)
                if not chunk:
                    break
                yield chunk
        finally:
            _close_spooled_xlsx(xlsx_file)

    return StreamingResponse(
        xlsx_chunks(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=dialogs_export.xlsx"},
        background=BackgroundTask(_close_spooled_xlsx, xlsx_file),
    )
