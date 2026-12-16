"""Causal stress flags: each value uses only data up to its own date."""

import logging

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM

from alphaaudit.core.config import Settings
from alphaaudit.data.panel import month_ends

logging.getLogger("hmmlearn").setLevel(logging.ERROR)


def daily_inputs(panel: pd.DataFrame) -> pd.DataFrame:
    """Equity return, volatility and downside features."""
    ret = np.log(panel["SPY"]).diff()
    return pd.DataFrame(
        {
            "ret": ret,
            "vol": ret.rolling(21).std(),
            "mean": ret.ewm(halflife=10).mean(),
            "downside": np.sqrt((ret.clip(upper=0) ** 2).ewm(halflife=10).mean()),
        }
    ).dropna()


def _forward_filter(model: GaussianHMM, x: np.ndarray) -> np.ndarray:
    """Filtered state probabilities, never using later observations."""
    means, covars = model.means_, model.covars_
    likelihood = np.empty((len(x), model.n_components))
    for k in range(model.n_components):
        cov = covars[k]
        diff = x - means[k]
        quad = np.einsum("ij,jk,ik->i", diff, np.linalg.inv(cov), diff)
        likelihood[:, k] = -0.5 * (quad + np.linalg.slogdet(2 * np.pi * cov)[1])
    out = np.empty_like(likelihood)
    prior = model.startprob_
    for t in range(len(x)):
        log_post = likelihood[t] + np.log(prior + 1e-300)
        post = np.exp(log_post - log_post.max())
        out[t] = post / post.sum()
        prior = out[t] @ model.transmat_
    return out


def _walk_forward(n: int, first: int, step: int) -> list[tuple[int, int]]:
    """Training end and test end positions of each refit block."""
    return [(end, min(end + step, n)) for end in range(first, n, step)]


def hmm_flags(panel: pd.DataFrame, settings: Settings) -> pd.Series:
    """Two state Gaussian HMM, refit on an expanding window."""
    frame = daily_inputs(panel)[["ret", "vol"]]
    cfg = settings.regimes
    flags = pd.Series(np.nan, index=frame.index)
    values = frame.to_numpy()
    for end, stop in _walk_forward(
        len(values), cfg["hmm_min_train_days"], cfg["refit_days"]
    ):
        mean, sd = values[:end].mean(axis=0), values[:end].std(axis=0)
        z = (values[:stop] - mean) / sd
        model = GaussianHMM(
            2,
            covariance_type="full",
            n_iter=50,
            random_state=settings.inference["seed"],
        )
        model.fit(z[:end])
        stressed = int(np.argmax(model.means_[:, 1]))
        prob = _forward_filter(model, z)[:, stressed]
        flags.iloc[end:stop] = (prob[end:stop] > 0.5).astype(float)
    return flags


def _jump_fit(x: np.ndarray, penalty: float) -> np.ndarray:
    """Centres of a two state statistical jump model."""
    order = np.argsort(x[:, -1])
    centres = np.stack(
        [x[order[: len(x) // 2]].mean(axis=0), x[order[len(x) // 2 :]].mean(axis=0)]
    )
    previous = None
    for _ in range(20):
        loss = 0.5 * ((x[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
        value = np.empty_like(loss)
        back = np.zeros(loss.shape, dtype=int)
        value[0] = loss[0]
        for t in range(1, len(x)):
            move = value[t - 1][:, None] + penalty * (1 - np.eye(2))
            back[t] = move.argmin(axis=0)
            value[t] = loss[t] + move.min(axis=0)
        states = np.empty(len(x), dtype=int)
        states[-1] = value[-1].argmin()
        for t in range(len(x) - 1, 0, -1):
            states[t - 1] = back[t, states[t]]
        if previous is not None and np.array_equal(states, previous):
            break
        previous = states
        for k in range(2):
            if np.any(states == k):
                centres[k] = x[states == k].mean(axis=0)
    return centres


def _jump_online(x: np.ndarray, centres: np.ndarray, penalty: float) -> np.ndarray:
    """State of each date given only the path up to it."""
    loss = 0.5 * ((x[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
    value = loss[0].copy()
    out = np.empty(len(x), dtype=int)
    out[0] = value.argmin()
    for t in range(1, len(x)):
        value = loss[t] + np.minimum(value, value[::-1] + penalty)
        value -= value.min()
        out[t] = value.argmin()
    return out


def jump_flags(panel: pd.DataFrame, settings: Settings) -> pd.Series:
    """Statistical jump model, which penalises frequent regime switches."""
    frame = daily_inputs(panel)[["mean", "vol", "downside"]]
    cfg = settings.regimes
    flags = pd.Series(np.nan, index=frame.index)
    values = frame.to_numpy()
    for end, stop in _walk_forward(
        len(values), cfg["hmm_min_train_days"], cfg["refit_days"]
    ):
        mean, sd = values[:end].mean(axis=0), values[:end].std(axis=0)
        z = (values[:stop] - mean) / sd
        centres = _jump_fit(z[:end], cfg["jump_penalty"])
        stressed = int(np.argmax(centres[:, -1]))
        states = _jump_online(z, centres, cfg["jump_penalty"])
        flags.iloc[end:stop] = (states[end:stop] == stressed).astype(float)
    return flags


def trend_flags(panel: pd.DataFrame, settings: Settings) -> pd.Series:
    """Equity below its moving average of month-end prices."""
    price = panel["SPY"].reindex(month_ends(panel.index))
    average = price.rolling(settings.regimes["trend_months"]).mean()
    return (price < average).astype(float).where(average.notna())


def volatility_flags(panel: pd.DataFrame, settings: Settings) -> pd.Series:
    """Recent volatility above an expanding quantile of its own history."""
    vol = daily_inputs(panel)["vol"]
    cfg = settings.regimes
    threshold = vol.expanding(cfg["hmm_min_train_days"]).quantile(cfg["vol_quantile"])
    return (vol > threshold).astype(float).where(threshold.notna())


RULES = {
    "hmm": hmm_flags,
    "jump": jump_flags,
    "trend": trend_flags,
    "volrule": volatility_flags,
}
