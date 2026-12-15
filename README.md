# mars-dtn-secure-routing

Monte Carlo simulation of a delay-tolerant network between Mars surface nodes and orbiters, with priority routing, BPSec-style protection and anomaly detection.

[![CI](https://github.com/MuradGaramollayev/mars-dtn-secure-routing/actions/workflows/ci.yml/badge.svg)](https://github.com/MuradGaramollayev/mars-dtn-secure-routing/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

This repository accompanies the paper *"Autonomous Delay-Tolerant Networking Architecture for Surface-to-Orbit Communication in Future Mars Missions"* (M. Garamollayev, A. Ibrahimova, H. Dadashzade), presented orally at the 77th International Astronautical Congress, Antalya, 2026 (IAC-26,B2,5,6,x108085).

## Results

Paper values come from Section 4. The other values come from this code: `python -m marsdtn.reproduce`, seed 2026, 500 routing runs and 40 detector samples per point. Intervals cover the central 90 % of the runs.

| Quantity | Paper | This code |
|---|---|---|
| Delivered bundles, FIFO | 7.0 % | 7.0 % (6.7 to 7.5) |
| Delivered bundles, priority score | 22.2 % | 21.2 % (19.9 to 22.7) |
| Critical-telemetry latency, FIFO | 60.67 windows | 58.9 windows (46.8 to 71.8) |
| Critical-telemetry latency, priority score | 0.74 windows | 0.66 windows (0.48 to 0.99) |
| BPSec overhead per bundle | 100 B (52 B BIB + 48 B BCB) | 100 B, checked on real bundles |
| BPSec overhead at 1 KB, 10 KB, 2000 KB | 8.9 %, ~1 %, ~0.005 % | 8.9 %, 0.97 %, 0.0049 % |
| Attack detection rate, 5 to 30 % malicious traffic | above 99 % | 98.9 to 99.0 % |
| False-positive rate | 4 to 5 % | 4.9 to 5.0 % |

All four published routing values lie inside the simulated 90 % range. The detection rate comes out slightly below the published one. Some parameters are not given in the paper and had to be chosen; see [Assumptions](#assumptions).

![Delivery ratio and critical latency](docs/figures/routing.png)

## The idea

A contact window between a rover and an orbiter is short and carries little data. With first-in, first-out sending, a large science image blocks small life-support messages behind it. The paper gives every bundle a score and sends the highest first:

```
Priority = 0.4*Criticality + 0.3*Energy + 0.2*(1/PredictedLatency) + 0.1*Rb
```

```mermaid
flowchart LR
    H[Habitats and<br/>science nodes] --> R[Relay rovers]
    R --> O[Orbital gateways]
    O --> E[Earth]
    subgraph Node[At every node]
        S[Store bundle] --> P[Priority score]
        P --> B[BIB + BCB]
        B --> F[Forward in window]
        L[Link budget] --> P
    end
    O -.-> D[Z-score anomaly detector]
```

## What is in the code

| Module | Paper section | Content |
|---|---|---|
| `linkbudget.py` | 3.2 | Received power, data rate Rb, slant range |
| `routing.py` | 3.3, 4.2 | Traffic model, FIFO and priority routing, Monte Carlo |
| `bpsec.py` | 3.4, 4.3 | HMAC-SHA-256 and AES-GCM protection, per-node and per-sol keys, replay check |
| `anomaly.py` | 3.4, 4.4 | Traffic with spoofing and flooding, z-score detector |
| `matlab/` | 3.3 to 4.4 | The same experiments in MATLAB, without toolboxes |

## Quick start

```bash
pip install -e ".[dev]"
python -m marsdtn.reproduce     # all results and figures
pytest
```

In MATLAB or GNU Octave:

```matlab
cd matlab
run_all        % results and figures
run_tests
```

CI runs the MATLAB files with GNU Octave. Python and MATLAB use different random streams, so their values agree statistically, not digit by digit.

## Assumptions

Table 2 of the paper fixes the number and size of bundles, the capacity and number of windows, the weights and the detection threshold. These points are open in the paper and were chosen here:

| Point | Choice | Effect |
|---|---|---|
| Science bundles up to 2000 KB, windows of 800 KB | A bundle larger than one window uses one complete window | Reading Algorithm 1 literally, such bundles are never sent. That gives 12.4 % (FIFO) and 23.3 % (priority) instead of 7.0 % and 21.2 % |
| Node energy | 10 nodes, uniform from 20 to 100 % | Sets how often urgent science data overtakes telemetry from a low-battery node |
| Detector listing | The paper describes Algorithm 2 in words. This version uses the median and MAD of sending gap, bundle size and sequence step for each node | Determines the false-positive rate |
| Flooding attack | Bursts of 100 bundles, 0.2 s apart on average | The first bundle of a burst looks normal, so short bursts are harder to catch |

The oversize rule and the burst length were selected because they bring the simulation close to the published values. The dependence on burst length at 20 % malicious traffic:

| Bundles per burst | 10 | 25 | 50 | 100 |
|---|---|---|---|---|
| Detection rate | 94.7 % | 97.6 % | 98.5 % | 99.0 % |

![Detection and false positives](docs/figures/anomaly_detection.png)

## Limitations

- This is a simulation with synthetic traffic. Nothing has been tested on flight hardware or in an analog mission.
- The bundle format is simplified and does not interoperate with real BPv7 or BPSec implementations.
- Contact windows have a fixed capacity. The link budget produces Rb for the score, but Rb is equal for all bundles in one window, so the fourth term does not change the order within a window.
- The weights are fixed. There is no learning.
- All bundles wait at time zero. New arrivals are not modelled.
- An attacker who follows the normal size, rate and sequence of a node is not detected by the z-score module.

## Project status and history

The code was written in December 2026 from the published paper, as a reference implementation. It is not the original script behind the paper's figures. An AI coding assistant was used, as the commit trailers show. The paper is copyrighted by the IAF and is not included.

## Citation

See [CITATION.cff](CITATION.cff).

## License

[MIT](LICENSE)
