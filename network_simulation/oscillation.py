"""Classify sustained activity using the fastest somatic train in each population."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Protocol

import numpy as np


class SpikingCell(Protocol):
    def give_spikes(self) -> tuple[Sequence[float], object, object]: ...


def fastest_train(cells: Iterable[SpikingCell]) -> tuple[float, float]:
    fastest = (0.0, -np.inf)
    for cell in cells:
        times, _, _ = cell.give_spikes()
        if len(times) >= 2:
            period = times[-1] - times[-2]
            if period > 0:
                fastest = max(fastest, (1000.0 / period, times[-1]))
    return fastest


def oscillation_frequency(
    pacemakers: Iterable[SpikingCell], relays: Iterable[SpikingCell], stop_ms: float
) -> float:
    pace, pace_last = fastest_train(pacemakers)
    relay, relay_last = fastest_train(relays)
    cutoff = stop_ms - (stop_ms / 3 + 7)
    if min(pace_last, relay_last) > cutoff and np.isclose(pace, relay, rtol=0.50):
        return relay
    return -1e-15
