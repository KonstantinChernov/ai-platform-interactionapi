"""Export API endpoints for dialog data."""

import io
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.api.deps import DbSession
from app.infra.db.models.enums import DialogType, LanguageType, SourceType
from app.schemas.common import ErrorResponse
from app.services.export import ExportService

router = APIRouter(prefix="/interactions/export", tags=["Export"])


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
    phone_number: str | None = Query(default=None, max_length=50, description="Filter by phone number (exact match)"),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    result_call: str | None = Query(default=None, max_length=255, description="Filter by result_call (partial match)"),
    is_autoban: bool | None = Query(default=None, description="Filter by autoban flag (LLM only)"),
    is_autocensor: bool | None = Query(default=None, description="Filter by autocensor flag (LLM only)"),
    language: LanguageType | None = Query(default=None, description="Filter by language (RU/UZ)"),
    dialog_length: int | None = Query(default=None, ge=0, description="Filter by exact dialog_length value"),
    is_rag: bool | None = Query(default=None, description="Filter by RAG flag (LLM only)"),
    is_transfered_to_operator: bool | None = Query(default=None, description="Filter by transferred to operator flag"),
    message_content_search: str | None = Query(
        default=None, description="Search interactions by message content (case-insensitive partial match)"
    ),
) -> StreamingResponse:
    """Export dialog data to XLSX."""
    service = ExportService(db)
    xlsx_bytes = await service.export_dialogs_xlsx(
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
        is_rag=is_rag,
        is_transfered_to_operator=is_transfered_to_operator,
        message_content_search=message_content_search,
    )

    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=dialogs_export.xlsx"},
    )
