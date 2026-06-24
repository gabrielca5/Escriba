from app.domain.models import (
    AudioInput,
    ProcessingResult,
    StructuredDocument,
    Transcript,
)
from app.domain.ports import StructuringPort, Template, TranscriptionPort


def test_audio_input_holds_bytes():
    audio = AudioInput(
        content=b"abc", content_type="audio/mpeg", filename="test.mp3"
    )
    assert audio.content == b"abc"
    assert audio.content_type == "audio/mpeg"
    assert audio.filename == "test.mp3"


def test_transcript_holds_text():
    t = Transcript(text="olá mundo")
    assert t.text == "olá mundo"


def test_structured_document_holds_data():
    doc = StructuredDocument(data={"resumo": "x"})
    assert doc.data["resumo"] == "x"


def test_processing_result_groups_transcript_and_document():
    result = ProcessingResult(
        transcript=Transcript(text="fala"),
        document=StructuredDocument(data={"resumo": "fala"}),
    )
    assert result.transcript.text == "fala"
    assert result.document.data["resumo"] == "fala"


def test_ports_define_expected_protocol_attributes():
    assert "transcribe" in TranscriptionPort.__protocol_attrs__
    assert "structure" in StructuringPort.__protocol_attrs__
    assert "prompt" in Template.__protocol_attrs__
    assert "json_schema" in Template.__protocol_attrs__
