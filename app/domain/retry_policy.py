from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RetryDecision:
    should_retry: bool
    delay_seconds: int


def decide_retry(*, attempts: int, max_attempts: int, base_seconds: int) -> RetryDecision:
    if attempts >= max_attempts:
        return RetryDecision(should_retry=False, delay_seconds=0)
    exponent = max(0, attempts - 1)
    return RetryDecision(
        should_retry=True,
        delay_seconds=base_seconds * (2**exponent),
    )
