"""Influence diagnostics and deletion comparisons for the manual candidate grid."""
import numpy as np
import pandas as pd
from scipy import stats

# (source_file, zero-based source_row_index) from Step 4's reviewed_offers.csv
# and Step 7's archived sensitivity.csv, revision 1b84118cc1087c3ee50c60cf7a00219d55831e77.
STEP4_TOP_COOK = [
    ("london_weekdays.csv", 1886), ("vienna_weekdays.csv", 210),
    ("vienna_weekends.csv", 879), ("athens_weekdays.csv", 1510),
    ("vienna_weekdays.csv", 45), ("paris_weekdays.csv", 2348),
    ("barcelona_weekends.csv", 898), ("barcelona_weekends.csv", 899),
    ("london_weekdays.csv", 1378), ("london_weekends.csv", 562),
]
VIENNA_PAIR = [("vienna_weekdays.csv", 210), ("vienna_weekends.csv", 879)]
LONDON_PAIR = [("london_weekdays.csv", 4312), ("london_weekends.csv", 4449)]
# Exploratory follow-up: two M6/M7 top-ten Cook cases at the same coordinates.
BUDAPEST_PAIR = [("budapest_weekdays.csv", 1249), ("budapest_weekends.csv", 1873)]


def focal_column(fit):
    indices = [j for j, name in enumerate(fit["names"])
               if ":" in name and "day_type" in name and "room_type" in name]
    if len(indices) != 1:
        raise ValueError("Expected a single weekend × entire-home coefficient")
    return indices[0]


def _influence(fit):
    x, cov, h, resid = (fit[key] for key in ("X", "inv", "hat", "resid"))
    n, p = x.shape
    if p != fit["rank"] or np.any(h >= 1):
        raise ValueError("Influence diagnostics require full rank and leverage below 1")
    j = focal_column(fit)
    sse = resid @ resid
    s_del = np.sqrt((sse - resid**2 / (1 - h)) / (n - p - 1))
    # beta_full - beta_deleted_i = inv(X'X) x_i residual_i / (1 - h_i).
    delta = -(x @ cov[:, j]) * resid / (1 - h)
    focal_dfbetas = -delta / (s_del * np.sqrt(cov[j, j]))
    cook = fit["stdresid"]**2 * h / (p * (1 - h))
    dffits = (resid / (s_del * np.sqrt(1 - h))) * np.sqrt(h / (1 - h))
    return {"cook": cook, "focal": focal_dfbetas, "delta": delta, "dffits": dffits}


def _top(values, count):
    return np.argsort(-values, kind="stable")[:count]


def _positions(source_keys, required):
    positions = source_keys.get_indexer(required)
    if np.any(positions < 0):
        raise ValueError("Historical sensitivity case missing from the common sample")
    return positions


def _case_table(model_id, offers, fit, diagnostic, baseline):
    h, residual = fit["hat"], fit["stdresid"]
    cook, focal, delta = (diagnostic[key] for key in ("cook", "focal", "delta"))
    reasons = {
        "Top 10 Cook": _top(cook, 10), "Top 5 absolute focal DFBETAS": _top(abs(focal), 5),
        "Maximum leverage": [np.argmax(h)], "Maximum absolute standardized residual": [np.argmax(abs(residual))],
        "Most negative single-deletion shift": [np.argmin(delta)],
        "Most positive single-deletion shift": [np.argmax(delta)],
    }
    indices = np.unique(np.concatenate(list(reasons.values())))
    row_data = offers.iloc[indices][[
        "analysis_row", "source_file", "source_row_index", "city", "day_type", "room_type",
        "realSum", "bedrooms", "dist", "metro_dist", "rest_index_norm", "attr_index_norm", "lng", "lat",
    ]].copy()
    row_data.insert(0, "model_id", model_id)
    row_data["review_reason"] = ["; ".join(key for key, rows in reasons.items() if idx in rows) for idx in indices]
    row_data["standardized_residual"] = residual[indices]
    row_data["leverage"] = h[indices]
    row_data["cook_D"] = cook[indices]
    row_data["focal_DFBETAS"] = focal[indices]
    row_data["single_deletion_log_change"] = delta[indices]
    row_data["M0_cook_rank"] = baseline["cook_rank"][indices]
    row_data["M0_abs_focal_DFBETAS_rank"] = baseline["focal_rank"][indices]
    return row_data


