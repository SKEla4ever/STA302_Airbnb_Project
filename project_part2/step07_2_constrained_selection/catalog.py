"""Generate the frozen six-model Step 7.2 catalog and compare its Gaussian OLS fits."""

from itertools import product
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.linalg import qr, solve_triangular
from scipy.stats import t

STEP71 = Path(__file__).resolve().parents[1] / "step07_1_manual_combinations"
if str(STEP71) not in sys.path:
    sys.path.insert(0, str(STEP71))

from models import FOCAL, design_matrix, fit_model, formula_for


RESTAURANT_FORMS = {
    "R1": "linear",
    "R2": "linear + centered quadratic",
    "R3": "natural log",
}
ROOM_SLOPE = "room_typeEntire home/apt:person_capacity"
REST_SQUARE = "I(rest_c^2)"


def fit_candidate(offers, restaurant, room_slope=False, cap_quad=False, log_metro=False):
    """Keep the M6 design and source order; change only declared terms."""
    if restaurant not in RESTAURANT_FORMS:
        raise ValueError(f"Unknown restaurant representation: {restaurant}")
    if cap_quad:
        raise ValueError("The frozen catalog excludes a capacity quadratic.")
    model_id = restaurant + ("-I" if room_slope else "") + ("-L" if log_metro else "")
    index = offers["rest_index_norm"].to_numpy(dtype=float)
    if not np.isfinite(index).all() or np.any(index <= 0):
        raise ValueError("The common sample must contain only positive, finite restaurant indices.")

    # For R1 use the historical fit directly, including its treatment coding.
    base = "M7" if log_metro else "M6"
    if restaurant == "R1" and not room_slope:
        fit = fit_model(offers, base)
        fit["model_id"] = model_id
    else:
        names, X = design_matrix(offers, base)
        formula = formula_for(base)
        if restaurant == "R2":
            rest_c = index - index.mean()
            names.append(REST_SQUARE)
            X = np.column_stack((X, rest_c ** 2))
            formula += " + " + REST_SQUARE
        if restaurant == "R3":
            j = names.index("rest_index_norm")
            names[j] = "log(rest_index_norm)"
            X[:, j] = np.log(index)
            formula = formula.replace(" + rest_index_norm + ", " + log(rest_index_norm) + ")
        if room_slope:
            entire = X[:, names.index("room_typeEntire home/apt")]
            capacity = X[:, names.index("person_capacity")]
            X = np.column_stack((X, entire * capacity))
            names.append(ROOM_SLOPE)
            formula += " + room_type:person_capacity"

        y = np.log(offers["realSum"].to_numpy())
        # Step 7.1 uses economy QR; the leverage is the squared row norm of Q.
        q, r = qr(X, mode="economic", check_finite=False)
        rank = np.linalg.matrix_rank(r)
        if rank != len(names):
            raise ValueError(f"{model_id} rank {rank} falls below {len(names)} columns.")
        beta = solve_triangular(r, q.T @ y)
        inverse_r = solve_triangular(r, np.eye(rank))
        inv = inverse_r @ inverse_r.T
        hat = np.einsum("ij,ij->i", q, q)
        fitted = X @ beta
        resid = y - fitted
        sigma = np.sqrt(resid @ resid / (len(y) - rank))
        stdresid = resid / (sigma * np.sqrt(1 - hat))
        fit = dict(model_id=model_id, formula=formula, names=names, X=X, y=y, beta=beta,
                   inv=inv, fitted=fitted, resid=resid, stdresid=stdresid, hat=hat,
                   rank=int(rank), sigma=sigma)

    fit.update(restaurant=restaurant, room_capacity=room_slope, log_metro=log_metro,
               analysis_rows=offers["analysis_row"].to_numpy())
    return fit


def fit_catalog(offers):
    """Enumerate the declared raw-metro primary models."""
    fits = {}
    for restaurant, room_slope in product(RESTAURANT_FORMS, (False, True)):
        fit = fit_candidate(offers, restaurant, room_slope)
        fits[fit["model_id"]] = fit
    return fits


def _metrics(fit):
    n = len(fit["y"])
    p = fit["rank"]
    sse = fit["resid"] @ fit["resid"]
    neg2ll = n * (np.log(2 * np.pi) + 1 + np.log(sse / n))
    j = fit["names"].index(FOCAL)
    delta = fit["beta"][j]
    se = fit["sigma"] * np.sqrt(fit["inv"][j, j])
    lo, hi = delta + np.array([-1, 1]) * t.ppf(0.975, n - p) * se
    return dict(n=n, rank=p, sse=sse, rse=fit["sigma"],
                adjusted_r2=1 - sse / (n - p) / np.var(fit["y"], ddof=1),
                aic=neg2ll + 2 * (p + 1), bic=neg2ll + np.log(n) * (p + 1),
                focal_log=delta, focal_se=se, ci_low_log=lo, ci_high_log=hi,
                ratio_of_ratios=np.exp(delta), focal_pct=100 * np.expm1(delta),
                ci_low_pct=100 * np.expm1(lo), ci_high_pct=100 * np.expm1(hi))


def comparison_table(fits, reference):
    """Summarize against historical M6. Only primary raw-metro candidates receive ranks."""
    base = _metrics(reference)
    rows = []
    for key, fit in fits.items():
        if key != fit["model_id"] or not np.array_equal(reference["y"], fit["y"]):
            raise ValueError(f"{key} has an inconsistent identifier or response vector.")
        if not np.array_equal(fit["analysis_rows"], np.arange(1, len(fit["y"]) + 1)):
            raise ValueError(f"{key} has different analysis rows or ordering than M6.")
        stats = _metrics(fit)
        family = fit["restaurant"]
        log_metro = fit["log_metro"]
        vif_cols = {
            "focal_vif": FOCAL,
            "attraction_vif": "attr_index_norm",
            "restaurant_vif": "log(rest_index_norm)" if family == "R3" else "rest_index_norm",
            "restaurant_quadratic_vif": REST_SQUARE,
            "capacity_vif": "person_capacity",
            "room_capacity_vif": ROOM_SLOPE,
            "metro_vif": "log(metro_dist)" if log_metro else "metro_dist",
        }
        vifs = {}
        for label, col in vif_cols.items():
            if col in fit["names"]:
                j = fit["names"].index(col)
                vifs[label] = len(fit["y"]) * fit["X"][:, j].var() * fit["inv"][j, j]
            else:
                vifs[label] = np.nan
        rows.append(dict(model_id=key, restaurant_form=RESTAURANT_FORMS[family],
                         room_capacity=fit["room_capacity"], metro_form="log" if log_metro else "raw",
                         formula=fit["formula"], **stats, aic_minus_M6=stats["aic"] - base["aic"],
                         bic_minus_M6=stats["bic"] - base["bic"],
                         sse_change_pct_vs_M6=100 * (stats["sse"] / base["sse"] - 1),
                         focal_change_pp_vs_M6=stats["focal_pct"] - base["focal_pct"], **vifs))

    table = pd.DataFrame(rows)
    primary = table.metro_form == "raw"
    for metric in ["aic", "bic"]:
        table[metric + "_rank"] = table[metric].where(primary).rank(method="min").astype("Int64")
    return table.sort_values(["aic_rank", "model_id"], kind="stable").reset_index(drop=True)
