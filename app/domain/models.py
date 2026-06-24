from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AudioInput:
    content: bytes
    content_type: str
    filename: str


@dataclass(frozen=True)
class Transcript:
    text: str


@dataclass(frozen=True)
class StructuredDocument:
    data: dict[str, Any]


@dataclass(frozen=True)
class ProcessingResult:
    transcript: Transcript
    document: StructuredDocument
