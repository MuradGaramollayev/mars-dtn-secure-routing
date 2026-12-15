"""Store-carry-forward routing: FIFO baseline and weighted priority score.

Implements Algorithm 1 and Section 3.3 of the paper:

    Priority = w1*Criticality + w2*Energy + w3*(1/PredictedLatency) + w4*Rb
"""

from dataclasses import dataclass

import numpy as np

from .config import Config
from .linkbudget import window_rates


@dataclass(frozen=True)
class Traffic:
    """Bundles waiting at time zero, in order of creation."""

    critical: np.ndarray
    size_kb: np.ndarray
    energy: np.ndarray
    inverse_latency: np.ndarray


@dataclass(frozen=True)
class RoutingResult:
    """Outcome of one run."""

    delivery_ratio: float
    critical_delivery_ratio: float
    critical_latency: float
    delivered_window: np.ndarray


def min_max(values: np.ndarray) -> np.ndarray:
    """Scale to [0, 1], as in the flowchart of the paper (Fig. 7)."""
    span = values.max() - values.min()
    return np.zeros_like(values) if span == 0 else (values - values.min()) / span


def generate_traffic(rng: np.random.Generator, config: Config) -> Traffic:
    """Draw the bundle population of Table 2."""
    paper, assumed = config.paper, config.assumed
    n = paper.bundles
    critical = rng.random(n) < paper.critical_fraction
    payload = np.where(
        critical, rng.uniform(*paper.critical_size_kb, n), rng.uniform(*paper.science_size_kb, n)
    )
    overhead_kb = (paper.bib_bytes + paper.bcb_bytes) / 1024
    node_energy = rng.uniform(*assumed.energy_range, assumed.nodes)
    latency = rng.uniform(*assumed.latency_minutes, n)
    return Traffic(
        critical=critical,
        size_kb=payload + overhead_kb,
        energy=node_energy[rng.integers(0, assumed.nodes, n)],
        inverse_latency=min_max(1 / latency),
    )


def priority(traffic: Traffic, rate: float, weights) -> np.ndarray:
    """Priority score of every bundle for a window with normalised rate `rate`."""
    w1, w2, w3, w4 = weights
    return w1 * traffic.critical + w2 * traffic.energy + w3 * traffic.inverse_latency + w4 * rate


def simulate(
    traffic: Traffic, rates: np.ndarray, config: Config, *, adaptive: bool
) -> RoutingResult:
    """Send bundles through the contact windows in FIFO or priority order.

    A window is filled in queue order until the next bundle does not fit. That
    bundle is carried to the next window and stays at the head of the queue.
    """
    paper = config.paper
    capacity = paper.window_capacity_kb
    whole_window = config.assumed.oversize_rule == "whole_window"
    size = traffic.size_kb
    delivered = np.full(size.size, -1)

    waiting = np.arange(size.size)
    if not whole_window:
        waiting = waiting[size <= capacity]

    for window in range(paper.windows):
        if waiting.size == 0:
            break
        if adaptive:
            score = priority(traffic, rates[window], paper.weights)[waiting]
            waiting = waiting[np.argsort(-score, kind="stable")]
        sent = int(np.searchsorted(np.cumsum(size[waiting]), capacity, side="right"))
        if sent == 0:  # only reachable with whole_window: one oversized bundle
            sent = 1
        delivered[waiting[:sent]] = window
        waiting = waiting[sent:]

    done = delivered >= 0
    critical_done = done & traffic.critical
    return RoutingResult(
        delivery_ratio=float(done.mean()),
        critical_delivery_ratio=float(critical_done.sum() / max(traffic.critical.sum(), 1)),
        critical_latency=float(delivered[critical_done].mean()) if critical_done.any() else np.nan,
        delivered_window=delivered,
    )


def monte_carlo(config: Config) -> dict[str, np.ndarray]:
    """Run FIFO and adaptive routing on the same traffic, `config.runs` times."""
    names = ("delivery_ratio", "critical_delivery_ratio", "critical_latency")
    out = {
        f"{mode}_{name}": np.empty(config.runs) for mode in ("fifo", "adaptive") for name in names
    }
    for run, child in enumerate(np.random.SeedSequence(config.seed).spawn(config.runs)):
        rng = np.random.default_rng(child)
        traffic = generate_traffic(rng, config)
        rates = min_max(window_rates(rng, config.paper.windows))
        for mode, adaptive in (("fifo", False), ("adaptive", True)):
            result = simulate(traffic, rates, config, adaptive=adaptive)
            for name in names:
                out[f"{mode}_{name}"][run] = getattr(result, name)
    return out
