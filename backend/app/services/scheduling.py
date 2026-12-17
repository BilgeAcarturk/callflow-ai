
from datetime import datetime


def select_slot(
    slots: list[dict],
    requested_start: str,
) -> dict | None:
    requested = datetime.fromisoformat(
        requested_start
    )

    if requested.tzinfo is None:
        raise ValueError(
            "requested_start must include timezone"
        )

    candidates = []

    for slot in slots:
        if not slot["available"]:
            continue

        slot_start = datetime.fromisoformat(
            slot["start"]
        )

        if slot_start >= requested:
            candidates.append(slot)

    if not candidates:
        return None

    return min(
        candidates,
        key=lambda slot: datetime.fromisoformat(
            slot["start"]
        ),
    )
