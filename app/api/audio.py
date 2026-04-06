"""Audio file download API endpoint."""

import logging
from pathlib import PurePosixPath

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.api.deps import MinioClientDep
from app.schemas.common import ErrorResponse
from app.services.audio import AudioFileNotFoundError, AudioFilePathValidationError, AudioService, validate_file_path

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Audio"])


@router.get(
    "/interaction_audio/{file_path:path}",
    responses={
        200: {
            "description": "Audio file stream (WAV)",
            "content": {"audio/wav": {}},
        },
        400: {"description": "Invalid file path", "model": ErrorResponse},
        404: {"description": "Audio file not found", "model": ErrorResponse},
        500: {"description": "Internal server error", "model": ErrorResponse},
    },
    summary="Download Interaction Audio",
    description=(
        "Download a call audio recording from storage. "
        "The file_path is an arbitrary object key in MinIO (directory traversal is rejected)."
    ),
    response_class=StreamingResponse,
)
async def download_audio(
    file_path: str,
    minio_client: MinioClientDep,
) -> StreamingResponse:
    """Stream audio file from MinIO storage.

    The endpoint validates the file_path, determines the correct bucket,
    and streams the audio content back to the client.
    """
    try:
        validate_file_path(file_path)
    except AudioFilePathValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "VALIDATION_ERROR", "message": str(exc)},
        ) from exc

    filename = PurePosixPath(file_path).name
    service = AudioService(minio_client)

    try:
        service.check_audio_exists(file_path)
    except AudioFileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(exc)},
        ) from exc

    return StreamingResponse(
        content=service.get_audio_stream(file_path),
        media_type="audio/wav",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
