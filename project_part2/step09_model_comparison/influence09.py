"""Fit each Step 9 specification on the same archived Step 7.2 deletion sets."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import f as f_distribution

STEP72 = Path(__file__).resolve().parents[1] / "step07_2_constrained_selection"
if str(STEP72) not in sys.path:
    sys.path.insert(0, str(STEP72))

from stability72 import _fixed_bins, _sensitivity_fit
from models import FACTOR_LEVELS


def _deletion_sets(offers):
    """Match the archived (file, row-in-file) keys and check the analysis-row IDs."""
    snapshots = pd.read_csv(STEP72 / "tables/matched_deletion_sensitivity.csv")
    reference = snapshots.loc[snapshots.model_id.eq("R3-I")].set_index("scenario", verify_integrity=True)
    cases = pd.read_csv(STEP72 / "tables/matched_deletion_cases.csv")
    keys = ["source_file", "source_row_index"]
    lookup = pd.MultiIndex.from_frame(offers[keys])
    if not lookup.is_unique or cases.duplicated(["scenario", *keys]).any():
        raise ValueError("Ambiguous source identity in the Step 7.2 deletion sets")
    if set(cases.scenario) != set(reference.index[reference.omitted_n.gt(0)]):
        raise ValueError("The Step 7.2 case manifest and sensitivity table have different scenarios")
    positions = lookup.get_indexer(pd.MultiIndex.from_frame(cases[keys]))
    if (positions < 0).any() or not np.array_equal(offers.analysis_row.iloc[positions], cases.analysis_row):
        raise ValueError("Archived deletion cases disagree with the pinned sample")
    return reference, cases, positions


def _check_subset(offers, fits, keep):
    """Check treatment levels, row alignment and exact column-by-column nesting after deletion."""
    reduced = fits["C1"]
    kept = offers.loc[keep]
    for field, levels in FACTOR_LEVELS.items():
        if set(kept[field]) != set(levels):
            raise ValueError(f"Deletion removed a {field} factor level")
    for model, metro in [("F", "metro_dist"), ("L", "log(metro_dist)")]:
        full = fits[model]
        if [term for term in full["names"] if term != metro] != reduced["names"]:
            raise ValueError(f"C1 does not have the expected {model} subdesign")
        indices = [full["names"].index(term) for term in reduced["names"]]
        if not np.array_equal(full["X"][keep][:, indices], reduced["X"][keep]):
            raise ValueError(f"C1 and {model} have different retained design columns")
    for model, fit in fits.items():
        if not np.array_equal(fit["analysis_rows"][keep], kept.analysis_row):
            raise ValueError(f"{model} retained-row order differs from the source")
        if not np.array_equal(fit["y"][keep], np.log(kept.realSum)):
            raise ValueError(f"{model} retained response differs from the source")


def run_influence(offers, fits, tables_dir):
    """Write scenario-level comparisons and the separate source-keyed deletion manifest."""
    reference, cases, positions = _deletion_sets(offers)
    rest_bins = _fixed_bins(offers.rest_index_norm.to_numpy())
    capacity_groups = pd.MultiIndex.from_frame(offers[["room_type", "person_capacity"]]).factorize()[0]
    rows = []
    for scenario, archived in reference.iterrows():
        keep = np.ones(len(offers), dtype=bool)
        keep[positions[cases.scenario.eq(scenario)]] = False
        if np.count_nonzero(~keep) != archived.omitted_n or keep.sum() != archived.n:
            raise ValueError(f"Retained sample differs from Step 7.2 for {scenario}")
        _check_subset(offers, fits, keep)
        for model in ["F", "C1", "L"]:
            fit = fits[model]
            # The archived helper refits directly by QR on the previously prepared columns.
            result = _sensitivity_fit(fit, keep, rest_bins, capacity_groups)
            if result["n"] != keep.sum() or result["rank"] != len(fit["names"]):
                raise ValueError(f"{model} lost rows or design rank in {scenario}")
            if model == "F":
                for metric, tol in [("SSE", 1e-7), ("AIC", 1e-7), ("BIC", 1e-7),
                                    ("focal_log", 1e-10), ("focal_SE", 1e-10),
                                    ("focal_pct", 1e-10), ("focal_low_pct", 1e-10), ("focal_high_pct", 1e-10)]:
                    np.testing.assert_allclose(result[metric], archived[metric], rtol=0, atol=tol,
                                               err_msg=f"F / {scenario} / {metric}")
            df = result["n"] - result["rank"]
            rows.append(dict(
                scenario=scenario, model=model, omitted_n=int(archived.omitted_n), n=result["n"],
                rank=result["rank"], residual_df=df, levels_preserved=True, nesting_verified=True,
                sse=result["SSE"], rse=np.sqrt(result["SSE"] / df), aic=result["AIC"], bic=result["BIC"],
                focal_log=result["focal_log"], focal_se=result["focal_SE"], focal_pct=result["focal_pct"],
                ci_low_pct=result["focal_low_pct"], ci_high_pct=result["focal_high_pct"],
            ))
    table = pd.DataFrame(rows)
    primary = table.loc[table.scenario.eq("All offers")].set_index("model")
    table["focal_change_pp_vs_complete_same_model"] = table.focal_pct - table.model.map(primary.focal_pct)
    full = table.loc[table.model.eq("F")].set_index("scenario")
    table["focal_change_pp_vs_matched_F"] = table.focal_pct - table.scenario.map(full.focal_pct)
    for metric in ["sse", "aic", "bic"]:
        table[f"{metric}_minus_matched_F"] = table[metric] - table.scenario.map(full[metric])

    # Within each subset, evaluate C1 versus F and C1 versus L independently.
    reduced = table.loc[table.model.eq("C1")].set_index("scenario")
    base_rows = table.loc[table.model.ne("C1")]
    q = base_rows["rank"] - base_rows.scenario.map(reduced["rank"])
    gain = base_rows.scenario.map(reduced.sse) - base_rows.sse
    if not q.eq(1).all() or gain.lt(0).any():
        raise ValueError("Unexpected rank difference or SSE gain in a nested deletion comparison")
    f_stat = gain / q / (base_rows.sse / base_rows.residual_df)
    table.loc[base_rows.index, "c1_minus_model_sse"] = gain
    table.loc[base_rows.index, "c1_minus_model_aic"] = base_rows.scenario.map(reduced.aic) - base_rows.aic
    table.loc[base_rows.index, "c1_minus_model_bic"] = base_rows.scenario.map(reduced.bic) - base_rows.bic
    table.loc[base_rows.index, "partial_r2_for_metro"] = gain / base_rows.scenario.map(reduced.sse)
    table.loc[base_rows.index, "partial_F_1df_for_metro"] = f_stat
    table.loc[base_rows.index, "partial_F_p_for_metro"] = f_distribution.sf(f_stat, q, base_rows.residual_df)
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    cases[["scenario", "analysis_row", "source_file", "source_row_index"]].to_csv(
        tables_dir / "influence_deletion_cases.csv", index=False)
    table.to_csv(tables_dir / "influence_sensitivity.csv", index=False)
    return table
