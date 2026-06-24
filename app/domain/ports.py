from typing import Protocol

from app.domain.models import AudioInput, StructuredDocument, Transcript


class Template(Protocol):
    id: str
    name: str
    description: str

    def prompt(self, transcript_text: str) -> str: ...

    def json_schema(self) -> dict: ...


class TranscriptionPort(Protocol):
    async def transcribe(self, audio: AudioInput) -> Transcript: ...


class StructuringPort(Protocol):
    async def structure(
        self, transcript: Transcript, template: Template
    ) -> StructuredDocument: ...
