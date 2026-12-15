# AlphaAudit study report

**When does timing risk beat simply holding less of it?**

Decisions from 2008-01-31 to 2026-10-30 (226 months). 9 strategies, each compared with its own control after costs.

## Verdict

7 of 9 strategies passed the pre-registered test: hmm_overlay, jump_overlay, trend_overlay, volrule_overlay, voltarget_trailing, voltarget_ewma, voltarget_har.

Of the timing rules that passed, 0 still pass when any single crisis is deleted. Read every pass together with that section.

| strategy           | verdict                      | adjusted p |
| ------------------ | ---------------------------- | ---------- |
| hmm_overlay        | protects beyond holding less | 0.044      |
| jump_overlay       | protects beyond holding less | 0.044      |
| trend_overlay      | protects beyond holding less | 0.044      |
| volrule_overlay    | protects beyond holding less | 0.044      |
| voltarget_trailing | protects beyond holding less | 0.044      |
| voltarget_ewma     | protects beyond holding less | 0.044      |
| voltarget_har      | protects beyond holding less | 0.044      |
| ml_ridge           | no better than control       | 0.958      |
| ml_gbm             | no better than control       | 0.800      |

![effects](effects.png)

## Performance against controls

| strategy           | sharpe | control sharpe | max drawdown | control drawdown | ann return | control return | turnover |
| ------------------ | ------ | -------------- | ------------ | ---------------- | ---------- | -------------- | -------- |
| hmm_overlay        | 0.84   | 0.72           | -14.3%       | -23.5%           | 7.3%       | 7.1%           | 1.20     |
| jump_overlay       | 0.79   | 0.72           | -20.5%       | -26.2%           | 8.0%       | 7.8%           | 0.40     |
| trend_overlay      | 0.75   | 0.72           | -16.2%       | -24.9%           | 7.0%       | 7.4%           | 0.99     |
| volrule_overlay    | 0.85   | 0.72           | -16.4%       | -24.9%           | 7.9%       | 7.4%           | 0.94     |
| voltarget_trailing | 0.80   | 0.72           | -12.3%       | -23.1%           | 6.8%       | 7.0%           | 0.87     |
| voltarget_ewma     | 0.81   | 0.72           | -13.0%       | -23.3%           | 6.8%       | 7.0%           | 1.20     |
| voltarget_har      | 0.80   | 0.72           | -15.9%       | -22.6%           | 6.6%       | 6.8%           | 1.45     |
| ml_ridge           | 0.58   | 0.58           | -21.6%       | -19.6%           | 5.9%       | 5.8%           | 3.22     |
| ml_gbm             | 0.52   | 0.58           | -20.3%       | -19.6%           | 5.5%       | 5.8%           | 4.74     |

![drawdowns](drawdowns.png)

## Does it rest on one crisis?

| strategy           | without                 | drawdown saved | p value | survives |
| ------------------ | ----------------------- | -------------- | ------- | -------- |
| hmm_overlay        | Inflation bear market   | 9.6%           | 0.010   | False    |
| jump_overlay       | Global financial crisis | -0.5%          | 0.228   | False    |
| trend_overlay      | Global financial crisis | 2.7%           | 0.106   | False    |
| volrule_overlay    | Global financial crisis | 4.0%           | 0.026   | False    |
| voltarget_trailing | Global financial crisis | 5.1%           | 0.032   | False    |
| voltarget_ewma     | Global financial crisis | 5.3%           | 0.026   | False    |
| voltarget_har      | Inflation bear market   | 7.0%           | 0.026   | False    |

Each timing rule is tested again with one episode deleted at a time; the most damaging removal is shown. Survives means the p-value still clears the level divided by the number of strategies. This check was added after the first results were seen.

## Where the return came from

| strategy           | static mix | exposure timing | selection | costs  |
| ------------------ | ---------- | --------------- | --------- | ------ |
| hmm_overlay        | +7.19%     | +0.20%          | +0.00%    | -0.12% |
| jump_overlay       | +7.93%     | +0.20%          | +0.00%    | -0.04% |
| trend_overlay      | +7.57%     | -0.43%          | +0.00%    | -0.10% |
| volrule_overlay    | +7.58%     | +0.41%          | +0.00%    | -0.09% |
| voltarget_trailing | +7.08%     | -0.16%          | -0.00%    | -0.09% |
| voltarget_ewma     | +7.13%     | -0.20%          | +0.00%    | -0.12% |
| voltarget_har      | +6.95%     | -0.18%          | +0.00%    | -0.14% |
| ml_ridge           | +6.15%     | -0.00%          | +0.20%    | -0.32% |
| ml_gbm             | +6.13%     | -0.00%          | +0.07%    | -0.47% |

