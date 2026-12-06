"""Reproduce M6 and audit the inputs before fitting any Step 7.2 candidate."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import t

HERE = Path(__file__).resolve().parent
STEP71 = HERE.parent / "step07_1_manual_combinations"
sys.path.insert(0, str(STEP71))
from models import FOCAL, fit_model, load_offers


# Entries cover every input column, including metadata and equivalent encodings.
FIELD_USE = {
    "source_row_index": "Source row key, paired with source_file",
    "realSum": "Response, fitted on the natural log scale",
    "room_type": "Focal factor and component of the existing city interaction",
    "room_shared": "Constant false in the retained sample",
    "room_private": "Equivalent to the private-room indicator",
    "person_capacity": "Existing linear size adjustment, audited at each observed value",
    "host_is_superhost": "Existing host adjustment",
    "multi": "Encoded by the 2-4 offers level of host_portfolio",
    "biz": "Encoded by the 5+ offers level of host_portfolio",
    "cleanliness_rating": "Existing linear and quadratic rating terms",
    "guest_satisfaction_overall": "Existing linear and quadratic rating terms",
    "bedrooms": "Already encoded by the four-level bedroom_group",
    "dist": "Existing distance-to-centre adjustment (km)",
    "metro_dist": "Existing raw metro-distance adjustment (km)",
    "attr_index": "Alternative scale of attr_index_norm within each city/day source",
    "attr_index_norm": "Existing linear and quadratic attraction terms",
    "rest_index": "Alternative scale of rest_index_norm within each city/day source",
    "rest_index_norm": "Existing restaurant-accessibility term",
    "lng": "Used in the within-city coordinate block",
    "lat": "Used in the within-city coordinate block",
    "city": "City adjustment, existing research interactions and spatial slopes",
    "day_type": "Focal factor and component of the existing city interaction",
    "source_file": "Source key and city/day metadata",
    "analysis_row": "Historical row ID",
    "host_portfolio": "Existing three-level host portfolio factor",
}


def audit_schema(offers, processed, raw_dir):
    with Path(processed).open(encoding="utf-8-sig", newline="") as stream:
        columns = next(csv.reader(stream))
    if set(columns) != set(FIELD_USE):
        raise ValueError("Processed input schema differs from the recorded field inventory.")
    raw_schema = None
    for filename in offers.source_file.unique():
        with (Path(raw_dir) / filename).open(encoding="utf-8-sig", newline="") as stream:
            headers = next(csv.reader(stream))
        if headers[0] != "":
            raise ValueError(f"Unrecognized raw row key in {filename}.")
        headers[0] = "source_row_index"
        if raw_schema is not None and headers != raw_schema:
            raise ValueError(f"Raw fields differ between source files at {filename}.")
        raw_schema = headers
    if set(raw_schema) - set(columns):
        raise ValueError("A raw input field is missing from the processed schema audit.")

    raw_index_scale = {}
    for field in ["attr_index", "rest_index"]:
        ratios = offers[field] / offers[field + "_norm"]
        ranges = ratios.groupby(offers.source_file).agg(["min", "max"])
        raw_index_scale[field] = (ranges["max"] - ranges["min"]).max()
        if not np.isfinite(ratios).all() or raw_index_scale[field] > 1e-10:
            raise ValueError(f"The source-specific proportionality check failed for {field}.")
    checks = [
        ~offers.room_shared,
        offers.room_private == (offers.room_type == "Private room"),
        (offers.multi == 1) == (offers.host_portfolio == "2-4 offers"),
        (offers.biz == 1) == (offers.host_portfolio == "5+ offers"),
    ]
    if not all(check.all() for check in checks):
        raise ValueError("Equivalent room or portfolio field no longer matches its encoding.")
    rows = []
    for field in columns:
        values = offers[field]
        numerical = pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values)
        rows.append(dict(field=field, origin="raw CSV" if field in raw_schema else "Part 1",
                         distinct=values.nunique(), missing=int(values.isna().sum()),
                         nonfinite_nonmissing=(int(np.isinf(values.dropna()).sum()) if numerical else None),
                         minimum=values.min() if numerical else None,
                         maximum=values.max() if numerical else None,
                         max_within_file_raw_to_normalized_ratio_span=raw_index_scale.get(field),
                         use=FIELD_USE[field]))
    return pd.DataFrame(rows)


def m6_verification(m6):
    n, rank = len(m6["y"]), m6["rank"]
    rss = m6["resid"] @ m6["resid"]
    neg2ll = n * (1 + np.log(2 * np.pi) + np.log(rss / n))
    i = m6["names"].index(FOCAL)
    beta = m6["beta"][i]
    se = m6["sigma"] * np.sqrt(m6["inv"][i, i])
    lo, hi = beta + se * t.ppf([.025, .975], n - rank)
    stats = dict(n=n, rank=rank, sse=rss, adjusted_r2=1 - (rss / (n-rank)) / m6["y"].var(ddof=1),
                 aic=neg2ll + 2*(rank+1), bic=neg2ll + np.log(n)*(rank+1),
                 residual_se=m6["sigma"], focal_log=beta, focal_se=se,
                 ci_low_pct=100*np.expm1(lo), ci_high_pct=100*np.expm1(hi))
    path = STEP71 / "tables" / "model_comparison.csv"
    reference = pd.read_csv(path).set_index("model_id", verify_integrity=True).loc["M6"]
    reference["sse"] = reference.residual_se**2 * (reference.n - reference["rank"])
    if m6["model_id"] != "M6" or m6["formula"] != reference.formula:
        raise ValueError("The preflight must use the recorded M6 specification.")
    rows = []
    for metric, value in stats.items():
        error = abs(value - reference[metric])
        if not np.isfinite(error) or error > 1e-7:
            raise ValueError(f"M6 {metric} differs from Step 7.1 ({error=}).")
        rows.append(dict(metric=metric, step71=reference[metric], reproduced=value,
                         absolute_difference=error))
    return pd.DataFrame(rows)


def run_preflight(offers, m6, tables, processed, raw_dir):
    """Write the schema, M6 verification, and residual means by observed capacity."""
    tables = Path(tables)
    tables.mkdir(exist_ok=True, parents=True)
    schema = audit_schema(offers, processed, raw_dir)
    schema.to_csv(tables / "preflight_schema.csv", index=False)
    m6_verification(m6).to_csv(tables / "preflight_m6.csv", index=False)
    rows = offers[["person_capacity", "room_type"]].copy()
    rows["stdres"] = m6["stdresid"]
    rows["res"] = m6["resid"]
    summaries = []
    for factors in [["person_capacity"], ["room_type", "person_capacity"]]:
        grouped = rows.groupby(factors, observed=True).agg(
            n=("stdres", "size"), mean_standardized=("stdres", "mean"),
            median_standardized=("stdres", "median"), sd_standardized=("stdres", "std"),
            mean_log_residual=("res", "mean")).reset_index()
        if "room_type" not in factors:
            grouped["room_type"] = "All offers"
        if grouped.n.sum() != len(offers):
            raise ValueError("Capacity summary lost analysis rows.")
        summaries.append(grouped)
    profile = pd.concat(summaries, ignore_index=True)
    profile[["room_type", "person_capacity", "n", "mean_standardized",
             "median_standardized", "sd_standardized", "mean_log_residual"]].to_csv(
                 tables / "preflight_capacity.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--out", type=Path, default=HERE, help="Parent of tables/")
    args = parser.parse_args()
    roots = ("project_part1_final", "STA302_FinalProject_Group199 copy/part1_regression")
    candidates = (HERE.parents[1] / path / "data/processed/part1_offers.csv" for path in roots)
    processed = args.processed or next((path for path in candidates if path.is_file()), None)
    if processed is None:
        parser.error("Pass --processed /path/to/part1_offers.csv")
    raw_dir = args.raw_dir or processed.parent.parent / "raw"
    offers = load_offers(processed, raw_dir)
    run_preflight(offers, fit_model(offers, "M6"), args.out / "tables", processed, raw_dir)
