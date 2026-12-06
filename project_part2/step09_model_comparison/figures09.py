"""Plot matched Step 9 residual diagnostics using the primary, complete sample."""

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
import numpy as np
import pandas as pd
from scipy.stats import norm

STEP71 = Path(__file__).resolve().parents[1] / "step07_1_manual_combinations"
if str(STEP71) not in sys.path:
    sys.path.insert(0, str(STEP71))
from diagnostics import _deciles, _profile


MODELS = ("F", "C1", "L")
NAMES = {"F": "F · Raw distance", "C1": "C1 · Metro omitted", "L": "L · Log distance"}
COLORS = {"F": "#245d89", "C1": "#ae442b", "L": "#267767"}
MARKERS = {"F": "o", "C1": "s", "L": "^"}
LINES = {"F": "-", "C1": "--", "L": ":"}
BANDS = ["[0,0.10)", "[0.10,0.25)", "[0.25,0.50)", "[0.50,1)", "[1,2)", "[2,Inf)"]
BAND_TICKS = ["<0.1", "0.1–0.25", "0.25–0.5", "0.5–1", "1–2", "≥2"]
INK = "#233543"
POINT = "#436778"


def _points(ax, x, y):
    # Every observation is drawn. Low opacity reveals the density of common offers.
    ax.scatter(x, y, s=3, color=POINT, alpha=.15, edgecolors="none", rasterized=True)


def _guide(ax):
    ax.axhline(0, color="#575e62", linewidth=.8, zorder=1)


def _save(fig, path):
    fig.savefig(path, dpi=155, facecolor="white", bbox_inches="tight", pad_inches=.15)
    plt.close(fig)


def _metro(offers, fits, profiles, out):
    fig, axes = plt.subplots(2, 2, figsize=(10.7, 7.8), sharey="row")
    fig.subplots_adjust(left=.105, right=.985, top=.84, bottom=.172, wspace=.14, hspace=.42)
    fig.suptitle("Residuals by distance to the nearest metro station",
                 x=.105, y=.975, ha="left", fontsize=17, fontweight="bold")
    fig.text(.105, .905, "All offers are shown for C1. The lower panels compare the three models within six fixed distance bands.")
    pooled = profiles.loc[profiles.city.eq("pooled")]
    distance = offers.metro_dist.to_numpy()
    for col, x, field, label in [
        (0, distance, "mean_metro_km", "Metro distance (km)"),
        (1, np.log(distance), "mean_log_metro", "Natural log of metro distance (km)")
    ]:
        top, bottom = axes[:, col]
        _points(top, x, fits["C1"]["resid"])
        for ax in (top, bottom):
            _guide(ax)
            ax.set_xlabel(label)
        for model in MODELS:
            band = pooled.loc[pooled.model_id.eq(model)].set_index("metro_band_km").loc[BANDS]
            bottom.plot(band[field], band.mean_residual_log, color=COLORS[model],
                        marker=MARKERS[model], ms=5, mfc="white", mew=1.3,
                        linestyle=LINES[model], lw=1.65, label=NAMES[model])
    axes[0, 0].set_ylabel("C1 residual (log price)")
    axes[1, 0].set_ylabel("Band mean residual (log price)")
    handles, labels = axes[1, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.54, .053),
               ncol=3, frameon=False, handlelength=2.5)
    fig.text(.105, .021, "Markers locate each band at its mean horizontal coordinate. The lower panels use an expanded vertical scale.",
             fontsize=9)
    _save(fig, out / "metro_distance.png")


