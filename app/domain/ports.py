from typing import Any, Protocol, runtime_checkable

from app.domain.models import AudioInput, StructuredDocument, Transcript


@runtime_checkable
class Template(Protocol):
    # isinstance() on a runtime_checkable Protocol only verifies method presence,
    # not data attribute presence (id, name, description). This is a known Python
    # limitation — rely on static type checking (mypy/pyright) for full enforcement.
    id: str
    name: str
    description: str

    def prompt(self, transcript_text: str) -> str: ...

    def json_schema(self) -> dict[str, Any]: ...


class TranscriptionPort(Protocol):
    async def transcribe(self, audio: AudioInput) -> Transcript: ...


class StructuringPort(Protocol):
    async def structure(
        self, transcript: Transcript, template: Template
    ) -> StructuredDocument: ...
