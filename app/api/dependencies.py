from functools import lru_cache

from openai import AsyncOpenAI

from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.infrastructure.config import Settings
from app.infrastructure.openai.structuring import OpenAIStructuringAdapter
from app.infrastructure.openai.transcription import OpenAITranscriptionAdapter


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_template_registry() -> TemplateRegistry:
    registry = TemplateRegistry()
    registry.register(SocialRecordTemplate())
    return registry


@lru_cache
def get_use_case() -> ProcessAudioUseCase:
    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    transcriber = OpenAITranscriptionAdapter(client, settings.stt_model)
    structurer = OpenAIStructuringAdapter(client, settings.structuring_model)
    return ProcessAudioUseCase(transcriber, structurer, get_template_registry())
