from app.domain.retry_policy import decide_retry


def test_retry_is_bounded_and_exponential():
    first = decide_retry(attempts=1, max_attempts=3, base_seconds=2)
    last = decide_retry(attempts=3, max_attempts=3, base_seconds=2)

    assert first.should_retry is True
    assert first.delay_seconds == 2
    assert last.should_retry is False
    assert last.delay_seconds == 0
