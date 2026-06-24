import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.dependencies import get_settings, get_template_registry, get_use_case
from app.api.schemas import MetaInfo, ProcessResponse, TemplateInfo
from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.domain.models import AudioInput
from app.infrastructure.config import Settings

router = APIRouter()


@router.post("/v1/process", response_model=ProcessResponse)
async def process_audio(
    audio: UploadFile = File(...),
    template_id: str = Form(...),
    use_case: ProcessAudioUseCase = Depends(get_use_case),
    settings: Settings = Depends(get_settings),
) -> ProcessResponse:
    content = await audio.read()
    max_bytes = settings.max_audio_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Áudio excede o limite de {settings.max_audio_mb} MB.",
        )

    audio_input = AudioInput(
        content=content,
        content_type=audio.content_type or "application/octet-stream",
        filename=audio.filename or "audio",
    )

    start = time.monotonic()
    try:
        result = await use_case.execute(audio_input, template_id)
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"template_id desconhecido: {template_id}",
        )
    processing_ms = int((time.monotonic() - start) * 1000)

    return ProcessResponse(
        template_id=template_id,
        transcript=result.transcript.text,
        structured=result.document.data,
        meta=MetaInfo(
            model=settings.structuring_model,
            processing_ms=processing_ms,
        ),
    )


@router.get("/v1/templates", response_model=list[TemplateInfo])
async def list_templates(
    registry: TemplateRegistry = Depends(get_template_registry),
) -> list[TemplateInfo]:
    return [
        TemplateInfo(id=t.id, name=t.name, description=t.description)
        for t in registry.list_all()
    ]
