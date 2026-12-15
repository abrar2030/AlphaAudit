# Methodology

## Timing and costs

A weight set at the last trading day of a month earns the following month's return. Weights drift with prices, and each rebalance pays the configured cost on the sum of absolute changes. Unallocated capital earns the 13 week bill yield.

## Signals are causal

The hidden Markov and jump models are refit on expanding windows and read forward only. Forecasters train on targets already realised at the decision date, and hold the untilted portfolio until they have enough history for a first forecast. The leakage test rebuilds every strategy on truncated data and requires identical weights.

## Circular shift test

The strategy's exposure path is rotated in time by every offset of at least a year. Each rotation keeps the average exposure, its persistence and the composition of the portfolio, and breaks the link with the market. The p-value is the share of rotations with at least as shallow a drawdown as the real path. With roughly 200 rotations the smallest attainable p-value is about 0.005.

## Multiple testing

Holm adjusted p-values decide the verdicts. The report also gives Hansen's superior predictive ability test, the probability of backtest overfitting by combinatorially symmetric cross-validation, and each strategy's deflated Sharpe ratio.

## Power

The power command generates histories in which each asset's own last month explains a chosen share of its next month, then runs the same forecasters. It shows how strong a signal must be before this sample length can find it. It measures power for forecasting, not for the timing test.

## Limits

One stressed exposure level, one base portfolio and about nineteen years of monthly evaluation. Vendor adjusted prices are restated after dividends. Parameters were chosen as conventional values and not tuned on results.
