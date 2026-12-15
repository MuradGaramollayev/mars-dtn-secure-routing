"""Simulation parameters.

`PaperParameters` holds the values printed in Table 2 of IAC-26,B2,5,6,x108085.
`Assumptions` holds everything the paper leaves open. Keeping the two apart
makes it clear which numbers come from the publication.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PaperParameters:
    """Table 2 of the paper."""

    bundles: int = 2000
    weights: tuple[float, float, float, float] = (0.4, 0.3, 0.2, 0.1)
    window_capacity_kb: float = 800.0
    windows: int = 120
    critical_fraction: float = 0.15
    critical_size_kb: tuple[float, float] = (1.0, 10.0)
    science_size_kb: tuple[float, float] = (50.0, 2000.0)
    bib_bytes: int = 52
    bcb_bytes: int = 48
    observed_bundles: int = 3000
    attack_intensities: tuple[float, ...] = (0.05, 0.10, 0.20, 0.30)
    z_threshold: float = 3.2


@dataclass(frozen=True)
class Assumptions:
    """Choices made here because the paper does not specify them."""

    #: Surface nodes that create bundles.
    nodes: int = 10
    #: Battery state of charge of a node, uniform. Nodes keep a 20 % reserve.
    energy_range: tuple[float, float] = (0.2, 1.0)
    #: One-way light time used as the latency forecast (Section 1 of the paper).
    latency_minutes: tuple[float, float] = (4.0, 24.0)
    #: "whole_window": a bundle larger than one window may use a complete window.
    #: "strict": such bundles are never sent (Algorithm 1, line 7, read literally).
    oversize_rule: str = "whole_window"

    # Traffic seen by the anomaly detector. The flood rate and burst length decide
    # how many attack bundles look normal; see the sensitivity table in the README.
    mean_gap_s: float = 60.0
    training_bundles_per_node: int = 500
    bundle_loss: float = 0.01
    flood_mean_gap_s: float = 0.2
    flood_burst: int = 100
    spoof_sequence_span: int = 1000


@dataclass(frozen=True)
class Config:
    """Everything one experiment needs."""

    paper: PaperParameters = field(default_factory=PaperParameters)
    assumed: Assumptions = field(default_factory=Assumptions)
    seed: int = 2026
    runs: int = 500
