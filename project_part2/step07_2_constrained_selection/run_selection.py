"""Execute the frozen Step 7.2 catalog on the verified Step 7.1 input."""
import argparse
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "step07_1_manual_combinations"
sys.path.insert(0, str(PREVIOUS))
from models import fit_model, load_offers
from catalog import comparison_table, fit_candidate, fit_catalog
from preflight import run_preflight
from diagnostics72 import run_diagnostics
from stability72 import run_stability


def select_shortlist(ranking):
    winner = ranking.loc[ranking.aic.idxmin()]
    bic_winner = ranking.loc[ranking.bic.idxmin(), "model_id"]
    ids = list(dict.fromkeys(["R1", winner.model_id, bic_winner]))
    if winner.model_id == bic_winner:
        other_form = ranking.loc[(ranking.room_capacity == winner.room_capacity) &
                                 (ranking.restaurant_form != winner.restaurant_form)]
        alternate = other_form.sort_values("aic").iloc[0].model_id
        if alternate not in ids:
            ids.append(alternate)
    return ids


def historical_references():
    source = pd.read_csv(PREVIOUS / "tables" / "model_comparison.csv")
    fields = ["model_id", "n", "rank", "adjusted_r2", "aic", "bic",
              "focal_log", "focal_pct", "ci_low_pct", "ci_high_pct", "formula"]
    return source.loc[source.model_id.isin(["M4", "M6", "M7"]), fields].copy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    paths = [HERE.parents[1] / path / "data/processed/part1_offers.csv" for path in
             ["project_part1_final", "STA302_FinalProject_Group199 copy/part1_regression"]]
    processed = args.processed or next((path for path in paths if path.is_file()), None)
    if processed is None:
        parser.error("Specify --processed /path/to/part1_offers.csv and --raw-dir /path/to/raw")
    raw_dir = args.raw_dir or processed.parent.parent / "raw"
    out = args.out.resolve()
    tables = out / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)

    offers = load_offers(processed, raw_dir)
    m6 = fit_model(offers, "M6")
    run_preflight(offers, m6, tables, processed, raw_dir)
    fits = fit_catalog(offers)
    assert len(fits) == 6
    np.testing.assert_allclose(fits["R1"]["fitted"], m6["fitted"], atol=1e-9, rtol=0)
    ranking = comparison_table(fits, m6)
    shortlist = select_shortlist(ranking)
    ranking["shortlist"] = ranking.model_id.isin(shortlist)
    for supplement in (run_diagnostics(offers, fits, shortlist, out),
                       run_stability(offers, fits, shortlist, out)):
        assert set(supplement.model_id) == set(ranking.model_id)
        cols = ["model_id"] + [col for col in supplement if col not in ranking]
        ranking = ranking.merge(supplement[cols], on="model_id", validate="one_to_one")
    ranking = ranking.sort_values("aic")
    ranking.to_csv(tables / "catalog_comparison.csv", index=False)

    log_fits = {}
    for mid in shortlist:
        primary = fits[mid]
        fit = fit_candidate(offers, primary["restaurant"], room_slope=primary["room_capacity"],
                            log_metro=True)
        log_fits[fit["model_id"]] = fit
    sensitivity = comparison_table(log_fits, m6)
    sensitivity["raw_model_id"] = sensitivity.model_id.str.removesuffix("-L")
    raw = ranking.set_index("model_id")
    for metric in ["aic", "bic", "sse", "focal_pct"]:
        sensitivity[metric + "_minus_matched_raw"] = (sensitivity[metric] -
            sensitivity.raw_model_id.map(raw[metric]))
    refs = historical_references()
    archived = refs.set_index("model_id")
    for current, historical_id in [(ranking.loc[ranking.model_id == "R1"], "M6"),
                                   (sensitivity.loc[sensitivity.model_id == "R1-L"], "M7")]:
        metrics = ["n", "rank", "aic", "bic", "adjusted_r2", "focal_pct"]
        np.testing.assert_allclose(current.iloc[0][metrics].astype(float),
                                   archived.loc[historical_id, metrics].astype(float), atol=1e-7, rtol=0)
    sensitivity.to_csv(tables / "log_metro_sensitivity.csv", index=False)
    refs.to_csv(tables / "historical_references.csv", index=False)
    coefficients = []
    for mid in shortlist:
        fit = fits[mid]
        coefficients.append(pd.DataFrame(dict(model_id=mid, term=fit["names"], estimate=fit["beta"],
                                ordinary_se=fit["sigma"] * np.sqrt(fit["inv"].diagonal()))))
    pd.concat(coefficients).to_csv(tables / "shortlist_coefficients.csv", index=False)
    print(ranking[["model_id", "rank", "aic", "bic", "adjusted_r2", "focal_pct", "shortlist"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
