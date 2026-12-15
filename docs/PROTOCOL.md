# Study protocol

Written before the first run of this code. The numbers live in `code/alphaaudit/configs/study.toml`.

## Question

When does timing risk beat simply holding less of it?

## Candidates

Four stress overlays on a 60/40 portfolio (hidden Markov model, statistical jump model, moving average trend, volatility threshold), three volatility targeting rules (trailing, exponentially weighted, HAR) and two return forecasters (ridge, gradient boosting). All nine count as trials.

## Controls

- Overlays and volatility targeting: a constant mix with the same average exposure.
- Return forecasters: the same inverse volatility portfolio without the forecast.

## Primary tests

- Timing rules: maximum drawdown saved against the control, with a circular shift p-value.
- Forecasters: Sharpe ratio gained against the control, with a stationary bootstrap p-value.

Holm's correction is applied across all nine at the 5% level. A timing rule also fails if its Sharpe ratio is more than 0.10 below its control. Any strategy whose weights change when later data are deleted is rejected.

## Amendments after the first run

These were made after results had been seen, so they are exploratory and change no pre-registered verdict.

- Added the single crisis removal test.
- Forecast R2 is now averaged over assets. The pooled version was dominated by the two most volatile assets.
- The power study plants a signal specific to each asset. The first version planted one shared signal, which a portfolio that tilts between assets cannot use.
- Forecasters hold the untilted portfolio until their first forecast, which the first run required in order to complete.

## What this is not

The data are retrospective, and earlier exploratory work on a similar stress overlay had been seen when this protocol was written. Treat in-sample passes as hypotheses. Confirmation comes only from months after the freeze record.

## Freeze record

The freeze record was re-hashed once, on 2026-12-15, after the source files were reorganised into subpackages. Each file covered by the hash was compared with its earlier version after mapping import paths: the code was identical apart from import lines, and the specification file was byte for byte the same. No months had arrived after the freeze, so nothing was scored under either hash. The earlier hash is kept in `results/freeze.json`.
