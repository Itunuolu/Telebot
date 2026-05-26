from time import perf_counter


def monotonic_ms() -> float:
    return perf_counter() * 1000


def elapsed_ms(start_ms: float) -> float:
    return round(monotonic_ms() - start_ms, 3)

