"""Audit the targeted model-building decisions and the conditional metro check."""
from pathlib import Path

import numpy as np
import pandas as pd

from step8_models import build_design, fit_ols, load_data

TABLES = Path(__file__).resolve().parent / "tables"
METRO_LABELS = ("<0.10", "0.10–0.25", "0.25–0.50", "0.50–1", "1–2", "≥2")
METRO_BREAKS = (0, .10, .25, .50, 1, 2, np.inf)


def metro_profiles(offers):
    bins = pd.cut(offers.metro_dist, METRO_BREAKS, right=False, labels=METRO_LABELS)
    records = []
    for model in ("M130", "M130_metro_raw", "M139", "M139_metro_raw"):
        names, x = build_design(offers, model)
        fit = fit_ols(names, x, np.log(offers.realSum))
        frame = pd.DataFrame({"band_km": bins, "city": offers.city, "residual": fit["resid"]})
        for groups in (["band_km"], ["city", "band_km"]):
            summary = frame.groupby(groups, observed=False)["residual"].agg(["size", "mean", "std"]).reset_index()
            if "city" not in groups:
                summary["city"] = "all"
            summary["model"] = model
            records.append(summary)
    result = pd.concat(records, ignore_index=True).rename(columns={
        "size": "n", "mean": "mean_residual_log", "std": "sd_residual_log"})
    result["n_lt_30"] = result.n < 30
    assert (result.loc[result.city == "all"].groupby("model").n.sum() == len(offers)).all()
    return result[["model", "city", "band_km", "n", "mean_residual_log", "sd_residual_log", "n_lt_30"]]


def term_review():
    rows = [
        ("Intercept, city, day, room", "Protected", "Keep all levels and parents", "Define the comparison and city baselines. There are 40 populated city × day × room cells.", "candidate_catalog.csv; profiles/"),
        ("city × day, city × room, day × room", "Protected", "Retain on every branch", "Allow city-specific day and room contrasts. Day × room defines the research target. H requires all three parents.", "focal_contrasts.csv"),
        ("Bedroom group", "Adjustment", "Retain the whole factor", "Studio, 1, 2 and 3+ bedrooms measure listing size conditional on guest capacity.", "candidate_catalog.csv"),
        ("Superhost and host portfolio", "Adjustment", "Retain both complete factors", "Part 1 explicitly conditions on the badge and portfolio. Omission changes the comparison and was already reviewed in the historical Step 8.", "candidate_catalog.csv"),
        ("Cleanliness and guest satisfaction", "Adjustment", "Keep linear and centered quadratic terms", "Keep the original centers 9 and 93 and the linear parents. Re-express these inputs in the supplemental power experiment.", "candidate_catalog.csv; boxcox/"),
        ("Centre distance D", "Location adjustment", "Retain pooled slope; review nine city slope deviations", "A km from the city centre can have a different meaning across markets. Compare S_C1 with S_dist and inspect within-city distance profiles.", "nested_comparisons.csv; profiles/"),
        ("Attraction A", "Location adjustment", "Retain linear and common quadratic; review nine slope deviations", "The baseline curve retains its center at 13. City-specific linear slopes allow different gradients while sharing curvature.", "nested_comparisons.csv; profiles/"),
        ("Restaurant R", "Location adjustment", "Retain log term; review nine city slope deviations", "Attraction and restaurant access may overlap. Assess their joint contribution with D and the coordinate surface.", "nested_comparisons.csv; profiles/"),
        ("LOC = D + A + R", "Location adjustment", "Carry on 124, M130 and M139", "Compare S_C1 with S_location and S_surface with S_location_surface. The two tests answer different questions.", "nested_comparisons.csv"),
        ("Linear city-specific coordinates", "Location adjustment", "Retain for all fits", "Local linear gradients underlie the city-specific quadratic surfaces. Within-city centering preserves lower-order terms.", "candidate_catalog.csv; profiles/"),
        ("Coordinate curvature Q", "Mean structure", "Carry u², uv, v² by city on 124, M130 and M139", "Compare S_C1 with S_surface and S_location with S_location_surface. Assess geographic residual means and leverage together.", "nested_comparisons.csv; profiles/"),
        ("Room-specific capacity K", "Listing size", "Keep the linear comparator 124 and the factor in M130/M139", "Levels 2–6 within each room add six dimensions beyond the two linear slopes. Zero training residual means within the ten groups follow from OLS.", "nested_comparisons.csv; profiles/"),
        ("Research heterogeneity H", "Research contrast", "Keep both common and city-specific branches for Step 9", "H tests equality of ten contrasts. All city, day and room main effects and pairwise interactions remain present. Cell-centered training residuals follow from OLS.", "nested_comparisons.csv; focal_contrasts.csv"),
        ("Raw metro", "Matched sensitivity", "Advance both 131 and 140", "Transit accessibility is a distinct Part 1 adjustment. Evaluate its conditional contribution under enhanced location control.", "metro_band_profiles.csv; nested_comparisons.csv"),
        ("Log metro on enhanced designs", "Conditional sensitivity", "Defer", "Across the six fixed bands, omitted-metro residual means oscillate and are close to zero below 100 m in both branches. Within-city patterns vary. Evidence did not motivate a common steep near-station curve.", "metro_band_profiles.csv"),
        ("Separate Q/LOC deletions from fully expanded models", "Optional reduction", "Defer", "Conditional comparisons at 124 and K at 130 already isolate the planned construction questions. High-leverage records are evaluated directly with matched deletions.", "comparison_plan.csv; profiles/"),
        ("Joint power transformations", "Requested sensitivity", "Keep separate from the log-price shortlist", "Changing response power changes the target. Evaluate the response and predictor changes separately and jointly on identical rows.", "boxcox/"),
    ]
    return pd.DataFrame(rows, columns=["block", "role", "disposition", "reason_and_hierarchy", "evidence_files"])


if __name__ == "__main__":
    TABLES.mkdir(exist_ok=True)
    metro_profiles(load_data()).to_csv(TABLES / "metro_band_profiles.csv", index=False)
    term_review().to_csv(TABLES / "term_review.csv", index=False)
