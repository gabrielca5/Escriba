import pytest
from httpx import ASGITransport, AsyncClient

from app.api.dependencies import get_settings, get_template_registry, get_use_case
from app.application.process_audio import ProcessAudioUseCase
from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.domain.models import StructuredDocument, Transcript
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


def fake_registry() -> TemplateRegistry:
    registry = TemplateRegistry()
    registry.register(SocialRecordTemplate())
    return registry


def fake_settings() -> Settings:
    return Settings(openai_api_key="sk-test")


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    app.dependency_overrides[get_use_case] = fake_use_case
    app.dependency_overrides[get_settings] = fake_settings
    app.dependency_overrides[get_template_registry] = fake_registry
    yield AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    app.dependency_overrides.clear()


@pytest.fixture
def client_zero_limit():
    # max_audio_mb=0 → max_bytes=0; any non-empty payload triggers 413
    app.dependency_overrides[get_use_case] = fake_use_case
    app.dependency_overrides[get_settings] = lambda: Settings(
        openai_api_key="sk-test", max_audio_mb=0
    )
    app.dependency_overrides[get_template_registry] = fake_registry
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


async def test_process_audio_exceeds_size_returns_413(client_zero_limit):
    async with client_zero_limit as c:
        response = await c.post(
            "/v1/process",
            data={"template_id": "social_record"},
            files={"audio": ("test.mp3", b"qualquer coisa", "audio/mpeg")},
        )
    assert response.status_code == 413
