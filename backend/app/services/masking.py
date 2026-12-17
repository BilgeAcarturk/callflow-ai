
import re


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+90\s*|0)?5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)"
)

IBAN_PATTERN = re.compile(
    r"\bTR\d{2}(?:\s?\d{4}){5}\s?\d{2}\b",
    re.IGNORECASE,
)

TC_ID_PATTERN = re.compile(
    r"(?<!\d)\d{11}(?!\d)"
)

CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d{4}[\s-]?){3}\d{4}(?!\d)"
)

PERSON_PATTERN = re.compile(
    r"\b(?P<intro>(?i:benim adım|adım|ismim|ben))\s+"
    r"(?P<name>"
    r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]+"
    r"(?:\s+[A-ZÇĞİÖŞÜ][a-zçğıöşü]+){1,2}"
    r")(?=[\s.,!?;:]|$)",
)

def mask_person_names(text: str) -> str:
    def replace_name(match):
        return f"{match.group('intro')} [PERSON]"

    return PERSON_PATTERN.sub(replace_name, text)

def mask_personal_data(text: str) -> str:
    masked = EMAIL_PATTERN.sub("[EMAIL]", text)
    masked = IBAN_PATTERN.sub("[IBAN]", masked)
    masked = CARD_PATTERN.sub("[CARD]", masked)
    masked = TC_ID_PATTERN.sub("[TC_ID]", masked)
    masked = PHONE_PATTERN.sub("[PHONE]", masked)
    masked = mask_person_names(masked)

    return masked