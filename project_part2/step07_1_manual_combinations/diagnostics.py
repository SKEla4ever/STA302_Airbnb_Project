"""Residual diagnostics for the fixed Step 7.1 grid (natural log price in all fits)."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.colors import Normalize
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from scipy.stats import norm


INK = "#1c6176"
ACCENT = "#b84924"
TARGETS = {
    "metro_dist": "Metro distance (km)",
    "rest_index_norm": "Restaurant accessibility (normalized)",
    "attr_index_norm": "Attraction accessibility (normalized)",
    "dist": "City-centre distance (km)",
    "cleanliness_rating": "Cleanliness rating",
    "guest_satisfaction_overall": "Guest satisfaction",
}


def _deciles(x):
    """Step 7's empirical quantile cuts; ties stay together, right endpoint included."""
    edges = np.unique(np.quantile(x, np.linspace(0, 1, 11)))
    return np.searchsorted(edges[1:-1], x, side="left") + 1


def _profile(x, bins, fit):
    data = pd.DataFrame({
        "bin": bins, "x": x, "resid": fit["resid"],
        "standard": fit["stdresid"], "scale": np.sqrt(np.abs(fit["stdresid"])),
    })
    return data.groupby("bin", as_index=False).agg(
        n=("x", "size"), x_min=("x", "min"), x_max=("x", "max"),
        x_mean=("x", "mean"), residual_mean=("resid", "mean"),
        residual_sd=("resid", "std"), standard_mean=("standard", "mean"),
        scale_mean=("scale", "mean"),
    )


def _spatial_cells(offers):
    city = np.asarray(offers["city"], dtype=str)
    lat = np.asarray(offers["lat"])
    lng = np.asarray(offers["lng"])
    x = np.empty(len(city))
    y = np.empty(len(city))
    for label in np.unique(city):
        rows = city == label
        origin = np.mean(lat[rows])
        x[rows] = (lng[rows] - np.mean(lng[rows])) * 111.32 * np.cos(np.deg2rad(origin))
        y[rows] = (lat[rows] - origin) * 111.32
    return pd.DataFrame({"city": city, "east_km": np.floor(x).astype(int),
                         "north_km": np.floor(y).astype(int)})


def _spatial_profile(cells, fit):
    data = cells.assign(residual=fit["resid"])
    return data.groupby(["city", "east_km", "north_km"], as_index=False).agg(
        n=("residual", "size"), cell_mean=("residual", "mean"))


def _save(fig, out, name):
    fig.savefig(Path(out) / "figures" / (name + ".png"), dpi=145, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


def _raw_points(ax, x, y):
    ax.scatter(x, y, s=3, c=INK, alpha=.11, linewidths=0, rasterized=True)


def _mean_line(ax, profile, col):
    ax.plot(profile["x_mean"], profile[col], "o-", color=ACCENT, ms=3.2, lw=1.6)


def _plot_targets(offers, fit, profiles, out, model):
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.4), layout="constrained")
    for i, key in enumerate(("metro_dist", "rest_index_norm")):
        top, bottom = axes[:, i]
        x = offers[key]
        _raw_points(top, x, fit["stdresid"])
        for ax in (top, bottom):
            ax.axhline(0, color="#777777", linewidth=.8)
            _mean_line(ax, profiles[key], "standard_mean")
            if key == "metro_dist":
                ax.set_xscale("log")
        top.set_title(TARGETS[key])
        bottom.set_xlabel(TARGETS[key])
        bottom.set_ylabel("Mean standardized residual")
        top.set_ylabel("Standardized residual")
    fig.suptitle(f"{model}  |  Residuals against candidate predictors\n"
                 "All offers (top) and means in fixed predictor deciles (bottom)", fontsize=13)
    _save(fig, out, f"target_residuals_{model}")


