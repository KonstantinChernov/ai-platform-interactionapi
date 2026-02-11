"""Interaction service layer for business logic."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.enums import CrmType, DialogType, SourceType
from app.infra.db.repositories.interaction import InteractionRepository
from app.schemas.interaction import (
    ChannelShortResponse,
    DeltamMetaResponse,
    GenesysMetaResponse,
    InteractionListResponse,
    InteractionShortResponse,
    LlmInteractionDetailResponse,
    LlmMetaResponse,
    MessageResponse,
    ProjectShortResponse,
    QualityControlResponse,
    RasaInteractionDetailResponse,
    RasaMetaResponse,
)


class InteractionNotFoundError(Exception):
    """Raised when interaction is not found."""

    def __init__(self, interaction_id: UUID, dialog_type: DialogType) -> None:
        self.interaction_id = interaction_id
        self.dialog_type = dialog_type
        super().__init__(f"{dialog_type.value} interaction with id {interaction_id} not found")


class InteractionService:
    """Service layer for interaction operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = InteractionRepository(session)

    async def get_rasa_interaction(self, interaction_id: UUID) -> RasaInteractionDetailResponse:
        """Get a RASA interaction by ID with full details."""
        interaction = await self._repo.get_by_id_with_details(interaction_id, DialogType.RASA)
        if interaction is None:
            raise InteractionNotFoundError(interaction_id, DialogType.RASA)
        return self._to_rasa_detail_response(interaction)

    async def get_llm_interaction(self, interaction_id: UUID) -> LlmInteractionDetailResponse:
        """Get an LLM interaction by ID with full details."""
        interaction = await self._repo.get_by_id_with_details(interaction_id, DialogType.LLM)
        if interaction is None:
            raise InteractionNotFoundError(interaction_id, DialogType.LLM)
        return self._to_llm_detail_response(interaction)

    async def list_rasa_interactions(
        self,
        offset: int = 0,
        limit: int = 20,
        project_id: UUID | None = None,
        channel_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        phone_number: str | None = None,
        status: str | None = None,
        source: SourceType | None = None,
        result_call: str | None = None,
    ) -> InteractionListResponse:
        """Get paginated list of RASA interactions."""
        interactions = await self._repo.get_list(
            dialog_type=DialogType.RASA,
            offset=offset,
            limit=limit,
            project_id=project_id,
            channel_id=channel_id,
            start_date=start_date,
            end_date=end_date,
            phone_number=phone_number,
            status=status,
            source=source,
            result_call=result_call,
        )
        total = await self._repo.get_total_count(
            dialog_type=DialogType.RASA,
            project_id=project_id,
            channel_id=channel_id,
            start_date=start_date,
            end_date=end_date,
            phone_number=phone_number,
            status=status,
            source=source,
            result_call=result_call,
        )
        return InteractionListResponse(
            items=[InteractionShortResponse.model_validate(i) for i in interactions],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def list_llm_interactions(
        self,
        offset: int = 0,
        limit: int = 20,
        project_id: UUID | None = None,
        channel_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        phone_number: str | None = None,
        status: str | None = None,
        source: SourceType | None = None,
        result_call: str | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
    ) -> InteractionListResponse:
        """Get paginated list of LLM interactions."""
        interactions = await self._repo.get_list(
            dialog_type=DialogType.LLM,
            offset=offset,
            limit=limit,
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
        )
        total = await self._repo.get_total_count(
            dialog_type=DialogType.LLM,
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
        )
        return InteractionListResponse(
            items=[InteractionShortResponse.model_validate(i) for i in interactions],
            total=total,
            offset=offset,
            limit=limit,
        )

    def _to_rasa_detail_response(self, interaction: "object") -> RasaInteractionDetailResponse:
        """Convert Interaction model to RasaInteractionDetailResponse."""
        from app.infra.db.models.interaction import Interaction

        i = interaction
        if not isinstance(i, Interaction):
            raise TypeError("Expected Interaction model")

        # Determine CRM meta based on project.crm value
        deltam_meta = None
        genesys_meta = None
        if i.project.crm == CrmType.DELTAM and i.deltam_meta:
            deltam_meta = DeltamMetaResponse.model_validate(i.deltam_meta)
        elif i.project.crm == CrmType.GENESYS and i.genesys_meta:
            genesys_meta = GenesysMetaResponse.model_validate(i.genesys_meta)

        return RasaInteractionDetailResponse(
            id=i.id,
            type=i.type,
            source=i.source,
            dialog_type=i.project.dialog_type.value if i.project.dialog_type else None,
            crm_type=i.crm_type.value if i.crm_type else None,
            project_id=i.project_id,
            channel_id=i.channel_id,
            aiph_call_id=i.aiph_call_id,
            aiph_rps_id=i.aiph_rps_id,
            aiph_rasa_id=i.aiph_rasa_id,
            aiph_scenario_path=i.aiph_scenario_path,
            aiph_channel=i.aiph_channel,
            status=i.status,
            meta_data=i.meta_data,
            metric_steps=i.metric_steps,
            events=i.events,
            start_time=i.start_time,
            end_time=i.end_time,
            audio_url=i.audio_url,
            hangup_reason=i.hangup_reason,
            result_call=i.result_call,
            duration=i.duration,
            phone_number=i.phone_number,
            payload_name=i.payload_name,
            is_interrupted=i.is_interrupted,
            is_fallback=i.is_fallback,
            is_empty=i.is_empty,
            is_problem=i.is_problem,
            is_error=i.is_error,
            error_type=i.error_type,
            error_message=i.error_message,
            created_at=i.created_at,
            updated_at=i.updated_at,
            rating=i.rating,
            feedback=i.feedback,
            feedback_created_at=i.feedback_created_at,
            feedback_updated_at=i.feedback_updated_at,
            messages=[MessageResponse.model_validate(m) for m in i.messages],
            quality_control=QualityControlResponse.model_validate(i.quality_control) if i.quality_control else None,
            project=ProjectShortResponse.model_validate(i.project),
            channel=ChannelShortResponse.model_validate(i.channel) if i.channel else None,
            deltam_meta=deltam_meta,
            genesys_meta=genesys_meta,
            rasa_meta=RasaMetaResponse.model_validate(i.rasa_meta) if i.rasa_meta else None,
        )

    def _to_llm_detail_response(self, interaction: "object") -> LlmInteractionDetailResponse:
        """Convert Interaction model to LlmInteractionDetailResponse."""
        from app.infra.db.models.interaction import Interaction

        i = interaction
        if not isinstance(i, Interaction):
            raise TypeError("Expected Interaction model")

        # Determine CRM meta based on project.crm value
        deltam_meta = None
        genesys_meta = None
        if i.project.crm == CrmType.DELTAM and i.deltam_meta:
            deltam_meta = DeltamMetaResponse.model_validate(i.deltam_meta)
        elif i.project.crm == CrmType.GENESYS and i.genesys_meta:
            genesys_meta = GenesysMetaResponse.model_validate(i.genesys_meta)

        return LlmInteractionDetailResponse(
            id=i.id,
            type=i.type,
            source=i.source,
            dialog_type=i.project.dialog_type.value if i.project.dialog_type else None,
            crm_type=i.crm_type.value if i.crm_type else None,
            project_id=i.project_id,
            channel_id=i.channel_id,
            aiph_call_id=i.aiph_call_id,
            aiph_rps_id=i.aiph_rps_id,
            aiph_rasa_id=i.aiph_rasa_id,
            aiph_scenario_path=i.aiph_scenario_path,
            aiph_channel=i.aiph_channel,
            status=i.status,
            meta_data=i.meta_data,
            metric_steps=i.metric_steps,
            events=i.events,
            start_time=i.start_time,
            end_time=i.end_time,
            audio_url=i.audio_url,
            hangup_reason=i.hangup_reason,
            result_call=i.result_call,
            duration=i.duration,
            phone_number=i.phone_number,
            payload_name=i.payload_name,
            is_interrupted=i.is_interrupted,
            is_fallback=i.is_fallback,
            is_empty=i.is_empty,
            is_problem=i.is_problem,
            is_error=i.is_error,
            error_type=i.error_type,
            error_message=i.error_message,
            created_at=i.created_at,
            updated_at=i.updated_at,
            rating=i.rating,
            feedback=i.feedback,
            feedback_created_at=i.feedback_created_at,
            feedback_updated_at=i.feedback_updated_at,
            messages=[MessageResponse.model_validate(m) for m in i.messages],
            quality_control=QualityControlResponse.model_validate(i.quality_control) if i.quality_control else None,
            project=ProjectShortResponse.model_validate(i.project),
            channel=ChannelShortResponse.model_validate(i.channel) if i.channel else None,
            deltam_meta=deltam_meta,
            genesys_meta=genesys_meta,
            llm_meta=LlmMetaResponse.model_validate(i.llm_meta) if i.llm_meta else None,
        )
