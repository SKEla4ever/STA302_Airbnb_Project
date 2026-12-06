"""Matched case deletion and influence screens for the frozen raw-metro catalog."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.linalg import qr, solve_triangular

from catalog import REST_SQUARE, ROOM_SLOPE
from influence import _influence, _top, focal_column


def _extension_terms(names):
    return [i for i, term in enumerate(names) if term in (REST_SQUARE, ROOM_SLOPE, "log(rest_index_norm)")]


def _fixed_bins(x):
    edges = np.unique(np.quantile(x, np.linspace(0, 1, 11)))
    return np.searchsorted(edges[1:-1], x, side="left")


def _sensitivity_fit(fit, keep, rest_bins, capacity_groups):
    """Refit on retained rows using the original contrast coding and column definitions."""
    j = focal_column(fit)
    if np.all(keep):
        beta, cov, resid, h = (fit[k] for k in ("beta", "inv", "resid", "hat"))
    else:
        x = fit["X"][keep]
        y = fit["y"][keep]
        q, r = qr(x, mode="economic", check_finite=False)
        if np.linalg.matrix_rank(r) < r.shape[1]:
            raise ValueError("A sensitivity deletion changed the design rank")
        beta = solve_triangular(r, q.T @ y)
        rinv = solve_triangular(r, np.eye(len(beta)))
        cov = rinv @ rinv.T
        resid = y - x @ beta
        h = np.einsum("ij,ij->i", q, q)
    n, p = len(resid), len(beta)
    sse = resid @ resid
    sigma = np.sqrt(sse / (n - p))
    stdresid = resid / (sigma * np.sqrt(1 - h))
    se = sigma * np.sqrt(cov[j, j])
    ci = beta[j] + np.array([-1, 1]) * stats.t.ppf(.975, n - p) * se
    rest_means = pd.Series(stdresid).groupby(rest_bins[keep]).mean().to_numpy()
    capacity = pd.Series(stdresid).groupby(capacity_groups[keep]).agg(["mean", "size"])
    deviance = n * (np.log(2 * np.pi * sse / n) + 1)
    summary = dict(
        n=n, rank=p, SSE=sse, AIC=deviance + 2 * (p + 1), BIC=deviance + np.log(n) * (p + 1),
        focal_log=beta[j], focal_SE=se, focal_pct=100 * np.expm1(beta[j]),
        focal_low_pct=100 * np.expm1(ci[0]), focal_high_pct=100 * np.expm1(ci[1]),
        restaurant_bin_rms_std=np.sqrt(np.mean(rest_means**2)),
        restaurant_low_bin_mean_std=rest_means[0], restaurant_high_bin_mean_std=rest_means[-1],
        room_capacity_weighted_rms_std=np.sqrt(np.average(capacity["mean"]**2, weights=capacity["size"])),
    )
    for i in _extension_terms(fit["names"]):
        term = fit["names"][i]
        if term == ROOM_SLOPE:
            summary["interaction_slope"] = beta[i]
            # Exact extra SSE on removing this single term, holding all other columns fixed.
            summary["interaction_extra_SSE"] = beta[i]**2 / cov[i, i]
        elif term == REST_SQUARE:
            summary["restaurant_quadratic"] = beta[i]
            summary["restaurant_quadratic_extra_SSE"] = beta[i]**2 / cov[i, i]
    return summary


def run_stability(offers, fits, shortlist, out):
    """Screen every catalog fit, then compare shortlisted models on matched deletions."""
    out = Path(out) / "tables"
    out.mkdir(parents=True, exist_ok=True)
    reference = "R1" if "R1" in fits else "M6"
    shortlist = list(dict.fromkeys([reference, *shortlist]))
    if not set(shortlist).issubset(fits):
        raise ValueError("Unknown model in the stability shortlist")
    keys = ["analysis_row", "source_file", "source_row_index", "city", "day_type", "room_type",
            "person_capacity", "realSum", "rest_index_norm", "lng", "lat"]
    if offers.duplicated(["source_file", "source_row_index"]).any():
        raise ValueError("Source keys must be unique")
    n = len(offers)
    baseline = _influence(fits[reference])
    metric_names = ["cook", "abs_focal_dfbetas", "leverage"]
    magnitudes = [baseline["cook"], abs(baseline["focal"]), fits[reference]["hat"]]
    reference_ranks = {name: stats.rankdata(-values, method="min")
                       for name, values in zip(metric_names, magnitudes)}
    counts = {"cook": 10, "abs_focal_dfbetas": 5, "leverage": 5}
    scenario_rows = {"All offers": [], "M6 top 10 Cook": _top(magnitudes[0], 10),
                     "M6 top 5 focal DFBETAS": _top(magnitudes[1], 5),
                     "M6 top 5 leverage": _top(magnitudes[2], 5),
                     "Highest 5 advertised prices": _top(offers.realSum.to_numpy(), 5)}
    new_cases, extension_cases = set(), set()
    summaries, important = [], []
    for model_id, fit in fits.items():
        diagnostic = baseline if model_id == reference else _influence(fit)
        metrics = dict(zip(metric_names, [diagnostic["cook"], abs(diagnostic["focal"]), fit["hat"]]))
        summary = {"model_id": model_id}
        reasons = {}
        for key, values in metrics.items():
            top = _top(values, counts[key])
            peak = top[0]
            new = top[reference_ranks[key][top] > counts[key]]
            summary.update({
                f"max_{key}": values[peak],
                f"max_{key}_analysis_row": offers.iloc[peak].analysis_row,
                f"max_{key}_M6_rank": reference_ranks[key][peak],
                f"new_in_{key}_top_{counts[key]}": len(new),
            })
            for i in top:
                reasons.setdefault(i, []).append(key)
            if model_id in shortlist:
                new_cases.update(set(top[:3]).intersection(new))
        summary["focal_dfbetas_flags"] = np.sum(metrics["abs_focal_dfbetas"] > 2 / np.sqrt(n))
        summary["leverage_flags"] = np.sum(metrics["leverage"] > 2 * fit["rank"] / n)
        summary["cook_flags"] = np.sum(metrics["cook"] > stats.f.ppf(.5, fit["rank"], n - fit["rank"]))
        summaries.append(summary)
        extension_metrics = {}
        if model_id in shortlist:
            h, e = fit["hat"], fit["resid"]
            deleted_sigma = np.sqrt((e @ e - e**2 / (1 - h)) / (n - fit["rank"] - 1))
            for j in _extension_terms(fit["names"]):
                dfbetas = (fit["X"] @ fit["inv"][:, j]) * e / (
                    (1 - h) * deleted_sigma * np.sqrt(fit["inv"][j, j]))
                kind = "room_capacity" if fit["names"][j] == ROOM_SLOPE else "restaurant_form"
                extension_metrics[kind + "_DFBETAS_signed"] = dfbetas
                top = _top(abs(dfbetas), 3)
                extension_cases.update(top)
                for i in top:
                    reasons.setdefault(i, []).append("Extension DFBETAS: " + fit["names"][j])
        positions = sorted(reasons)
        rows = offers.iloc[positions][keys].copy()
        rows.insert(0, "model_id", model_id)
        rows["review_reason"] = ["; ".join(reasons[i]) for i in positions]
        for key, values in metrics.items():
            rows[key] = values[positions]
            rows[key + "_M6_rank"] = reference_ranks[key][positions]
        rows["focal_DFBETAS_signed"] = diagnostic["focal"][positions]
        for name, values in extension_metrics.items():
            rows[name] = values[positions]
        rows["standardized_residual"] = fit["stdresid"][positions]
        important.append(rows)
    if new_cases:
        scenario_rows["New shortlist top-three influence cases"] = sorted(new_cases)
    if extension_cases:
        scenario_rows["Top extension-term DFBETAS (pooled)"] = sorted(extension_cases)

    rest_bins = _fixed_bins(offers.rest_index_norm.to_numpy())
    capacity_groups = pd.MultiIndex.from_frame(offers[["room_type", "person_capacity"]]).factorize()[0]
    sensitivity, case_sets = [], []
    for scenario, positions in scenario_rows.items():
        keep = np.ones(n, dtype=bool)
        keep[np.asarray(positions, dtype=int)] = False
        removed = offers.iloc[positions][keys].copy()
        removed.insert(0, "scenario", scenario)
        case_sets.append(removed)
        for model_id in shortlist:
            result = _sensitivity_fit(fits[model_id], keep, rest_bins, capacity_groups)
            sensitivity.append({"scenario": scenario, "model_id": model_id, "omitted_n": int(sum(~keep)), **result})
    sensitivity = pd.DataFrame(sensitivity)
    matched = sensitivity[sensitivity.model_id == reference].set_index("scenario")
    for metric in ["SSE", "AIC", "BIC", "focal_pct", "restaurant_bin_rms_std", "room_capacity_weighted_rms_std"]:
        sensitivity["delta_" + metric + "_vs_M6"] = sensitivity[metric] - sensitivity.scenario.map(matched[metric])
    sensitivity["SSE_reduction_pct_vs_M6"] = (
        -100 * sensitivity.delta_SSE_vs_M6 / sensitivity.scenario.map(matched.SSE))
    full_focal = sensitivity[sensitivity.scenario == "All offers"].set_index("model_id").focal_pct
    sensitivity["focal_deletion_change_pp"] = sensitivity.focal_pct - sensitivity.model_id.map(full_focal)

    summary = pd.DataFrame(summaries)
    summary.to_csv(out / "influence_summary.csv", index=False)
    pd.concat(important, ignore_index=True).to_csv(out / "influence_cases.csv", index=False)
    pd.concat(case_sets, ignore_index=True).to_csv(out / "matched_deletion_cases.csv", index=False)
    sensitivity.to_csv(out / "matched_deletion_sensitivity.csv", index=False)
    return summary
