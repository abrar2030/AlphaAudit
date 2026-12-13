"""Discussion and summary text assembled from the paragraphs."""

from typing import Any

from alphaaudit.reporting.narrative.forecast import (
    diagnosis_paragraph,
    forecast_paragraph,
    repair_paragraph,
)
from alphaaudit.reporting.narrative.portfolio import (
    exploratory_paragraph,
    overlay_paragraph,
    sample_paragraph,
    sensitivity_paragraph,
    stress_paragraph,
)
from alphaaudit.reporting.narrative.robustness import (
    holdout_paragraph,
    period_paragraph,
    prior_paragraph,
    window_paragraph,
)


def discussion(res: dict[str, Any], f: dict[str, Any]) -> list[str]:
    """Discussion section paragraphs."""
    parts = [
        f["answer"],
        forecast_paragraph(f),
        repair_paragraph(res),
        diagnosis_paragraph(res),
        overlay_paragraph(res),
        stress_paragraph(res),
        sample_paragraph(res),
        period_paragraph(res),
        window_paragraph(res),
        exploratory_paragraph(res),
        sensitivity_paragraph(res),
        prior_paragraph(res),
        holdout_paragraph(res),
    ]
    return [p for p in parts if p]


def summary_points(res: dict[str, Any], f: dict[str, Any]) -> list[str]:
    """Short summary of findings; the detail is in the discussion."""
    s = res["summary"]
    skill = res["skill_period"]
    pos = skill[(skill["Period"] != "full") & (skill["MeanR2OOS"] > 0)]
    points = [
        f"- The research hypothesis is {'supported' if f['supported'] else 'not supported'}. {f['top']} has the highest "
        "Sharpe ratio among the AlphaAudit portfolios and the classical benchmarks.",
        f"- Forecasting: the original stacked ensemble has a mean information coefficient of {f['mean_ic']:.3f}, "
        f"significantly negative for {f['sig_neg']} of {f['n_assets']} assets. "
        + (
            "No forecast has a positive mean R2 in either period."
            if pos.empty
            else "Some forecasts have a positive mean R2 in at least one period."
        ),
    ]
    if {"Regime_60_40", "Static_60_40"} <= set(s.index):
        points.append(
            f"- Overlay ablation: the stress rule moves the 60/40 Sharpe ratio from {s.at['Static_60_40', 'Sharpe']:.2f} to "
            f"{s.at['Regime_60_40', 'Sharpe']:.2f} and its maximum drawdown from {s.at['Static_60_40', 'MaxDrawdown']:.1%} "
            f"to {s.at['Regime_60_40', 'MaxDrawdown']:.1%}. It also holds more cash, which by itself reduces drawdown."
        )
    t = res["sensitivity"]
    pr = res["prior"][res["prior"]["Variant"] == "BL_ML_Regime"]
    points.append(
        f"- Robustness: {int((t['Sharpe'] > t['Sharpe_60_40']).sum())} of {len(t)} Black-Litterman settings exceed the "
        f"60/40 Sharpe ratio, and {int(((pr['p_value'] < 0.05) & (pr['Diff'] > 0)).sum())} of {len(pr)} priors are "
        "significantly improved."
    )
    points.append("- Evidence status: " + holdout_paragraph(res))
    return ["\n".join(points)]
