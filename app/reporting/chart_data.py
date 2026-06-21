from __future__ import annotations


def moving_average(values: list[float], window: int = 7) -> list[float | None]:
    out: list[float | None] = []
    for i in range(len(values)):
        if i + 1 < window:
            out.append(None)
        else:
            chunk = values[i - window + 1 : i + 1]
            out.append(sum(chunk) / window)
    return out
