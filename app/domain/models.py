from dataclasses import dataclass


@dataclass
class AudioInput:
    content: bytes
    content_type: str
    filename: str


@dataclass
class Transcript:
    text: str


@dataclass
class StructuredDocument:
    data: dict


@dataclass
class ProcessingResult:
    transcript: Transcript
    document: StructuredDocument
