
from app.services import extraction_router


def test_rule_provider(monkeypatch):
    monkeypatch.setenv("EXTRACTION_PROVIDER", "rule")

    result = extraction_router.run_extraction(
        "Yarın toplantı yapmak istiyorum."
    )

    assert result["meeting_requested"] is True


def test_llm_provider(monkeypatch):
    monkeypatch.setenv("EXTRACTION_PROVIDER", "llm")

    class FakeResult:
        def model_dump(self):
            return {
                "meeting_requested": True,
                "complaint_detected": False,
                "requested_date_text": "yarın",
                "requested_time": None,
                "complaint_summary": None,
            }

    monkeypatch.setattr(
        extraction_router,
        "extract_call_actions",
        lambda text: FakeResult(),
    )

    result = extraction_router.run_extraction(
        "Yarın görüşebilir miyiz?"
    )

    assert result["meeting_requested"] is True
    assert result["requested_date_text"] == "yarın"


def test_invalid_provider(monkeypatch):
    import pytest

    monkeypatch.setenv(
        "EXTRACTION_PROVIDER",
        "unknown",
    )

    with pytest.raises(ValueError):
        extraction_router.run_extraction("Merhaba")
