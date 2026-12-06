"""Create the bookmarked Step 8 course-diagnostic atlas from the verified fits."""

from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
from scipy import special, stats
from pypdf import PdfReader, PdfWriter

HERE = Path(__file__).resolve().parent
STEP = HERE.parent
for path in [STEP, STEP / "profiles", STEP / "boxcox", STEP / "influence"]:
    sys.path.insert(0, str(path))
from step8_models import build_design, load_data, designs, fit_ols
from run_profiles import strict_pairs
from course_influence import course_cutoffs, influence_values

INK, MUTED, GRID, RED, TEAL = "#16303d", "#435d6c", "#d3dddd", "#b74322", "#207284"
CMAP = LinearSegmentedColormap.from_list(
    "counts", ["#ffffff", "#d6e9e9", "#8fbec2", "#448e98", "#185568"]
)
plt.rcParams.update(
    {
        "font.size": 9,
        "font.family": "DejaVu Sans",
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.edgecolor": GRID,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
PAGES = ["Model diagnostics", "Numeric predictors", "Categorical predictors", "Influence"]
PRIORITY = [
    "S_C1",
    "S_location_surface",
    "M130",
    "M139",
    "M130_joint_BC",
    "M139_joint_BC",
    "M130_metro_raw",
    "M139_metro_raw",
]
TITLES = {
    "S_C1": "Pooled location slopes and linear capacity",
    "S_location_surface": "City-specific slopes and quadratic coordinates",
    "M130": "Enhanced adjustment, common contrast",
    "M139": "Enhanced adjustment, city-specific contrasts",
    "M130_joint_BC": "Joint Box-Cox sensitivity, common transformed-scale contrast",
    "M139_joint_BC": "Joint Box-Cox sensitivity, city-specific transformed-scale contrasts",
    "S_dist": "City-specific centre-distance slopes",
    "S_attr": "City-specific attraction slopes",
    "S_rest": "City-specific log-restaurant slopes",
    "S_location": "City-specific location slopes",
    "S_surface": "City-specific quadratic coordinate terms",
    "S_capacity": "Room-specific categorical capacity",
    "S_heterogeneity": "Baseline adjustment, city-specific contrasts",
    "old_F": "Historical raw-metro reference",
    "old_L": "Historical log-metro reference",
    "M130_metro_raw": "M130 with raw metro distance",
    "M139_metro_raw": "M139 with raw metro distance",
}
POWERS_CASE = {"joint": "joint_BC", "predictors_only": "X_BC", "response_only": "Y_BC"}
BASE_VARS = [
    ("dist", "Centre distance (km)"),
    ("attr_index_norm", "Attraction index"),
    ("rest_index_norm", "Restaurant index"),
    ("cleanliness_rating", "Cleanliness score"),
    ("guest_satisfaction_overall", "Satisfaction score"),
    ("person_capacity", "Person capacity"),
    ("u", "East (km)"),
    ("v", "North (km)"),
    ("metro_dist", "Metro distance (km)"),
]
MODEL_X = [
    "dist",
    "attr_index_norm",
    "rest_index_norm",
    "cleanliness_rating",
    "guest_satisfaction_overall",
]


def binned(x, y, bins=22):
    """Mean y against mean x, keeping equal predictor values in the same bin."""
    levels = np.unique(x)
    if len(levels) <= bins:
        code = np.searchsorted(levels, x)
    else:
        edges = np.unique(np.quantile(x, np.linspace(0, 1, bins + 1)))
        code = np.searchsorted(edges[1:-1], x, side="left")
    counts = np.bincount(code)
    used = counts > 0
    return (
        np.bincount(code, weights=x)[used] / counts[used],
        np.bincount(code, weights=y)[used] / counts[used],
    )


def density(ax, x, y, xlim, ylim, bins=(85, 58)):
    hist, _, _ = np.histogram2d(x, y, bins=bins, range=[xlim, ylim])
    ax.imshow(
        np.log1p(hist.T),
        extent=(*xlim, *ylim),
        cmap=CMAP,
        origin="lower",
        aspect="auto",
        interpolation="nearest",
        vmin=0,
        vmax=max(1, np.log1p(hist.max())),
    )
    ax.set(xlim=xlim, ylim=ylim)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))


