"""Markdown and self-contained HTML report with figures."""

import base64
import html
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from alphaaudit.audit.engine import Audit

PASSING = ("protects beyond holding less", "beats its control")
GREEN, GREY = "#0b6e4f", "#9aa5b1"
PCT, TWO, THREE = "{:.1%}", "{:.2f}", "{:.3f}"
SHARE = "{:.0%}"

Block = tuple[str, Any]


def _cells(frame: pd.DataFrame, formats: dict[str, str]) -> list[list[str]]:
    """Header and formatted rows."""
    rows = [[str(c).replace("_", " ") for c in frame.columns]]
    for _, row in frame.iterrows():
        cells = []
        for column in frame.columns:
            value = row[column]
            if column in formats:
                cells.append("n/a" if pd.isna(value) else formats[column].format(value))
            else:
                cells.append(str(value))
        rows.append(cells)
    return rows


def to_markdown(blocks: list[Block]) -> str:
    """Render blocks as Markdown."""
    out = []
    for kind, content in blocks:
        if kind == "table":
            header, *rows = content
            lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            lines += ["| " + " | ".join(row) + " |" for row in rows]
            out.append("\n".join(lines))
        elif kind == "image":
            out.append(f"![{content.stem}]({content.name})")
        else:
            prefix = {"title": "# ", "heading": "## ", "text": ""}[kind]
            out.append(prefix + content)
    return "\n\n".join(out) + "\n"


STYLE = """
:root{color-scheme:light dark;--fg:#17202a;--bg:#fff;--line:#d5dbe1}
@media (prefers-color-scheme:dark){:root{--fg:#e6edf3;--bg:#0f1419;--line:#2b3440}}
body{font:16px/1.6 system-ui,sans-serif;color:var(--fg);background:var(--bg);
max-width:980px;margin:0 auto;padding:24px}
table{border-collapse:collapse;font-size:14px}
td,th{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left}
div.wide{overflow-x:auto}
img{max-width:100%;background:#fff;border-radius:6px}
"""


def to_html(blocks: list[Block]) -> str:
    """Render blocks as one HTML file with embedded figures."""
    body = []
    for kind, content in blocks:
        if kind == "table":
            header, *rows = content
            head = "".join(f"<th>{html.escape(c)}</th>" for c in header)
            lines = "".join(
                "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            body.append(
                f'<div class="wide"><table><tr>{head}</tr>{lines}</table></div>'
            )
        elif kind == "image":
            data = base64.b64encode(content.read_bytes()).decode()
            body.append(
                f'<img alt="{content.stem}" src="data:image/png;base64,{data}">'
            )
        else:
            tag = {"title": "h1", "heading": "h2", "text": "p"}[kind]
            body.append(f"<{tag}>{html.escape(content.replace('**', ''))}</{tag}>")
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>AlphaAudit report</title><style>{STYLE}</style></head><body>"
        + "".join(body)
        + "</body></html>"
    )


def _save(fig: Any, path: Path) -> Block:
    """Write a figure and return its block."""
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return ("image", path)


