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