def curve(ax, x, y):
    centers, means = binned(x, y)
    ax.plot(centers, means, ".-", color=RED, lw=1.35, ms=3, clip_on=True)


def page(model, section, text, nrow, ncol, page_no, foot, width=13.2, height=8.55):
    fig, axes = plt.subplots(nrow, ncol, figsize=(width, height), squeeze=False)
    fig.subplots_adjust(
        left=0.078, right=0.967, top=0.838, bottom=0.142, wspace=0.32, hspace=0.60 if nrow < 3 else 0.79
    )
    fig.text(0.045, 0.955, section, weight="bold", size=19, va="center")
    fig.text(0.045, 0.910, model + "  /  " + text, color=MUTED, size=10, va="center")
    fig.text(0.045, 0.044, foot, color=MUTED, size=8.4, va="center", linespacing=1.4)
    fig.text(0.964, 0.047, str(page_no), color=MUTED, size=9, ha="right")
    return fig, axes.flat


def compact(ex):
    return f"{ex:.2g}"


def padded(x, q=None):
    lo, hi = np.quantile(x, q) if q else [x.min(), x.max()]
    d = max(hi - lo, 1.0e-8) * 0.035
    return (lo - d, hi + d)


def mini_fit(names, x, y):
    f = fit_ols(names, x, y)
    measures = influence_values(f)
    keep = {key: f[key] for key in ["fitted", "y", "resid", "stdresid", "rank"]}
    for key in ["leverage", "cook", "dffits", "max_dfbetas"]:
        keep[key] = measures[key]
    return keep


def get_fits(offers, core_only):
    collected, powers = {}, {}
    for mid, names, x in designs(offers):
        collected[mid] = mini_fit(names, x, np.log(offers.realSum.to_numpy()))
    if not core_only:
        from boxcox_sensitivity import transformed_design

        table = pd.read_csv(STEP / "boxcox/tables/powers.csv")
        for model in ["M130", "M139"]:
            names, x = build_design(offers, model)
            for case, suffix in POWERS_CASE.items():
                selected = table.loc[table["sample"].eq("full") & table["case"].eq(case)].iloc[0]
                pw = {s: float(selected[s]) for s in ["response", *MODEL_X]}
                xbc, ybc = transformed_design(offers, names, x, pw)
                mid = model + "_" + suffix
                powers[mid] = pw
                collected[mid] = mini_fit(names, xbc, ybc)
    return collected, powers


