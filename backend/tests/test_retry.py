import pytest

from app.retry import calculate_retry_delay

@pytest.mark.parametrize(
    "attempts, expected",
    [
        (1, 5),
        (2, 10),
        (3, 20),
        (4, 40),
        (5, 60),
    ],
)

def test_retry_delay(attempts, expected):
    result = calculate_retry_delay(attempts)

    assert result == expected

def test_retry_delay_rejects_invalid_attempts():
    with pytest.raises(ValueError):
        calculate_retry_delay(0)