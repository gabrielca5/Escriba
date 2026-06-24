import json

from openai import AsyncOpenAI

from app.domain.models import StructuredDocument, Transcript
from app.domain.ports import Template


class OpenAIStructuringAdapter:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def structure(
        self, transcript: Transcript, template: Template
    ) -> StructuredDocument:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": template.prompt(transcript.text)}],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": template.id,
                    "schema": template.json_schema(),
                },
            },
        )
        data = json.loads(response.choices[0].message.content)
        return StructuredDocument(data=data)