def diagnostics(pdf, mid, fit, pairs, scales, page_no, transformed):
    x, e, z, y = (fit[k] for k in ["fitted", "resid", "stdresid", "y"])
    xlim, elim, ylim, zlim = scales
    scale = "gλ(price / 200)" if transformed else "Log price"
    fig, axes = page(
        mid,
        PAGES[0],
        f"{len(e):,} offers   /   k = {fit['rank']}   /   {scale}",
        2,
        3,
        page_no,
        "Darker cells contain more offers (log count). Orange points are means within up to 22 fitted-value bins. The upper panels zoom into the main cloud.\n"
        "Q-Q includes both extremes; histogram shows the central range. Proxy pairs match exact recorded coordinates and seven listing attributes within city; listing IDs are unavailable.",
    )
    a = axes[0]
    density(a, x, y, xlim, ylim)
    a.plot(xlim, xlim, lw=1, ls="--", color=MUTED)
    curve(a, x, y)
    a.set(
        title="Observed response vs fitted",
        xlabel="Fitted " + scale.lower(),
        ylabel="Observed " + scale.lower(),
    )
    a = axes[1]
    density(a, x, e, xlim, elim)
    a.axhline(0, color=MUTED, lw=0.85, ls="--")
    curve(a, x, e)
    a.set(title="Residuals vs fitted", xlabel="Fitted " + scale.lower(), ylabel="Observed − fitted")
    a = axes[2]
    sz = np.sqrt(np.abs(z))
    density(a, x, sz, xlim, (0, 2.22))
    curve(a, x, sz)
    a.set(title="Scale–Location", xlabel="Fitted " + scale.lower(), ylabel="√|standardized residual|")
    a = axes[3]
    zsort = np.sort(z)
    n = len(z)
    idx = np.unique(
        np.r_[np.arange(100), np.linspace(99, n - 100, 1000).astype(int), np.arange(n - 100, n)]
    )
    th = stats.norm.ppf((idx + 0.5) / n)
    a.plot(th, zsort[idx], ".", color=TEAL, ms=2.5)
    qs = np.quantile(z, [0.25, 0.75])
    scale_qq = (qs[1] - qs[0]) / (2 * stats.norm.ppf(0.75))
    a.plot(th[[0, -1]], np.mean(qs) + scale_qq * th[[0, -1]], ls="--", color=RED, lw=1.2)
    a.set(
        title="Normal Q–Q",
        xlabel="Theoretical normal quantile",
        ylabel="Standardized residual",
        ylim=zlim,
    )
    a = axes[4]
    grid = np.linspace(-4, 4, 53)
    a.hist(
        z,
        bins=grid,
        weights=np.full(n, 1 / (n * np.diff(grid)[0])),
        color="#77b0b5",
        edgecolor="white",
        lw=0.35,
    )
    xx = np.linspace(-4, 4, 151)
    a.plot(xx, stats.norm.pdf(xx), color=RED, lw=1.25)
    a.set(title="Residual histogram", xlabel="Standardized residual", ylabel="Density", xlim=(-4, 4))
    a.text(
        0.96,
        0.92,
        f"{np.count_nonzero(np.abs(z)>4):,} outside ±4",
        transform=a.transAxes,
        ha="right",
        va="top",
        size=8,
    )
    a = axes[5]
    l, r = z[pairs[:, 0]], z[pairs[:, 1]]
    density(a, l, r, (-3.5, 3.5), (-3.5, 3.5))
    a.plot([-3.5, 3.5], [-3.5, 3.5], ls="--", color=MUTED, lw=0.85)
    a.set(
        title="Paired weekday / weekend offers",
        xlabel="Weekday standardized residual",
        ylabel="Weekend standardized residual",
    )
    corr = np.corrcoef(e[pairs].T)[0, 1]
    a.text(
        0.04,
        0.95,
        f"{len(l):,} pairs   raw residual r = {corr:.3f}",
        transform=a.transAxes,
        va="top",
        size=8,
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=2),
    )
    pdf.savefig(fig)
    plt.close(fig)


def predictor_values(offers, mid, powers):
    result = []
    for key, label in BASE_VARS:
        vals = offers[key].to_numpy(dtype=float)
        if mid in powers and key in powers[mid]:
            lam = powers[mid][key]
            from boxcox_sensitivity import CENTERS, FIELDS

            vals = special.boxcox(vals / CENTERS[FIELDS.index(key)], lam)
            label = label + f"  /  BC({lam:.2f})"
        elif key == "rest_index_norm" or (mid == "old_L" and key == "metro_dist"):
            vals = np.log(vals)
            label = "Log " + label.lower()
        if key == "metro_dist" and mid not in ["old_L", "old_F"] and "metro" not in mid:
            label += "  /  omitted"
        result.append((label, vals))
    return result


def numeric(pdf, mid, fit, predictors, page_no):
    fig, axes = page(
        mid,
        PAGES[1],
        "Standardized residuals against each numeric covariate",
        3,
        3,
        page_no,
        "Darker cells represent higher density. Orange lines show mean standardized residual in up to 22 predictor bins; equal predictor values stay together.\n"
        "Vertical view is ±3.5. Horizontal axes show the observed range. Metro is also shown as a candidate adjustment in models that omit it.",
    )
    for a, (label, x) in zip(axes, predictors):
        xp = padded(x)
        density(a, x, fit["stdresid"], xp, (-3.5, 3.5), bins=(83, 45))
        a.axhline(0, ls="--", color=MUTED, lw=0.8)
        curve(a, x, fit["stdresid"])
        a.set_title(label, loc="left", fontsize=9.5, pad=4)
    for a in [axes[0], axes[3], axes[6]]:
        a.set_ylabel("Standardized residual")
    pdf.savefig(fig)
    plt.close(fig)


