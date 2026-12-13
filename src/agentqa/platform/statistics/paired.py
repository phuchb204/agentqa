from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

DEFAULT_REPLICATES = 10_000


@dataclass(frozen=True)
class PairedResult:
    estimate: float | None
    lower: float | None
    upper: float | None
    confidence: float
    replicates: int
    seed: int
    strata: int
    pairs: int
    sufficient_support: bool
    reason: str | None = None
    p_value: float | None = None


def paired_bootstrap(
    pairs_by_stratum: Mapping[str, Sequence[tuple[float, float]]],
    *,
    confidence: float = 0.95,
    replicates: int = DEFAULT_REPLICATES,
    seed: int = 20261010,
) -> PairedResult:
    strata = {name: list(pairs) for name, pairs in pairs_by_stratum.items() if pairs}
    total_pairs = sum(len(pairs) for pairs in strata.values())
    if len(strata) < 2 or total_pairs == 0:
        return PairedResult(
            estimate=None,
            lower=None,
            upper=None,
            confidence=confidence,
            replicates=replicates,
            seed=seed,
            strata=len(strata),
            pairs=total_pairs,
            sufficient_support=False,
            reason="insufficient_support",
        )
    import numpy as np

    rng = np.random.default_rng(seed)
    names = sorted(strata)
    cluster_means = np.asarray([_mean_delta(strata[name]) for name in names], dtype=float)
    observed = float(np.mean(cluster_means))
    indices = rng.integers(0, len(names), size=(replicates, len(names)))
    draws = np.mean(cluster_means[indices], axis=1)
    lower = float(np.quantile(draws, (1.0 - confidence) / 2.0))
    upper = float(np.quantile(draws, 1.0 - (1.0 - confidence) / 2.0))
    p_value = _paired_sign_flip_pvalue(cluster_means, rng=rng, replicates=replicates)
    return PairedResult(
        estimate=observed,
        lower=lower,
        upper=upper,
        confidence=confidence,
        replicates=replicates,
        seed=seed,
        strata=len(strata),
        pairs=total_pairs,
        sufficient_support=True,
        p_value=p_value,
    )


def _paired_sign_flip_pvalue(cluster_means, *, rng, replicates: int) -> float:
    import numpy as np

    k = len(cluster_means)
    observed_abs = abs(float(np.mean(cluster_means)))
    if observed_abs == 0.0:
        return 1.0
    if k <= 12:
        total = 1 << k
        extreme = 0
        for mask in range(total):
            signs = np.asarray([1.0 if (mask >> bit) & 1 else -1.0 for bit in range(k)], dtype=float)
            if abs(float(np.mean(cluster_means * signs))) >= observed_abs - 1e-12:
                extreme += 1
        return min(1.0, extreme / total)
    signs = rng.choice(np.asarray([-1.0, 1.0]), size=(replicates, k))
    perm_means = np.abs(np.mean(signs * cluster_means[None, :], axis=1))
    extreme = int(np.sum(perm_means >= observed_abs - 1e-12))
    return min(1.0, (extreme + 1) / (replicates + 1))


def _mean_delta(pairs: Sequence[tuple[float, float]]) -> float:
    return sum(left - right for left, right in pairs) / len(pairs)
