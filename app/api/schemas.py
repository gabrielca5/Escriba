from pydantic import BaseModel


class TemplateInfo(BaseModel):
    id: str
    name: str
    description: str


class MetaInfo(BaseModel):
    model: str
    processing_ms: int
    audio_duration_seconds: float | None = None


class ProcessResponse(BaseModel):
    template_id: str
    transcript: str
    structured: dict
    meta: MetaInfo
