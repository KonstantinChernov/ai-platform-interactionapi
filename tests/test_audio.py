"""Tests for Audio download API endpoint."""

from collections.abc import AsyncGenerator
from unittest.mock import MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from minio import Minio
from minio.error import S3Error

from app.api.deps import get_minio_client
from app.main import app
from app.services.audio import (
    BUCKET_ASR_DATA,
    BUCKET_RECORDS_FREESWITCH,
    AudioFileNotFoundError,
    AudioFilePathValidationError,
    AudioService,
    determine_bucket,
    validate_file_path,
)

# ==================== Fixtures ====================


@pytest.fixture
def mock_minio_client() -> MagicMock:
    """Create a mock MinIO client."""
    return MagicMock(spec=Minio)


@pytest.fixture
async def test_client(mock_minio_client: MagicMock) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with mocked MinIO client."""

    def override_get_minio_client() -> Minio:
        return mock_minio_client

    app.dependency_overrides[get_minio_client] = override_get_minio_client
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# ==================== Unit Tests: validate_file_path ====================


class TestValidateFilePath:
    """Tests for file_path validation logic."""

    def test_valid_path(self) -> None:
        """Valid YYYY-MM-DD/UUID.wav path should pass."""
        validate_file_path("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

    def test_valid_path_uppercase_uuid(self) -> None:
        """Valid path with uppercase UUID hex chars should pass."""
        validate_file_path("2026-02-16/A23CC110-3C72-48BD-8A2B-B52DE37D3641.wav")

    def test_directory_traversal_rejected(self) -> None:
        """Path with .. should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="Directory traversal"):
            validate_file_path("../2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

    def test_directory_traversal_in_middle(self) -> None:
        """Path with .. in the middle should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="Directory traversal"):
            validate_file_path("2026-02-16/../etc/passwd")

    def test_invalid_format_no_slash(self) -> None:
        """Path without slash separator should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("invalid-format.wav")

    def test_invalid_format_bad_date(self) -> None:
        """Path with non-date prefix should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("not-a-date/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

    def test_invalid_format_bad_uuid(self) -> None:
        """Path with non-UUID filename should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("2026-02-16/not-a-uuid.wav")

    def test_invalid_format_wrong_extension(self) -> None:
        """Path with non-.wav extension should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.mp3")

    def test_invalid_format_extra_segments(self) -> None:
        """Path with extra segments should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("extra/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

    def test_empty_path(self) -> None:
        """Empty path should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("")

    def test_only_slashes(self) -> None:
        """Path with only slashes should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("///")

    def test_no_wav_extension(self) -> None:
        """Path without .wav extension should be rejected."""
        with pytest.raises(AudioFilePathValidationError, match="file_path must match format"):
            validate_file_path("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641")

    def test_etc_passwd_attempt(self) -> None:
        """Attempt to access /etc/passwd should be rejected."""
        with pytest.raises(AudioFilePathValidationError):
            validate_file_path("../etc/passwd")

    def test_null_bytes_rejected(self) -> None:
        """Path with null bytes should be rejected."""
        with pytest.raises(AudioFilePathValidationError):
            validate_file_path("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav\x00.txt")


# ==================== Unit Tests: determine_bucket ====================


class TestDetermineBucket:
    """Tests for bucket determination logic."""

    def test_regular_path_uses_freeswitch(self) -> None:
        """Regular path should use records-freeswitch bucket."""
        assert determine_bucket("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav") == BUCKET_RECORDS_FREESWITCH

    def test_pipelines_path_uses_asr_data(self) -> None:
        """Path containing 'pipelines' should use asr-data bucket."""
        assert determine_bucket("pipelines/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav") == BUCKET_ASR_DATA

    def test_pipelines_in_middle(self) -> None:
        """Path with 'pipelines' in the middle should use asr-data bucket."""
        assert determine_bucket("some/pipelines/path.wav") == BUCKET_ASR_DATA

    def test_no_pipelines_uses_freeswitch(self) -> None:
        """Path without 'pipelines' should use records-freeswitch."""
        assert determine_bucket("some/other/path.wav") == BUCKET_RECORDS_FREESWITCH


# ==================== Unit Tests: AudioService ====================


class TestAudioService:
    """Tests for AudioService."""

    def test_get_audio_stream_success(self, mock_minio_client: MagicMock) -> None:
        """Successful retrieval returns streamed chunks."""
        mock_response = MagicMock()
        mock_response.stream.return_value = iter([b"chunk1", b"chunk2"])
        mock_minio_client.get_object.return_value = mock_response

        service = AudioService(mock_minio_client)
        chunks = list(service.get_audio_stream("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav"))

        assert chunks == [b"chunk1", b"chunk2"]
        mock_minio_client.get_object.assert_called_once_with(
            BUCKET_RECORDS_FREESWITCH,
            "2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav",
        )
        mock_response.close.assert_called_once()
        mock_response.release_conn.assert_called_once()

    def test_check_audio_exists_not_found(self, mock_minio_client: MagicMock) -> None:
        """stat_object raising NoSuchKey should raise AudioFileNotFoundError."""
        error = S3Error(
            code="NoSuchKey",
            message="Object not found",
            resource="/test",
            request_id="req123",
            host_id="host123",
            response=MagicMock(),
        )
        mock_minio_client.stat_object.side_effect = error

        service = AudioService(mock_minio_client)
        with pytest.raises(AudioFileNotFoundError, match="Audio file not found"):
            service.check_audio_exists("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

    def test_check_audio_exists_other_s3_error(self, mock_minio_client: MagicMock) -> None:
        """stat_object raising non-NoSuchKey S3Error should re-raise."""
        error = S3Error(
            code="AccessDenied",
            message="Access denied",
            resource="/test",
            request_id="req123",
            host_id="host123",
            response=MagicMock(),
        )
        mock_minio_client.stat_object.side_effect = error

        service = AudioService(mock_minio_client)
        with pytest.raises(S3Error, match="Access denied"):
            service.check_audio_exists("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

    def test_check_audio_exists_success(self, mock_minio_client: MagicMock) -> None:
        """stat_object succeeding should not raise."""
        service = AudioService(mock_minio_client)
        service.check_audio_exists("2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        mock_minio_client.stat_object.assert_called_once_with(
            BUCKET_RECORDS_FREESWITCH,
            "2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav",
        )

    def test_get_audio_stream_correct_bucket_for_pipelines(self, mock_minio_client: MagicMock) -> None:
        """Path with 'pipelines' should query the asr-data bucket."""
        mock_response = MagicMock()
        mock_response.stream.return_value = iter([b"data"])
        mock_minio_client.get_object.return_value = mock_response

        service = AudioService(mock_minio_client)
        # Note: this path won't pass validation in production (format check),
        # but the service itself does not validate — that's the API layer's job.
        list(service.get_audio_stream("pipelines/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav"))

        mock_minio_client.get_object.assert_called_once_with(
            BUCKET_ASR_DATA,
            "pipelines/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav",
        )


# ==================== Integration Tests: GET /interaction_audio/{file_path} ====================


class TestDownloadAudioEndpoint:
    """Integration tests for the audio download endpoint."""

    @pytest.mark.asyncio
    async def test_download_audio_success(
        self,
        test_client: AsyncClient,
        mock_minio_client: MagicMock,
    ) -> None:
        """Successful download returns 200 with correct headers and streamed content."""
        mock_response = MagicMock()
        mock_response.stream.return_value = iter([b"audio-data-chunk"])
        mock_minio_client.get_object.return_value = mock_response

        resp = await test_client.get("/interaction_audio/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        assert resp.status_code == 200
        assert resp.headers["content-type"] == "audio/wav"
        assert 'filename="a23cc110-3c72-48bd-8a2b-b52de37d3641.wav"' in resp.headers["content-disposition"]
        assert resp.content == b"audio-data-chunk"

    @pytest.mark.asyncio
    async def test_download_audio_invalid_format_returns_400(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Invalid file_path format returns 400."""
        resp = await test_client.get("/interaction_audio/invalid-format.wav")

        assert resp.status_code == 400
        body = resp.json()
        assert body["detail"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_download_audio_directory_traversal_returns_400(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Directory traversal attempt returns 400.

        Note: HTTP clients normalize '../' in paths, so we use a path that
        reaches the handler but still contains '..' in the path parameter value.
        """
        resp = await test_client.get("/interaction_audio/2026-02-16/..%2F..%2Fetc%2Fpasswd")

        assert resp.status_code == 400
        body = resp.json()
        assert body["detail"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_download_audio_file_not_found_returns_404(
        self,
        test_client: AsyncClient,
        mock_minio_client: MagicMock,
    ) -> None:
        """File not found in MinIO returns 404."""
        error = S3Error(
            code="NoSuchKey",
            message="Object not found",
            resource="/test",
            request_id="req123",
            host_id="host123",
            response=MagicMock(),
        )
        mock_minio_client.stat_object.side_effect = error

        resp = await test_client.get("/interaction_audio/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        assert resp.status_code == 404
        body = resp.json()
        assert body["detail"]["code"] == "NOT_FOUND"

    @pytest.mark.asyncio
    async def test_download_audio_correct_bucket_freeswitch(
        self,
        test_client: AsyncClient,
        mock_minio_client: MagicMock,
    ) -> None:
        """Regular path should query records-freeswitch bucket."""
        mock_response = MagicMock()
        mock_response.stream.return_value = iter([b"data"])
        mock_minio_client.get_object.return_value = mock_response

        await test_client.get("/interaction_audio/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        mock_minio_client.get_object.assert_called_once_with(
            BUCKET_RECORDS_FREESWITCH,
            "2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav",
        )

    @pytest.mark.asyncio
    async def test_download_audio_bad_date_format_returns_400(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Path with wrong date format returns 400."""
        resp = await test_client.get("/interaction_audio/16-02-2026/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_download_audio_bad_uuid_returns_400(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Path with malformed UUID returns 400."""
        resp = await test_client.get("/interaction_audio/2026-02-16/not-a-valid-uuid.wav")

        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_download_audio_empty_path_returns_400_or_404(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Empty or nearly empty path returns 400."""
        resp = await test_client.get("/interaction_audio/")
        # FastAPI may return 404 for empty path segment or 400 from validation
        assert resp.status_code in (400, 404, 405)

    @pytest.mark.asyncio
    async def test_download_audio_content_disposition_filename(
        self,
        test_client: AsyncClient,
        mock_minio_client: MagicMock,
    ) -> None:
        """Content-Disposition header contains the correct filename."""
        mock_response = MagicMock()
        mock_response.stream.return_value = iter([b"data"])
        mock_minio_client.get_object.return_value = mock_response

        resp = await test_client.get("/interaction_audio/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        assert resp.status_code == 200
        assert resp.headers["content-disposition"] == (
            'attachment; filename="a23cc110-3c72-48bd-8a2b-b52de37d3641.wav"'
        )

    @pytest.mark.asyncio
    async def test_download_audio_content_type_is_wav(
        self,
        test_client: AsyncClient,
        mock_minio_client: MagicMock,
    ) -> None:
        """Content-Type must be audio/wav."""
        mock_response = MagicMock()
        mock_response.stream.return_value = iter([b"audio"])
        mock_minio_client.get_object.return_value = mock_response

        resp = await test_client.get("/interaction_audio/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        assert resp.headers["content-type"] == "audio/wav"

    @pytest.mark.asyncio
    async def test_download_audio_mp3_extension_returns_400(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Path with .mp3 extension returns 400."""
        resp = await test_client.get("/interaction_audio/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.mp3")

        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_download_audio_extra_path_segments_returns_400(
        self,
        test_client: AsyncClient,
    ) -> None:
        """Path with extra path segments returns 400."""
        resp = await test_client.get("/interaction_audio/extra/2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav")

        assert resp.status_code == 400
