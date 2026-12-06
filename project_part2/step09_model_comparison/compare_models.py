"""Compare the three Step 9 candidates on the pinned offers. Run from the project root."""

import argparse
from hashlib import sha1
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import linalg, stats

STEP = Path(__file__).resolve().parent
ROOT = STEP.parents[1]
STEP72 = STEP.parent / "step07_2_constrained_selection"
STEP8 = STEP.parent / "step08_optional_terms"
sys.path[:0] = [str(STEP72), str(STEP8)]

from catalog import _metrics, fit_candidate
from models import PROCESSED_BLOB, load_offers
from review_optional_terms import reference_and_catalog


def blob(path):
    data = path.read_bytes()
    return sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def fit_reduction(reference, formula):
    """Fit C1 on exactly the F design after deleting the sole raw distance column."""
    names = reference["names"]
    keep = [i for i, name in enumerate(names) if name != "metro_dist"]
    if len(keep) != len(names) - 1:
        raise ValueError("Expected exactly one metro_dist column in F.")
    x = reference["X"][:, keep]
    y = reference["y"]
    u, s, vt = linalg.svd(x, full_matrices=False)
    rank = int(np.sum(s > s[0] * max(x.shape) * np.finfo(s.dtype).eps))
    if rank != x.shape[1]:
        raise ValueError(f"The reduced design has rank {rank} for {x.shape[1]} columns.")
    beta = vt.T @ ((u.T @ y) / s)
    fitted = x @ beta
    resid = y - fitted
    hat = (u * u).sum(axis=1)
    sigma = np.sqrt((resid @ resid) / (len(y) - rank))
    scaled_v = vt.T / s
    return dict(model_id="C1", formula=formula, names=[names[i] for i in keep], X=x, y=y,
                rank=rank, beta=beta, inv=scaled_v @ scaled_v.T, fitted=fitted, resid=resid,
                sigma=sigma, hat=hat, stdresid=resid / (sigma * np.sqrt(1 - hat)),
                analysis_rows=reference["analysis_rows"])


def fit_models(offers, processed):
    """Verify the archived full models and their common design before comparing C1."""
    for field in ("realSum", "metro_dist", "rest_index_norm"):
        values = offers[field].to_numpy()
        if not (np.isfinite(values) & (values > 0)).all():
            raise ValueError(f"Log input {field} must be finite and strictly positive.")
    raw = fit_candidate(offers, "R3", room_slope=True)
    log = fit_candidate(offers, "R3", room_slope=True, log_metro=True)
    review = pd.read_csv(STEP8 / "tables/term_review.csv")
    prior = pd.read_csv(STEP72 / "tables/catalog_comparison.csv").set_index("model_id").loc["R3-I"]
    published_log = pd.read_csv(STEP72 / "tables/log_metro_sensitivity.csv").set_index("model_id").loc["R3-I-L"]
    ref, catalog = reference_and_catalog(offers, raw, processed, review, prior)
    frozen = pd.read_csv(STEP8 / "tables/candidate_catalog.csv").set_index("candidate_id")
    catalog = catalog.set_index("candidate_id")
    checks = ref.to_dict("records")

    def check(name, expected, actual, atol=None, engine="Step 9"):
        error = None if atol is None else abs(actual - expected)
        passed = expected == actual if atol is None else np.isfinite(error) and error <= atol
        if not passed:
            raise ValueError(f"{name}: expected {expected}, observed {actual}")
        checks.append(dict(metric=name, expected=expected, observed=actual, absolute_error=error,
                           tolerance=atol, passed=True, engine=engine))

    check("processed_git_blob", PROCESSED_BLOB, blob(processed))
    # These are Git blob IDs at the Step 7.2 handoff commit f449137e8d.
    pinned = {
        "step07_1_manual_combinations/models.py": "d44457de9ed2564024aff033e08423f936852467",
        "step07_2_constrained_selection/catalog.py": "0e71f50e941a6dba37a4fd3413a5a7a4497341b5",
        "step07_2_constrained_selection/tables/catalog_comparison.csv": "4981250f50fa2dd14857bba88f1e47b95692be49",
        "step07_2_constrained_selection/tables/log_metro_sensitivity.csv": "d69221a72c2e3748c76a4e4350fdadff0c6e3f66",
        "step07_2_constrained_selection/tables/matched_deletion_cases.csv": "08b599ae09cffb229056b539813d162d9e2a1858",
    }
    for relative, expected in pinned.items():
        check(f"pinned_source/{relative}", expected, blob(STEP.parent / relative))
    flags = offers[["multi", "biz"]]
    check("portfolio_flags_valid", True, flags.isin([0, 1]).all().all() and flags.sum(axis=1).le(1).all())
    portfolio = np.select([offers.biz == 1, offers.multi == 1], ["5+ offers", "2-4 offers"], default="Single offer")
    check("host_portfolio_matches_source_flags", True, np.array_equal(portfolio, offers.host_portfolio))
    check("frozen_F_C1_catalog", True, frozen.exact_formula.equals(catalog.exact_formula))
    check("positive_finite_log_inputs", True,
          all((np.isfinite(offers[k]) & (offers[k] > 0)).all()
              for k in ("realSum", "metro_dist", "rest_index_norm")))
    check("L_archived_formula", published_log.formula, log["formula"])
    for key, value in _metrics(log).items():
        tol = 1e-7 if key in ("sse", "aic", "bic") else 1e-10
        check(f"L_{key}", published_log[key], value, 0 if key in ("rank", "n") else tol)
    c1 = fit_reduction(raw, frozen.loc["C1", "exact_formula"])
    fits = {"F": raw, "C1": c1, "L": log}
    for model, fit in fits.items():
        fit["model_id"] = model
        check(f"{model}_identical_ordered_rows", True, np.array_equal(fit["analysis_rows"], offers.analysis_row))
        check(f"{model}_identical_response", True, np.array_equal(fit["y"], np.log(offers.realSum)))
        check(f"{model}_finite_design", True, np.isfinite(fit["X"]).all())
        check(f"{model}_full_rank", 67 if model == "C1" else 68, fit["rank"], 0)
    for model, term, values in (("F", "metro_dist", offers.metro_dist),
                                ("L", "log(metro_dist)", np.log(offers.metro_dist))):
        fit = fits[model]
        j = fit["names"].index(term)
        retained = [i for i in range(len(fit["names"])) if i != j]
        check(f"{model}_shares_C1_design", True,
              [fit["names"][i] for i in retained] == c1["names"]
              and np.array_equal(fit["X"][:, retained], c1["X"]))
        check(f"{model}_additional_column_values", True, np.array_equal(fit["X"][:, j], values))
    return fits, pd.DataFrame(checks)