def _deletion_result(fit, omitted):
    """Exact group-deletion OLS using the full-fit inverse and a small linear solve."""
    x, cov, resid = (fit[key] for key in ("X", "inv", "resid"))
    n, p = x.shape
    j = focal_column(fit)
    keep = np.ones(n, dtype=bool)
    keep[omitted] = False
    estimate = fit["beta"][j]
    var_factor = cov[j, j]
    fitted = fit["fitted"]
    h = fit["hat"]
    if len(omitted):
        # Reuse full-fit X and y. With D the omitted group, invert I - H_DD.
        xd_cov = x[omitted] @ cov
        deletion_matrix = np.eye(len(omitted)) - xd_cov @ x[omitted].T
        weights = np.linalg.solve(deletion_matrix, resid[omitted])
        shift = xd_cov.T @ weights
        cross_hat = x[keep] @ xd_cov.T
        # Diagonal of the new hat matrix for the retained sample.
        hat_adjustment = np.linalg.solve(deletion_matrix, cross_hat.T).T
        h = h[keep] + np.einsum("ij,ij->i", cross_hat, hat_adjustment)
        resid = resid[keep] + cross_hat @ weights
        fitted = fit["y"][keep] - resid
        estimate -= shift[j]
        var_factor += xd_cov[:, j] @ np.linalg.solve(deletion_matrix, xd_cov[:, j])
    df = len(resid) - p
    sigma = np.sqrt((resid @ resid) / df)
    se = sigma * np.sqrt(var_factor)
    ci = estimate + np.array([-1, 1]) * stats.t.ppf(0.975, df) * se
    bins = pd.qcut(fitted, 10, labels=False, duplicates="drop")
    spread = pd.Series(resid).groupby(bins).std()
    return {
        "n": len(resid), "log_interaction": estimate, "SE_log": se,
        "ratio_difference_percent": 100 * np.expm1(estimate),
        "CI_low_percent": 100 * np.expm1(ci[0]), "CI_high_percent": 100 * np.expm1(ci[1]),
        "fitted_decile_SD_ratio": spread.max() / spread.min(),
        "standardized_residual_p999": np.quantile(resid / (sigma * np.sqrt(1 - h)), .999),
    }


