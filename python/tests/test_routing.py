from dataclasses import replace

import numpy as np
import pytest
from marsdtn.config import Assumptions, Config
from marsdtn.linkbudget import LinkBudget, slant_range_km
from marsdtn.routing import Traffic, generate_traffic, monte_carlo, priority, simulate


def traffic(sizes, critical):
    n = len(sizes)
    return Traffic(np.array(critical, bool), np.array(sizes, float), np.full(n, 0.5), np.zeros(n))


def test_fifo_blocks_behind_a_large_bundle():
    result = simulate(traffic([700, 200, 5], [0, 0, 1]), np.zeros(120), Config(), adaptive=False)
    assert result.delivered_window.tolist() == [0, 1, 1]


def test_priority_sends_critical_first():
    result = simulate(traffic([700, 200, 5], [0, 0, 1]), np.zeros(120), Config(), adaptive=True)
    assert result.delivered_window[2] == 0
    assert result.critical_latency == 0


def test_oversized_bundle_rules():
    data = traffic([1500, 5], [0, 1])
    loose = simulate(data, np.zeros(120), Config(), adaptive=False)
    strict = simulate(
        data, np.zeros(120), Config(assumed=Assumptions(oversize_rule="strict")), adaptive=False
    )
    assert loose.delivered_window.tolist() == [0, 1]
    assert strict.delivered_window.tolist() == [-1, 0]


def test_window_capacity_is_respected():
    config = Config()
    data = generate_traffic(np.random.default_rng(1), config)
    result = simulate(data, np.zeros(120), config, adaptive=True)
    for window in range(120):
        sizes = data.size_kb[result.delivered_window == window]
        assert sizes.size == 1 or sizes.sum() <= config.paper.window_capacity_kb


def test_window_rate_does_not_change_the_order():
    # Rb is shared by every bundle in a window, so w4 shifts all scores equally.
    data = generate_traffic(np.random.default_rng(2), Config())
    weights = Config().paper.weights
    order = [np.argsort(-priority(data, rate, weights), kind="stable")[:50] for rate in (0.0, 1.0)]
    assert np.array_equal(*order)


def test_published_routing_results_lie_in_the_simulated_range():
    runs = monte_carlo(replace(Config(), runs=200))
    for name, published in {
        "fifo_delivery_ratio": 0.070,
        "adaptive_delivery_ratio": 0.222,
        "fifo_critical_latency": 60.67,
        "adaptive_critical_latency": 0.74,
    }.items():
        low, high = np.percentile(runs[name], [5, 95])
        assert low <= published <= high, name


def test_monte_carlo_is_repeatable():
    config = replace(Config(), runs=3)
    first, second = monte_carlo(config), monte_carlo(config)
    assert all(np.array_equal(first[k], second[k]) for k in first)


def test_link_budget():
    link = LinkBudget()
    assert slant_range_km(90) == pytest.approx(400)
    assert slant_range_km(10) > slant_range_km(45)
    # doubling the distance costs 6.02 dB and divides the rate by four
    assert link.received_dbm(400) - link.received_dbm(800) == pytest.approx(6.02, abs=0.01)
    assert link.data_rate_bps(400) / link.data_rate_bps(800) == pytest.approx(4)
