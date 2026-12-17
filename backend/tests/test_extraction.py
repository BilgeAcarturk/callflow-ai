
import pytest

from app.services.extraction import extract_actions


@pytest.mark.parametrize(
    "text, expected_meeting, expected_complaint",
    [
        (
            "Yarın bir toplantı yapmak istiyorum.",
            True,
            False,
        ),
        (
            "Aldığım hizmetten memnun kalmadım.",
            False,
            True,
        ),
        (
            "Salı günü görüşmek istiyorum. "
            "Ayrıca bir şikâyetim var.",
            True,
            True,
        ),
        (
            "Merhaba, çalışma saatlerinizi öğrenmek istiyorum.",
            False,
            False,
        ),
    ],
)
def test_call_classification(
    text,
    expected_meeting,
    expected_complaint,
):
    result = extract_actions(text)

    assert result["meeting_requested"] == expected_meeting
    assert result["complaint_detected"] == expected_complaint


def test_requested_time():
    result = extract_actions(
        "Salı günü saat 14:30'da görüşmek istiyorum."
    )

    assert result["requested_time"] == "14:30"