def write_comparisons(fits, out):
    metrics = {model: _metrics(fit) for model, fit in fits.items()}
    f = metrics["F"]
    comparisons, targets, nested = [], [], []
    for model, m in metrics.items():
        comparisons.append(dict(model=model, formula=fits[model]["formula"], n=m["n"], rank=m["rank"],
                                coefficients=len(fits[model]["beta"]), residual_df=m["n"] - m["rank"],
                                ic_parameters=m["rank"] + 1,
                                **{k: m[k] for k in ("sse", "rse", "adjusted_r2", "aic", "bic")},
                                **{k + "_minus_F": m[k] - f[k] for k in ("aic", "bic", "adjusted_r2")}))
        delta = m["focal_pct"] - f["focal_pct"]
        width = m["ci_high_pct"] - m["ci_low_pct"]
        log_width = m["ci_high_log"] - m["ci_low_log"]
        targets.append(dict(model=model, **{k: m[k] for k in ("focal_log", "focal_se", "ci_low_log", "ci_high_log",
                                                              "ratio_of_ratios", "focal_pct", "ci_low_pct", "ci_high_pct")},
                            ci_low_ratio=np.exp(m["ci_low_log"]), ci_high_ratio=np.exp(m["ci_high_log"]),
                            change_vs_F_pp=delta, abs_change_vs_F_pp=abs(delta), se_minus_F=m["focal_se"] - f["focal_se"],
                            ci_width_log=log_width, ci_width_log_minus_F=log_width - (f["ci_high_log"] - f["ci_low_log"]),
                            ci_width_pp=width, ci_width_minus_F_pp=width - (f["ci_high_pct"] - f["ci_low_pct"])))
    reduced = metrics["C1"]
    for full, term in (("F", "metro_dist"), ("L", "log(metro_dist)")):
        m = metrics[full]
        q = m["rank"] - reduced["rank"]
        df = m["n"] - m["rank"]
        diff = reduced["sse"] - m["sse"]
        statistic = (diff / q) / (m["sse"] / df)
        # With one extra predictor this is also the squared ordinary coefficient t statistic.
        fit = fits[full]
        j = fit["names"].index(term)
        se = m["rse"] * np.sqrt(fit["inv"][j, j])
        np.testing.assert_allclose(statistic, (fit["beta"][j] / se) ** 2, rtol=1e-9, atol=1e-10)
        nested.append(dict(reduced="C1", full=full, added_term=term, n=m["n"], df_num=q, df_den=df,
                           sse_reduced=reduced["sse"], sse_full=m["sse"], sse_increase=diff,
                           sse_increase_pct_of_full=100 * diff / m["sse"], f_statistic=statistic,
                           ordinary_p=stats.f.sf(statistic, q, df), partial_r2=diff / reduced["sse"],
                           added_term_estimate=fit["beta"][j], added_term_se=se))
    for name, records in (("model_comparison", comparisons), ("focal_contrasts", targets),
                          ("nested_comparisons", nested)):
        pd.DataFrame(records).to_csv(out / f"{name}.csv", index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, default=ROOT / "project_part1_final/data/processed/part1_offers.csv")
    parser.add_argument("--raw-dir", type=Path, help="Defaults to the raw folder alongside processed.")
    parser.add_argument("--out", type=Path, default=STEP, help="Destination for tables/ and figures/.")
    args = parser.parse_args()
    offers = load_offers(args.processed, args.raw_dir or args.processed.parent.parent / "raw")
    fits, checks = fit_models(offers, args.processed)
    tables, figures = args.out / "tables", args.out / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    checks.to_csv(tables / "reference_check.csv", index=False)
    write_comparisons(fits, tables)
    from diagnostics09 import run_diagnostics
    from influence09 import run_influence
    from figures09 import make_figures
    run_diagnostics(offers, fits, tables)
    run_influence(offers, fits, tables)
    make_figures(offers, fits, tables, figures)
    print(f"Compared F, C1 and L on {len(offers):,} offers; {len(checks)} reference checks passed.")


if __name__ == "__main__":
    main()