def _plot_sensitivity(table, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    models = list(table["model_id"].unique())
    scenarios = list(table["scenario"].unique())
    fig, axes = plt.subplots(1, len(models), figsize=(3.5 + 2.6 * len(models), 4.9),
                             sharex=True, sharey=True, squeeze=False)
    for ax, model in zip(axes.flat, models):
        model_table = table[table["model_id"] == model].reset_index(drop=True)
        for i, row in model_table.iterrows():
            color = "#145C75" if i == 0 else "#53767B"
            ax.hlines(i, row["CI_low_percent"], row["CI_high_percent"], color=color, linewidth=1.6)
            ax.scatter(row["ratio_difference_percent"], i, color=color, s=28, zorder=2)
        ax.axvline(0, color="#A35B26", linestyle="--", linewidth=1)
        ax.set_title(model, fontsize=11)
        ax.grid(axis="x", color="#DCE2E3", alpha=.75)
        ax.set_axisbelow(True)
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.tick_params(axis="both", length=0, labelsize=9)
    axes.flat[0].set_yticks(range(len(scenarios)), scenarios)
    axes.flat[0].set_ylim(len(scenarios) - .5, -.5)
    fig.suptitle("Focal contrast under case deletion", x=.02, ha="left", fontweight="bold")
    fig.supxlabel("Difference from a ratio of ratios of 1 (%)", fontsize=10, y=.08)
    fig.text(.02, .015, "Points show estimates. Lines show ordinary 95% OLS confidence intervals.", fontsize=8)
    fig.tight_layout(rect=(0, .13, 1, .97))
    fig.savefig(out / "sensitivity_intervals.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def run_influence(offers, fits, shortlist, out):
    """Write grid screens, source-keyed cases and fixed/adaptive shortlist deletions."""
    table_dir = out / "tables"
    fig_dir = out / "figures"
    table_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)
    source_keys = pd.MultiIndex.from_frame(offers[["source_file", "source_row_index"]])
    if not source_keys.is_unique:
        raise ValueError("Duplicate source keys in common sample")
    fixed_groups = {
        "Top 10 Cook from Step 4": _positions(source_keys, STEP4_TOP_COOK),
        "Vienna private-room pair": _positions(source_keys, VIENNA_PAIR),
        "London private-room pair": _positions(source_keys, LONDON_PAIR),
        "Budapest coordinate-matched pair": _positions(source_keys, BUDAPEST_PAIR),
    }
    summaries, cases, sensitivity = [], [], []
    baseline = _influence(fits["M0"])
    baseline["cook_rank"] = stats.rankdata(-baseline["cook"], method="min")
    baseline["focal_rank"] = stats.rankdata(-abs(baseline["focal"]), method="min")
    for model_id, fit in fits.items():
        diagnostic = baseline if model_id == "M0" else _influence(fit)
        cook, focal, delta = (diagnostic[key] for key in ("cook", "focal", "delta"))
        n, p = fit["X"].shape
        cook_cut = stats.f.ppf(.5, p, n - p)
        cook_max, focal_max = np.argmax(cook), np.argmax(abs(focal))
        summaries.append({
            "model_id": model_id, "max_cook": cook[cook_max],
            "max_cook_analysis_row": offers.iloc[cook_max]["analysis_row"],
            "cook_cutoff": cook_cut, "cook_flag_count": np.sum(cook > cook_cut),
            "max_abs_focal_dfbetas": abs(focal[focal_max]),
            "max_abs_focal_dfbetas_analysis_row": offers.iloc[focal_max]["analysis_row"],
            "focal_dfbetas_cutoff": 2 / np.sqrt(n), "focal_dfbetas_flag_count": np.sum(abs(focal) > 2 / np.sqrt(n)),
            "max_leverage": np.max(fit["hat"]), "leverage_flag_count": np.sum(fit["hat"] > 2 * p / n),
            "max_abs_std_resid": np.max(abs(fit["stdresid"])), "abs_std_resid_above_4": np.sum(abs(fit["stdresid"]) > 4),
            "max_abs_dffits": np.max(abs(diagnostic["dffits"])),
            "abs_dffits_flag_count": np.sum(abs(diagnostic["dffits"]) > 2 * np.sqrt(p / n)),
        })
        cases.append(_case_table(model_id, offers, fit, diagnostic, baseline))
        if model_id not in shortlist:
            continue
        scenarios = {
            "All offers": np.array([], dtype=int),
            "Largest downward single shift": np.array([np.argmin(delta)]),
            "Largest upward single shift": np.array([np.argmax(delta)]),
            "Top 10 Cook (current fit)": _top(cook, 10),
            "Top 5 focal DFBETAS (current fit)": _top(abs(focal), 5),
            **fixed_groups,
        }
        for name, indices in scenarios.items():
            result = _deletion_result(fit, indices)
            if len(indices) == 1:
                np.testing.assert_allclose(result["log_interaction"] - fit["beta"][focal_column(fit)],
                                           delta[indices[0]], atol=1e-10)
            result["change_from_full_pp"] = result["ratio_difference_percent"] - 100 * np.expm1(fit["beta"][focal_column(fit)])
            omitted = offers.iloc[indices]
            sensitivity.append({"model_id": model_id, "scenario": name,
                                "omitted_analysis_rows": ", ".join(omitted["analysis_row"].astype(str)),
                                "omitted_source_keys": ", ".join(omitted["source_file"].astype(str) + "#" + omitted["source_row_index"].astype(str)),
                                **result})
    summary_table = pd.DataFrame(summaries)
    summary_table.to_csv(table_dir / "influence_summary.csv", index=False)
    pd.concat(cases, ignore_index=True).to_csv(table_dir / "influence_cases.csv", index=False)
    sensitivity_table = pd.DataFrame(sensitivity)
    sensitivity_table.to_csv(table_dir / "sensitivity.csv", index=False)
    _plot_sensitivity(sensitivity_table, fig_dir)
    return summary_table