def _plot_map(cells, limit, out, model):
    shown = cells[cells["n"] >= 5]
    cities = sorted(shown["city"].unique())
    fig, axes = plt.subplots(2, 5, figsize=(14.3, 6.5), layout="constrained")
    cmap = plt.get_cmap("RdBu_r")
    color = Normalize(-limit, limit, clip=True)
    for ax, city in zip(axes.flat, cities):
        group = shown[shown["city"] == city]
        coords = zip(group["east_km"], group["north_km"])
        marks = [Rectangle(location, 1, 1) for location in coords]
        blocks = PatchCollection(marks, edgecolor="none", cmap=cmap, norm=color)
        blocks.set_array(group["cell_mean"].to_numpy())
        ax.add_collection(blocks)
        ax.autoscale_view()
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(city.title(), fontsize=10)
        ax.tick_params(labelsize=8)
    fig.colorbar(plt.cm.ScalarMappable(norm=color, cmap=cmap), ax=axes.ravel().tolist(),
                 shrink=.75, pad=.015, label="Cell mean log-price residual", extend="both")
    fig.supxlabel("East of within-city origin (km)", fontsize=10)
    fig.supylabel("North of within-city origin (km)", fontsize=10)
    fig.suptitle(f"{model}  |  Mean residual in 1 km cells with at least five offers\n"
                 f"All maps use the M0 colour limits (±{limit:.3f} log units)", fontsize=13)
    _save(fig, out, f"spatial_residuals_{model}")


def _plot_fit(offers, fit, profile, out, model):
    x, y = np.asarray(fit["fitted"]), np.log(np.asarray(offers["realSum"]))
    stdresid = np.asarray(fit["stdresid"])
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 7.1), layout="constrained")
    ax = axes[0, 0]
    _raw_points(ax, x, stdresid)
    ax.axhline(0, color="grey", lw=.8)
    _mean_line(ax, profile, "standard_mean")
    ax.set(title="Residuals against fitted values", xlabel="Fitted log price",
           ylabel="Standardized residual")
    ax = axes[0, 1]
    _raw_points(ax, x, np.sqrt(np.abs(stdresid)))
    _mean_line(ax, profile, "scale_mean")
    ax.set(title="Scale–location", xlabel="Fitted log price",
           ylabel="Square root of |standardized residual|")
    ax = axes[1, 0]
    ordered = np.sort(stdresid)
    p = (np.arange(len(ordered)) + .5) / len(ordered)
    z = norm.ppf(p)
    _raw_points(ax, z, ordered)
    q1, q3 = np.quantile(ordered, [.25, .75])
    line = (q3 - q1) / (2 * norm.ppf(.75))
    ax.plot(z[[0, -1]], (q3 + q1) / 2 + line * z[[0, -1]], color=ACCENT, lw=1.5)
    ax.set(title="Normal Q–Q", xlabel="Theoretical normal quantile",
           ylabel="Standardized residual")
    ax = axes[1, 1]
    _raw_points(ax, x, y)
    ax.plot([x.min(), x.max()], [x.min(), x.max()], color="gray", lw=1, linestyle="--")
    ax.plot(profile.x_mean, profile.x_mean + profile.residual_mean, "o-", color=ACCENT, ms=3)
    ax.set(title="Conditional mean response check", xlabel="Fitted log price",
           ylabel="Observed log price")
    fig.suptitle(f"{model}  |  Full-sample diagnostics\n"
                 "Orange curves show fitted-decile means or the Q–Q quartile line", fontsize=13)
    _save(fig, out, f"fit_diagnostics_{model}")


def _predictor_pairs(offers, out):
    pairs = [("attr_index_norm", "rest_index_norm"), ("dist", "rest_index_norm"),
             ("metro_dist", "rest_index_norm"), ("dist", "attr_index_norm"),
             ("metro_dist", "attr_index_norm"), ("lng_c", "lat_c")]
    labels = dict(TARGETS, lng_c="Within-city longitude (degrees)",
                  lat_c="Within-city latitude (degrees)")
    sample = np.unique(np.round(np.linspace(0, len(offers) - 1, 1800)).astype(int))
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 7), layout="constrained")
    tables = []
    for ax, (left, right) in zip(axes.flat, pairs):
        x, y = np.asarray(offers[left]), np.asarray(offers[right])
        grouped = pd.DataFrame({"decile": _deciles(x), "x": x, "y": y}).groupby("decile")
        profile = grouped.agg(n=("x", "size"), x_mean=("x", "mean"), y_mean=("y", "mean"))
        table = profile.reset_index().assign(predictor_x=left, predictor_y=right)
        tables.append(table)
        ax.scatter(x[sample], y[sample], s=7, color=INK, alpha=.25, linewidths=0)
        ax.plot(profile.x_mean, profile.y_mean, "o-", color=ACCENT, ms=3, lw=1.6)
        ax.set(xlabel=labels[left], ylabel=labels[right])
    fig.suptitle("Conditional mean predictor check  |  Selected location pairs\n"
                 "1,800 systematic display rows; decile means use all offers", fontsize=13)
    _save(fig, out, "conditional_mean_predictors")
    pd.concat(tables, ignore_index=True).to_csv(Path(out) / "tables" /
                                                "conditional_mean_predictors.csv", index=False)


