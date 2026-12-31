# Models and validation

## Validation protocol

New models follow a fixed protocol before they may influence a decision:

| Step | Purpose |
|---|---|
| Point-in-time features | each example is rebuilt exactly as it looked at the moment of detection, which protects against look-ahead bias |
| Walk-forward validation | training uses only fixtures that started before the test window |
| Permutation control | the model must clearly beat the same architecture trained on shuffled targets |
| Cluster bootstrap | confidence intervals resample whole fixtures, because bets on one fixture are correlated |
| Strong baseline | candidates compete with the market price, one of the most efficient predictors available |
| Pre-registered criteria | acceptance thresholds are fixed before the data is collected |
| Shadow deployment | the model scores live traffic without affecting it until it meets the criteria |
| Champion / challenger | twice a week a retrained model replaces the current one only if it is better on unseen fixtures |

Reference implementations: [evaluation.py](../odds_value/evaluation.py)

## Model portfolio

| Model | Task | Method | Performance | Status |
|---|---|---|---|---|
| **Bet rating** | probability that a price beats the closing line | gradient boosting, 18 features | AUC 0.737 on 66,000 bets; 0.726 on higher-value bets against 0.608 for the baseline | in production, scales the stake |
| **Refined fair price** | true outcome probability | logit-space blend | log loss 0.6465 → 0.6383 on new data, calibration below | in production |
| **Closing price forecast** | movement of the fair price until kick-off | gradient boosting regression on logits, 39 features | AUC 0.765 against 0.701 for the refined price and 0.647 for the permutation control | shadow mode |
| **Edge durability** | will the edge survive the next hour? | gradient boosting | AUC 0.78 against 0.65 for a lookup-table baseline | shadow mode |
| **Team statistics** | distribution of corners, shots, fouls and cards | Poisson regression with a purpose-built IRLS solver, time-decayed team strength, 80,433 fixtures | 3 to 19% more accurate than the league average | research complete, market prices preferred for live use |

## Calibration

![Predicted against realised return](../assets/results.svg)

The left panel compares the edge predicted at detection with the return before tax on 23,331 settled bets from the journal. The prediction lies within the 90% interval in all six groups. The refined price needs both sides of a market, so one-sided player props are outside its scope and not included.

## Evidence-driven decisions

Research on 56,581 fixtures with closing odds tested whether the market systematically misprices particular teams or leagues, and learned bookmaker weights were benchmarked against the logit blend. In both cases the simpler solution won. Keeping only components with proven incremental value keeps the production stack fast, explainable and easy to maintain.
