from app.application.templates.registry import TemplateRegistry
from app.domain.models import AudioInput, ProcessingResult
from app.domain.ports import StructuringPort, TranscriptionPort


class ProcessAudioUseCase:
    def __init__(
        self,
        transcriber: TranscriptionPort,
        structurer: StructuringPort,
        templates: TemplateRegistry,
    ) -> None:
        self._transcriber = transcriber
        self._structurer = structurer
        self._templates = templates

    async def execute(self, audio: AudioInput, template_id: str) -> ProcessingResult:
        template = self._templates.get(template_id)
        transcript = await self._transcriber.transcribe(audio)
        document = await self._structurer.structure(transcript, template)
        return ProcessingResult(transcript=transcript, document=document)
