"""One-pass influence screening for full-rank OLS, with fixed predictors and powers."""
import numpy as np
from scipy.stats import f


def course_cutoffs(n, k):
    return {
        "leverage": 2 * k / n,
        "standardized": 4. if n >= 50 else 2.,
        "cook": f.ppf(.5, k, n - k),
        "dffits": 2 * np.sqrt(k / n),
        "dfbetas": 2 / np.sqrt(n),
    }


def influence_values(fit):
    """Return per-row measures and compact all-coefficient DFBETAS summaries."""
    x, inv = fit["X"], fit["inv"]
    n, k = x.shape
    h = fit["hat"]
    if k != fit["rank"] or n <= k+1 or np.any(h >= 1):
        raise ValueError("Influence requires full rank, case-deletion df, and h < 1")
    r = fit["stdresid"]
    resid = fit["resid"]
    s_deleted = np.sqrt((resid @ resid - resid**2 / (1-h)) / (n-k-1))
    deletion_weight = resid / ((1-h) * s_deleted)
    scale = np.sqrt(np.diag(inv))
    max_dfbetas = np.empty(n)
    which_coef = np.empty(n, dtype=int)
    coef_max = np.full(k, -1.)
    coef_case = np.zeros(k, dtype=int)
    coef_count = np.zeros(k, dtype=int)
    cutoff = course_cutoffs(n, k)["dfbetas"]
    for start in range(0, n, 4096):
        block = slice(start, min(n, start + 4096))
        # beta(full) - beta(-i) divided by the deleted sigma and full Gram SE factor.
        a = np.abs((x[block] @ inv / scale) * deletion_weight[block, None])
        j = np.argmax(a, axis=1)
        max_dfbetas[block] = a[np.arange(len(j)), j]
        which_coef[block] = j
        m = np.argmax(a, axis=0)
        v = a[m, np.arange(k)]
        use = v > coef_max
        coef_max[use], coef_case[use] = v[use], start + m[use]
        coef_count += np.count_nonzero(a > cutoff, axis=0)
    return dict(leverage=h, standardized=r, cook=r**2 * h / (k * (1-h)),
                dffits=deletion_weight * np.sqrt(h), max_dfbetas=max_dfbetas,
                max_dfbetas_column=which_coef, coef_max=coef_max, coef_case=coef_case,
                coef_count=coef_count, deletion_weight=deletion_weight)


def contrast_dfbetas(fit, values, contrasts):
    """Column or linear-contrast deletion change in units of its deleted-sigma SE."""
    cov_c = fit["inv"] @ contrasts.T
    var = np.einsum("ij,ji->i", contrasts, cov_c)
    return (fit["X"] @ cov_c / np.sqrt(var)) * values["deletion_weight"][:, None]
