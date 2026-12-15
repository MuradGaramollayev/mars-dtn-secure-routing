"""Z-score anomaly detection at the orbital gateway (Sections 3.4 and 4.4).

The paper describes the detector in words and gives the threshold, but prints
no listing of its Algorithm 2. This module is a reconstruction. It watches the
three properties named in the paper, separately for every node:

    transmission frequency   log of the time since the node's previous bundle
    bundle size              log of the size, per traffic class
    source ID sequence       step of the node's sequence number

Median and MAD replace mean and standard deviation, so outliers in the training
data do not widen the limits.
"""

from dataclasses import dataclass

import numpy as np

from .config import Config

LEGITIMATE, SPOOFED, FLOOD = 0, 1, 2


@dataclass(frozen=True)
class Stream:
    """Bundles in order of arrival at the gateway."""

    time: np.ndarray
    node: np.ndarray
    critical: np.ndarray
    size_kb: np.ndarray
    sequence: np.ndarray
    label: np.ndarray


@dataclass(frozen=True)
class Baseline:
    """Location and scale of one feature."""

    median: float
    scale: float

    @classmethod
    def fit(cls, values: np.ndarray, floor: float = 1e-9) -> "Baseline":
        median = float(np.median(values))
        mad = float(np.median(np.abs(values - median)))
        return cls(median, max(1.4826 * mad, floor))

    def z(self, value: float) -> float:
        return abs(value - self.median) / self.scale


def _sizes(rng, critical, paper):
    n = critical.size
    return np.where(
        critical, rng.uniform(*paper.critical_size_kb, n), rng.uniform(*paper.science_size_kb, n)
    )


def legitimate_stream(rng: np.random.Generator, config: Config, total: int) -> Stream:
    """Independent Poisson senders. A lost bundle leaves a gap in the sequence."""
    paper, assumed = config.paper, config.assumed
    per_node = np.bincount(rng.integers(0, assumed.nodes, total), minlength=assumed.nodes)
    time, node, sequence = [], [], []
    for index, count in enumerate(per_node):
        time.append(np.cumsum(rng.exponential(assumed.mean_gap_s, count)))
        node.append(np.full(count, index))
        sequence.append(np.cumsum(1 + (rng.random(count) < assumed.bundle_loss)))
    time, node, sequence = map(np.concatenate, (time, node, sequence))
    critical = rng.random(total) < paper.critical_fraction
    order = np.argsort(time)
    return Stream(
        time[order],
        node[order],
        critical,
        _sizes(rng, critical, paper),
        sequence[order],
        np.zeros(total, dtype=int),
    )


def inject_attacks(rng: np.random.Generator, stream: Stream, count: int, config: Config) -> Stream:
    """Add `count` malicious bundles: half spoofed identities, half flooding bursts."""
    assumed, paper = config.assumed, config.paper
    end = stream.time[-1]
    spoofed = count // 2
    flood = count - spoofed
    bursts = int(np.ceil(flood / assumed.flood_burst))
    starts = np.repeat(rng.uniform(0, end, bursts), assumed.flood_burst)[:flood]
    targets = np.repeat(rng.integers(0, assumed.nodes, bursts), assumed.flood_burst)[:flood]
    gaps = rng.exponential(assumed.flood_mean_gap_s, flood)
    offsets = np.concatenate(
        [
            np.cumsum(g)
            for g in np.split(gaps, range(assumed.flood_burst, flood, assumed.flood_burst))
        ]
    )
    time = np.concatenate([rng.uniform(0, end, spoofed), starts + offsets])
    node = np.concatenate([rng.integers(0, assumed.nodes, spoofed), targets])

    # A spoofer guesses the sequence number. A flooding node knows its own, so
    # only the sending rate gives it away.
    sequence = np.empty(count, dtype=int)
    for i in range(count):
        sent = np.searchsorted(stream.time, time[i])
        previous = stream.sequence[:sent][stream.node[:sent] == node[i]]
        current = int(previous[-1]) if previous.size else 0
        span = assumed.spoof_sequence_span
        sequence[i] = current + (rng.integers(-span, span + 1) if i < spoofed else 1)

    critical = rng.random(count) < paper.critical_fraction
    label = np.concatenate([np.full(spoofed, SPOOFED), np.full(flood, FLOOD)])
    columns = (
        (stream.time, time),
        (stream.node, node),
        (stream.critical, critical),
        (stream.size_kb, _sizes(rng, critical, paper)),
        (stream.sequence, sequence),
        (stream.label, label),
    )
    order = np.argsort(np.concatenate(columns[0]), kind="stable")
    return Stream(*(np.concatenate(pair)[order] for pair in columns))


class ZScoreDetector:
    """Flags a bundle when any feature leaves the node's normal range."""

    def __init__(self, threshold: float):
        self.threshold = threshold
        self.gap: dict[int, Baseline] = {}
        self.size: dict[bool, Baseline] = {}

    def fit(self, stream: Stream) -> "ZScoreDetector":
        """Learn the baselines from clean traffic."""
        for node in np.unique(stream.node):
            gaps = np.diff(stream.time[stream.node == node])
            self.gap[int(node)] = Baseline.fit(np.log(gaps))
        for flag in (False, True):
            self.size[flag] = Baseline.fit(np.log(stream.size_kb[stream.critical == flag]))
        return self

    def predict(self, stream: Stream) -> np.ndarray:
        """True for every bundle that should be quarantined. Labels are not used."""
        flagged = np.zeros(stream.time.size, dtype=bool)
        last_time: dict[int, float] = {}
        trusted: dict[int, int] = {}  # last sequence number that looked normal
        latest: dict[int, int] = {}  # last sequence number seen, normal or not
        for i in range(stream.time.size):
            node, sequence = int(stream.node[i]), int(stream.sequence[i])
            scores = [self.size[bool(stream.critical[i])].z(np.log(stream.size_kb[i]))]
            sequence_score = 0.0
            if node in last_time:
                gap = max(stream.time[i] - last_time[node], 1e-6)
                scores.append(self.gap[node].z(np.log(gap)))
                # The normal step is 1. A scale of 0.5 tolerates one lost bundle.
                # Comparing with the latest number as well lets the detector
                # recover after several legitimate bundles were lost in a row.
                step = min(abs(sequence - trusted[node] - 1), abs(sequence - latest[node] - 1))
                sequence_score = step / 0.5
                scores.append(sequence_score)
            flagged[i] = max(scores) > self.threshold
            last_time[node] = stream.time[i]
            latest[node] = sequence
            if sequence_score <= self.threshold:
                trusted[node] = sequence
        return flagged


def evaluate(rng: np.random.Generator, config: Config, intensity: float) -> tuple[float, float]:
    """Detection rate and false-positive rate for one traffic sample."""
    paper, assumed = config.paper, config.assumed
    training = legitimate_stream(rng, config, assumed.nodes * assumed.training_bundles_per_node)
    detector = ZScoreDetector(paper.z_threshold).fit(training)
    malicious = round(paper.observed_bundles * intensity)
    stream = legitimate_stream(rng, config, paper.observed_bundles - malicious)
    stream = inject_attacks(rng, stream, malicious, config)
    flagged = detector.predict(stream)
    attack = stream.label != LEGITIMATE
    return float(flagged[attack].mean()), float(flagged[~attack].mean())
