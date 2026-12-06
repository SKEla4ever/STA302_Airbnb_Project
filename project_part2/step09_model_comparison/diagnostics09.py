"""Compare residuals on common observations, bins and spatial cells."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

PART2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PART2 / "step07_1_manual_combinations"))
from diagnostics import _deciles, _profile, _spatial_cells, _spatial_profile

BAND_LABELS = ("[0,0.10)", "[0.10,0.25)", "[0.25,0.50)", "[0.50,1)", "[1,2)", "[2,Inf)")
BAND_EDGES = [0, .1, .25, .5, 1, 2, np.inf]
MODELS = ("F", "C1", "L")


def _metro_profile(frame):
    """The six fixed bands apply pooled and within every city, including empty bands."""
    columns = dict(n=("residual", "size"), mean_metro_km=("metro_dist", "mean"),
                   mean_log_metro=("log_metro", "mean"), mean_residual_log=("residual", "mean"),
                   sd_residual_log=("residual", "std"), mean_standardized_residual=("stdres", "mean"),
                   sd_standardized_residual=("stdres", "std"))
    pooled = frame.groupby("metro_band_km", observed=False).agg(**columns).reset_index()
    pooled.insert(0, "city", "pooled")
    cities = frame.groupby(["city", "metro_band_km"], observed=False).agg(**columns).reset_index()
    result = pd.concat([pooled, cities], ignore_index=True)
    result["sparse_lt30"] = result.n < 30
    return result


def _subgroups(frame, keys):
    return frame.groupby(keys, observed=True, as_index=False).agg(
        n=("residual", "size"), residual_mean=("residual", "mean"),
        residual_sd=("residual", "std"), std_mean=("stdres", "mean"), std_sd=("stdres", "std"))


def _weighted_rms(table, column):
    """Offer-weighted RMS of the group means, in the units of column."""
    return np.sqrt(np.average(table[column] ** 2, weights=table.n))


def _check_archive(current, archived, keys, measures):
    """Align by keys, including empty bands, then verify the archived counts and values."""
    def indexed(table):
        table = table[[*keys, *measures]].copy()
        for key in keys:
            if isinstance(table[key].dtype, pd.CategoricalDtype):
                table[key] = table[key].astype(str)
        return table.set_index(keys, verify_integrity=True).sort_index()

    left, right = indexed(current), indexed(archived)
    if not left.index.equals(right.index):
        raise ValueError(f"Different archived diagnostic groups for {keys}")
    np.testing.assert_allclose(left.to_numpy(dtype=float), right.to_numpy(dtype=float),
                               rtol=0, atol=1e-9, equal_nan=True,
                               err_msg=f"F diagnostic mismatch for {keys} on {measures}")


def _verify_full_diagnostics(tables):
    """Check the F metro bands, fitted deciles, group membership and spatial history."""
    previous = PART2 / "step07_2_constrained_selection/tables"
    step8 = PART2 / "step08_optional_terms/tables"

    def full(key):
        frame = tables[key]
        return frame.loc[frame.model_id == "F"]

    def r3i(key):
        frame = pd.read_csv(previous / (key + ".csv"))
        return frame.loc[frame.model_id == "R3-I"]

    _check_archive(full("metro_residual_profiles"), pd.read_csv(step8 / "metro_residual_profiles.csv"),
                   ["city", "metro_band_km"], ["n", "mean_metro_km", "mean_residual_log",
                                               "sd_residual_log", "mean_standardized_residual"])
    prior_bins = r3i("residual_profiles")
    _check_archive(full("fitted_deciles"), prior_bins.loc[prior_bins.predictor == "fitted"],
                   ["bin"], ["n", "x_min", "x_max", "x_mean", "residual_mean", "residual_sd",
                             "standard_mean", "scale_mean"])
    _check_archive(full("room_capacity_residuals"), r3i("room_capacity_residuals"),
                   ["room_type", "capacity"], ["n", "std_mean", "residual_mean", "residual_sd"])
    counts = pd.read_csv(step8 / "superhost_prevalence.csv").rename(columns={"offers": "n"})
    _check_archive(full("city_day_room_residuals"), counts.loc[counts.city != "All cities"],
                   ["city", "day_type", "room_type"], ["n"])
    _check_archive(full("spatial_cells"), r3i("shortlist_spatial_cells"),
                   ["city", "east_km", "north_km"], ["n", "cell_mean"])
    _check_archive(full("city_diagnostics"), r3i("city_diagnostics"), ["city"],
                   ["n", "displayed_offers", "displayed_cells", "residual_sd", "spatial_cell_rms_log"])


def run_diagnostics(offers, fits, tables_dir):
    """Write matched profiles. Every group statistic uses all its observations.

    Means give each offer equal weight. SD is the sample SD. F fitted-value
    decile RMS weights ten bin means equally. Room × capacity, city × day ×
    room, and spatial RMS weight each group mean by offer count. Spatial RMS
    uses occupied 1-km cells with n >= 5 using the original within-city grid.
    The metro sparse flag denotes n < 30. Standardized residuals use each
    model's residual SE and leverage. Quantiles are empirical (linear).
    """
    if set(fits) != set(MODELS):
        raise ValueError("Step 9 requires exactly F, C1 and L.")
    ids = offers.analysis_row.to_numpy()
    fixed_fitted = fits["F"]["fitted"]
    bins = _deciles(fixed_fitted)
    cells = _spatial_cells(offers)
    shared = offers[["city", "day_type", "room_type", "person_capacity", "metro_dist"]].rename(
        columns={"person_capacity": "capacity"}).reset_index(drop=True)
    shared["metro_band_km"] = pd.cut(shared.metro_dist, BAND_EDGES, labels=BAND_LABELS, right=False)
    shared["log_metro"] = np.log(shared.metro_dist)
    collected = {}
    summaries = []

    for model in MODELS:
        fit = fits[model]
        if not np.array_equal(fit["analysis_rows"], ids):
            raise ValueError(f"{model}: offer order differs from the fixed groups.")
        residual = np.asarray(fit["resid"])
        std = np.asarray(fit["stdresid"])
        frame = shared.assign(residual=residual, stdres=std)
        metro = _metro_profile(frame)
        fitted = _profile(fixed_fitted, bins, fit)
        cap = _subgroups(frame, ["room_type", "capacity"])
        research = _subgroups(frame, ["city", "day_type", "room_type"])
        spatial = _spatial_profile(cells, fit)
        shown = spatial.loc[spatial.n >= 5].copy()
        shown["weighted_sq"] = shown.n * shown.cell_mean ** 2
        local = shown.groupby("city", as_index=False).agg(displayed_cells=("n", "size"),
                    displayed_offers=("n", "sum"), weighted_sq=("weighted_sq", "sum"))
        local["spatial_cell_rms_log"] = np.sqrt(local.pop("weighted_sq") / local.displayed_offers)
        cities = _subgroups(frame, ["city"]).merge(local, on="city", validate="one_to_one")
        # Each of these partitions accounts for every row once.
        for partition in [fitted, cap, research, spatial, cities, metro.loc[metro.city == "pooled"],
                          metro.loc[metro.city != "pooled"]]:
            if partition.n.sum() != len(offers):
                raise ValueError(f"{model}: incomplete diagnostic partition.")
        for name, result in [("metro_residual_profiles", metro), ("fitted_deciles", fitted),
                             ("room_capacity_residuals", cap), ("city_day_room_residuals", research),
                             ("spatial_cells", spatial), ("city_diagnostics", cities)]:
            result.insert(0, "model_id", model)
            collected.setdefault(name, []).append(result)
        summaries.append(dict(
            model_id=model, n=len(offers), fitted_deciles=len(fitted),
            fitted_decile_sd_ratio=fitted.residual_sd.max() / fitted.residual_sd.min(),
            fitted_bin_rms_log=np.sqrt(np.mean(fitted.residual_mean ** 2)),
            fitted_bin_rms_std=np.sqrt(np.mean(fitted.standard_mean ** 2)),
            city_day_room_groups=len(research), city_day_room_rms_log=_weighted_rms(research, "residual_mean"),
            city_day_room_rms_std=_weighted_rms(research, "std_mean"),
            capacity_by_room_groups=len(cap), capacity_by_room_rms_log=_weighted_rms(cap, "residual_mean"),
            capacity_by_room_rms_std=_weighted_rms(cap, "std_mean"),
            spatial_cell_rms_log=_weighted_rms(shown, "cell_mean"),
            spatial_display_cells=len(shown), spatial_display_offers=shown.n.sum(),
            city_sd_ratio=cities.residual_sd.max() / cities.residual_sd.min(),
            stdresid_min=std.min(), min_analysis_row=ids[std.argmin()], stdresid_q01=np.quantile(std, .01),
            stdresid_q99=np.quantile(std, .99), stdresid_q999=np.quantile(std, .999),
            stdresid_max=std.max(), max_analysis_row=ids[std.argmax()],
            n_stdresid_below_minus3=np.count_nonzero(std < -3), n_stdresid_above3=np.count_nonzero(std > 3),
        ))

    tables = {name: pd.concat(parts, ignore_index=True) for name, parts in collected.items()}
    tables["diagnostic_summary"] = pd.DataFrame(summaries)
    _verify_full_diagnostics(tables)
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(tables_dir / (name + ".csv"), index=False)
    return tables["diagnostic_summary"]
