"""Run every experiment and write results/results.json and docs/figures/*.png.

python -m marsdtn.reproduce            full run (about one to two minutes)
python -m marsdtn.reproduce --quick    small run for CI, writes nothing
"""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .anomaly import evaluate
from .bpsec import overhead_percent
from .config import Config
from .routing import monte_carlo

ROOT = Path(__file__).resolve().parents[3]
PUBLISHED = {
    "fifo_delivery_ratio": 0.070,
    "adaptive_delivery_ratio": 0.222,
    "fifo_critical_latency": 60.67,
    "adaptive_critical_latency": 0.74,
}
BASELINE, PROPOSED, ALERT = "#64748b", "#1d4ed8", "#c2410c"


def summary(values: np.ndarray) -> dict[str, float]:
    """Mean and central 90 % interval over the runs."""
    low, high = np.percentile(values, [5, 95])
    return {"mean": float(values.mean()), "p05": float(low), "p95": float(high)}


def detection(config: Config, intensity: float, runs: int) -> dict[str, dict[str, float]]:
    """Detection and false-positive rate over independent traffic samples."""
    seeds = np.random.SeedSequence([config.seed, round(intensity * 1000)]).spawn(runs)
    rates = np.array([evaluate(np.random.default_rng(s), config, intensity) for s in seeds])
    return {"detection": summary(rates[:, 0]), "false_positive": summary(rates[:, 1])}


def run(config: Config, detector_runs: int) -> dict:
    """Run all experiments."""
    routing = monte_carlo(config)
    strict = monte_carlo(replace(config, assumed=replace(config.assumed, oversize_rule="strict")))
    bursts = {}
    for burst in (10, 25, 50, 100):
        variant = replace(config, assumed=replace(config.assumed, flood_burst=burst))
        bursts[str(burst)] = detection(variant, 0.20, detector_runs)
    return {
        "seed": config.seed,
        "routing_runs": config.runs,
        "detector_runs": detector_runs,
        "published": PUBLISHED,
        "routing": {name: summary(values) for name, values in routing.items()},
        "routing_strict_rule": {name: summary(values) for name, values in strict.items()},
        "overhead_percent": {str(kb): overhead_percent(kb * 1024) for kb in (1, 10, 50, 2000)},
        "anomaly": {
            str(i): detection(config, i, detector_runs) for i in config.paper.attack_intensities
        },
        "anomaly_burst_sensitivity": bursts,
    }


def _bars(axis, results, key, scale, label, decimals):
    names = [f"fifo_{key}", f"adaptive_{key}"]
    means = np.array([results["routing"][n]["mean"] for n in names]) * scale
    low = means - np.array([results["routing"][n]["p05"] for n in names]) * scale
    high = np.array([results["routing"][n]["p95"] for n in names]) * scale - means
    axis.bar([0, 1], means, yerr=[low, high], color=[BASELINE, PROPOSED], capsize=5, width=0.5)
    published = [PUBLISHED[n] * scale for n in names]
    axis.scatter([0.36, 1.36], published, marker="D", color=ALERT, zorder=3, label="Paper")
    for x, (mean, top) in enumerate(zip(means, means + high, strict=True)):
        axis.annotate(
            f"{mean:.{decimals}f}", (x, top), xytext=(0, 4), textcoords="offset points", ha="center"
        )
    axis.set_xticks([0, 1], ["FIFO", "Priority score"])
    axis.set_xlim(-0.5, 1.7)
    axis.set_ylabel(label)
    axis.margins(y=0.15)
    axis.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0))


def plot(results: dict, folder: Path) -> None:
    """Draw the figures used in the README."""
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.alpha": 0.25,
        }
    )
    folder.mkdir(parents=True, exist_ok=True)

    figure, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    _bars(axes[0], results, "delivery_ratio", 100, "Delivered bundles (%)", 1)
    _bars(axes[1], results, "critical_latency", 1, "Critical latency (contact windows)", 2)
    figure.tight_layout()
    figure.savefig(folder / "routing.png")

    sizes = np.logspace(0, np.log10(2000), 200)
    figure, axis = plt.subplots(figsize=(6, 3.6))
    axis.semilogx(sizes, overhead_percent(sizes * 1024), color=PROPOSED, lw=2)
    axis.axvspan(1, 10, color=ALERT, alpha=0.08)
    axis.text(1.15, 0.4, "critical telemetry", color=ALERT, fontsize=9)
    axis.set(xlabel="Payload (KB)", ylabel="BPSec overhead (% of sent bytes)", ylim=(0, None))
    figure.tight_layout()
    figure.savefig(folder / "bpsec_overhead.png")

    intensity = [float(i) * 100 for i in results["anomaly"]]
    figure, axis = plt.subplots(figsize=(6, 3.6))
    for key, colour, label in (
        ("detection", PROPOSED, "Detection rate"),
        ("false_positive", ALERT, "False-positive rate"),
    ):
        rows = [
            100 * np.array([r[key][k] for k in ("mean", "p05", "p95")])
            for r in results["anomaly"].values()
        ]
        mean, low, high = np.array(rows).T
        axis.plot(intensity, mean, "o-", color=colour, label=label)
        axis.fill_between(intensity, low, high, color=colour, alpha=0.15)
    axis.set(xlabel="Malicious share of traffic (%)", ylabel="Rate (%)", ylim=(0, 105))
    axis.legend(frameon=False, loc="center right")
    figure.tight_layout()
    figure.savefig(folder / "anomaly_detection.png")
    plt.close("all")


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small run, writes nothing")
    args = parser.parse_args()
    config = Config(runs=20) if args.quick else Config()
    results = run(config, detector_runs=2 if args.quick else 40)
    print(json.dumps(results, indent=2))
    if not args.quick:
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results" / "results.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        plot(results, ROOT / "docs" / "figures")


if __name__ == "__main__":
    main()
