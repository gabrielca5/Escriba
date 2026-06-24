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
    assert "observacoes" in required