def _effects_figure(table: pd.DataFrame, path: Path) -> Block:
    """Drawdown saved and Sharpe gained against each control."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    y = np.arange(len(table))
    panels = (
        ("drawdown_saved", "drawdown_low", "drawdown_high", "Drawdown saved"),
        ("sharpe_diff", "sharpe_low", "sharpe_high", "Sharpe ratio gained"),
    )
    for axis, (mid, low, high, title) in zip(axes, panels, strict=True):
        axis.hlines(y, table[low], table[high], color=GREY, linewidth=3)
        axis.plot(table[mid], y, "o", color=GREEN)
        axis.axvline(0, color="black", linewidth=0.8)
        axis.set_title(title + " vs control, 95% interval")
    axes[0].set_yticks(y, table["strategy"])
    axes[0].invert_yaxis()
    return _save(fig, path)


def _drawdown_figure(audits: list[Audit], path: Path) -> Block:
    """Drawdown of each strategy beside its control."""
    rows = int(np.ceil(len(audits) / 3))
    fig, axes = plt.subplots(rows, 3, figsize=(12, 2.8 * rows), squeeze=False)
    for axis, audit in zip(axes.flat, audits, strict=False):
        for bt, label, color in (
            (audit.control, "control", GREY),
            (audit.backtest, "strategy", GREEN),
        ):
            curve = (1 + bt["net"]).cumprod()
            peak = np.maximum(curve.cummax(), 1.0)
            axis.plot(curve / peak - 1, label=label, color=color, linewidth=1)
        axis.set_title(audit.name)
        axis.tick_params(labelsize=7)
    for axis in list(axes.flat)[len(audits) :]:
        axis.set_visible(False)
    axes[0, 0].legend(fontsize=8)
    return _save(fig, path)


def _frontier_figure(frontier: pd.DataFrame, path: Path) -> Block:
    """Pass rate against timer accuracy."""
    fig, axis = plt.subplots(figsize=(7, 4))
    axis.plot(frontier["accuracy"], frontier["pass_rate"], "o-", color=GREEN)
    axis.axhline(0.8, color=GREY, linestyle="--")
    axis.set_xlabel("timer accuracy (0 is chance, 1 is perfect)")
    axis.set_ylabel("share of timers that pass")
    axis.set_ylim(-0.02, 1.02)
    return _save(fig, path)


def _curve_figure(curve: pd.DataFrame, path: Path) -> Block:
    """Specification curve of both effects."""
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    ordered = curve.sort_values("drawdown_saved").reset_index(drop=True)
    colors = {r: f"C{i}" for i, r in enumerate(sorted(ordered["rule"].unique()))}
    for axis, column in zip(axes, ("drawdown_saved", "sharpe_diff"), strict=True):
        for rule, group in ordered.groupby("rule"):
            axis.scatter(
                group.index, group[column], s=12, color=colors[rule], label=rule
            )
        axis.axhline(0, color="black", linewidth=0.8)
        axis.set_ylabel(column.replace("_", " "))
    axes[0].legend(ncol=4, fontsize=8)
    axes[1].set_xlabel("variant, ordered by drawdown saved")
    return _save(fig, path)


def _power_figure(power: pd.DataFrame, path: Path) -> Block:
    """Detection rate against the planted signal strength."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for axis, column, title in (
        (axes[0], "forecast_detected", "Forecast beats historical mean"),
        (axes[1], "portfolio_detected", "Portfolio significantly beats control"),
    ):
        for model, group in power.groupby("model"):
            axis.plot(group["planted_r2"], group[column], "o-", label=model)
        axis.set_title(title)
        axis.set_xlabel("planted monthly R2")
        axis.set_ylim(-0.02, 1.02)
    axes[0].set_ylabel("share of trials")
    axes[0].legend()
    return _save(fig, path)


