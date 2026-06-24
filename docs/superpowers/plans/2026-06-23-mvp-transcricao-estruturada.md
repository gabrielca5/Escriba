# Escriba MVP — Transcrição com Saída Estruturada — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir uma API FastAPI stateless que recebe áudio, transcreve via OpenAI e devolve um documento estruturado conforme um `Template` selecionável.

**Architecture:** Hexagonal (Ports & Adapters). `domain/` e `application/` são puros (sem imports de FastAPI ou OpenAI). Adapters concretos vivem em `infrastructure/` e são injetados via `api/dependencies.py`. Novo tipo de documento = novo `Template` — o `ProcessAudioUseCase` nunca muda.

**Tech Stack:** Python 3.12 · FastAPI · OpenAI SDK (AsyncOpenAI) · Pydantic v2 · pydantic-settings · pytest + pytest-asyncio · httpx · ruff · Docker · GitHub Actions

---

## Mapa de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `pyproject.toml` | Build, dependências, config do ruff e pytest |
| `app/domain/models.py` | Value objects: `AudioInput`, `Transcript`, `StructuredDocument`, `ProcessingResult` |
| `app/domain/ports.py` | Protocols: `TranscriptionPort`, `StructuringPort`, `Template` |
| `app/application/process_audio.py` | `ProcessAudioUseCase` — orquestra transcrição → estruturação |
| `app/application/templates/registry.py` | `TemplateRegistry` — registra e busca templates por ID |
| `app/application/templates/social_record.py` | `SocialRecordTemplate` — template-semente |
| `app/infrastructure/config.py` | `Settings` via pydantic-settings (lê .env) |
| `app/infrastructure/openai/transcription.py` | `OpenAITranscriptionAdapter` — chama Whisper/gpt-4o-transcribe |
| `app/infrastructure/openai/structuring.py` | `OpenAIStructuringAdapter` — chama GPT-4o com structured outputs |
| `app/api/schemas.py` | DTOs Pydantic: `ProcessResponse`, `TemplateInfo`, `MetaInfo` |
| `app/api/dependencies.py` | Wiring: cria e injeta adapters no use case via Depends |
| `app/api/routes.py` | Endpoints FastAPI: POST /v1/process, GET /v1/templates |
| `app/main.py` | Cria app FastAPI, registra router, GET /health |
| `tests/unit/test_templates.py` | Testa SocialRecordTemplate e TemplateRegistry (sem rede) |
| `tests/unit/test_process_audio.py` | Testa ProcessAudioUseCase com fakes (sem rede) |
| `tests/unit/test_adapters.py` | Testa adapters OpenAI com mocks (sem rede) |
| `tests/integration/test_api.py` | Testa endpoints via httpx + adapters fake injetados |
| `.env.example` | Variáveis de ambiente documentadas |
| `Dockerfile` | Build multi-stage enxuto |
| `docker-compose.yml` | Sobe a API com env_file |
| `.github/workflows/ci.yml` | CI: lint + testes + build da imagem |

---

## Task 1: Project scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `app/__init__.py` (e todos os `__init__.py` das subpastas)

- [ ] **Step 1: Criar pyproject.toml**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "escriba"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.111.0",
    "uvicorn[standard]>=0.29.0",
    "openai>=1.30.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.3.0",
    "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2.0",
    "pytest-asyncio>=0.23.0",
    "httpx>=0.27.0",
    "ruff>=0.4.0",
]

[tool.hatch.build.targets.wheel]
packages = ["app"]

