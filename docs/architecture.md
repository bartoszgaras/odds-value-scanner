# Architecture

![Architecture diagram](../assets/architecture.svg)

## Live pipeline

| Stage | Responsibility | Key techniques |
|---|---|---|
| **1.&nbsp;Ingest** | Reads 15 sources through dedicated adapters that emit one canonical market model | `asyncio`, REST polling, gRPC-web streams with a custom Protobuf decoder, WebSocket feeds, adaptive throttling |
| **2.&nbsp;Resolve** | Joins the same fixture across sources | Unicode normalisation, fuzzy matching on both teams, kick-off windows, one-to-one assignment, mirrored-fixture detection ([code](../odds_value/matching.py)) |
| **3.&nbsp;Price** | Estimates the fair probability of every outcome | power-method de-vigging, leave-one-out consensus, logit-space blending ([code](../odds_value/pricing.py)) |
| **4.&nbsp;Decide** | Turns a price gap into a sized signal | expected value after tax, independent confirmations, ML rating, live re-check, fractional Kelly |

Every candidate is journalled, not only the ones that trigger an alert. Market snapshots at fixed offsets until kick-off give the models a rich training set that also covers rejected candidates.

## Yield-driven scheduling

Each request usually returns a single fixture and every source has a rate limit, so the order of requests is an optimisation problem. The scheduler learns from the journal which competitions produce value, assigns each fixture a target refresh interval, and shortens it close to kick-off or after a price move. Capacity flows to where it pays off.

## Performance engineering

![Performance results](../assets/performance.svg)

- **Write-ahead logging** removes disk synchronisation from the hot path.
- **Single-core inference** eliminates thread contention between the models and the event loop.
- **Memoised de-vigging with an early exit** at floating-point convergence gives bit-identical results in a third of the time.

## Reliability

- **Automatic failover.** A standby server receives the database every 5 minutes, monitors the primary and takes over when it stops responding. The switchover was verified in a live drill.
- **Defence in depth for data.** Daily backups are replicated to a third location at a different provider and verified after upload.
- **Independent watchdogs.** Health checks run on separate machines, so an outage is reported even when the affected server cannot do it itself.
- **Safe releases.** Each version is tested, staged and checksum-verified on both servers, then activated in a low-traffic window, with an abort switch.
- **Data-quality monitoring.** Daily coverage checks per source and market catch silent parser degradation.
