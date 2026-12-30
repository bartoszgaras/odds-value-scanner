<p align="center"><img src="assets/banner.svg" alt="odds-value-scanner: a near-real-time pricing engine for sports markets" width="100%"></p>

<p align="center">
<a href="https://github.com/bartoszgaras/odds-value-scanner/actions/workflows/tests.yml"><img src="https://github.com/bartoszgaras/odds-value-scanner/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
<img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
<img src="https://img.shields.io/badge/asyncio-streaming%20I%2FO-338ced" alt="asyncio streaming I/O">
<img src="https://img.shields.io/badge/gRPC--web-Protobuf-00a888" alt="gRPC-web and Protobuf">
<img src="https://img.shields.io/badge/scikit--learn-gradient%20boosting-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn gradient boosting">
<img src="https://img.shields.io/badge/SQLite-WAL-003B57?logo=sqlite&logoColor=white" alt="SQLite in WAL mode">
</p>

A production system that ingests live odds from **15 sources**, reconstructs the fair probability behind every price and flags the moments when a single bookmaker is out of line with the market. It runs 24/7 on a 3-core ARM server, sweeps the entire football, basketball and tennis offer in about a minute, and retrains its own models twice a week.

This repository presents the design, the methodology and a self-contained extract of the core algorithms, runnable on simulated data. The production codebase (about 16,000 lines of Python) is private.

> **Live metrics.** Sample sizes, results and charts on this page are regenerated automatically from production data. Last refresh: **29 December 2026**, production release **1.0.32.1**.

## Highlights

- **Asynchronous streaming pipeline.** Concurrent collectors over REST, gRPC-web and WebSocket feed one event loop, with adaptive throttling per source and a scheduler that spends the request budget where value historically appears.
- **Calibrated probabilities.** Across 22,592 logged bets, the predicted edge falls inside the 90% confidence interval of the realised return in all six groups.
- **Machine learning with production-grade governance.** Gradient-boosted models with walk-forward validation, cluster bootstrap, permutation controls and automatic champion / challenger promotion.
- **High availability.** Incremental database replication every 5 minutes, automatic failover to a standby server, off-site backups and independent watchdogs.
- **Engineered for speed.** Profiling and targeted optimisation made the critical paths 3 to 46 times faster.

## Demo

<p align="center"><img src="assets/demo.gif" alt="Animated demo: simulated bookmaker prices, the fair price drawn as a line and the mispriced bar breaking through it" width="100%"></p>

The interactive version runs the pricing algorithm in the browser and shows the latest production metrics: [docs/index.html](docs/index.html), a single file with no libraries.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture diagram: ingest, resolve, price and decide stages with a learning loop and an operations layer" width="100%"></p>

Component-level description: [docs/architecture.md](docs/architecture.md)

## Quantitative core

**Margin removal.** Quoted odds $o_i$ contain the bookmaker's margin. The power method recovers fair probabilities by solving for the exponent $k$, which assigns proportionally more of the margin to outsiders, matching how bookmakers price:

```math
p_i = o_i^{-k}, \qquad \sum_i p_i = 1
```

**Fair price.** The baseline consensus is estimated leave-one-out, independently of the price under evaluation, and is then refined in logit space with fixed weights $w_b$ for the most informative sources $b$:

```math
\operatorname{logit}(p^{*}) = \operatorname{logit}(p) + \sum_b w_b \left[\operatorname{logit}(p_b) - \operatorname{logit}(p)\right]
```

**Signal and sizing.** Expected value is computed net of turnover tax $\tau$, and the stake follows a fractional Kelly criterion with fraction $\lambda$, bankroll $B$ and an odds-dependent cap:

```math
\mathrm{EV} = p^{*} o\,(1-\tau) - 1, \qquad s = \lambda B\,\frac{\mathrm{EV}}{o\,(1-\tau) - 1}
```

**Quality metric.** Performance is tracked with closing line value, which compares the price taken with the fair price at kick-off and reveals skill with far fewer observations than profit and loss.

## Results

<p align="center"><img src="assets/results.svg" alt="Predicted against realised return for six groups of bets, and AUC of the machine learning rating: 0.734 against 0.615" width="100%"></p>

- Bets with a predicted edge of 7 to 13% returned **+10.5%** before tax (3,658 logged bets, 90% CI +6% to +15%). The 1,188 bets logged after the pricing formula was frozen returned **+8.4%** (90% CI +0% to +16%).
- Live alerts beat the closing price by **+2.1% on average after a turnover tax of up to 12%** (139 alerts, sample still growing).
- The ML rating lifts AUC from 0.615 to **0.734** on the bets that matter most.

