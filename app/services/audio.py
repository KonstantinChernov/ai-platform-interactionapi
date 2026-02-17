"""Audio file retrieval service for MinIO storage."""

import logging
import re
from collections.abc import Iterator

from minio import Minio
from minio.error import S3Error

logger = logging.getLogger(__name__)

FILE_PATH_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\.wav$"
)

BUCKET_ASR_DATA = "asr-data"
BUCKET_RECORDS_FREESWITCH = "records-freeswitch"


class AudioFileNotFoundError(Exception):
    """Raised when the requested audio file is not found in MinIO."""


class AudioFilePathValidationError(Exception):
    """Raised when the file_path fails validation."""


def validate_file_path(file_path: str) -> None:
    """Validate file_path format and security.

    Expected format: YYYY-MM-DD/UUID.wav
    Rejects directory traversal and any path not matching the pattern.

    Raises:
        AudioFilePathValidationError: If validation fails.
    """
    if ".." in file_path:
        raise AudioFilePathValidationError("Directory traversal is not allowed in file_path")

    if not FILE_PATH_PATTERN.match(file_path):
        raise AudioFilePathValidationError(
            "file_path must match format YYYY-MM-DD/UUID.wav "
            "(e.g. 2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav)"
        )


def determine_bucket(file_path: str) -> str:
    """Determine MinIO bucket based on file_path content.

    If file_path contains 'pipelines', use 'asr-data' bucket.
    Otherwise use 'records-freeswitch' bucket.
    """
    if "pipelines" in file_path:
        return BUCKET_ASR_DATA
    return BUCKET_RECORDS_FREESWITCH


class AudioService:
    """Service for retrieving audio files from MinIO."""

    def __init__(self, minio_client: Minio) -> None:
        self._client = minio_client

    def check_audio_exists(self, file_path: str) -> None:
        """Verify audio file exists in MinIO.

        Args:
            file_path: Path to check in the appropriate bucket.

        Raises:
            AudioFileNotFoundError: If the file does not exist.
        """
        bucket = determine_bucket(file_path)
        try:
            self._client.stat_object(bucket, file_path)
        except S3Error as exc:
            if exc.code == "NoSuchKey":
                raise AudioFileNotFoundError(f"Audio file not found: {file_path} in bucket {bucket}") from exc
            raise

    def get_audio_stream(self, file_path: str) -> Iterator[bytes]:
        """Stream audio file bytes from MinIO.

        Call check_audio_exists() first to get a proper 404 before streaming.

        Args:
            file_path: Validated path in format YYYY-MM-DD/UUID.wav

        Returns:
            Iterator of bytes chunks from the MinIO object.
        """
        bucket = determine_bucket(file_path)
        logger.info("Retrieving audio file from MinIO", extra={"bucket": bucket, "file_path": file_path})

        response = self._client.get_object(bucket, file_path)
        try:
            yield from response.stream(amt=8192)
        finally:
            response.close()
            response.release_conn()
