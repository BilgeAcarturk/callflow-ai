
import pytest

from app.services.masking import mask_personal_data


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Ben Ayşe Yılmaz, toplantı istiyorum.",
            "Ben [PERSON], toplantı istiyorum.",
        ),
        (
            "E-posta: deneme@example.com",
            "E-posta: [EMAIL]",
        ),
        (
            "Telefonum 0532 123 45 67.",
            "Telefonum [PHONE].",
        ),
        (
            "Kimlik numaram 12345678901.",
            "Kimlik numaram [TC_ID].",
        ),
        (
            "Kart numaram 4111 1111 1111 1111.",
            "Kart numaram [CARD].",
        ),
    ],
)
def test_personal_data_masking(text, expected):
    assert mask_personal_data(text) == expected