Arithmetic annual contributions that add to the mean net return. Exposure timing is what changing the amount invested earned or cost.

## Crisis scorecard

| episode                 | strategy           | return | control return |
| ----------------------- | ------------------ | ------ | -------------- |
| Global financial crisis | hmm_overlay        | -10.9% | -18.7%         |
| Global financial crisis | jump_overlay       | -10.9% | -21.1%         |
| Global financial crisis | trend_overlay      | -10.9% | -20.0%         |
| Global financial crisis | volrule_overlay    | -13.1% | -20.0%         |
| Global financial crisis | voltarget_trailing | -9.6%  | -18.4%         |
| Global financial crisis | voltarget_ewma     | -10.4% | -18.5%         |
| Global financial crisis | voltarget_har      | -13.1% | -18.0%         |
| Global financial crisis | ml_ridge           | -1.5%  | -2.3%          |
| Global financial crisis | ml_gbm             | -2.3%  | -2.3%          |
| Euro debt crisis        | hmm_overlay        | -1.3%  | -0.0%          |
| Euro debt crisis        | jump_overlay       | -1.3%  | -0.1%          |
| Euro debt crisis        | trend_overlay      | -1.3%  | -0.0%          |
| Euro debt crisis        | volrule_overlay    | -1.3%  | -0.0%          |
| Euro debt crisis        | voltarget_trailing | -1.6%  | -0.0%          |
| Euro debt crisis        | voltarget_ewma     | -1.0%  | -0.0%          |
| Euro debt crisis        | voltarget_har      | -0.5%  | -0.0%          |
| Euro debt crisis        | ml_ridge           | 3.0%   | 3.2%           |
| Euro debt crisis        | ml_gbm             | 3.8%   | 3.2%           |
| China slowdown          | hmm_overlay        | -2.5%  | -0.2%          |
| China slowdown          | jump_overlay       | -0.2%  | -0.2%          |
| China slowdown          | trend_overlay      | -2.5%  | -0.2%          |
| China slowdown          | volrule_overlay    | -2.5%  | -0.2%          |
| China slowdown          | voltarget_trailing | -1.7%  | -0.1%          |
| China slowdown          | voltarget_ewma     | -1.7%  | -0.2%          |
| China slowdown          | voltarget_har      | -1.3%  | -0.1%          |
| China slowdown          | ml_ridge           | -2.7%  | -3.1%          |
| China slowdown          | ml_gbm             | -3.6%  | -3.1%          |
| Late 2018 sell-off      | hmm_overlay        | -1.1%  | -2.1%          |
| Late 2018 sell-off      | jump_overlay       | -2.6%  | -2.4%          |
| Late 2018 sell-off      | trend_overlay      | -3.4%  | -2.3%          |
| Late 2018 sell-off      | volrule_overlay    | -3.4%  | -2.3%          |
| Late 2018 sell-off      | voltarget_trailing | -1.4%  | -2.1%          |
| Late 2018 sell-off      | voltarget_ewma     | -1.5%  | -2.1%          |
| Late 2018 sell-off      | voltarget_har      | -1.5%  | -2.0%          |
| Late 2018 sell-off      | ml_ridge           | 0.0%   | -0.6%          |
| Late 2018 sell-off      | ml_gbm             | 0.2%   | -0.6%          |
| Pandemic crash          | hmm_overlay        | -6.5%  | -7.8%          |
| Pandemic crash          | jump_overlay       | -9.4%  | -8.9%          |
| Pandemic crash          | trend_overlay      | -6.5%  | -8.4%          |
| Pandemic crash          | volrule_overlay    | -6.5%  | -8.4%          |
| Pandemic crash          | voltarget_trailing | -8.2%  | -7.7%          |
| Pandemic crash          | voltarget_ewma     | -6.5%  | -7.8%          |
| Pandemic crash          | voltarget_har      | -6.0%  | -7.5%          |
| Pandemic crash          | ml_ridge           | -3.6%  | -7.3%          |
| Pandemic crash          | ml_gbm             | -4.7%  | -7.3%          |
| Inflation bear market   | hmm_overlay        | -8.2%  | -14.3%         |
| Inflation bear market   | jump_overlay       | -17.1% | -16.2%         |
| Inflation bear market   | trend_overlay      | -14.3% | -15.2%         |
| Inflation bear market   | volrule_overlay    | -13.0% | -15.3%         |
| Inflation bear market   | voltarget_trailing | -10.4% | -14.0%         |
| Inflation bear market   | voltarget_ewma     | -10.6% | -14.1%         |
| Inflation bear market   | voltarget_har      | -10.1% | -13.7%         |
| Inflation bear market   | ml_ridge           | -18.2% | -18.1%         |
| Inflation bear market   | ml_gbm             | -17.3% | -18.1%         |

