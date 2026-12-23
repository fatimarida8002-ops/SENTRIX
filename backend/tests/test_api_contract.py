from pydantic import ValidationError
import pytest

from backend.main import TextRequest, analyze, health


def test_health_response_contract():
    assert health() == {"status": "ok", "analysis": "transparent baseline rules"}


def test_analysis_endpoint_function_response_contract():
    result = analyze(TextRequest(text="Police officer calling. Do not tell anyone. Transfer money immediately."))
    assert {"language", "risk_score", "risk_level", "risk_assessment", "findings", "timeline", "recommendations"} <= set(result)
    assert result["risk_level"] in {"High", "Critical"}


@pytest.mark.parametrize("text", ["", "   ", "xy"])
def test_invalid_request_model_rejects_empty_and_short_text(text):
    with pytest.raises(ValidationError):
        TextRequest(text=text)