[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: Criar .env.example**

```bash
OPENAI_API_KEY=sk-...
STT_MODEL=gpt-4o-transcribe
STRUCTURING_MODEL=gpt-4o
MAX_AUDIO_MB=25
LOG_LEVEL=INFO
```

- [ ] **Step 3: Criar estrutura de pastas e arquivos `__init__.py` vazios**

```
app/__init__.py
app/domain/__init__.py
app/application/__init__.py
app/application/templates/__init__.py
app/infrastructure/__init__.py
app/infrastructure/openai/__init__.py
app/api/__init__.py
tests/__init__.py
tests/unit/__init__.py
tests/integration/__init__.py
```

Todos os arquivos são vazios (só precisam existir para o Python tratar como pacote).

- [ ] **Step 4: Instalar dependências de dev**

```bash
pip install -e ".[dev]"
```

Expected: instalação sem erros.

- [ ] **Step 5: Verificar que ruff e pytest funcionam**

```bash
ruff check .
pytest --collect-only
```

Expected: `ruff` sem erros, `pytest` coleta 0 testes (ainda não há nenhum).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .env.example app/ tests/
git commit -m "chore: scaffold project structure and dependencies"
```

---

## Task 2: Domain layer — models e ports

**Files:**
- Create: `app/domain/models.py`
- Create: `app/domain/ports.py`

- [ ] **Step 1: Escrever o teste de importação e instanciação dos modelos**

`tests/unit/test_domain.py`:
```python
from app.domain.models import AudioInput, ProcessingResult, StructuredDocument, Transcript
from app.domain.ports import StructuringPort, Template, TranscriptionPort


def test_audio_input_holds_bytes():
    audio = AudioInput(content=b"abc", content_type="audio/mpeg", filename="test.mp3")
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


def test_ports_are_protocols():
    # garante que os tipos existem e podem ser importados como Protocol
    assert TranscriptionPort is not None
    assert StructuringPort is not None
    assert Template is not None
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_domain.py -v
```

Expected: `ImportError` — módulos ainda não existem.

- [ ] **Step 3: Implementar `app/domain/models.py`**

```python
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
```

- [ ] **Step 4: Implementar `app/domain/ports.py`**

```python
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
```

- [ ] **Step 5: Rodar testes**

```bash
pytest tests/unit/test_domain.py -v
```

Expected: todos PASS.

- [ ] **Step 6: Commit**

```bash
git add app/domain/ tests/unit/test_domain.py
git commit -m "feat: add domain models and port protocols"
```

---

## Task 3: SocialRecordTemplate

**Files:**
- Create: `app/application/templates/social_record.py`
- Create: `tests/unit/test_templates.py`

- [ ] **Step 1: Escrever o teste**

`tests/unit/test_templates.py`:
```python
from app.application.templates.social_record import SocialRecordTemplate


def test_template_has_required_attributes():
    t = SocialRecordTemplate()
    assert t.id == "social_record"
    assert isinstance(t.name, str) and t.name
    assert isinstance(t.description, str) and t.description


def test_prompt_includes_transcript_text():
    t = SocialRecordTemplate()
    transcript = "cliente relatou dificuldade de acesso"
    result = t.prompt(transcript)
    assert transcript in result


def test_json_schema_has_required_fields():
    t = SocialRecordTemplate()
    schema = t.json_schema()
    assert schema["type"] == "object"
    props = schema["properties"]
    assert "resumo" in props
    assert "demandas_identificadas" in props
    assert "encaminhamentos" in props
    assert "observacoes" in props


def test_json_schema_required_fields():
    t = SocialRecordTemplate()
    schema = t.json_schema()
    required = schema["required"]
    assert "resumo" in required
    assert "demandas_identificadas" in required
    assert "encaminhamentos" in required
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_templates.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implementar `app/application/templates/social_record.py`**

```python
class SocialRecordTemplate:
    id = "social_record"
    name = "Registro de atendimento (assistência social)"
    description = "Estrutura a fala do atendimento em um registro com campos padronizados."

    def prompt(self, transcript_text: str) -> str:
        return (
            "Você é um assistente que transforma a fala de um atendimento em um "
            "registro estruturado. A partir da transcrição abaixo, extraia os campos "
            "do schema. Não invente dados; se algo não foi dito, deixe null.\n\n"
            f"Transcrição:\n{transcript_text}"
        )

    def json_schema(self) -> dict:
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "resumo": {"type": "string"},
                "demandas_identificadas": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "encaminhamentos": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "observacoes": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            },
            "required": [
                "resumo",
                "demandas_identificadas",
                "encaminhamentos",
                "observacoes",
            ],
        }
```

- [ ] **Step 4: Rodar testes**

```bash
pytest tests/unit/test_templates.py -v
```

Expected: todos PASS.

- [ ] **Step 5: Commit**

```bash
git add app/application/templates/social_record.py tests/unit/test_templates.py
git commit -m "feat: add SocialRecordTemplate with prompt and json schema"
```

---

## Task 4: TemplateRegistry

**Files:**
- Create: `app/application/templates/registry.py`
- Modify: `tests/unit/test_templates.py` (adicionar testes da registry)

- [ ] **Step 1: Adicionar testes da registry em `tests/unit/test_templates.py`**

Adicione ao final do arquivo:
```python
import pytest

from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate


def test_registry_returns_registered_template():
    registry = TemplateRegistry()
    t = SocialRecordTemplate()
    registry.register(t)
    assert registry.get("social_record") is t


def test_registry_raises_for_unknown_template():
    registry = TemplateRegistry()
    with pytest.raises(KeyError, match="unknown"):
        registry.get("unknown")


def test_registry_list_all_returns_all_templates():
    registry = TemplateRegistry()
    t = SocialRecordTemplate()
    registry.register(t)
    all_templates = registry.list_all()
    assert len(all_templates) == 1
    assert all_templates[0] is t


def test_registry_empty_list_all():
    registry = TemplateRegistry()
    assert registry.list_all() == []
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_templates.py -v -k "registry"
```

Expected: `ImportError`.

- [ ] **Step 3: Implementar `app/application/templates/registry.py`**

```python
from app.domain.ports import Template


class TemplateRegistry:
    def __init__(self) -> None:
        self._templates: dict[str, Template] = {}

    def register(self, template: Template) -> None:
        self._templates[template.id] = template

    def get(self, template_id: str) -> Template:
        if template_id not in self._templates:
            raise KeyError(f"Template '{template_id}' not found")
        return self._templates[template_id]

    def list_all(self) -> list[Template]:
        return list(self._templates.values())
```

- [ ] **Step 4: Rodar testes**

```bash
pytest tests/unit/test_templates.py -v
```

Expected: todos PASS.

- [ ] **Step 5: Commit**

```bash
git add app/application/templates/registry.py tests/unit/test_templates.py
git commit -m "feat: add TemplateRegistry with register/get/list"
```

---

## Task 5: ProcessAudioUseCase

**Files:**
- Create: `app/application/process_audio.py`
- Create: `tests/unit/test_process_audio.py`

- [ ] **Step 1: Escrever os testes com fakes**

`tests/unit/test_process_audio.py`:
```python
import pytest

from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.domain.models import AudioInput, ProcessingResult, StructuredDocument, Transcript


class FakeTranscriber:
    async def transcribe(self, audio: AudioInput) -> Transcript:
        return Transcript(text="cliente relatou dificuldade de acesso a benefício")


class FakeStructurer:
    async def structure(self, transcript: Transcript, template) -> StructuredDocument:
        return StructuredDocument(
            data={
                "resumo": "Dificuldade de acesso",
                "demandas_identificadas": ["acesso a benefício"],
                "encaminhamentos": [],
                "observacoes": None,
            }
        )


def make_registry() -> TemplateRegistry:
    registry = TemplateRegistry()
    registry.register(SocialRecordTemplate())
    return registry


def make_audio() -> AudioInput:
    return AudioInput(content=b"fake", content_type="audio/mpeg", filename="test.mp3")


async def test_execute_returns_processing_result():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    result = await use_case.execute(make_audio(), "social_record")
    assert isinstance(result, ProcessingResult)


async def test_execute_transcript_is_preserved():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    result = await use_case.execute(make_audio(), "social_record")
    assert result.transcript.text == "cliente relatou dificuldade de acesso a benefício"


async def test_execute_structured_document_has_resumo():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    result = await use_case.execute(make_audio(), "social_record")
    assert "resumo" in result.document.data


async def test_execute_raises_for_unknown_template():
    use_case = ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), make_registry())
    with pytest.raises(KeyError):
        await use_case.execute(make_audio(), "nao_existe")
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_process_audio.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implementar `app/application/process_audio.py`**

```python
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
```

- [ ] **Step 4: Rodar testes**

```bash
pytest tests/unit/test_process_audio.py -v
```

Expected: todos PASS.

- [ ] **Step 5: Rodar todos os testes até agora**

```bash
pytest -v
```

Expected: todos PASS, nenhuma falha.

- [ ] **Step 6: Commit**

```bash
git add app/application/process_audio.py tests/unit/test_process_audio.py
git commit -m "feat: add ProcessAudioUseCase orchestrating transcription and structuring"
```

---

## Task 6: Infrastructure Settings

**Files:**
- Create: `app/infrastructure/config.py`
- Create: `tests/unit/test_config.py`

- [ ] **Step 1: Escrever o teste**

`tests/unit/test_config.py`:
```python
import os

import pytest

from app.infrastructure.config import Settings


def test_settings_load_from_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    settings = Settings()
    assert settings.openai_api_key == "sk-test-123"


def test_settings_default_stt_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = Settings()
    assert settings.stt_model == "gpt-4o-transcribe"


def test_settings_default_structuring_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = Settings()
    assert settings.structuring_model == "gpt-4o"


def test_settings_default_max_audio_mb(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    settings = Settings()
    assert settings.max_audio_mb == 25


def test_settings_raises_without_api_key():
    with pytest.raises(Exception):
        Settings(_env_file=None)
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_config.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implementar `app/infrastructure/config.py`**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str
    stt_model: str = "gpt-4o-transcribe"
    structuring_model: str = "gpt-4o"
    max_audio_mb: int = 25
    log_level: str = "INFO"
```

- [ ] **Step 4: Rodar testes**

```bash
pytest tests/unit/test_config.py -v
```

Expected: todos PASS.

- [ ] **Step 5: Commit**

```bash
git add app/infrastructure/config.py tests/unit/test_config.py
git commit -m "feat: add Settings via pydantic-settings"
```

---

## Task 7: OpenAI Adapters

**Files:**
- Create: `app/infrastructure/openai/transcription.py`
- Create: `app/infrastructure/openai/structuring.py`
- Create: `tests/unit/test_adapters.py`

- [ ] **Step 1: Escrever os testes com mocks**

`tests/unit/test_adapters.py`:
```python
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.templates.social_record import SocialRecordTemplate
from app.domain.models import AudioInput, Transcript
from app.infrastructure.openai.structuring import OpenAIStructuringAdapter
from app.infrastructure.openai.transcription import OpenAITranscriptionAdapter


def make_audio() -> AudioInput:
    return AudioInput(content=b"fake audio", content_type="audio/mpeg", filename="test.mp3")


# ── Transcription Adapter ──────────────────────────────────────────────────────

async def test_transcription_adapter_returns_transcript():
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(
        return_value=MagicMock(text="texto transcrito")
    )
    adapter = OpenAITranscriptionAdapter(mock_client, "gpt-4o-transcribe")
    result = await adapter.transcribe(make_audio())
    assert result.text == "texto transcrito"


async def test_transcription_adapter_passes_correct_model():
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create = AsyncMock(
        return_value=MagicMock(text="x")
    )
    adapter = OpenAITranscriptionAdapter(mock_client, "gpt-4o-transcribe")
    await adapter.transcribe(make_audio())
    call_kwargs = mock_client.audio.transcriptions.create.call_args.kwargs
    assert call_kwargs["model"] == "gpt-4o-transcribe"


# ── Structuring Adapter ────────────────────────────────────────────────────────

async def test_structuring_adapter_returns_structured_document():
    structured_data = {
        "resumo": "Atendimento realizado",
        "demandas_identificadas": ["benefício"],
        "encaminhamentos": [],
        "observacoes": None,
    }
    mock_message = MagicMock()
    mock_message.content = json.dumps(structured_data)
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    adapter = OpenAIStructuringAdapter(mock_client, "gpt-4o")
    template = SocialRecordTemplate()
    transcript = Transcript(text="cliente relatou dificuldade")
    result = await adapter.structure(transcript, template)

    assert result.data["resumo"] == "Atendimento realizado"
    assert result.data["demandas_identificadas"] == ["benefício"]


async def test_structuring_adapter_passes_correct_model():
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=MagicMock(
            choices=[MagicMock(message=MagicMock(content=json.dumps({"resumo": "x", "demandas_identificadas": [], "encaminhamentos": [], "observacoes": None})))]
        )
    )
    adapter = OpenAIStructuringAdapter(mock_client, "gpt-4o")
    await adapter.structure(Transcript(text="fala"), SocialRecordTemplate())
    call_kwargs = mock_client.chat.completions.create.call_args.kwargs
    assert call_kwargs["model"] == "gpt-4o"
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_adapters.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implementar `app/infrastructure/openai/transcription.py`**

```python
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
```

- [ ] **Step 4: Implementar `app/infrastructure/openai/structuring.py`**

```python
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
```

- [ ] **Step 5: Rodar testes**

```bash
pytest tests/unit/test_adapters.py -v
```

Expected: todos PASS.

- [ ] **Step 6: Rodar todos os testes**

```bash
pytest -v
```

Expected: todos PASS.

- [ ] **Step 7: Commit**

```bash
git add app/infrastructure/openai/ tests/unit/test_adapters.py
git commit -m "feat: add OpenAI transcription and structuring adapters"
```

---

## Task 8: API schemas

**Files:**
- Create: `app/api/schemas.py`
- Create: `tests/unit/test_schemas.py`

- [ ] **Step 1: Escrever o teste**

`tests/unit/test_schemas.py`:
```python
from app.api.schemas import MetaInfo, ProcessResponse, TemplateInfo


def test_template_info_schema():
    t = TemplateInfo(id="x", name="X", description="desc")
    assert t.id == "x"


def test_meta_info_without_duration():
    m = MetaInfo(model="gpt-4o", processing_ms=1200)
    assert m.audio_duration_seconds is None


def test_process_response_serializes_to_dict():
    resp = ProcessResponse(
        template_id="social_record",
        transcript="fala",
        structured={"resumo": "x"},
        meta=MetaInfo(model="gpt-4o", processing_ms=500),
    )
    data = resp.model_dump()
    assert data["template_id"] == "social_record"
    assert data["structured"]["resumo"] == "x"
    assert data["meta"]["model"] == "gpt-4o"
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
pytest tests/unit/test_schemas.py -v
```

Expected: `ImportError`.

- [ ] **Step 3: Implementar `app/api/schemas.py`**

```python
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
```

- [ ] **Step 4: Rodar testes**

```bash
pytest tests/unit/test_schemas.py -v
```

Expected: todos PASS.

- [ ] **Step 5: Commit**

```bash
git add app/api/schemas.py tests/unit/test_schemas.py
git commit -m "feat: add API response schemas"
```

---

## Task 9: App FastAPI + endpoints + DI

**Files:**
- Create: `app/api/dependencies.py`
- Create: `app/api/routes.py`
- Create: `app/main.py`

> Não há teste unitário para o wiring — isso será coberto pelos testes de integração da Task 10.

- [ ] **Step 1: Implementar `app/api/dependencies.py`**

```python
from functools import lru_cache

from openai import AsyncOpenAI

from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.infrastructure.config import Settings
from app.infrastructure.openai.structuring import OpenAIStructuringAdapter
from app.infrastructure.openai.transcription import OpenAITranscriptionAdapter


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_template_registry() -> TemplateRegistry:
    registry = TemplateRegistry()
    registry.register(SocialRecordTemplate())
    return registry


@lru_cache
def get_use_case() -> ProcessAudioUseCase:
    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    transcriber = OpenAITranscriptionAdapter(client, settings.stt_model)
    structurer = OpenAIStructuringAdapter(client, settings.structuring_model)
    return ProcessAudioUseCase(transcriber, structurer, get_template_registry())
```

- [ ] **Step 2: Implementar `app/api/routes.py`**

```python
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
```

- [ ] **Step 3: Implementar `app/main.py`**

```python
from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="Escriba",
    description="Transforma áudio de fala em documento estruturado.",
    version="0.1.0",
)

app.include_router(router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
```

- [ ] **Step 4: Verificar que a app importa sem erros**

```bash
python -c "from app.main import app; print('OK')"
```

Expected: `OK` (mas vai falhar se `.env` não existir — usar env var inline):

```bash
OPENAI_API_KEY=sk-test python -c "from app.main import app; print('OK')"
```

Expected: `OK`.

- [ ] **Step 5: Commit**

```bash
git add app/api/ app/main.py
git commit -m "feat: add FastAPI app with routes and dependency injection"
```

---

## Task 10: Testes de integração

**Files:**
- Create: `tests/integration/test_api.py`

- [ ] **Step 1: Escrever os testes**

`tests/integration/test_api.py`:
```python
import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.dependencies import get_use_case, get_settings
from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.domain.models import ProcessingResult, StructuredDocument, Transcript
from app.infrastructure.config import Settings
from app.main import app


# ── Fakes ─────────────────────────────────────────────────────────────────────

class FakeTranscriber:
    async def transcribe(self, audio):
        return Transcript(text="cliente relatou problema de acesso")


class FakeStructurer:
    async def structure(self, transcript, template):
        return StructuredDocument(
            data={
                "resumo": "Problema de acesso",
                "demandas_identificadas": ["acesso"],
                "encaminhamentos": [],
                "observacoes": None,
            }
        )


def fake_use_case() -> ProcessAudioUseCase:
    registry = TemplateRegistry()
    registry.register(SocialRecordTemplate())
    return ProcessAudioUseCase(FakeTranscriber(), FakeStructurer(), registry)


def fake_settings() -> Settings:
    return Settings(openai_api_key="sk-test")


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    app.dependency_overrides[get_use_case] = fake_use_case
    app.dependency_overrides[get_settings] = fake_settings
    yield AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    app.dependency_overrides.clear()


# ── Tests ─────────────────────────────────────────────────────────────────────

async def test_health(client):
    async with client as c:
        response = await c.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_list_templates(client):
    async with client as c:
        response = await c.get("/v1/templates")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "social_record"
    assert "name" in data[0]
    assert "description" in data[0]


async def test_process_audio_returns_structured_document(client):
    audio_bytes = b"fake audio content"
    async with client as c:
        response = await c.post(
            "/v1/process",
            data={"template_id": "social_record"},
            files={"audio": ("test.mp3", audio_bytes, "audio/mpeg")},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["template_id"] == "social_record"
    assert data["transcript"] == "cliente relatou problema de acesso"
    assert "resumo" in data["structured"]
    assert "model" in data["meta"]
    assert "processing_ms" in data["meta"]


async def test_process_audio_unknown_template_returns_400(client):
    async with client as c:
        response = await c.post(
            "/v1/process",
            data={"template_id": "nao_existe"},
            files={"audio": ("test.mp3", b"fake", "audio/mpeg")},
        )
    assert response.status_code == 400


async def test_process_audio_exceeds_size_returns_413(client):
    # Sobrescreve settings com limite de 0 MB para forçar 413
    def tiny_settings():
        return Settings(openai_api_key="sk-test", max_audio_mb=0)

    app.dependency_overrides[get_settings] = tiny_settings
    async with client as c:
        response = await c.post(
            "/v1/process",
            data={"template_id": "social_record"},
            files={"audio": ("test.mp3", b"qualquer coisa", "audio/mpeg")},
        )
    assert response.status_code == 413
```

- [ ] **Step 2: Rodar e confirmar falha (se ainda há imports faltando)**

```bash
pytest tests/integration/test_api.py -v
```

Expected: todos PASS (se Tasks 1-9 foram concluídas corretamente) ou falhas de import específicas.

- [ ] **Step 3: Rodar toda a suíte**

```bash
pytest -v
```

Expected: todos PASS.

- [ ] **Step 4: Lint**

```bash
ruff check .
```

Expected: sem erros. Se houver, corrigir com `ruff check . --fix` e revisar.

- [ ] **Step 5: Commit**

```bash
git add tests/integration/test_api.py
git commit -m "test: add integration tests for all API endpoints"
```

---

## Task 11: Docker

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`

- [ ] **Step 1: Criar `Dockerfile`**

```dockerfile
FROM python:3.12-slim AS base
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /code

COPY pyproject.toml .
RUN pip install --upgrade pip && pip install .

COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Criar `docker-compose.yml`**

```yaml
services:
  api:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    restart: unless-stopped
```

- [ ] **Step 3: Verificar que a imagem builda (requer Docker instalado)**

```bash
docker build -t escriba:local .
```

Expected: `Successfully built ...` sem erros.

- [ ] **Step 4: Commit**

```bash
git add Dockerfile docker-compose.yml
git commit -m "feat: add Dockerfile and docker-compose for local deployment"
```

---

## Task 12: CI/CD — GitHub Actions

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Criar `.github/workflows/ci.yml`**

```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install ".[dev]"
      - run: ruff check .
      - run: pytest -q

  build:
    needs: quality
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t escriba:${{ github.sha }} .
```

- [ ] **Step 2: Rodar verificação final local**

```bash
ruff check . && pytest -q
```

Expected: `ruff` sem erros, todos os testes PASS.

- [ ] **Step 3: Commit final**

```bash
git add .github/
git commit -m "feat: add GitHub Actions CI (lint + tests + docker build)"
```

---

## Definition of Done (checklist do MVP)

- [ ] `POST /v1/process` recebe áudio + `template_id` e devolve documento estruturado válido.
- [ ] `GET /v1/templates` lista o(s) template(s).
- [ ] Núcleo (`domain/` + `application/`) sem nenhum import de FastAPI ou OpenAI.
- [ ] Testes unitários do caso de uso passando com fakes (sem rede).
- [ ] `docker compose up` sobe a API funcional.
- [ ] CI verde no PR (lint + testes) e build da imagem no `main`.