## How good would a timer need to be?

| accuracy | pass rate | median percentile |
| -------- | --------- | ----------------- |
| 0.00     | 0%        | 47%               |
| 0.25     | 9%        | 80%               |
| 0.50     | 39%       | 99%               |
| 0.75     | 72%       | 100%              |
| 1.00     | 100%      | 100%              |

Simulated timers are told the worst fifth of months with the stated accuracy and judged by the same test as the real rules. A low pass rate means this sample cannot distinguish that much skill from luck.

![frontier](frontier.png)

## Specification curve

Across 55 variants, 98% saved drawdown and 96% added Sharpe ratio against their controls. Superior predictive ability test on mean return: p = 0.592. Probability of backtest overfitting: 87%.

![speccurve](speccurve.png)

## Alternate histories

| strategy           | drawdown saved | sharpe diff | helps drawdown | helps sharpe | histories |
| ------------------ | -------------- | ----------- | -------------- | ------------ | --------- |
| hmm_overlay        | +4.3%          | -0.003      | 87%            | 50%          | 100       |
| jump_overlay       | +1.7%          | -0.011      | 54%            | 39%          | 100       |
| trend_overlay      | +3.4%          | -0.001      | 78%            | 45%          | 100       |
| volrule_overlay    | +3.2%          | +0.011      | 73%            | 56%          | 100       |
| voltarget_ewma     | +4.1%          | -0.001      | 86%            | 54%          | 100       |
| voltarget_har      | +3.2%          | +0.002      | 87%            | 52%          | 100       |
| voltarget_trailing | +3.7%          | -0.019      | 82%            | 40%          | 100       |

Each rule rerun on histories assembled from year-long blocks of real days. Block resampling breaks longer cycles.

## Overfitting and look-ahead

Superior predictive ability test across the pre-registered strategies: p = 0.669. Probability of backtest overfitting: 80%.

| strategy           | deflated sharpe | leak    |
| ------------------ | --------------- | ------- |
| hmm_overlay        | 0.997           | 0.0e+00 |
| jump_overlay       | 0.993           | 0.0e+00 |
| trend_overlay      | 0.990           | 0.0e+00 |
| volrule_overlay    | 0.997           | 0.0e+00 |
| voltarget_trailing | 0.994           | 0.0e+00 |
| voltarget_ewma     | 0.995           | 0.0e+00 |
| voltarget_har      | 0.994           | 0.0e+00 |
| ml_ridge           | 0.956           | 0.0e+00 |
| ml_gbm             | 0.933           | 0.0e+00 |

Leak is the largest weight change after deleting later data. A causal strategy scores zero.

## Forecast skill

| model | r2 oos  | mean ic | observations |
| ----- | ------- | ------- | ------------ |
| ridge | -0.0627 | -0.014  | 1731         |
| gbm   | -0.0185 | -0.037  | 1731         |

| model    | qlike  | months |
| -------- | ------ | ------ |
| trailing | 0.5884 | 226    |
| ewma     | 0.4423 | 226    |
| har      | 0.3759 | 226    |

Return forecasts are scored against the historical mean. Volatility forecasts are scored by QLIKE, where lower is better.

## Could a real return signal have been found?

| planted r2 | model | r2 oos  | mean ic | sharpe diff | forecast detected | portfolio detected | trials |
| ---------- | ----- | ------- | ------- | ----------- | ----------------- | ------------------ | ------ |
| 0.00       | gbm   | -0.0191 | -0.003  | -0.053      | 5%                | 0%                 | 100    |
| 0.00       | ridge | -0.0145 | -0.008  | -0.040      | 3%                | 0%                 | 100    |
| 0.01       | gbm   | -0.0107 | 0.023   | +0.010      | 26%               | 9%                 | 100    |
| 0.01       | ridge | -0.0041 | 0.037   | +0.045      | 33%               | 25%                | 100    |
| 0.03       | gbm   | 0.0078  | 0.084   | +0.131      | 69%               | 77%                | 100    |
| 0.03       | ridge | 0.0157  | 0.109   | +0.169      | 87%               | 92%                | 100    |
| 0.10       | gbm   | 0.0751  | 0.239   | +0.385      | 100%              | 100%               | 100    |
| 0.10       | ridge | 0.0845  | 0.258   | +0.414      | 100%              | 100%               | 100    |

Synthetic histories with a signal of known strength, run through the same forecasters. A planted R2 of zero is the placebo.

![power](power.png)

## Reading these results

Intervals come from a stationary bootstrap. Timing claims are tested by shifting the exposure path in time, which keeps average exposure and persistence. Matched controls use hindsight and are diagnostics, not tradable portfolios. The data are retrospective vendor prices. Nothing here is investment advice.
