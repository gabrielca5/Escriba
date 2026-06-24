import json
from unittest.mock import AsyncMock, MagicMock

from app.application.templates.social_record import SocialRecordTemplate
from app.domain.models import AudioInput, Transcript
from app.infrastructure.openai.structuring import OpenAIStructuringAdapter
from app.infrastructure.openai.transcription import OpenAITranscriptionAdapter


def make_audio() -> AudioInput:
    return AudioInput(
        content=b"fake audio", content_type="audio/mpeg", filename="test.mp3"
    )


# ── Transcription Adapter ──────────────────────────────────────────────────────

async def test_transcription_adapter_returns_transcript():
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(
        return_value=MagicMock(text="texto transcrito")
    )
    adapter = OpenAITranscriptionAdapter(mock_client, "gpt-4o-transcribe")
    result = await adapter.transcribe(make_audio())
    assert result.text == "texto transcrito"


async def test_transcription_adapter_passes_correct_model():
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(
        return_value=MagicMock(text="x")
    )
    adapter = OpenAITranscriptionAdapter(mock_client, "gpt-4o-transcribe")
    await adapter.transcribe(make_audio())
    call_kwargs = mock_client.audio.transcriptions.create.call_args.kwargs
    assert call_kwargs["model"] == "gpt-4o-transcribe"


# ── Structuring Adapter ────────────────────────────────────────────────────────

async def test_structuring_adapter_returns_structured_document():
    structured_data = {
        "resumo": "Atendimento realizado",
        "demandas_identificadas": ["benefício"],
        "encaminhamentos": [],
        "observacoes": None,
    }
    mock_message = MagicMock()
    mock_message.content = json.dumps(structured_data)
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    adapter = OpenAIStructuringAdapter(mock_client, "gpt-4o")
    template = SocialRecordTemplate()
    transcript = Transcript(text="cliente relatou dificuldade")
    result = await adapter.structure(transcript, template)

    assert result.data["resumo"] == "Atendimento realizado"
    assert result.data["demandas_identificadas"] == ["benefício"]


async def test_structuring_adapter_passes_correct_model():
    structured_data = {
        "resumo": "x",
        "demandas_identificadas": [],
        "encaminhamentos": [],
        "observacoes": None,
    }
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=MagicMock(
            choices=[
                MagicMock(message=MagicMock(content=json.dumps(structured_data)))
            ]
        )
    )
    adapter = OpenAIStructuringAdapter(mock_client, "gpt-4o")
    await adapter.structure(Transcript(text="fala"), SocialRecordTemplate())
    call_kwargs = mock_client.chat.completions.create.call_args.kwargs
    assert call_kwargs["model"] == "gpt-4o"
