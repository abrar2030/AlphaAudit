# Data

This folder holds the price cache that AlphaAudit reads. There is one CSV file per series in `data/raw/`. See the [root README](../README.md) for the project overview.

## Source

Data come from Yahoo Finance through `yfinance`, using adjusted closes from 2003-01-01 (`data.start` in `code/alphaaudit/configs/study.toml`). The `power` command is the exception: it uses synthetic panels and does not read this folder.

## Files

| File          | Yahoo ticker | Role                                        | First date |
| ------------- | ------------ | ------------------------------------------- | ---------- |
| `SPY.csv`     | SPY          | US equities, base portfolio, regime signals | 2003-01-02 |
| `IEF.csv`     | IEF          | Intermediate Treasuries, base portfolio     | 2003-01-02 |
| `EFA.csv`     | EFA          | International developed equities            | 2003-01-02 |
| `TLT.csv`     | TLT          | Long Treasuries                             | 2003-01-02 |
| `HYG.csv`     | HYG          | High yield credit                           | 2007-04-11 |
| `GLD.csv`     | GLD          | Gold                                        | 2004-11-18 |
| `DBC.csv`     | DBC          | Broad commodities                           | 2006-02-06 |
| `BTC_USD.csv` | BTC-USD      | Bitcoin                                     | 2014-09-17 |
| `ETH_USD.csv` | ETH-USD      | Ethereum                                    | 2017-11-09 |
| `VIX.csv`     | ^VIX         | Forecast feature                            | 2003-01-02 |
| `IRX.csv`     | ^IRX         | 13 week bill yield, used as the cash rate   | 2003-01-02 |

First dates are from a snapshot that ends on 2026-11-30.

The file name is the ticker with `^` removed and `-` replaced by `_`. Each file has two columns, a date and a value. The loader reads the second column by position, so its header name does not matter.

```
Date,SPY
2003-01-02,59.1820182800293
2003-01-03,59.363983154296875
```

## Getting and Updating Data

| Command                                      | Effect                                        |
| -------------------------------------------- | --------------------------------------------- |
| `alphaaudit data`                            | Downloads missing files and checks the panel  |
| `alphaaudit data --refresh`                  | Downloads every file again                    |
| `alphaaudit data --refresh --end 2026-12-01` | Downloads up to, but not including, that date |

An existing file is reused until you pass `--refresh`. `--end` affects only files that are being downloaded. Other commands that need prices also download any missing file.

To use a different folder, put the global option before the command: `alphaaudit --raw path/to/cache study`.

## Processing

The files are combined into a daily panel in memory. No processed files are written.

| Step          | Behaviour                                                       |
| ------------- | --------------------------------------------------------------- |
| Calendar      | Business days, so weekend crypto prices are dropped             |
| Gaps          | Forward filled for up to five business days                     |
| Cash rate     | `IRX` is divided by 100                                         |
| Required data | Days without SPY, IEF, VIX and the cash rate are removed        |
| Month ends    | An incomplete final month is not used                           |
| Eligibility   | Some strategies select an asset only after 36 months of history |

## Validation

| Check       | Rule                                                         |
| ----------- | ------------------------------------------------------------ |
| Daily moves | Asset moves above 60% (80% for crypto) raise an error        |
| History     | The panel must have at least 756 business days (three years) |

These checks catch gross corruption only. They do not detect smaller bad ticks or a wrong series saved under a ticker's name.

## Reproducibility

Yahoo restates adjusted closes after dividends, so a new download can differ slightly from an earlier one. To reproduce a run exactly, keep a private copy of `data/raw/`. `scripts/verify_results.sh` compares a rerun with `results/` using whatever is in the cache, and `scripts/clean.sh` never deletes these files.

## Adding an Asset

Add the Yahoo ticker to `data.assets` in `code/alphaaudit/configs/study.toml`. It is downloaded on the next run. This changes the specification hash, so an existing freeze record will no longer match.

## Troubleshooting

| Symptom                                     | Fix                                                     |
| ------------------------------------------- | ------------------------------------------------------- |
| `could not download ... from Yahoo Finance` | Wait and retry; Yahoo may be rate limiting              |
| `daily move ... check the data`             | Delete that file and run `alphaaudit data --refresh`    |
| `at least three years of daily data`        | The cache is truncated; run `alphaaudit data --refresh` |