def factor_groups(d):
    day = d.day_type.astype(str).map({"weekdays": "Weekday", "weekends": "Weekend"})
    room = d.room_type.astype(str).map({"Private room": "Private", "Entire home/apt": "Entire"})
    data = [
        ("City", d.city.astype(str).str.title()),
        ("Day type", day),
        ("Room type", room),
        ("Day × room", day + "\n" + room),
        ("Bedrooms", d.bedroom_group.astype(str)),
        ("Superhost", d.host_is_superhost.astype(str)),
        ("Host portfolio", d.host_portfolio.astype(str)),
        ("Room × capacity", room + "\n" + d.person_capacity.astype(str)),
    ]
    return [
        (
            name,
            [
                (str(lev), np.flatnonzero(var == lev))
                for lev in (["Studio", "1", "2", "3+"] if name == "Bedrooms" else sorted(set(var)))
            ],
        )
        for name, var in data
    ]


def groups(pdf, mid, fit, grps, page_no):
    fig, axes = page(
        mid,
        PAGES[2],
        "Spread, asymmetry and location by observed category",
        2,
        4,
        page_no,
        "Boxes show median and interquartile range. Whiskers reach the last value within 1.5 IQR of the box. Outlier points are omitted on this page.\n"
        "All panels share the same vertical axis. Fully interacted group means can equal zero by construction; spread and shape remain informative.",
    )
    fig.subplots_adjust(left=0.062, right=0.974, wspace=0.26, hspace=0.71, bottom=0.186)
    for ax, (name, g) in zip(axes, grps):
        ax.boxplot(
            [fit["stdresid"][idx] for label, idx in g],
            showfliers=False,
            patch_artist=True,
            widths=0.68,
            boxprops=dict(facecolor="#bed9db", edgecolor=TEAL, lw=0.8),
            whiskerprops=dict(color=TEAL, lw=0.8),
            capprops=dict(color=TEAL, lw=0.8),
            medianprops=dict(color=INK, lw=1.2),
        )
        ax.axhline(0, color=RED, alpha=0.6, ls="--", lw=0.8)
        labels = [label for label, idx in g]
        if name == "City":
            labels = [s[:3] for s in labels]
        if name == "Room × capacity":
            labels = [s.replace("Entire", "E").replace("Private", "P") for s in labels]
        ax.set_xticks(
            range(1, len(g) + 1),
            labels,
            rotation=45 if name == "City" else 0,
            fontsize=7.2 if len(g) > 3 else 8,
        )
        ax.set_ylim(-3.2, 3.2)
        ax.set_title(name)
    axes[0].set_ylabel("Standardized residual")
    axes[4].set_ylabel("Standardized residual")
    pdf.savefig(fig)
    plt.close(fig)


def influence(pdf, mid, fit, ids, page_no):
    n, k = len(ids), fit["rank"]
    fig, axes = page(
        mid,
        PAGES[3],
        "Course thresholds and influential rows",
        2,
        3,
        page_no,
        "Each dot is the largest magnitude in a consecutive block of 128 analysis rows, plotted at its exact row ID. Red dashes mark the course cutoff.\n"
        "Counts use all rows. Row order identifies cases; it has no time interpretation. DFBETAS uses the largest magnitude across all fitted coefficients for each case.",
    )
    limits = course_cutoffs(n, k)
    screens = [
        ("leverage", "Leverage", fit["leverage"]),
        ("standardized", "|Standardized residual|", abs(fit["stdresid"])),
        ("cook", "Cook’s distance", fit["cook"]),
        ("dffits", "|DFFITS|", abs(fit["dffits"])),
        ("dfbetas", "Maximum |DFBETAS|", fit["max_dfbetas"]),
    ]
    for a, (key, title, vals) in zip(axes, screens):
        threshold = limits[key]
        chunks = np.arange(0, n, 128)
        peak = np.array([s + int(np.argmax(vals[s : s + 128])) for s in chunks])
        a.scatter(ids[peak], vals[peak], s=6, c=TEAL, linewidths=0, alpha=0.82)
        a.axhline(threshold, color=RED, lw=0.9, ls="--")
        imax = vals.argmax()
        a.scatter(ids[imax], vals[imax], s=19, c=RED, zorder=3)
        a.set_yscale("log")
        a.set(title=title, xlabel="Analysis row", xlim=(0, n * 1.01))
        a.text(
            0.03,
            0.96,
            f"{np.sum(vals>threshold):,} above {compact(threshold)}\nPeak row {ids[imax]:,}",
            va="top",
            transform=a.transAxes,
            size=7.7,
            bbox=dict(facecolor="white", alpha=0.83, edgecolor="none", pad=1),
        )
    a = axes[5]
    # Use log10(h) to keep both ordinary and extreme leverage observations legible.
    h = np.log10(fit["leverage"])
    density(a, h, fit["stdresid"], padded(h), padded(fit["stdresid"]), bins=(70, 65))
    a.axhline(0, color=MUTED, lw=0.8, ls="--")
    a.axvline(np.log10(limits["leverage"]), color=RED, lw=0.9, ls="--")
    a.set(title="Residual vs leverage", xlabel="log₁₀(leverage)", ylabel="Standardized residual")
    pdf.savefig(fig)
    plt.close(fig)


