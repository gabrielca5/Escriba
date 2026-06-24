import pytest

from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.domain.models import (
    AudioInput,
    ProcessingResult,
    StructuredDocument,
    Transcript,
)


class FakeTranscriber:
    async def transcribe(self, audio: AudioInput) -> Transcript:
        return Transcript(text="cliente relatou dificuldade de acesso a benefício")


class FakeStructurer:
    async def structure(self, transcript: Transcript, template) -> StructuredDocument:
        return StructuredDocument(
            data={
                "resumo": "Dificuldade de acesso",
                "demandas_identificadas": ["acesso a benefício"],
                "encaminhamentos": [],
                "observacoes": None,
            }
        )


def make_registry() -> TemplateRegistry:
    registry = TemplateRegistry()
    registry.register(SocialRecordTemplate())
    return registry


def make_audio() -> AudioInput:
    return AudioInput(content=b"fake", content_type="audio/mpeg", filename="test.mp3")


async def test_execute_returns_processing_result():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    result = await use_case.execute(make_audio(), "social_record")
    assert isinstance(result, ProcessingResult)


async def test_execute_transcript_is_preserved():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    result = await use_case.execute(make_audio(), "social_record")
    assert result.transcript.text == "cliente relatou dificuldade de acesso a benefício"


async def test_execute_structured_document_has_resumo():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    result = await use_case.execute(make_audio(), "social_record")
    assert "resumo" in result.document.data


async def test_execute_raises_for_unknown_template():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    with pytest.raises(KeyError):
        await use_case.execute(make_audio(), "nao_existe")
