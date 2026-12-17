
from app.services.scheduling import select_slot


SLOTS = [
    {
        "start": "2026-11-03T13:00:00+03:00",
        "available": True,
    },
    {
        "start": "2026-11-03T14:00:00+03:00",
        "available": False,
    },
    {
        "start": "2026-11-03T15:00:00+03:00",
        "available": True,
    },
    {
        "start": "2026-11-03T16:00:00+03:00",
        "available": True,
    },
]


def test_selects_exact_slot():
    result = select_slot(
        SLOTS,
        "2026-11-03T13:00:00+03:00",
    )

    assert result["start"] == (
        "2026-11-03T13:00:00+03:00"
    )


def test_selects_next_available_slot():
    result = select_slot(
        SLOTS,
        "2026-11-03T14:00:00+03:00",
    )

    assert result["start"] == (
        "2026-11-03T15:00:00+03:00"
    )


def test_returns_none_when_no_slot_available():
    result = select_slot(
        SLOTS,
        "2026-11-03T17:00:00+03:00",
    )

    assert result is None
