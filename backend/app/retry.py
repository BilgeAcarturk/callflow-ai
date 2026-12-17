BASE_DELAY_SECONDS = 5
MAX_DELAY_SECONDS = 60
MAX_ATTEMPTS = 4

def calculate_retry_delay(attempts: int) -> int:
    if attempts < 1:
        raise ValueError("Attempts must be at least 1")

    return min(BASE_DELAY_SECONDS * (2 ** (attempts -1)), MAX_DELAY_SECONDS)