<p align="center"><img src="assets/performance.svg" alt="Performance work: database write 4.6 to 0.1 ms, model inference 89 to 4 ms, market evaluation 15.7 to 5.1 s" width="100%"></p>

<p align="center"><img src="assets/growth.svg" alt="Dataset growth: cumulative price changes and logged bets" width="100%"></p>

## Recent releases

- **1.0.35 (29 December 2026):** Combination engine: selections that are too weak on their own wait in an in-memory pool and are paired across fixtures once their joint expected value clears a bar set separately for each source. Both selections are re-priced on fresh data right before sending, and each group of related markets can be used only once. Production and historical replay share the same pairing code, so the backtest and live behaviour cannot drift apart. Criteria for keeping the feature were written down before any live data was collected.
- **1.0.29 to 1.0.32 (28 December 2026):** Pre-alert price check no longer waits for the slowest, rate-limited source, which cuts it from about 8 s to about 1 s when that source quotes the market. Alerts sent to the secondary channel go through the same fresh price check as the main one. Every release is replayed against the production journal before deployment, and any difference in decisions between the old and the new version has to be approved explicitly. Three market groups withdrawn after a study of price movement and results, with the conditions for bringing them back written down in advance.
- **1.0.28 (24 December 2026):** Edge-durability model deployed in shadow mode: it predicts whether the rest of the market is about to move towards the outlying price. New selection rule recorded live next to the production rules, with acceptance criteria written before any data was collected. Rating model retrained on every monitored source, with a promotion gate based on ranking quality and log loss. Team-statistics models retired after three independent tests showed no information beyond the market price.

Full history: [CHANGELOG.md](CHANGELOG.md)

## Technical skills applied

| Area | What the project uses |
|---|---|
| **Asynchronous programming** | concurrent `asyncio` collectors, long-lived streams, background task management, adaptive rate limiting with cool-down |
| **Protocols and data formats** | REST, gRPC-web with a lightweight custom Protobuf decoder, WebSocket, incremental stream parsing |
| **Numerical methods** | bisection root finding, logit-space blending, Poisson regression fitted with a purpose-built IRLS solver |
| **Statistics** | cluster bootstrap, permutation tests, calibration analysis, closing line value, fractional Kelly |
| **Machine learning** | gradient boosting, feature engineering, walk-forward validation, leakage control, shadow deployment, champion / challenger |
| **Entity resolution** | Unicode normalisation, fuzzy string matching, one-to-one assignment, mirrored-record detection |
| **Data engineering** | point-in-time feature snapshots, 3.6 million recorded price changes, SQLite in WAL mode, delta replication of live databases |
| **Performance** | profiling, memoisation, thread-pool control for inference, request scheduling driven by historical yield |
| **Reliability and DevOps** | Linux, systemd, automatic failover, off-site backups, watchdogs, staged checksum-verified releases |
| **Automation** | self-updating documentation: metrics exported nightly from production, text and SVG figures rebuilt from templates, published only after tests and content checks pass |
| **Visualisation** | hand-written SVG chart generator and an interactive Canvas demo, both without external libraries |
| **Quality assurance** | 109 test scripts with more than 1,400 checks, CI with GitHub Actions, daily data-coverage monitoring |

## Run it

```bash
pip install -r requirements.txt
python demo.py
python -m unittest discover -s tests -t .
```

The demo simulates 3,000 matches priced by 7 bookmakers with different reaction speeds, detects value, measures it against the closing price and puts a gradient-boosted model through the permutation control:

```text
signals            3,096 value bets on 1,590 of 3,000 fixtures, average stake 4.02
expected value     +8.8% at detection
closing line value +6.0% (90% CI +5.6% to +6.3%, bootstrap by fixture)
model              AUC 0.773 on later fixtures
permutation test   passed, shuffled targets reach 0.502 on average, 0.636 at best
```

| Module | Contents |
|---|---|
| [`odds_value/pricing.py`](odds_value/pricing.py) | power-method de-vigging, leave-one-out consensus, expected value after tax, fractional Kelly |
| [`odds_value/matching.py`](odds_value/matching.py) | cross-source entity resolution with mirrored-fixture detection |
| [`odds_value/evaluation.py`](odds_value/evaluation.py) | closing line value, cluster bootstrap, walk-forward splits, permutation control |
| [`docs/models.md`](docs/models.md) | model portfolio and validation protocol |

## About

Designed, directed and operated by **Bartosz Garaś**. I set the goals and rules, approve every model and release, and run the system in production. The code was written with an AI coding assistant (Claude) under my direction, in a workflow built on written specifications, regression tests and acceptance criteria.

The system is analytical: it covers pre-match prices only, respects source limits and places no bets by itself.