def inspect_baseline(offers, fit, out):
    """Write baseline evidence first, then return bins and cells frozen for the grid."""
    out = Path(out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    bins = {key: _deciles(offers[key]) for key in TARGETS}
    # Step 7 used actual levels for predictors taking fewer than 12 distinct values.
    for key in TARGETS:
        if offers[key].nunique() < 12:
            bins[key] = np.asarray(offers[key])
    profiles = {key: _profile(offers[key], bins[key], fit) for key in TARGETS}
    cells = _spatial_cells(offers)
    spatial = _spatial_profile(cells, fit)
    limit = np.quantile(np.abs(spatial.loc[spatial.n >= 5, "cell_mean"]), .95)
    _plot_targets(offers, fit, profiles, out, "M0")
    _plot_map(spatial, limit, out, "M0")
    _predictor_pairs(offers, out)
    return {"bins": bins, "cells": cells, "map_limit": limit}


def _rms(x):
    return np.sqrt(np.mean(np.square(x)))


def _plot_spatial_change(by_city, out):
    rms = by_city.pivot(index="city", columns="model_id", values="spatial_cell_rms_log")
    rms = rms.loc[(rms.M0 - rms.M6).sort_values(ascending=False).index]
    y = np.arange(len(rms))
    fig, ax = plt.subplots(figsize=(7.2, 4.8), layout="constrained")
    ax.hlines(y, rms.M0, rms.M6, color="#939da0", linewidth=2.7, zorder=2)
    ax.scatter(rms.M0, y, s=65, color="white", edgecolor=INK, lw=1.8,
               label="M0  ·  Step 7 reference", zorder=3)
    ax.scatter(rms.M6, y, s=43, color=ACCENT, marker="D",
               label="M6  ·  Restaurant + city slopes", zorder=4)
    ax.set_yticks(y, [city.title() for city in rms.index])
    ax.invert_yaxis()
    ax.grid(axis="x", color="#dfe4e4", lw=.85)
    ax.set_axisbelow(True)
    ax.set_xlabel("Offer-weighted RMS of cell mean residuals (log-price units)")
    ax.set_title("Within-city spatial residual patterns", loc="left", weight="bold", pad=28)
    ax.text(0, 1.02, "Lower values indicate smaller cell mean residuals. Cities are ordered by improvement.",
            transform=ax.transAxes, fontsize=9, color="#394647")
    ax.legend(loc="center left", bbox_to_anchor=(0, -.19), ncol=2, frameon=False, fontsize=9)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    _save(fig, out, "spatial_change_by_city")


def _plot_grid_profiles(profiles, out):
    axes_data = [("fitted", "Fitted log price"), ("metro_dist", TARGETS["metro_dist"]),
                 ("rest_index_norm", TARGETS["rest_index_norm"])]
    colors = ["#2166ac", "#d6604d", "#1b7837", "#7b3294"]
    fig, axes = plt.subplots(2, 3, figsize=(12.8, 6.6), layout="constrained", sharey="col")
    for row, start in enumerate((0, 4)):
        for ax, (key, xlabel) in zip(axes[row], axes_data):
            ax.axhline(0, color="grey", lw=.8)
            for j, color in enumerate(colors):
                model = f"M{start + j}"
                group = profiles[(profiles.model_id == model) & (profiles.predictor == key)]
                ax.plot(group.x_mean, group.standard_mean, "o-", ms=3,
                        lw=1.4, color=color, label=model)
            if key == "metro_dist":
                ax.set_xscale("log")
            ax.set_xlabel(xlabel)
            if key == "fitted":
                ax.set_ylabel("Mean standardized residual")
                ax.legend(ncols=2, fontsize=8)
    fig.suptitle("Mean residual profiles across the eight models\n"
                 "Top row without coordinates; bottom row with city-specific slopes", fontsize=13)
    _save(fig, out, "grid_residual_profiles")


def grid_diagnostics(offers, fits, out, design, shortlist=("M0", "M6", "M7")):
    """Export all-model diagnostics and full-range views of the specified shortlist."""
    out = Path(out)
    profiles, spatial_tables, city_tables, summaries = [], [], [], []
    for model, fit in fits.items():
        fitted = fit["fitted"]
        fprof = _profile(fitted, _deciles(fitted), fit)
        targets = {key: _profile(offers[key], bins, fit)
                   for key, bins in design["bins"].items()}
        for key, table in {"fitted": fprof, **targets}.items():
            profiles.append(table.assign(model_id=model, predictor=key))
        cities = pd.DataFrame({"city": np.asarray(offers.city, dtype=str),
                               "residual": fit["resid"], "stdresid": fit["stdresid"]})
        city_table = cities.groupby("city", as_index=False).agg(
            n=("residual", "size"), residual_sd=("residual", "std"),
            standardized_sd=("stdresid", "std"))
        city_tables.append(city_table.assign(model_id=model))
        spatial = _spatial_profile(design["cells"], fit)
        spatial_tables.append(spatial.assign(model_id=model))
        sh = spatial[spatial.n >= 5]
        summary = dict(
            model_id=model, fitted_decile_sd_ratio=fprof.residual_sd.max()/fprof.residual_sd.min(),
            fitted_bin_rms_std=_rms(fprof.standard_mean),
            metro_bin_rms_std=_rms(targets["metro_dist"].standard_mean),
            restaurant_bin_rms_std=_rms(targets["rest_index_norm"].standard_mean),
            attraction_bin_rms_std=_rms(targets["attr_index_norm"].standard_mean),
            spatial_cell_rms_log=np.sqrt(np.average(sh.cell_mean**2, weights=sh.n)),
            spatial_display_cells=len(sh), spatial_display_offers=sh.n.sum(),
            city_sd_ratio=city_table.residual_sd.max()/city_table.residual_sd.min(),
            stdresid_min=np.min(fit["stdresid"]), stdresid_max=np.max(fit["stdresid"]),
            stdresid_q01=np.quantile(fit["stdresid"], .01),
            stdresid_q99=np.quantile(fit["stdresid"], .99),
        )
        summaries.append(summary)
        if model in shortlist or model == "M0":
            _plot_fit(offers, fit, fprof, out, model)
            if model != "M0":
                _plot_targets(offers, fit, targets, out, model)
                _plot_map(spatial, design["map_limit"], out, model)

    profiles = pd.concat(profiles, ignore_index=True)
    _plot_grid_profiles(profiles, out)
    summary = pd.DataFrame(summaries)
    spatial = pd.concat(spatial_tables, ignore_index=True)
    shown = spatial.loc[spatial.n >= 5].copy()
    shown["weighted_square"] = shown.n * shown.cell_mean ** 2
    by_city = shown.groupby(["model_id", "city"], as_index=False).agg(
        displayed_offers=("n", "sum"), displayed_cells=("n", "size"),
        weighted_square_sum=("weighted_square", "sum"))
    by_city["spatial_cell_rms_log"] = np.sqrt(
        by_city.pop("weighted_square_sum") / by_city.displayed_offers)
    _plot_spatial_change(by_city, out)
    for name, table in (("diagnostic_summary", summary), ("residual_profiles", profiles),
                        ("spatial_residual_cells", spatial), ("spatial_by_city", by_city),
                        ("city_residual_spread", pd.concat(city_tables))):
        table.to_csv(out / "tables" / (name + ".csv"), index=False)
    return summary