def _metro_by_city(profiles, out):
    city_order = ["pooled", *sorted(set(profiles.city) - {"pooled"})]

    def grid(model, field):
        selected = profiles.loc[profiles.model_id.eq(model)]
        return selected.pivot(index="city", columns="metro_band_km", values=field).loc[city_order, BANDS].to_numpy()

    c1 = grid("C1", "mean_residual_log")
    differences = [c1 - grid(model, "mean_residual_log") for model in ("F", "L")]
    for model in ("F", "L"):
        if not np.array_equal(grid("C1", "n"), grid(model, "n")):
            raise ValueError(f"City/metro band counts differ between C1 and {model}.")
    counts = grid("C1", "n")
    abs_limit = np.nanmax(np.abs(c1))
    delta_limit = np.nanmax(np.abs(differences))
    limits = [abs_limit, delta_limit, delta_limit]
    fig, axes = plt.subplots(1, 3, figsize=(13, 6.15), sharey=True)
    fig.subplots_adjust(top=.80, bottom=.20, left=.08, right=.985, wspace=.09)
    fig.suptitle("Metro residual patterns within cities", x=.08, y=.975, ha="left",
                 fontsize=17, fontweight="bold")
    fig.text(.08, .898, "Each cell contains the same offers across models. The two difference panels use a common colour scale.")
    cmap = plt.get_cmap("RdBu_r").copy()
    cmap.set_bad("#e1e3e6")
    for ax, values, title, limit in zip(axes, [c1, *differences],
                                       ["C1 mean residual", "C1 minus F", "C1 minus L"], limits):
        im = ax.imshow(values, cmap=cmap, norm=Normalize(-limit, limit), aspect="auto",
                       interpolation="nearest")
        ax.set_title(title, fontsize=12, fontweight="bold", pad=7)
        ax.grid(False)
        ax.set_xticks(range(len(BANDS)), BAND_TICKS, rotation=32, ha="right", fontsize=8.8)
        ax.set_yticks(range(len(city_order)), [name.title() for name in city_order])
        ax.tick_params(length=0)
        ax.axhline(.5, color="#4d565d", lw=1)
        for row, col in zip(*np.where((counts > 0) & (counts < 30))):
            # High-contrast double ring on both dark and light cells.
            ax.scatter(col, row, s=24, facecolors="white", edgecolors=INK, linewidths=.9)
        for row, col in zip(*np.where(counts == 0)):
            ax.text(col, row, "–", ha="center", va="center", color=INK)
        bar = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=.046, pad=.19, shrink=.82,
                           ticks=[-limit, 0, limit], aspect=24)
        bar.ax.set_xticklabels([f"−{limit:.3f}", "0", f"+{limit:.3f}"])
        bar.set_label("Mean residual (log price)" if ax is axes[0] else "Change in mean residual (log price)", fontsize=9)
    fig.text(.08, .038, "Columns show distance bands in kilometres. White dots mark 1–29 offers. A dash marks an empty band.",
             fontsize=9)
    _save(fig, out / "metro_by_city.png")


def _fit_panels(fits, out):
    fig, axes = plt.subplots(3, 3, figsize=(12.2, 10.3), sharey="row")
    fig.subplots_adjust(left=.096, right=.985, top=.86, bottom=.08, wspace=.12, hspace=.31)
    fig.suptitle("Fitted values, residual spread and normal Q–Q plots",
                 x=.096, y=.975, ha="left", fontsize=17, fontweight="bold")
    fig.text(.096, .927, "Axes match across each row. The upper panels use each model’s own fitted log prices and fitted deciles.")
    fitted_min = min(fit["fitted"].min() for fit in fits.values())
    fitted_max = max(fit["fitted"].max() for fit in fits.values())
    pad = .025 * (fitted_max - fitted_min)
    for col, model in enumerate(MODELS):
        fit = fits[model]
        x, s = fit["fitted"], fit["stdresid"]
        profile = _profile(x, _deciles(x), fit)
        mean, spread, qq = axes[:, col]
        mean.set_title(NAMES[model], fontweight="bold", color=COLORS[model], pad=10)
        for ax, values, field in [(mean, fit["resid"], "residual_mean"),
                                  (spread, np.sqrt(np.abs(s)), "scale_mean")]:
            _points(ax, x, values)
            ax.plot(profile.x_mean, profile[field], "o-", color="#ba452d", lw=1.55, ms=3.5)
            ax.set_xlim(fitted_min - pad, fitted_max + pad)
        _guide(mean)
        spread.set_xlabel("Fitted log price")
        observed = np.sort(s)
        z = norm.ppf((np.arange(len(s)) + .5) / len(s))
        qq.scatter(z, observed, s=4, color=POINT, alpha=.58, edgecolors="none", rasterized=True)
        q1, q3 = np.quantile(observed, [.25, .75])
        endpoints = z[[0, -1]]
        qq.plot(endpoints, (q1 + q3) / 2 + (q3 - q1) / (2 * norm.ppf(.75)) * endpoints,
                color="#ba452d", lw=1.65)
        qq.set_xlabel("Theoretical normal quantile")
    axes[0, 0].set_ylabel("Residual (log price)")
    axes[1, 0].set_ylabel("√|standardized residual|")
    axes[2, 0].set_ylabel("Ordered standardized residual")
    fig.text(.096, .018, "Orange lines show decile means in the top two rows. In each Q–Q panel the line passes through the first and third quartiles.",
             fontsize=9)
    _save(fig, out / "fit_diagnostics.png")


def make_figures(offers, fits, tables_dir, figures_dir):
    """Render three figures after run_diagnostics has written the common profiles."""
    out = Path(figures_dir)
    out.mkdir(parents=True, exist_ok=True)
    profiles = pd.read_csv(Path(tables_dir) / "metro_residual_profiles.csv")
    with plt.rc_context({"font.size": 10, "text.color": INK, "axes.labelcolor": INK,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#87929a", "axes.grid": True,
                         "axes.axisbelow": True, "grid.color": "#e5e9ec", "grid.linewidth": .65,
                         "xtick.color": INK, "ytick.color": INK}):
        _metro(offers, fits, profiles, out)
        _metro_by_city(profiles, out)
        _fit_panels(fits, out)
