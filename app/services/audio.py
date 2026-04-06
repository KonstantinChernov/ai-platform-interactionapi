"""Audio file retrieval service for MinIO storage."""

import logging
from collections.abc import Iterator

from minio import Minio
from minio.error import S3Error

logger = logging.getLogger(__name__)

BUCKET_ASR_DATA = "asr-data"
BUCKET_RECORDS_FREESWITCH = "records-freeswitch"


class AudioFileNotFoundError(Exception):
    """Raised when the requested audio file is not found in MinIO."""


class AudioFilePathValidationError(Exception):
    """Raised when the file_path fails validation."""


def validate_file_path(file_path: str) -> None:
    """Validate file_path security constraints.

    Rejects empty paths, directory traversal, and null bytes.
    The actual object existence is verified by MinIO at a later stage.

    Raises:
        AudioFilePathValidationError: If validation fails.
    """
    if not file_path:
        raise AudioFilePathValidationError("file_path must not be empty")

    if ".." in file_path:
        raise AudioFilePathValidationError("Directory traversal is not allowed in file_path")

    if "\x00" in file_path:
        raise AudioFilePathValidationError("Null bytes are not allowed in file_path")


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
            file_path: Validated path to the audio object in MinIO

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
