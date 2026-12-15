import numpy as np
import pytest
from marsdtn.anomaly import FLOOD, SPOOFED, Baseline, evaluate, inject_attacks, legitimate_stream
from marsdtn.bpsec import PRIMARY, SecurityError, derive_key, overhead_percent, protect, unprotect
from marsdtn.config import Config

MASTER = bytes(range(32))


def test_round_trip_and_exact_overhead():
    payload = b"cabin pressure 101.3 kPa"
    bundle = protect(MASTER, 3, 120, 8, payload)
    assert unprotect(MASTER, bundle, last_sequence=7) == (3, 8, payload)
    assert len(bundle) - len(payload) - PRIMARY.size == 100


def test_every_modified_byte_is_rejected():
    bundle = bytearray(protect(MASTER, 3, 120, 8, b"oxygen ok"))
    for position in range(len(bundle)):
        bundle[position] ^= 1
        with pytest.raises(SecurityError):
            unprotect(MASTER, bytes(bundle))
        bundle[position] ^= 1


def test_replay_and_truncation_are_rejected():
    bundle = protect(MASTER, 3, 120, 8, b"oxygen ok")
    with pytest.raises(SecurityError, match="stale"):
        unprotect(MASTER, bundle, last_sequence=8)
    with pytest.raises(SecurityError):
        unprotect(MASTER, bundle[:50])


def test_keys_differ_by_node_sol_and_purpose():
    keys = {derive_key(MASTER, n, s, p) for n in (1, 2) for s in (5, 6) for p in (b"bib", b"bcb")}
    assert len(keys) == 8


@pytest.mark.parametrize(
    ("kb", "percent", "tolerance"), [(1, 8.9, 0.05), (10, 1.0, 0.05), (2000, 0.005, 0.0005)]
)
def test_overhead_matches_the_paper(kb, percent, tolerance):
    assert overhead_percent(kb * 1024) == pytest.approx(percent, abs=tolerance)


def test_mad_baseline_resists_outliers():
    values = np.concatenate([np.random.default_rng(0).normal(0, 1, 1000), np.full(50, 1e6)])
    assert Baseline.fit(values).scale < 1.3


def test_attack_mix():
    rng, config = np.random.default_rng(0), Config()
    stream = inject_attacks(rng, legitimate_stream(rng, config, 2700), 300, config)
    assert stream.time.size == 3000
    assert np.all(np.diff(stream.time) >= 0)
    assert (stream.label == SPOOFED).sum() == (stream.label == FLOOD).sum() == 150


@pytest.mark.parametrize("intensity", [0.05, 0.30])
def test_detector_performance(intensity):
    rates = [evaluate(np.random.default_rng(s), Config(), intensity) for s in range(6)]
    detection, false_positive = np.mean(rates, axis=0)
    assert detection > 0.98
    assert false_positive < 0.07
