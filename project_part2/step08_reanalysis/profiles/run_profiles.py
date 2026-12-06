"""In-sample Step 8 diagnostics on fixed reference groups and matched deletion sets."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from step8_models import load_data, designs, fit_ols

SHORTLIST = ("S_C1", "S_location_surface", "M130", "M139")
PAIR_FIELDS = ["city", "lng", "lat", "room_type", "person_capacity", "bedrooms",
               "host_is_superhost", "host_portfolio", "cleanliness_rating", "guest_satisfaction_overall"]
PRED = ["dist", "attr_index_norm", "log_rest", "metro_dist"]


def deciles(values):
    cut = np.unique(np.quantile(values, np.arange(1, 10) / 10))
    return np.searchsorted(cut, values, side="left") + 1


def strict_pairs(d):
    counts = (d.assign(pos=np.arange(len(d))).groupby([*PAIR_FIELDS, "day_type"], observed=True)
              .pos.agg(["size", "first"]).unstack("day_type"))
    counts = counts.reindex(columns=["weekdays", "weekends"], level="day_type")
    both = counts["size"].notna().all(axis=1)
    unique = counts["size"].eq(1).all(axis=1)
    return counts["first"].loc[unique, ["weekdays", "weekends"]].to_numpy(dtype=int), int((both & ~unique).sum())


def group_stats(frame, keys):
    return frame.groupby(keys, observed=True, sort=True).agg(
        n=("resid", "size"), mean_resid_log=("resid", "mean"), sd_resid_log=("resid", "std"),
        mean_standardized=("standard", "mean")).reset_index()


def grouped_rms(tab, col="mean_resid_log"):
    return np.sqrt(np.average(tab[col]**2, weights=tab.n))


def add_id(frame, mid):
    return frame.assign(model=mid)


def describe_fit(mid, fit, offers, covariates, fixed, pairs, ambiguous):
    residual = fit["resid"]
    df = (covariates.copy().assign(resid=residual, standard=fit["stdresid"],
           fixed_fitted=fixed, own_fitted=fit["fitted"]))
    decile_tables = []
    for col in ["fixed_fitted", "own_fitted", *PRED]:
        for scope in (["pooled", "within_city"] if col in PRED else ["pooled"]):
            df["bin"] = (df.groupby("city", observed=True)[col].transform(deciles)
                         if scope == "within_city" else deciles(df[col]))
            by = ["city", "bin"] if scope == "within_city" else ["bin"]
            cell = group_stats(df, by)
            coord = (df.groupby(by, observed=True, sort=True)[col].agg(["min", "mean", "max"])
                     .reset_index().rename(columns={"min":"x_min", "mean":"x_mean", "max":"x_max"}))
            cell = cell.merge(coord, on=by, validate="one_to_one").assign(variable=col, scope=scope)
            decile_tables.append(cell)
    dec = pd.concat(decile_tables, ignore_index=True)
    grouped = {}
    for group, keys in [("city", ["city"]), ("room_capacity", ["room_type", "person_capacity"]),
                        ("city_day_room", ["city", "day_type", "room_type"]),
                        ("cell", ["city", "u_cell", "v_cell"])]:
        grouped[group] = group_stats(df, keys).assign(group=group)
    spatial = grouped["cell"]
    eligible = spatial.loc[spatial.n.ge(5)].copy()
    by_city = grouped["city"]
    own = dec.loc[dec.variable.eq("own_fitted")]
    ref = dec.loc[dec.variable.eq("fixed_fitted")]
    std = fit["stdresid"]
    hat = fit["hat"]
    cooks = (std**2 / fit["rank"]) * hat / (1-hat)
    dates = residual[pairs]
    summary = dict(model=mid, n=len(offers), rank=fit["rank"],
                   fixed_C1_bin_mean_rms_log=grouped_rms(ref),
                   fixed_C1_bin_mean_rms_std=grouped_rms(ref, "mean_standardized"),
                   own_bin_mean_rms_std=grouped_rms(own, "mean_standardized"),
                   fixed_C1_bin_sd_ratio=ref.sd_resid_log.max()/ref.sd_resid_log.min(),
                   city_sd_ratio=by_city.sd_resid_log.max()/by_city.sd_resid_log.min(),
                   room_capacity_mean_rms_log=grouped_rms(grouped["room_capacity"]),
                   city_day_room_mean_rms_log=grouped_rms(grouped["city_day_room"]),
                   cells_ge5=len(eligible), offers_cells_ge5=eligible.n.sum(),
                   cell_ge5_mean_rms_log=grouped_rms(eligible), q001_std=np.quantile(std, .001),
                   q999_std=np.quantile(std, .999), minimum_std=std.min(), maximum_std=std.max(),
                   count_abs_std_gt4=(np.abs(std)>4).sum(), max_leverage=hat.max(),
                   max_Cooks_D=cooks.max(), n_over_4_over_n_Cook=(cooks>4/len(offers)).sum(),
                   strict_pairs=len(pairs), ambiguous_strict_crossday_keys=ambiguous,
                   strict_pair_resid_r=np.corrcoef(dates.T)[0,1])
    for variable in PRED:
        for scope in ("pooled", "within_city"):
            rows = dec.loc[dec.variable.eq(variable) & dec.scope.eq(scope)]
            summary[f"{variable}_{scope}_mean_rms_log"] = grouped_rms(rows)
    return summary, add_id(dec, mid), {k:add_id(v, mid) for k,v in grouped.items()}, cooks


def focal_contrasts(offers, mid, names):
    focal = names.index("day_typeweekends:room_typeEntire home/apt")
    weights = np.zeros(len(names))
    weights[focal] = 1
    if mid != "M139":
        return {"common":weights}
    levels = list(offers.city.cat.categories)
    vectors = {}
    for index, city in enumerate(levels):
        c = weights.copy()
        if index:
            c[names.index(f"focal:{city}")] = 1
        vectors[city] = c
    shares = offers.city.value_counts(normalize=True)
    vectors["offer_weighted"] = sum(vectors[city]*shares.loc[city] for city in levels)
    return vectors


def matched_deletions(offers, y, choices):
    # A shared mask for all models. Include the earlier project's frozen ten Cook cases
    # for traceability and a current set to probe the revised designs specifically.
    old = pd.read_csv(HERE.parents[1]/"step07_2_constrained_selection"/"tables"/"matched_deletion_cases.csv")
    old = old.loc[old.scenario.eq("M6 top 10 Cook"), ["analysis_row", "source_file", "source_row_index"]]
    keys = ["source_file", "source_row_index"]
    check = old.merge(offers[["analysis_row",*keys]], on=keys, validate="one_to_one")
    if len(check) != 10 or not check.analysis_row_x.equals(check.analysis_row_y):
        raise ValueError("Historical deletion identities disagree")
    sets = {
        "full_sample": set(),
        "archived_M6_top10_Cook": set(old.analysis_row),
        "union_top5_Cook_shortlist": set().union(*choices.values())
    }
    manifest = []
    for name, records in sets.items():
        for row in offers.loc[offers.analysis_row.isin(records), ["analysis_row", *keys]].to_dict("records"):
            sources = ",".join(model for model, ids in choices.items() if row["analysis_row"] in ids)
            manifest.append({**row, "scenario":name, "shortlist_top5_membership": sources})
    pd.DataFrame(manifest).to_csv(HERE/"deletion_cases.csv", index=False)
    results = []
    for mid, names, X in designs(offers):
        if mid not in SHORTLIST:
            continue
        c_list = focal_contrasts(offers, mid, names)
        for scenario, records in sets.items():
            keep = ~offers.analysis_row.isin(records).to_numpy()
            f = fit_ols(names, X[keep], y[keep])
            if f["rank"] != len(names):
                raise ValueError("Deletion subset no longer full rank")
            crit = stats.t.ppf(.975, keep.sum() - f["rank"])
            for target, c in c_list.items():
                est = c @ f["beta"]
                se = f["sigma"] * np.sqrt(c @ f["inv"] @ c)
                pct = 100*np.expm1(est+se*np.array([-crit, 0, crit]))
                results.append(dict(model=mid, scenario=scenario, omitted=len(records), n=keep.sum(),
                                    rank=f["rank"], target=target, estimate_log=est, se_log=se,
                                    low_pct=pct[0], estimate_pct=pct[1], high_pct=pct[2]))
    table = pd.DataFrame(results)
    full = table.loc[table.scenario.eq("full_sample"), ["model", "target", "estimate_pct"]]
    table = table.merge(full.rename(columns={"estimate_pct":"full_estimate_pct"}), on=["model","target"],
                        validate="many_to_one")
    table["change_pp"] = table.estimate_pct - table.full_estimate_pct
    table.to_csv(HERE/"matched_deletion_sensitivity.csv",index=False)


def main():
    offers = load_data()
    y = np.log(offers.realSum.to_numpy())
    lat_center = offers.groupby("city", observed=True).lat.transform("mean")
    d = offers[["city", "room_type", "day_type", "person_capacity", "dist", "attr_index_norm", "metro_dist"]].copy()
    d["log_rest"] = np.log(offers.rest_index_norm)
    d["u_cell"] = np.floor(111.32*np.cos(np.deg2rad(lat_center))*offers.lng_c).astype(int)
    d["v_cell"] = np.floor(111.32*offers.lat_c).astype(int)
    pairs, ambiguous = strict_pairs(offers)
    summaries, deciles_all, memberships = [], [], {}
    paired_residuals = {}
    tables = {k:[] for k in ["city", "room_capacity", "city_day_room", "cell"]}
    fixed = None
    for mid,names,X in designs(offers):
        fit = fit_ols(names, X, y)
        if mid == "S_C1":
            fixed = fit["fitted"].copy()
        if fixed is None:
            raise ValueError("Expected S_C1 first")
        summary, dec, grouped, cooks = describe_fit(mid, fit, offers, d, fixed, pairs, ambiguous)
        summaries.append(summary)
        deciles_all.append(dec)
        for grp, values in grouped.items():
            tables[grp].append(values)
        if mid in ("M130", "M139"):
            paired_residuals[mid] = fit["resid"][pairs]
        if mid in SHORTLIST:
            order = np.lexsort((offers.analysis_row.to_numpy(), -cooks))[:5]
            memberships[mid] = set(offers.analysis_row.iloc[order].tolist())
    pd.DataFrame(summaries).to_csv(HERE/"diagnostic_summary.csv", index=False)
    pd.concat(deciles_all, ignore_index=True).to_csv(HERE/"binned_profiles.csv",index=False)
    for name, parts in tables.items():
        tab = pd.concat(parts, ignore_index=True)
        tab.to_csv(HERE/f"{name}_profiles.csv",index=False)
    matched_deletions(offers, y, memberships)
    from plot_profiles import render
    render(HERE, paired_residuals)


if __name__ == "__main__":
    main()
