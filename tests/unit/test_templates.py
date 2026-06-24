import pytest

from app.application.templates.registry import TemplateRegistry
from app.application.templates.social_record import SocialRecordTemplate
from app.domain.ports import Template


def test_template_has_required_attributes():
    t = SocialRecordTemplate()
    assert t.id == "social_record"
    assert isinstance(t.name, str) and t.name
    assert isinstance(t.description, str) and t.description


def test_template_satisfies_protocol():
    t = SocialRecordTemplate()
    assert isinstance(t, Template)


def test_prompt_includes_transcript_text():
    t = SocialRecordTemplate()
    transcript = "cliente relatou dificuldade de acesso"
    result = t.prompt(transcript)
    assert transcript in result


def test_json_schema_properties():
    t = SocialRecordTemplate()
    schema = t.json_schema()
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    props = schema["properties"]
    assert "resumo" in props
    assert "demandas_identificadas" in props
    assert "encaminhamentos" in props
    assert "observacoes" in props
    assert props["demandas_identificadas"]["items"] == {"type": "string"}
    assert props["encaminhamentos"]["items"] == {"type": "string"}


def test_json_schema_required_list():
    t = SocialRecordTemplate()
    schema = t.json_schema()
    required = schema["required"]
    assert "resumo" in required
    assert "demandas_identificadas" in required
    assert "encaminhamentos" in required
    assert "observacoes" in required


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
