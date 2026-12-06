"""Common-sample diagnostics for the Step 7.2 candidate catalog."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

STEP71 = Path(__file__).resolve().parent.parent / "step07_1_manual_combinations"
sys.path.insert(0, str(STEP71))
from diagnostics import (_deciles, _plot_fit, _plot_map, _profile, _rms, _save,
                         _spatial_cells, _spatial_profile)
import matplotlib.pyplot as plt

PALETTE = ("#344e62", "#be4f28", "#16847c", "#7556a3")


def _reference_cells(offers, baseline):
    archived = pd.read_csv(STEP71 / "tables/spatial_residual_cells.csv")
    cell_keys = ["city", "east_km", "north_km", "n"]
    ref = archived[archived.model_id == "M6"].reset_index(drop=True)
    cells = _spatial_cells(offers)
    current = _spatial_profile(cells, baseline)
    if not (current[cell_keys].equals(ref[cell_keys]) and
            np.allclose(current.cell_mean, ref.cell_mean, atol=1e-9, rtol=0)):
        raise ValueError("Step 7.2 reference spatial cells or their means differ from M6.")
    shown = archived[(archived.model_id == "M0") & (archived.n >= 5)]
    return cells, np.quantile(abs(shown.cell_mean), .95)


def _room_capacity(offers, fit):
    frame = pd.DataFrame({"room_type": np.asarray(offers.room_type, dtype=str),
                          "capacity": np.asarray(offers.person_capacity),
                          "std_residual": fit["stdresid"], "residual": fit["resid"]})
    return frame.groupby(["room_type", "capacity"], as_index=False).agg(
        n=("residual", "size"), std_mean=("std_residual", "mean"),
        residual_mean=("residual", "mean"), residual_sd=("residual", "std"))


def _target_figure(profiles, capacity, shortlist, out):
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.6), layout="constrained", sharey=False)
    restaurant = profiles[profiles.predictor == "restaurant"]
    for model, color in zip(shortlist, PALETTE):
        s = restaurant[restaurant.model_id == model]
        axes[0].plot(s.x_mean, s.standard_mean, "o-", ms=4, color=color, label=model)
    axes[0].set(xlabel="Mean index in fixed restaurant decile", title="Restaurant accessibility",
                ylabel="Mean standardized residual")
    axes[0].legend(frameon=False, fontsize=9)
    room_order = ["Private room", "Entire home/apt"]
    common = capacity[capacity.model_id.isin(shortlist)]
    lo, hi = common.std_mean.min(), common.std_mean.max()
    margin = .08 * max(hi - lo, .01)
    for ax, room in zip(axes[1:], room_order):
        group = capacity[capacity.room_type == room]
        counts = group[group.model_id == "R1"]
        for model, color in zip(shortlist, PALETTE):
            s = group[group.model_id == model]
            ax.plot(s.capacity, s.std_mean, "o-", ms=4, color=color)
        ax.set_xticks(counts.capacity,
                      [f"{int(c)}\n{int(n):,}" for c, n in zip(counts.capacity, counts.n)])
        ax.set_ylim(lo - margin, hi + margin)
        ax.set(title=room, xlabel="Person capacity\nOffer count")
    for ax in axes:
        ax.axhline(0, color="#777777", lw=.8, zorder=0)
        ax.grid(axis="y", alpha=.22)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Residual profiles by restaurant accessibility and capacity within room type",
                 fontsize=14)
    _save(fig, out, "shortlist_target_profiles")


def _city_figure(city, shortlist, out):
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.9), sharey=True, layout="constrained")
    labels = sorted(city.city.unique())
    for ax, key, title in zip(axes, ["residual_sd", "spatial_cell_rms_log"],
                              ["Within-city residual SD", "Weighted RMS of cell means"]):
        for delta, model, color in zip(np.linspace(-.22, .22, len(shortlist)), shortlist, PALETTE):
            s = city[city.model_id == model].set_index("city").loc[labels]
            ax.scatter(s[key], np.arange(len(labels)) + delta, s=23, label=model, color=color)
        ax.set(xlabel="Log-price units", title=title)
        ax.grid(axis="x", alpha=.25)
        ax.spines[["top", "right", "left"]].set_visible(False)
    axes[0].set_yticks(range(len(labels)), [c.title() for c in labels])
    axes[0].invert_yaxis()
    axes[1].legend(loc="lower left", bbox_to_anchor=(0, -.26), ncols=len(shortlist),
                   frameon=False, fontsize=9)
    fig.suptitle("Residual spread and local mean residuals by city", fontsize=14)
    _save(fig, out, "shortlist_city_diagnostics")


def _location_overlap(offers, out):
    variables = ["rest_index_norm", "attr_index_norm", "lng_c", "lat_c"]
    pairs = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3)]
    labels = ["Restaurant\n× attraction", "Restaurant\n× longitude",
              "Restaurant\n× latitude", "Attraction\n× longitude", "Attraction\n× latitude"]
    rows = []
    for city, group in offers.groupby("city", observed=True, sort=True):
        corr = group[variables].corr()
        for i, j in pairs:
            rows.append(dict(city=city, n=len(group), left=variables[i], right=variables[j],
                             correlation=corr.iloc[i, j]))
    result = pd.DataFrame(rows)
    result.to_csv(out / "tables/location_overlap_by_city.csv", index=False)
    cities = list(dict.fromkeys(result.city))
    values = result.correlation.to_numpy().reshape(len(cities), len(pairs))
    fig, ax = plt.subplots(figsize=(8.2, 5.1), layout="constrained")
    im = ax.imshow(values, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
    for i, j in np.ndindex(values.shape):
        r = values[i, j]
        ax.text(j, i, f"{r:.2f}", ha="center", va="center", color="white" if abs(r) > .6 else "#172d36")
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(cities)), [str(c).title() for c in cities])
    ax.set_title("Within-city Pearson correlations of location predictors", pad=13)
    fig.colorbar(im, ax=ax, label="Pearson correlation", shrink=.8)
    _save(fig, out, "location_overlap_by_city")


def run_diagnostics(offers, fits, shortlist, out):
    """Summarize every primary fit. Only the shortlist receives detailed figure panels."""
    out = Path(out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    shortlist = list(dict.fromkeys(["R1", *shortlist]))
    cells, limit = _reference_cells(offers, fits["R1"])
    x = offers.rest_index_norm.to_numpy()
    bins = _deciles(x)
    base_res = np.asarray(fits["R1"]["resid"])
    # Fixed subset for this arithmetic check only. Every model is fitted on all offers.
    ordinary = np.abs(base_res) <= np.quantile(np.abs(base_res), .99)
    baseline_sse = base_res[ordinary] @ base_res[ordinary]
    summaries, profiles, groups, city_data, maps, decile_sse = [], [], [], [], [], []
    for model, fit in fits.items():
        residual, std = np.asarray(fit["resid"]), np.asarray(fit["stdresid"])
        f = np.asarray(fit["fitted"])
        fitted = _profile(f, _deciles(f), fit)
        restaurant = _profile(x, bins, fit)
        profiles.extend([fitted.assign(model_id=model, predictor="fitted"),
                         restaurant.assign(model_id=model, predictor="restaurant")])
        gains = pd.DataFrame({"restaurant_decile": bins, "base_sq": base_res**2,
                              "model_sq": residual**2})
        by_bin = gains.groupby("restaurant_decile", as_index=False).agg(
            n=("base_sq", "size"), reference_sse=("base_sq", "sum"), model_sse=("model_sq", "sum"))
        by_bin["sse_reduction"] = by_bin.reference_sse - by_bin.model_sse
        decile_sse.append(by_bin.assign(model_id=model))
        cap = _room_capacity(offers, fit)
        cap_levels = pd.DataFrame({"capacity": np.asarray(offers.person_capacity),
                                   "standard": std}).groupby("capacity").standard.mean()
        groups.append(cap.assign(model_id=model))
        spatial = _spatial_profile(cells, fit)
        shown = spatial[spatial.n >= 5].copy()
        shown["weighted_square"] = shown.n * shown.cell_mean**2
        cities = shown.groupby("city", as_index=False).agg(
            displayed_cells=("n", "size"), displayed_offers=("n", "sum"),
            weighted_square=("weighted_square", "sum"))
        cities["spatial_cell_rms_log"] = np.sqrt(cities.pop("weighted_square")/cities.displayed_offers)
        spread = pd.DataFrame({"city": np.asarray(offers.city, dtype=str),
                               "residual": residual}).groupby("city", as_index=False).agg(
                                   n=("residual", "size"), residual_sd=("residual", "std"))
        cities = cities.merge(spread, on="city", validate="one_to_one")
        city_data.append(cities.assign(model_id=model))
        summaries.append(dict(
            model_id=model, fitted_decile_sd_ratio=fitted.residual_sd.max()/fitted.residual_sd.min(),
            fitted_bin_rms_std=_rms(fitted.standard_mean), restaurant_bin_rms_std=_rms(restaurant.standard_mean),
            capacity_level_rms_std=_rms(cap_levels),
            capacity_by_room_rms_std=np.sqrt(np.average(cap.std_mean**2, weights=cap.n)),
            capacity_by_room_max_abs_std=np.max(abs(cap.std_mean)), city_sd_ratio=cities.residual_sd.max()/cities.residual_sd.min(),
            spatial_cell_rms_log=np.sqrt(np.average(shown.cell_mean**2, weights=shown.n)),
            spatial_display_cells=len(shown), spatial_display_offers=shown.n.sum(),
            stdresid_min=std.min(), stdresid_q01=np.quantile(std, .01),
            stdresid_q99=np.quantile(std, .99), stdresid_max=std.max(),
            n_outside_reference_top1pct_abs_resid=int(ordinary.sum()),
            pct_sse_reduction_outside_reference_top1pct_abs_resid=100*(1-residual[ordinary] @ residual[ordinary]/baseline_sse),
        ))
        if model in shortlist:
            maps.append(spatial.assign(model_id=model))
            _plot_fit(offers, fit, fitted, out, model)
            _plot_map(spatial, limit, out, model)
    summary = pd.DataFrame(summaries)
    profiles = pd.concat(profiles, ignore_index=True)
    capacity = pd.concat(groups, ignore_index=True)
    cities = pd.concat(city_data, ignore_index=True)
    for name, table in (("diagnostic_summary", summary), ("residual_profiles", profiles),
                        ("room_capacity_residuals", capacity), ("city_diagnostics", cities),
                        ("restaurant_decile_sse", pd.concat(decile_sse)),
                        ("shortlist_spatial_cells", pd.concat(maps))):
        table.to_csv(out / "tables" / (name + ".csv"), index=False)
    _target_figure(profiles, capacity, shortlist, out)
    _city_figure(cities, shortlist, out)
    _location_overlap(offers, out)
    return summary