def build(
    results: dict[str, Any],
    out: Path,
    power: pd.DataFrame | None = None,
    histories: pd.DataFrame | None = None,
) -> list[Block]:
    """Assemble the report blocks and write its figures."""
    table, summary = results["results"], results["summary"]
    curve_summary = results["variant_summary"]
    survivors = table[table["verdict"].isin(PASSING)]["strategy"].tolist()

    worst = results["dependence_worst"]
    sturdy = int(worst[worst["strategy"].isin(survivors)]["survives"].sum())

    def grid(frame: pd.DataFrame, formats: dict[str, str]) -> Block:
        """Table block."""
        return ("table", _cells(frame, formats))

    blocks: list[Block] = [
        ("title", "AlphaAudit study report"),
        ("text", "**When does timing risk beat simply holding less of it?**"),
        (
            "text",
            f"Decisions from {summary['first_decision']} to "
            f"{summary['last_decision']} ({summary['months']} months). "
            f"{summary['strategies_tried']} strategies, each compared with its own "
            "control after costs.",
        ),
        ("heading", "Verdict"),
        (
            "text",
            f"{len(survivors)} of {len(table)} strategies passed the pre-registered "
            "test" + (f": {', '.join(survivors)}." if survivors else "."),
        ),
        (
            "text",
            f"Of the timing rules that passed, {sturdy} still pass when any single "
            "crisis is deleted. Read every pass together with that section.",
        ),
        grid(table[["strategy", "verdict", "adjusted_p"]], {"adjusted_p": THREE}),
        _effects_figure(table, out / "effects.png"),
        ("heading", "Performance against controls"),
        grid(
            table[
                [
                    "strategy",
                    "sharpe",
                    "control_sharpe",
                    "max_drawdown",
                    "control_drawdown",
                    "ann_return",
                    "control_return",
                    "turnover",
                ]
            ],
            {
                "sharpe": TWO,
                "control_sharpe": TWO,
                "max_drawdown": PCT,
                "control_drawdown": PCT,
                "ann_return": PCT,
                "control_return": PCT,
                "turnover": TWO,
            },
        ),
        _drawdown_figure(results["audits"], out / "drawdowns.png"),
        ("heading", "Does it rest on one crisis?"),
        grid(results["dependence_worst"], {"drawdown_saved": PCT, "p_value": THREE}),
        (
            "text",
            "Each timing rule is tested again with one episode deleted at a time; "
            "the most damaging removal is shown. Survives means the p-value still "
            "clears the level divided by the number of strategies. This check was "
            "added after the first results were seen.",
        ),
        ("heading", "Where the return came from"),
        grid(
            results["attribution"],
            {
                c: "{:+.2%}"
                for c in ("static_mix", "exposure_timing", "selection", "costs")
            },
        ),
        (
            "text",
            "Arithmetic annual contributions that add to the mean net return. "
            "Exposure timing is what changing the amount invested earned or cost.",
        ),
        ("heading", "Crisis scorecard"),
        grid(results["episodes"], {"return": PCT, "control_return": PCT}),
        ("heading", "How good would a timer need to be?"),
        grid(
            results["frontier"],
            {"accuracy": TWO, "pass_rate": SHARE, "median_percentile": SHARE},
        ),
        (
            "text",
            "Simulated timers are told the worst fifth of months with the stated "
            "accuracy and judged by the same test as the real rules. A low pass "
            "rate means this sample cannot distinguish that much skill from luck.",
        ),
        _frontier_figure(results["frontier"], out / "frontier.png"),
        ("heading", "Specification curve"),
        (
            "text",
            f"Across {curve_summary['variants']} variants, "
            f"{curve_summary['share_saving_drawdown']:.0%} saved drawdown and "
            f"{curve_summary['share_adding_sharpe']:.0%} added Sharpe ratio against "
            "their controls. Superior predictive ability test on mean return: "
            f"p = {curve_summary['spa_p_value']:.3f}. Probability of backtest "
            f"overfitting: {curve_summary['overfitting_probability']:.0%}.",
        ),
        _curve_figure(results["variants"], out / "speccurve.png"),
    ]
    if histories is not None:
        blocks += [
            ("heading", "Alternate histories"),
            grid(
                histories,
                {
                    "drawdown_saved": "{:+.1%}",
                    "sharpe_diff": "{:+.3f}",
                    "helps_drawdown": SHARE,
                    "helps_sharpe": SHARE,
                    "histories": "{:.0f}",
                },
            ),
            (
                "text",
                "Each rule rerun on histories assembled from year-long blocks of "
                "real days. Block resampling breaks longer cycles.",
            ),
        ]
    blocks += [
        ("heading", "Overfitting and look-ahead"),
        (
            "text",
            "Superior predictive ability test across the pre-registered strategies: "
            f"p = {summary['spa_p_value']:.3f}. Probability of backtest overfitting: "
            f"{summary['overfitting_probability']:.0%}.",
        ),
        grid(
            table[["strategy", "deflated_sharpe", "leak"]],
            {"deflated_sharpe": THREE, "leak": "{:.1e}"},
        ),
        (
            "text",
            "Leak is the largest weight change after deleting later data. A causal "
            "strategy scores zero.",
        ),
        ("heading", "Forecast skill"),
        grid(
            results["forecast_skill"],
            {"r2_oos": "{:.4f}", "mean_ic": THREE, "observations": "{:.0f}"},
        ),
        grid(results["volatility_skill"], {"qlike": "{:.4f}", "months": "{:.0f}"}),
        (
            "text",
            "Return forecasts are scored against the historical mean. Volatility "
            "forecasts are scored by QLIKE, where lower is better.",
        ),
    ]
    if power is not None:
        blocks += [
            ("heading", "Could a real return signal have been found?"),
            grid(
                power,
                {
                    "planted_r2": TWO,
                    "r2_oos": "{:.4f}",
                    "mean_ic": THREE,
                    "sharpe_diff": "{:+.3f}",
                    "forecast_detected": SHARE,
                    "portfolio_detected": SHARE,
                    "trials": "{:.0f}",
                },
            ),
            (
                "text",
                "Synthetic histories with a signal of known strength, run through "
                "the same forecasters. A planted R2 of zero is the placebo.",
            ),
            _power_figure(power, out / "power.png"),
        ]
    blocks += [
        ("heading", "Reading these results"),
        (
            "text",
            "Intervals come from a stationary bootstrap. Timing claims are tested by "
            "shifting the exposure path in time, which keeps average exposure and "
            "persistence. Matched controls use hindsight and are diagnostics, not "
            "tradable portfolios. The data are retrospective vendor prices. Nothing "
            "here is investment advice.",
        ),
    ]
    return blocks


def write(
    results: dict[str, Any],
    out: Path,
    power: pd.DataFrame | None = None,
    histories: pd.DataFrame | None = None,
) -> Path:
    """Write report.md and report.html."""
    out.mkdir(parents=True, exist_ok=True)
    blocks = build(results, out, power, histories)
    (out / "report.md").write_text(to_markdown(blocks), encoding="utf-8")
    path = out / "report.html"
    path.write_text(to_html(blocks), encoding="utf-8")
    return path
