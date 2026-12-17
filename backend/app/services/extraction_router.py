
import os

from app.services.extraction import extract_actions
from app.services.llm_extraction import extract_call_actions


def run_extraction(text: str) -> dict:
    provider = os.getenv(
        "EXTRACTION_PROVIDER",
        "rule",
    ).lower()

    if provider == "rule":
        return extract_actions(text)

    if provider == "llm":
        result = extract_call_actions(text)
        return result.model_dump()

    raise ValueError(
        f"Unsupported extraction provider: {provider}"
    )
