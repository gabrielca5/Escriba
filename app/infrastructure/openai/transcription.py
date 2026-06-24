import io

from openai import AsyncOpenAI

from app.domain.models import AudioInput, Transcript


class OpenAITranscriptionAdapter:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def transcribe(self, audio: AudioInput) -> Transcript:
        buf = io.BytesIO(audio.content)
        buf.name = audio.filename
        response = await self._client.audio.transcriptions.create(
            model=self._model,
            file=buf,
        )
        return Transcript(text=response.text)