def pair_matrix(pdf, mid, predictors, page_no, sample):
    vals = [arr for label, arr in predictors]
    short = [
        "Centre dist.",
        "Attraction",
        "Restaurant",
        "Cleanliness",
        "Satisfaction",
        "Capacity",
        "East",
        "North",
        "Metro",
    ]
    lims = [padded(arr) for arr in vals]
    n = len(vals)
    fig, axes = plt.subplots(n, n, figsize=(12.9, 10.2))
    fig.subplots_adjust(left=0.065, right=0.975, top=0.872, bottom=0.113, wspace=0.11, hspace=0.13)
    fig.text(0.043, 0.951, "Numeric predictor pairs", size=19, weight="bold")
    fig.text(
        0.043,
        0.910,
        mid + "  /  All observations determine both directional mean profiles.",
        size=10,
        color=MUTED,
    )
    if "Box-Cox" in mid:
        scale_note = "Distance, attraction, restaurant and both ratings use their fitted Box-Cox scales (powers on each model’s numeric residual page)."
    elif "log-metro" in mid:
        scale_note = "Restaurant and metro use natural logs; centre distance and attraction use their original scales."
    else:
        scale_note = "Restaurant uses its natural log; centre distance, attraction and metro use their original scales."
    fig.text(0.043, 0.883, scale_note, size=8.8, color=MUTED)
    for i, y in enumerate(vals):
        for j, x in enumerate(vals):
            a = axes[i, j]
            if i == j:
                a.text(
                    0.5,
                    0.53,
                    short[i],
                    transform=a.transAxes,
                    ha="center",
                    va="center",
                    weight="bold",
                    size=8.5,
                )
                a.set_facecolor("#e3eff0")
            else:
                a.scatter(x[sample], y[sample], s=0.8, c=TEAL, alpha=0.21, linewidths=0, rasterized=True)
                centers, means = binned(x, y, 16)
                a.plot(centers, means, ".-", color=RED, lw=0.95, ms=2)
                a.set(xlim=lims[j], ylim=lims[i])
            a.set(xticks=[], yticks=[])
            if j == 0 and i != 0:
                a.set_ylabel(short[i], fontsize=8)
            if i == n - 1 and j != n - 1:
                a.set_xlabel(short[j], fontsize=8, labelpad=4)
    fig.text(
        0.044,
        0.055,
        "Column = predictor on the horizontal axis; row = variable on the vertical axis. Dots are the same fixed 1,100 sampled offers; orange means use all 51,341.\n"
        "Curvature can flag a failure of pairwise linear conditional means. Subgroup mixing, factors, and higher-order design columns limit what this screen can establish.",
        color=MUTED,
        size=8.5,
    )
    fig.text(0.966, 0.054, str(page_no), ha="right", size=9, color=MUTED)
    pdf.savefig(fig, dpi=80)
    plt.close(fig)


