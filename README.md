# AlphaAudit

[![cicd](https://github.com/abrar2030/AlphaAudit/actions/workflows/cicd.yml/badge.svg)](https://github.com/abrar2030/AlphaAudit/actions/workflows/cicd.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)

**Test whether a strategy does more than hold less risk.**

A strategy that shrinks drawdowns may simply hold more cash. AlphaAudit compares each strategy with a control that holds the same risk without the timing, shifts its exposure in time to see whether the dates mattered, checks it for look-ahead, and corrects for the number of things you tried. It ships with nine built-in strategies and audits your own.

![Drawdown saved and Sharpe ratio gained against each control, with 95% intervals](results/effects.png)

This is research software, not investment advice. It does not place trades.

## Table of Contents

- [Overview](#overview)
- [Headline Results](#headline-results)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Capabilities](#capabilities)
- [Technology Stack](#technology-stack)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Commands](#commands)
- [Built-in Strategies](#built-in-strategies)
- [Verdicts](#verdicts)
- [Statistical Methods](#statistical-methods)
- [Audit Your Own Strategy](#audit-your-own-strategy)
- [Configuration](#configuration)
- [Data](#data)
- [Outputs](#outputs)
- [Freeze and Holdout](#freeze-and-holdout)
- [Scripts](#scripts)
- [Testing and Development](#testing-and-development)
- [CI/CD Pipeline](#cicd-pipeline)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Glossary](#glossary)
- [Documentation](#documentation)
- [Contributing and Security](#contributing-and-security)
- [License](#license)

## Overview

| Topic    | Summary                                                                                    |
| -------- | ------------------------------------------------------------------------------------------ |
| Question | When does timing risk beat simply holding less of it?                                      |
| Universe | SPY, EFA, TLT, IEF, HYG, GLD, DBC, BTC-USD and ETH-USD                                     |
| Rules    | Four stress overlays, three volatility targeting rules and two return forecasters          |
| Cadence  | Monthly decisions, evaluated from January 2008, after costs                                |
| Protocol | Written before the first run ([docs/PROTOCOL.md](docs/PROTOCOL.md)), with a frozen holdout |

## Headline Results

From the committed run: 226 monthly decisions, 2008-01-31 to 2026-10-30. The full report is in [results/report.md](results/report.md).

- All seven timing and risk rules pass the pre-registered test, with a Holm adjusted p-value of 0.044 each.
- **None of the seven still passes when any single crisis is deleted.** Read every pass with that in mind.
- Neither forecaster beats its control. Both have negative out-of-sample R2 and rank IC.
- Across 100 alternate histories, the timing and risk rules saved drawdown in 54% to 87% of cases, and raised the Sharpe ratio in 39% to 56%.
- No months have yet arrived after the freeze, so there is no confirmatory evidence.

| Strategy             | Sharpe (control) | Max drawdown (control) | Verdict                      |
| -------------------- | ---------------- | ---------------------- | ---------------------------- |
| `hmm_overlay`        | 0.84 (0.72)      | -14.3% (-23.5%)        | protects beyond holding less |
| `jump_overlay`       | 0.79 (0.72)      | -20.5% (-26.2%)        | protects beyond holding less |
| `trend_overlay`      | 0.75 (0.72)      | -16.2% (-24.9%)        | protects beyond holding less |
| `volrule_overlay`    | 0.85 (0.72)      | -16.4% (-24.9%)        | protects beyond holding less |
| `voltarget_trailing` | 0.80 (0.72)      | -12.3% (-23.1%)        | protects beyond holding less |
| `voltarget_ewma`     | 0.81 (0.72)      | -13.0% (-23.3%)        | protects beyond holding less |
| `voltarget_har`      | 0.80 (0.72)      | -15.9% (-22.6%)        | protects beyond holding less |
| `ml_ridge`           | 0.58 (0.58)      | -21.6% (-19.6%)        | no better than control       |
| `ml_gbm`             | 0.52 (0.58)      | -20.3% (-19.6%)        | no better than control       |

## Architecture

```mermaid
flowchart LR
    yahoo["Yahoo Finance or cache"] --> panel["data: validated daily panel"]
    spec["configs/study.toml"] --> study
    panel --> signals["signals: regimes, volatility, returns"]
    signals --> core["core: strategies and backtest"]
    core --> audit["audit and stats: controls, tests, corrections"]
    audit --> study["pipeline: study"]
    study --> report["results: tables, figures, report"]
    research["research: frontier and specification curve"] --> study
    synthetic["synthetic panels"] --> power["research: power"]
    panel --> histories["research: alternate histories"]
    power --> report
    histories --> report
```

## Project Structure

Only the README, licence and packaging file sit at the top level, apart from hidden tool files (`.gitignore`, `.gitattributes`, `.editorconfig`) that must live there.

| Path                                     | Content                                                                                  |
| ---------------------------------------- | ---------------------------------------------------------------------------------------- |
| `README.md`, `LICENSE`, `pyproject.toml` | Overview, licence, package metadata and tool settings                                    |
| `code/alphaaudit/`                       | The Python package; its top level holds only `__init__.py`, `__main__.py` and `py.typed` |
| `code/alphaaudit/core/`                  | Backtest engine, metrics, settings loader, strategy library                              |
| `code/alphaaudit/configs/study.toml`     | The pre-registered specification                                                         |
| `code/alphaaudit/data/`                  | Download, cache, validation, synthetic panels                                            |
| `code/alphaaudit/signals/`               | Regime, volatility and return signals                                                    |
| `code/alphaaudit/audit/`                 | Control, leakage, attribution, episodes, crisis removal                                  |
| `code/alphaaudit/stats/`                 | Bootstrap, timing test, multiple testing                                                 |
| `code/alphaaudit/research/`              | Frontier, specification curve, histories, power                                          |
| `code/alphaaudit/pipeline/`              | Study, freeze record, report                                                             |
| `code/alphaaudit/cli/`                   | Command line interface                                                                   |
| `code/tests/`                            | Unit and end-to-end tests                                                                |
| `scripts/`                               | Setup, checks, full study, holdout update, verification, Docker, release, cleanup        |
| `docs/`                                  | Protocol, methodology, contributing guide, security policy                               |
| `infrastructure/`                        | Dockerfile, Makefile, pinned requirements, pre-commit config                             |
| `data/raw/`                              | Price cache ([data guide](data/README.md))                                               |
| `results/`                               | Study output                                                                             |
| `.github/`                               | CI/CD workflow and [its documentation](.github/readme/README.md)                         |

## Capabilities

| Capability          | What it answers                                                     | Where, under `code/alphaaudit/` |
| ------------------- | ------------------------------------------------------------------- | ------------------------------- |
| Matched control     | Is it better than holding the same average exposure?                | `audit/engine.py`               |
| Circular shift test | Did the dates matter, or only the amount of cash?                   | `stats/timing.py`               |
| Truncation test     | Do weights change when later data are deleted?                      | `audit/leakage.py`              |
| Return attribution  | How much came from the average mix, timing, selection and costs?    | `audit/attribution.py`          |
| Crisis removal      | Does the result survive deleting any single crisis?                 | `audit/dependence.py`           |
| Multiple testing    | Would the best of many rules look this good by chance?              | `stats/multiple.py`             |
| Skill frontier      | How accurate must a timer be before this data could tell?           | `research/frontier.py`          |
| Specification curve | What happens across every reasonable parameter choice?              | `research/speccurve.py`         |
| Alternate histories | Would it have worked in other plausible market paths?               | `research/histories.py`         |
| Power study         | Could a real return signal of known size have been found?           | `research/power.py`             |
| Freeze and holdout  | Does it still work on months that arrive after the method is fixed? | `pipeline/freeze.py`            |

## Technology Stack

| Area        | Technology                                 |
| ----------- | ------------------------------------------ |
| Language    | Python 3.11 or newer                       |
| Numerics    | NumPy, pandas, SciPy, joblib               |
| Models      | scikit-learn, hmmlearn                     |
| Market data | yfinance                                   |
| Figures     | Matplotlib                                 |
| Quality     | Ruff, mypy, pytest, pytest-cov, ShellCheck |
| Delivery    | Docker, GitHub Actions, CodeQL             |

## Installation

| Method                 | Command                                                                                                                                                 |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| From source            | `pip install -r infrastructure/requirements.txt && pip install -e .`                                                                                    |
| With development tools | `pip install -r infrastructure/requirements-dev.txt && pip install -e .`                                                                                |
| Docker                 | `docker build -f infrastructure/Dockerfile -t alphaaudit . && docker run --rm -v "$PWD/data:/app/data" -v "$PWD/results:/app/results" alphaaudit study` |
| Check the install      | `alphaaudit --help` or `python -m alphaaudit --help`                                                                                                    |

| Requirement            | Version                                                            |
| ---------------------- | ------------------------------------------------------------------ |
| Python                 | 3.11 or newer (CI tests 3.12)                                      |
| numpy, pandas, scipy   | 2.4.4, 3.0.2, 1.17.1 (pinned in `infrastructure/requirements.txt`) |
| scikit-learn, hmmlearn | 1.8.0, 0.3.3                                                       |
| matplotlib, joblib     | 3.10.8, 1.5.3                                                      |
| yfinance               | 1.7.0 or newer, below 2                                            |

## Quick Start

```bash
alphaaudit data --refresh     # download prices into data/raw
alphaaudit study              # audit the nine built-in strategies
alphaaudit power              # could a real signal have been detected?
alphaaudit histories          # rerun the rules on alternate histories
alphaaudit study              # rebuild the report with those results included
alphaaudit freeze             # record the method before new data arrive
```

The report is written to `results/report.html`, with a Markdown copy beside it.

These commands use 20 power trials and 50 alternate histories, and overwrite the files in `results/`. The committed results use 100 of each. To run at that size:

```bash
bash scripts/full_study.sh
```

## Commands

Global options go before the command name.

| Command                | Purpose                                            | Options                                                        | Writes                                          |
| ---------------------- | -------------------------------------------------- | -------------------------------------------------------------- | ----------------------------------------------- |
| `alphaaudit data`      | Download or check the price cache                  | `--refresh`, `--end YYYY-MM-DD` (exclusive)                    | `data/raw/*.csv`                                |
| `alphaaudit study`     | Audit every built-in strategy and build the report | none                                                           | `results/`, report                              |
| `alphaaudit audit`     | Audit your own strategy                            | `--weights FILE` or `--strategy module:function`, `--trials N` | `results/audit_<name>.csv`                      |
| `alphaaudit power`     | Planted signal detection study                     | `--seeds N` (default 20), `--jobs N`                           | `results/power.csv`, `power_trials.csv`         |
| `alphaaudit histories` | Rerun the rules on alternate histories             | `--count N` (default 50), `--jobs N`                           | `results/histories.csv`, `histories_trials.csv` |
| `alphaaudit freeze`    | Record the specification hash and data cut-off     | none                                                           | `results/freeze.json`                           |
| `alphaaudit holdout`   | Score months that arrived after the freeze         | none                                                           | `results/holdout.csv`                           |

| Global option | Default                    | Meaning                                               |
| ------------- | -------------------------- | ----------------------------------------------------- |
| `--spec PATH` | the installed `study.toml` | Specification file                                    |
| `--raw PATH`  | `data/raw`                 | Price cache directory, relative to the current folder |
| `--out PATH`  | `results`                  | Output directory, relative to the current folder      |

## Built-in Strategies

All nine count as trials in every correction.

| Name                 | Family   | Rule                                                                                                                                          | Control                             |
| -------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| `hmm_overlay`        | timing   | Two state Gaussian HMM on daily SPY return and 21 day volatility, refit yearly; cut exposure when the filtered stress probability exceeds 0.5 | Constant mix, same average exposure |
| `jump_overlay`       | timing   | Statistical jump model that penalises frequent switches                                                                                       | Constant mix, same average exposure |
| `trend_overlay`      | timing   | SPY month-end price below its 10 month average                                                                                                | Constant mix, same average exposure |
| `volrule_overlay`    | timing   | 21 day volatility above its expanding 80th percentile                                                                                         | Constant mix, same average exposure |
| `voltarget_trailing` | risk     | Scale the base portfolio to a target volatility using a 63 day variance                                                                       | Constant mix, same average exposure |
| `voltarget_ewma`     | risk     | Same, with an exponentially weighted variance (lambda 0.94)                                                                                   | Constant mix, same average exposure |
| `voltarget_har`      | risk     | Same, with a HAR regression on daily, weekly and monthly variance                                                                             | Constant mix, same average exposure |
| `ml_ridge`           | forecast | Inverse volatility weights tilted by a pooled ridge forecast                                                                                  | `inverse_vol`                       |
| `ml_gbm`             | forecast | Inverse volatility weights tilted by a gradient boosting forecast                                                                             | `inverse_vol`                       |

| Benchmark      | Definition                                        |
| -------------- | ------------------------------------------------- |
| `static_60_40` | 60% SPY, 40% IEF, rebalanced monthly              |
| `equal_weight` | Equal weights across assets with enough history   |
| `inverse_vol`  | Weights proportional to inverse 63 day volatility |

## Verdicts

| Condition                                                                                                                      | Verdict                           |
| ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------- |
| Weights change when later data are deleted                                                                                     | rejected: uses future data        |
| Timing or risk rule, effect above zero, Holm adjusted p below alpha, Sharpe ratio no more than the tolerance below its control | protects beyond holding less      |
| Timing or risk rule, effect above zero, not significant                                                                        | shallower drawdown, could be luck |
| Timing or risk rule, effect not above zero                                                                                     | no better than holding less       |
| Forecaster, Sharpe gain above zero, Holm adjusted p below alpha                                                                | beats its control                 |
| Forecaster, Sharpe gain above zero, not significant                                                                            | ahead of control, could be luck   |
| Forecaster, Sharpe gain not above zero                                                                                         | no better than control            |

| Rule family     | Primary effect                             | Primary p-value      |
| --------------- | ------------------------------------------ | -------------------- |
| Timing and risk | Maximum drawdown saved against the control | Circular shift test  |
| Forecast        | Sharpe ratio gained against the control    | Stationary bootstrap |

The crisis removal check is reported beside the verdict and does not change it.

## Statistical Methods

| Method                              | Used for                                                             | Implementation       |
| ----------------------------------- | -------------------------------------------------------------------- | -------------------- |
| Stationary bootstrap                | Intervals and p-values for Sharpe and drawdown differences           | `stats/bootstrap.py` |
| Circular shift test                 | Whether the timing of exposure mattered                              | `stats/timing.py`    |
| Holm correction                     | Adjusting p-values for nine strategies                               | `stats/multiple.py`  |
| Deflated Sharpe ratio               | Sharpe ratio after allowing for the number of trials                 | `stats/multiple.py`  |
| Superior predictive ability test    | Whether any strategy beats its control on mean return                | `stats/multiple.py`  |
| Probability of backtest overfitting | Chance that the best in-sample rule ranks below median out of sample | `stats/multiple.py`  |
| Truncation test                     | Look-ahead detection                                                 | `audit/leakage.py`   |

| Method                              | Reference                                      |
| ----------------------------------- | ---------------------------------------------- |
| Stationary bootstrap                | Politis and Romano (1994)                      |
| Holm correction                     | Holm (1979)                                    |
| Deflated Sharpe ratio               | Bailey and Lopez de Prado (2014)               |
| Probability of backtest overfitting | Bailey, Borwein, Lopez de Prado and Zhu (2017) |
| Superior predictive ability         | Hansen (2005)                                  |
| HAR volatility model                | Corsi (2009)                                   |
| QLIKE loss                          | Patton (2011)                                  |
| Statistical jump models             | Bemporad, Breschi, Piga and Boyd (2018)        |
| Specification curve                 | Simonsohn, Simmons and Nelson (2020)           |

The implementations are original and simplified. Read `docs/METHODOLOGY.md` before relying on them.

## Audit Your Own Strategy

| Input           | Command                                                      | Look-ahead test                 |
| --------------- | ------------------------------------------------------------ | ------------------------------- |
| Weights file    | `alphaaudit audit --weights my_weights.csv --trials 8 `      | Not possible from weights alone |
| Python function | `alphaaudit audit --strategy mystrategy:momentum --trials 5` | Yes                             |

`--trials` is the number of variants you tried before choosing this one. Your p-value is multiplied by it.

The circular shift test has a smallest possible p-value of about 0.005 on the current history (roughly 200 shifts). With `--trials` of 11 or more, a timing rule therefore cannot pass at the 5% level, however good it is.

| Weights file rule | Detail                                                    |
| ----------------- | --------------------------------------------------------- |
| Index             | First column is the date, parsed as a date                |
| Columns           | One per asset, named as in `data.assets`                  |
| Dates             | Month ends covering the whole audited range, with no gaps |
| Cash              | Whatever is not allocated; rows should sum to at most 1   |
| Timing            | Weights set on a date earn the following month's return   |

| Function contract | Detail                                                                   |
| ----------------- | ------------------------------------------------------------------------ |
| Signature         | `function(panel, settings) -> DataFrame`                                 |
| Input             | `panel` is the daily price panel, `settings` is the parsed specification |
| Output            | Month-end weights, one column per asset                                  |
| Causality         | A weight on date d may use only data up to d                             |

```python
# mystrategy.py
import pandas as pd
from alphaaudit.data.panel import month_ends


def momentum(panel, settings):
    prices = panel["SPY"].reindex(month_ends(panel.index))
    signal = (prices > prices.shift(12)).astype(float)
    return pd.DataFrame({"SPY": signal, "IEF": 1 - signal}).iloc[12:]
```

### What each audit reports

| Item                                | Meaning                                                                     |
| ----------------------------------- | --------------------------------------------------------------------------- |
| Months                              | Number of monthly decisions audited                                         |
| Sharpe, max drawdown, annual return | Strategy figures beside the control's                                       |
| Adjusted p-value                    | Primary p-value after correcting for trials                                 |
| Sharpe by cost                      | Sharpe ratio at each cost level in `cost_grid`                              |
| Look-ahead                          | Largest weight change after deleting later data; zero for a causal strategy |

## Configuration

All settings live in `code/alphaaudit/configs/study.toml`, which is installed with the package. Changing any of them changes the freeze hash.

| Section       | Key                   | Default                 | Meaning                                                       |
| ------------- | --------------------- | ----------------------- | ------------------------------------------------------------- |
| `data`        | `start`               | 2003-01-01              | First price date downloaded                                   |
| `data`        | `evaluation_start`    | 2008-01-01              | First decision date evaluated                                 |
| `data`        | `assets`              | nine tickers            | Universe: SPY, EFA, TLT, IEF, HYG, GLD, DBC, BTC-USD, ETH-USD |
| `portfolio`   | `base`                | SPY 0.6, IEF 0.4        | Base portfolio for overlays and volatility targeting          |
| `portfolio`   | `stressed_exposure`   | 0.5                     | Share of the base portfolio held when stressed                |
| `portfolio`   | `cost_bps`            | 10                      | Cost per unit of turnover, in basis points                    |
| `portfolio`   | `cost_grid`           | 0, 10, 25, 50           | Costs for the sensitivity table                               |
| `regimes`     | `hmm_min_train_days`  | 504                     | Days of history before the first regime flag                  |
| `regimes`     | `refit_days`          | 252                     | Days between model refits                                     |
| `regimes`     | `jump_penalty`        | 50.0                    | Cost of switching regime in the jump model                    |
| `regimes`     | `trend_months`        | 10                      | Moving average length for the trend rule                      |
| `regimes`     | `vol_quantile`        | 0.8                     | Volatility quantile that triggers the volatility rule         |
| `risk`        | `trailing_days`       | 63                      | Window of the trailing variance forecast                      |
| `risk`        | `ewma_lambda`         | 0.94                    | Decay of the exponentially weighted variance                  |
| `forecasting` | `min_train_months`    | 60                      | Months of history before the first forecast                   |
| `forecasting` | `min_asset_months`    | 36                      | History an asset needs to be eligible                         |
| `forecasting` | `refit_months`        | 6                       | Months between model refits                                   |
| `forecasting` | `ridge_alpha`         | 10.0                    | Ridge penalty                                                 |
| `forecasting` | `tilt`                | 0.5                     | Strength of the forecast tilt                                 |
| `inference`   | `seed`                | 690                     | Random seed                                                   |
| `inference`   | `draws`               | 4000                    | Bootstrap draws                                               |
| `inference`   | `block_months`        | 6                       | Mean bootstrap block length                                   |
| `inference`   | `min_shift_months`    | 12                      | Smallest shift in the circular shift test                     |
| `inference`   | `alpha`               | 0.05                    | Significance level                                            |
| `inference`   | `sharpe_tolerance`    | 0.10                    | Sharpe ratio a timing rule may lose and still pass            |
| `inference`   | `pbo_blocks`          | 10                      | Blocks for the overfitting probability                        |
| `frontier`    | `accuracies`          | 0 to 1 in steps of 0.25 | Timer accuracies simulated                                    |
| `frontier`    | `simulations`         | 200                     | Simulated timers per accuracy                                 |
| `variants`    | `trend_months`        | 6, 8, 10, 12            | Trend lengths in the specification curve                      |
| `variants`    | `vol_quantile`        | 0.7, 0.8, 0.9           | Volatility thresholds in the curve                            |
| `variants`    | `jump_penalty`        | 10, 50, 100             | Jump penalties in the curve                                   |
| `variants`    | `refit_days`          | 126, 252                | HMM refit intervals in the curve                              |
| `variants`    | `stressed_exposure`   | 0, 0.25, 0.5, 0.75      | Exposure levels in the curve                                  |
| `variants`    | `trailing_days`       | 21, 63, 126             | Trailing windows in the curve                                 |
| `variants`    | `ewma_lambda`         | 0.90, 0.94, 0.97        | Decay rates in the curve                                      |
| `episodes`    | one entry per episode | six named episodes      | First and last decision date of each crisis                   |

Use `--spec` to point at another file.

## Data

Daily adjusted closes come from Yahoo Finance. File formats, processing and validation are described in the [data guide](data/README.md).

| Series                  | Ticker | Used for                                         |
| ----------------------- | ------ | ------------------------------------------------ |
| SPY                     | SPY    | Equity, base portfolio, regime signals           |
| IEF                     | IEF    | Bond leg of the base portfolio                   |
| EFA, TLT, HYG, GLD, DBC | same   | Extra assets for forecasters and benchmarks      |
| BTC-USD, ETH-USD        | same   | Extra assets once they have 36 months of history |
| VIX                     | ^VIX   | Forecast feature                                 |
| Cash rate               | ^IRX   | 13 week bill yield, divided by 100               |

## Outputs

| File                                                                         | Content                                                        |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------- |
| `report.html`                                                                | Self-contained report with figures                             |
| `report.md`                                                                  | Same report in Markdown, with image files beside it            |
| `results.csv`                                                                | One row per strategy with metrics, p-values and verdict        |
| `returns.csv`                                                                | Monthly net returns of every strategy and benchmark            |
| `attribution.csv`                                                            | Annual contribution of static mix, timing, selection and costs |
| `episodes.csv`                                                               | Return of each strategy and control in each crisis             |
| `dependence.csv`, `dependence_worst.csv`                                     | Crisis removal results and the worst removal per rule          |
| `frontier.csv`                                                               | Pass rate against timer accuracy                               |
| `variants.csv`                                                               | Specification curve effects                                    |
| `forecast_skill.csv`, `volatility_skill.csv`                                 | Forecast R2 and rank IC, volatility QLIKE                      |
| `summary.json`                                                               | Dates, counts, SPA p-value and overfitting probability         |
| `power.csv`, `power_trials.csv`                                              | Planted signal detection rates and every trial                 |
| `histories.csv`, `histories_trials.csv`                                      | Alternate history results and every trial                      |
| `freeze.json`, `holdout.csv`                                                 | Freeze record and scores of months after it                    |
| `effects.png`, `drawdowns.png`, `frontier.png`, `speccurve.png`, `power.png` | Report figures                                                 |

## Freeze and Holdout

| Step       | Command                     | Effect                                                                                                         |
| ---------- | --------------------------- | -------------------------------------------------------------------------------------------------------------- |
| 1. Freeze  | `alphaaudit freeze`         | Writes the data cut-off and a hash of the specification and method code. An existing record is never replaced. |
| 2. Wait    |                             | New months arrive                                                                                              |
| 3. Refresh | `alphaaudit data --refresh` | Downloads newer prices                                                                                         |
| 4. Score   | `alphaaudit holdout`        | Reports total returns after the cut-off and whether the hash still matches                                     |

| Hash covers                                                                  | Hash ignores                                                   |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------- |
| The specification file                                                       | Reports, figures, the command line interface                   |
| `signals/`, `stats/`, `audit/`                                               | `research/`, `data/synthetic.py`                               |
| `core/backtest.py`, `core/metrics.py`, `core/strategies.py`, `data/panel.py` | `core/config.py`, `pipeline/`, `cli/`, tests and documentation |

Line endings are normalised, so the hash is the same on Windows and Linux.

The committed record covers data through 2026-11-30. It was re-hashed once, on 2026-12-15, after the source files moved into subpackages; [the protocol](docs/PROTOCOL.md#freeze-record) records that only import lines changed and that no new months had arrived.

## Scripts

Run from the repository root as `bash scripts/<name>.sh` (Linux, macOS, WSL or Git Bash). This works whatever the file permissions are. To call them directly as `scripts/<name>.sh`, set the executable bit once with `git update-index --chmod=+x scripts/*.sh`. Each script accepts `--help`.

| Script                      | Purpose                                                                          | Options                                                                                   |
| --------------------------- | -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `scripts/setup.sh`          | Create `.venv` and install the package                                           | `--dev`, `--venv PATH`                                                                    |
| `scripts/check.sh`          | Run lint, format check, types and tests with coverage (not ShellCheck)           | `--fast`, `--build`                                                                       |
| `scripts/full_study.sh`     | Prices, power study, alternate histories (100 each by default), study and report | `--refresh`, `--seeds N`, `--histories N`, `--jobs N`, `--skip-power`, `--skip-histories` |
| `scripts/update_holdout.sh` | Download newer prices and score months after the freeze                          | `--end DATE`, `--freeze`                                                                  |
| `scripts/verify_results.sh` | Rerun the study and compare it with `results/`                                   | `--tolerance X`                                                                           |
| `scripts/docker_run.sh`     | Run any command inside the Docker image                                          | `--rebuild`                                                                               |
| `scripts/release.sh`        | Check a release and create its tag without pushing                               | `VERSION`, `--dry-run`                                                                    |
| `scripts/clean.sh`          | Remove caches and build output                                                   | `--results`, `--venv`                                                                     |
| `scripts/_common.sh`        | Shared helpers, sourced by the others                                            | not run directly                                                                          |

| Safety rule       | Behaviour                                                                                                          |
| ----------------- | ------------------------------------------------------------------------------------------------------------------ |
| Downloaded prices | `clean.sh` never deletes `data/raw`                                                                                |
| Freeze record     | `clean.sh --results` keeps `results/freeze.json`; `update_holdout.sh` never replaces an existing one               |
| Releases          | `release.sh` refuses a dirty tree, a version mismatch, an existing tag or a missing git identity, and never pushes |
| Exit status       | Every script stops at the first error and returns non-zero                                                         |

## Testing and Development

Run these from the repository root.

| Task                            | Command                                                                    |
| ------------------------------- | -------------------------------------------------------------------------- |
| Install with tools              | `bash scripts/setup.sh --dev` or `make -f infrastructure/Makefile install` |
| Lint, types, tests and package  | `bash scripts/check.sh --build`                                            |
| Quick check                     | `bash scripts/check.sh --fast`                                             |
| Lint and format check           | `make -f infrastructure/Makefile lint`                                     |
| Apply formatting and safe fixes | `make -f infrastructure/Makefile format`                                   |
| Type check                      | `make -f infrastructure/Makefile typecheck`                                |
| Tests with coverage (floor 90%) | `make -f infrastructure/Makefile cov`                                      |
| Install git hooks               | `pre-commit install -c infrastructure/pre-commit-config.yaml`              |

Tests live in `code/tests/` and cover the backtest core, the audit and statistics, the data panel, the freeze record, the command line, the shell scripts and the README tables. `scripts/check.sh` does not run ShellCheck or the Docker and CodeQL jobs; see the [CI/CD guide](.github/readme/README.md#reproducing-the-checks-locally).

## CI/CD Pipeline

One workflow, `.github/workflows/cicd.yml`, runs five independent jobs on pushes to `main`, pull requests, `v*` tags, a Monday schedule and manual dispatch.

| Job      | What it does                                                  |
| -------- | ------------------------------------------------------------- |
| `lint`   | Ruff, format check, mypy and ShellCheck                       |
| `test`   | Tests with a 90% coverage floor and a command line smoke test |
| `build`  | Builds and checks the package, then installs the wheel        |
| `docker` | Builds the image and runs `--help`                            |
| `codeql` | Static security analysis of the Python code                   |

The workflow does not publish releases or packages. Details are in the [CI/CD guide](.github/readme/README.md).

## Troubleshooting

| Symptom                                                                             | Likely cause                                              | Fix                                                                                                 |
| ----------------------------------------------------------------------------------- | --------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `could not download SPY from Yahoo Finance: 'NoneType' object is not subscriptable` | Yahoo returned an error response or is rate limiting      | Delete `~/.cache/py-yfinance`, wait a few minutes, retry; upgrade yfinance within the allowed range |
| `weights lack N dates`                                                              | Your weights file skips month ends                        | Provide every month end between its first and last date                                             |
| `unknown assets in weights`                                                         | A column name is not in `data.assets`                     | Rename the column or add the asset to the specification                                             |
| `holds an asset on a date without a price`                                          | Weights are non-zero before the asset has data            | Set the weight to zero until the asset trades                                                       |
| `spec_unchanged` is false                                                           | The specification or method code changed after the freeze | Revert the change, or treat the holdout as a new study                                              |
| `no freeze record`                                                                  | `alphaaudit freeze` has not been run                      | Run it before `holdout`                                                                             |
| `daily move ... check the data`                                                     | A cached series is corrupted                              | Delete that file in `data/raw` and run `alphaaudit data --refresh`                                  |
| `at least three years of daily data are needed`                                     | The cache is truncated                                    | Run `alphaaudit data --refresh`                                                                     |
| Command not found on Windows                                                        | Scripts folder is not on the path                         | Use `python -m alphaaudit`                                                                          |
| Numbers differ slightly after refreshing data                                       | Yahoo restated adjusted closes                            | Keep a private copy of `data/raw` to reproduce a run exactly                                        |

## Limitations

| Limit                                              | Consequence                                                                                    |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| One base portfolio and one stressed exposure level | Results may not carry to other mixes                                                           |
| About 19 years of monthly decisions                | Low power; one crisis can dominate a result                                                    |
| Matched controls use hindsight                     | They are diagnostics, not tradable portfolios                                                  |
| Vendor adjusted prices                             | Retrospective and subject to restatement                                                       |
| Block resampled histories                          | Longer market cycles are broken                                                                |
| Power study covers return forecasting              | It does not measure power for the timing test; the skill frontier does that                    |
| Original implementations                           | Not independently reviewed                                                                     |
| Circular shift p-values have a floor               | With nine strategies, every current pass sits at the smallest adjusted value the test can give |
| Bootstrap intervals are wide                       | The 95% intervals for all nine strategies include zero                                         |

## Glossary

| Term                 | Meaning                                                                                |
| -------------------- | -------------------------------------------------------------------------------------- |
| Control              | A portfolio that holds the same risk as the strategy without its timing                |
| Matched exposure     | A constant mix whose average exposure equals the strategy's                            |
| Drawdown saved       | Strategy maximum drawdown minus the control's; positive means shallower                |
| Circular shift       | Rotating the exposure path in time to break its link with the market                   |
| Truncation test      | Rebuilding weights on data cut at an earlier date                                      |
| Holm correction      | Stepwise p-value adjustment that controls the chance of any false pass                 |
| Deflated Sharpe      | Probability that a Sharpe ratio exceeds what the best of many random trials would show |
| PBO                  | Probability of backtest overfitting                                                    |
| QLIKE                | Loss function for variance forecasts; lower is better                                  |
| Frozen specification | The settings and method code recorded before new data arrive                           |

## Documentation

| Document                                | Contents                                |
| --------------------------------------- | --------------------------------------- |
| [Study protocol](docs/PROTOCOL.md)      | Question, candidates, tests, amendments |
| [Methodology](docs/METHODOLOGY.md)      | Timing, costs, tests and limits         |
| [Data guide](data/README.md)            | Price cache, processing and checks      |
| [CI/CD guide](.github/readme/README.md) | Workflow jobs and local reproduction    |
| [Study report](results/report.md)       | Committed results                       |
| [Contributing](docs/CONTRIBUTING.md)    | Workflow and rules for method changes   |
| [Security](docs/SECURITY.md)            | Reporting a vulnerability               |

## Contributing and Security

See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for the workflow and [docs/SECURITY.md](docs/SECURITY.md) for reporting a vulnerability.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
