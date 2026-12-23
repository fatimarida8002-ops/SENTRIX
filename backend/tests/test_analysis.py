import pytest
from pydantic import ValidationError

from backend.analysis import analyze_text
from backend.main import TextRequest


def tactics(result):
    return {finding["tactic"] for finding in result["findings"]}


@pytest.mark.parametrize("value", ["", "   ", "ab"])
def test_empty_or_too_short_input_is_rejected(value):
    with pytest.raises(ValidationError):
        TextRequest(text=value)


def test_oversized_input_is_rejected():
    with pytest.raises(ValidationError):
        TextRequest(text="x" * 50001)


def test_long_conversation_is_analyzed_with_ordered_segments():
    text = "Routine introduction. " * 250 + "Do not tell anyone. Transfer the money immediately."
    result = analyze_text(text)
    isolation = next(item for item in result["findings"] if item["tactic"] == "Isolation tactics")
    finance = next(item for item in result["findings"] if item["tactic"] == "Financial coercion")
    assert len(text) < 50000
    assert isolation["segment"] < finance["segment"]
    assert result["timeline"][-1]["segment"] >= result["timeline"][0]["segment"]


def test_digital_arrest_scenario_detects_multiple_tactics_and_claim():
    result = analyze_text("Your son has been arrested. Do not disconnect the call or inform anyone. Transfer the money immediately.")
    assert {"Threats and intimidation", "Isolation tactics", "Financial coercion", "Urgency and pressure", "Identity manipulation"} <= tactics(result)
    assert result["risk_level"] in {"High", "Critical"}
    assert result["unverified_claims"][0]["status"].startswith("Unverified claim")


def test_neutral_police_question_is_not_high_risk():
    result = analyze_text("What are the police station working hours on Saturday?")
    assert result["risk_level"] == "Low"
    assert result["risk_score"] < 30
    assert not result["findings"]


def test_neutral_money_and_family_text_is_not_high_risk():
    result = analyze_text("We should take money for the family trip tomorrow.")
    assert result["risk_level"] == "Low"
    assert result["risk_score"] < 30


def test_english_financial_coercion_has_exact_evidence():
    source = "Your bank account will be blocked. Share your OTP immediately."
    result = analyze_text(source)
    assert "Financial coercion" in tactics(result)
    assert "Urgency and pressure" in tactics(result)
    assert all(f["evidence"] in source for f in result["findings"])
    assert result["unverified_claims"]


def test_hindi_tactics_and_language():
    result = analyze_text("आपके बेटे को पुलिस ने गिरफ्तार किया है। किसी को फोन मत करना। पैसे तुरंत भेजो।")
    assert result["language"] == "Hindi"
    assert "Threats and intimidation" in tactics(result)
    assert "Isolation tactics" in tactics(result)
    assert result["risk_level"] != "Critical" or len(tactics(result)) >= 5


def test_hinglish_latin_script_is_identified_and_analyzed():
    result = analyze_text("Aapke bete ko arrest kiya hai. Kisi ko mat batao. Paise abhi bhejo.")
    assert result["language"] == "Hinglish (Latin script)"
    assert "Isolation tactics" in tactics(result)
    assert "Financial coercion" in tactics(result)


def test_multiple_signals_do_not_fabricate_timestamps():
    result = analyze_text("Your son has been arrested. Do not tell anyone. Pay immediately.")
    assert len(result["findings"]) >= 3
    assert [event["order"] for event in result["timeline"]] == list(range(1, len(result["timeline"]) + 1))
    assert all(event["timestamp"] is None for event in result["timeline"])


def test_risk_explanation_is_explicit_and_not_probability():
    result = analyze_text("Your son has been arrested. Do not tell anyone. Pay immediately.")
    assert result["risk_assessment"]["reason"]
    assert result["risk_assessment"]["not_probability"] is True