def order_page(pdf, ids, offers, fits, selected, page_no):
    fig, axes = page(
        "Shortlist",
        "Residuals in archived file order",
        "The archived sequence groups offers by source file.",
        2,
        3,
        page_no,
        "Vertical rules separate source files. Orange lines average consecutive blocks of 256 rows. Horizontal order is an administrative index, without timestamps.\n"
        "The paired-residual panels and the separate within-city spatial maps provide checks tied to the collection design.",
    )
    border = np.flatnonzero(offers.source_file.to_numpy()[1:] != offers.source_file.to_numpy()[:-1]) + 1
    blocks = np.arange(0, len(ids), 256)
    xcent = np.add.reduceat(ids, blocks) / np.diff(np.r_[blocks, len(ids)])
    for a, mid in zip(axes, selected):
        z = fits[mid]["stdresid"]
        density(a, ids, z, (1, len(ids)), (-3.5, 3.5), bins=(100, 54))
        for b in border:
            a.axvline(ids[b], color=MUTED, lw=0.42, alpha=0.5)
        means = np.add.reduceat(z, blocks) / np.diff(np.r_[blocks, len(z)])
        a.plot(xcent, means, color=RED, lw=1)
        a.set(title=mid, xlabel="Analysis row", ylabel="Standardized residual")
    for k in range(len(selected), 6):
        axes[k].set_visible(False)
    pdf.savefig(fig)
    plt.close(fig)


def index_page(pdf, models, matrix_list, start, order_page_no):
    fig = plt.figure(figsize=(13.2, 8.55))
    fig.text(0.054, 0.913, "Step 8 diagnostic plots", weight="bold", size=25)
    fig.text(
        0.056,
        0.859,
        "51,341 Airbnb offers  /  Ordinary least squares  /  Use the PDF bookmarks or page numbers below.",
        size=11,
        color=MUTED,
    )
    fig.text(0.056, 0.766, "Model", size=13, weight="bold")
    fig.text(0.385, 0.766, "Pages", ha="right", size=13, weight="bold")
    left, right = models[:11], models[11:]
    for col, subset in enumerate([left, right]):
        xx = 0.056 + col * 0.37
        xr = 0.385 + col * 0.37
        if col:
            fig.text(xx, 0.766, "Model", size=13, weight="bold")
            fig.text(xr, 0.766, "Pages", ha="right", size=13, weight="bold")
        for j, mid in enumerate(subset):
            y = 0.714 - j * 0.0447
            p = start[mid]
            fig.text(xx, y, mid, fontsize=10.8, color=TEAL if mid in PRIORITY else INK)
            fig.text(xr, y, f"{p}–{p+3}", fontsize=10.4, ha="right")
    fig.text(0.797, 0.766, "Inside each model", size=12, weight="bold")
    notes = [
        "1. Fit, tails and proxy pairs",
        "2. Numeric residual plots",
        "3. Factor boxplots",
        "4. Leverage and influence",
    ]
    for i, line in enumerate(notes):
        fig.text(0.797, 0.717 - i * 0.044, line, size=9.7)
    fig.text(0.797, 0.471, "Shared diagnostics", size=12, weight="bold")
    fig.text(0.797, 0.417, f"Source sequence    p. {order_page_no}", size=9.5)
    for i, (tag, _, pno) in enumerate(matrix_list):
        fig.text(0.797, 0.375 - i * 0.044, f"{tag}    p. {pno}", size=9.3)
    fig.text(
        0.056,
        0.116,
        "joint_BC estimates powers for response and predictors; X_BC and Y_BC vary only one side. Both branches reuse powers estimated under M130.",
        size=9,
        color=MUTED,
    )
    fig.text(
        0.056,
        0.076,
        "Shared pair matrices are indexed by predictor coding. Numeric residual plots label the fitted predictor scale, including the scaled Box-Cox function gλ(x / c).",
        size=9,
        color=MUTED,
    )
    pdf.savefig(fig)
    plt.close(fig)


def shared_scales(fits, powers):
    families = {}
    for mid in fits:
        families[mid] = ("bc" if powers[mid]["response"] else "shifted_log") if mid in powers else "log"
    result = {}
    all_z = np.concatenate([f["stdresid"] for f in fits.values()])
    zr = padded(all_z)
    for family in set(families.values()):
        members = [mid for mid, code in families.items() if code == family]
        x = np.concatenate([fits[mid]["fitted"] for mid in members])
        y = np.concatenate([fits[mid]["y"] for mid in members])
        e = np.concatenate([fits[mid]["resid"] for mid in members])
        lim = (padded(x, (0.001, 0.999)), padded(e, (0.002, 0.998)), padded(y, (0.001, 0.999)), zr)
        for mid in members:
            result[mid] = lim
    return result


