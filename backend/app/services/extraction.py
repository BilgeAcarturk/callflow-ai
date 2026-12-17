
import re
from dataclasses import dataclass, asdict


MEETING_WORDS = (
    "toplantı",
    "randevu",
    "görüşmek",
    "görüşme",
)

COMPLAINT_WORDS = (
    "şikayet",
    "şikâyet",
    "memnun kalmad",
    "memnun değil",
    "meşkay",
)

DATE_PATTERN = re.compile(
    r"\b(?:önümüzdeki|gelecek|bu)\s+"
    r"(?:pazartesi|salı|çarşamba|perşembe|cuma|cumartesi|pazar)"
    r"(?:\s+günü)?\b",
    re.IGNORECASE,
)

TIME_PATTERN = re.compile(
    r"\bsaat\s+(\d{1,2})(?:[:.](\d{2}))?\b",
    re.IGNORECASE,
)


@dataclass
class CallActions:
    meeting_requested: bool
    complaint_detected: bool
    requested_date_text: str | None
    requested_time: str | None
    complaint_summary: str | None


def extract_actions(text: str) -> dict:
    normalized = text.casefold()

    meeting_requested = any(
        word in normalized
        for word in MEETING_WORDS
    )

    complaint_detected = any(
        word in normalized
        for word in COMPLAINT_WORDS
    )

    date_match = DATE_PATTERN.search(text)
    time_match = TIME_PATTERN.search(text)

    requested_time = None

    if meeting_requested and time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)

        if hour < 24 and minute < 60:
            requested_time = f"{hour:02d}:{minute:02d}"

    complaint_summary = None

    if complaint_detected:
        complaint_summary = (
            "Müşteri hizmetle ilgili "
            "memnuniyetsizlik veya şikâyet bildiriyor."
        )

    result = CallActions(
        meeting_requested=meeting_requested,
        complaint_detected=complaint_detected,
        requested_date_text=(
            date_match.group(0)
            if meeting_requested and date_match
            else None
        ),
        requested_time=requested_time,
        complaint_summary=complaint_summary,
    )

    return asdict(result)
