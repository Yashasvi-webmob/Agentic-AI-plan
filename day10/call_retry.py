import random
import time
from collections import Counter


class RateLimited(Exception):
    def __init__(self, retry_after=None):
        super().__init__("429 rate limited")
        self.retry_after = retry_after


class ServerError(Exception):
    pass


class Timeout(Exception):
    pass


class BadRequestException(Exception):
    pass


class GaveUp(Exception):
    pass


OUTCOMES = ["ok", "429", "500", "timeout", "400"]
WEIGHTS = [35, 20, 20, 15, 10]


def flaky_call(i):
    outcome = random.choices(OUTCOMES, weights=WEIGHTS)[0]
    if outcome == "ok":
        return f"result{i}"
    if outcome == "429":
        raise RateLimited(retry_after=random.choice([None, 1.0]))
    if outcome == "500":
        raise ServerError
    if outcome == "timeout":
        raise Timeout
    if outcome == "400":
        raise BadRequestException


RETRYABLE = (RateLimited, ServerError, Timeout)


def call_with_retry(fn, *args, max_attempts=5, base=0.5, cap=8, **kwargs):
    last_error = None
    for attempt in range(max_attempts):
        try:
            return fn(*args, **kwargs)
        except RETRYABLE as e:
            last_error = e
            if attempt == max_attempts - 1:
                break  # last try: don't sleep, just give up

            # How long to wait:
            # 1) if the server said retry_after, use that
            # 2) otherwise, exponential backoff with full jitter
            retry_after = getattr(e, "retry_after", None)
            if retry_after is not None:
                delay = retry_after
            else:
                delay = random.uniform(0, min(cap, base * 2**attempt))

            print(f"  attempt={attempt + 1} error={type(e).__name__} sleep={delay:.2f}s")
            time.sleep(delay)
    raise GaveUp(f"failed after {max_attempts} attempts") from last_error


def main():
    random.seed(42)
    counts = Counter()
    for i in range(10):
        print(f"call{i}")
        try:
            result = call_with_retry(flaky_call, i, base=0.1)
            print(f"result:{result}")
            counts["ok"] += 1
        except GaveUp:
            counts["gave_up"] += 1
            print(f"Gave up: {counts['gave_up']}")
            pass
        except BadRequestException:
            counts["bad_request"] += 1
            print(f"Bad Request: {counts['bad_request']}")
            pass
    print("\n summary:", dict(counts))


if __name__ == "__main__":
    main()
