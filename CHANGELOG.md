# Changelog

Main changes in the production system. Minor fixes and rule updates are omitted.

## 1.0.35 (29 December 2026)

- Combination engine: selections that are too weak on their own wait in an in-memory pool and are paired across fixtures once their joint expected value clears a bar set separately for each source
- Both selections are re-priced on fresh data right before sending, and each group of related markets can be used only once
- Production and historical replay share the same pairing code, so the backtest and live behaviour cannot drift apart
- Criteria for keeping the feature were written down before any live data was collected

## 1.0.29 to 1.0.32 (28 December 2026)

- Pre-alert price check no longer waits for the slowest, rate-limited source, which cuts it from about 8 s to about 1 s when that source quotes the market
- Alerts sent to the secondary channel go through the same fresh price check as the main one
- Every release is replayed against the production journal before deployment, and any difference in decisions between the old and the new version has to be approved explicitly
- Three market groups withdrawn after a study of price movement and results, with the conditions for bringing them back written down in advance

## 1.0.28 (24 December 2026)

- Edge-durability model deployed in shadow mode: it predicts whether the rest of the market is about to move towards the outlying price
- New selection rule recorded live next to the production rules, with acceptance criteria written before any data was collected
- Rating model retrained on every monitored source, with a promotion gate based on ranking quality and log loss
- Team-statistics models retired after three independent tests showed no information beyond the market price

## 1.0.27 (24 December 2026)

- Fixtures listed with home and away swapped are detected again immediately before every alert, which closes a race condition in the matching layer

## 1.0.26 (21 December 2026)

- Closing-price forecasting model deployed in shadow mode, scoring live traffic next to the production rating
- Model inference moved to single-core execution, which removed latency spikes from the event loop

## 1.0.25 (20 December 2026)

- Refined logit-space fair price now drives stake sizing
- Write-ahead logging cut the time of a database write from 4.6 ms to 0.1 ms
- Team-name knowledge base merges fixtures that were split across sources

## 1.0.23 and 1.0.24 (18 December 2026)

- Main football market consumed from a long-lived gRPC-web stream instead of polling
- Bulk retrieval of whole market types, with the saved request budget moved to high-yield markets

## 1.0.22 (17 December 2026)

- Yield-driven scheduler ranks fixtures by the value their competitions have produced
- Only fixtures with changed prices are re-evaluated

## Infrastructure (9 December 2026)

- Standby server with automatic failover, verified in a live switchover drill
- Main server scaled to 3 ARM cores and 18 GB of memory

## 1.0.12 (2 December 2026)

- Machine learning rating integrated into alerts and stake sizing

## Data platform (26 November 2026)

- Full price-change history and point-in-time market snapshots, the foundation of every model
- Memoised margin removal made a full market evaluation three times faster