def title(mid):
    if mid.endswith("Y_BC"):
        return mid[:4] + " with response-only Box-Cox powers"
    if mid.endswith("X_BC"):
        return mid[:4] + " with predictor-only Box-Cox powers"
    return TITLES.get(mid, mid)


def run(core_only=False):
    offers = load_data()
    fits, powers = get_fits(offers, core_only)
    models = [mid for mid in PRIORITY if mid in fits] + [mid for mid in fits if mid not in PRIORITY]
    scales = shared_scales(fits, powers)
    groups_cached = factor_groups(offers)
    ids = offers.analysis_row.to_numpy()
    pair_indices, ambiguous = strict_pairs(offers)
    if len(pair_indices) != 18315 or ambiguous != 97:
        raise ValueError("Unexpected strict proxy-pair count.")
    start = {mid: 2 + 4 * j for j, mid in enumerate(models)}
    seq = 2 + 4 * len(models)
    matrix_spec = [("Log models / raw metro", "old_F"), ("Old log-metro model", "old_L")]
    if powers:
        matrix_spec += [("Joint Box-Cox", "M130_joint_BC"), ("Predictor-only Box-Cox", "M130_X_BC")]
    matrices = [(tag, mid, seq + i + 1) for i, (tag, mid) in enumerate(matrix_spec)]
    entries = [(mid, name, start[mid] + i) for mid in models for i, name in enumerate(PAGES)]
    entries += [("Shared", "Residuals in archived file order", seq)]
    entries += [("Shared", "Predictor pairs / " + tag, p) for tag, mid, p in matrices]
    pdfname = "Step08_Diagnostic_Atlas.pdf" if not core_only else "Step08_Core_Diagnostic_Atlas.pdf"
    with TemporaryDirectory() as temp:
        draft = Path(temp) / "pages.pdf"
        with PdfPages(
            draft,
            metadata={
                "Title": "Step 8 diagnostic plots",
                "Subject": "STA302 | Airbnb regression diagnostics",
            },
        ) as pdf:
            index_page(pdf, models, matrices, start, seq)
            for mid in models:
                print("Rendering", mid, flush=True)
                f = fits[mid]
                p = start[mid]
                diagnostics(pdf, mid, f, pair_indices, scales[mid], p, mid in powers)
                numeric(pdf, mid, f, predictor_values(offers, mid, powers), p + 1)
                groups(pdf, mid, f, groups_cached, p + 2)
                influence(pdf, mid, f, ids, p + 3)
            order_page(pdf, ids, offers, fits, [mid for mid in PRIORITY[:6] if mid in fits], seq)
            sample = np.random.default_rng(30208).choice(len(offers), size=1100, replace=False)
            for tag, mid, p in matrices:
                pair_matrix(pdf, tag, predictor_values(offers, mid, powers), p, sample)
        reader = PdfReader(draft)
        writer = PdfWriter()
        writer.append(reader, import_outline=False)
        writer.add_metadata(
            {"/Title": "Step 8 diagnostic plots", "/Subject": "STA302 | Airbnb regression diagnostics"}
        )
        writer.add_outline_item("Guide to the plots", 0)
        chapters = {}
        for mid in models:
            chapters[mid] = writer.add_outline_item(
                mid + " | " + title(mid), start[mid] - 1, is_open=False
            )
        chapters["Shared"] = writer.add_outline_item("Cross-model diagnostics", seq - 1)
        for mid, section, p in entries:
            writer.add_outline_item(section, p - 1, parent=chapters[mid])
        with open(HERE / pdfname, "wb") as out:
            writer.write(out)
        if len(PdfReader(HERE / pdfname).pages) != matrices[-1][-1]:
            raise ValueError("PDF page count does not match index.")
    csvname = "plot_index.csv" if not core_only else "core_plot_index.csv"
    pd.DataFrame(entries, columns=["model", "plot_section", "page"]).to_csv(HERE / csvname, index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-only", action="store_true", help="Build only the fixed-log atlas.")
    run(parser.parse_args().core_only)
