"""Forest plot of all M139 research contrasts alongside the common M130 contrast."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pandas as pd


def main():
    here = Path(__file__).resolve().parent
    data = pd.read_csv(here / "tables/focal_contrasts.csv")
    cities = data[(data.model == "M139") & (data.target != "sample_offer_weighted")].sort_values("target")
    overall = pd.concat([data[(data.model == "M130") & (data.target == "common")],
                         data[(data.model == "M139") & (data.target == "sample_offer_weighted")]])
    assert len(cities) == 10 and len(overall) == 2
    figure, axis = plt.subplots(figsize=(9, 6.8))
    figure.subplots_adjust(left=.31, right=.74, top=.83, bottom=.18)
    ink, blue, orange = "#192f43", "#076d78", "#9c4e26"
    figure.text(.055, .948, "Does the weekend–weekday comparison vary by city?",
                color=ink, fontsize=18, weight="bold")
    figure.text(.055, .900, "Adjusted weekend/weekday price ratio for entire homes relative to private rooms",
                color=ink, fontsize=11.2)
    labels = list(cities.target.str.title()) + ["M130  ·  common", "M139  ·  offer-weighted"]
    ys = list(range(12, 2, -1)) + [1.3, .3]
    records = pd.concat([cities, overall], ignore_index=True)
    style = dict(transform=axis.get_yaxis_transform(), va="center", ha="left", clip_on=False)
    axis.text(1.08, 13.1, "Estimate [95% CI]", color=ink, fontsize=10.5, weight="bold", **style)
    for index, (row, y) in enumerate(zip(records.itertuples(), ys)):
        color = blue if index < 10 else orange
        axis.hlines(y, row.low_pct, row.high_pct, color=color, lw=1.8)
        axis.vlines([row.low_pct, row.high_pct], y-.09, y+.09, lw=1.2, color=color)
        axis.scatter(row.estimate_pct, y, marker="o" if index < 10 else "D", color=color, s=28, zorder=3)
        axis.text(1.08, y, f"{row.estimate_pct:+.1f}%  [{row.low_pct:+.1f}, {row.high_pct:+.1f}]",
                  color=ink, fontsize=9.6, **style)
    axis.axvline(0, ls="--", lw=1.1, color="#758690", zorder=0)
    axis.axhline(2.24, color="#c6cfd3", lw=1)
    axis.set(xlim=(-14,26), ylim=(-.55,13.5), yticks=ys, yticklabels=labels,
             xlabel="Relative difference in weekend/weekday ratios")
    axis.xaxis.set_major_formatter(FuncFormatter(lambda val, _: f"{val:.0f}%"))
    axis.set_axisbelow(True)
    axis.grid(axis="x", color="#e5eaec", lw=.7)
    axis.spines[["top","right","left"]].set_visible(False)
    axis.spines["bottom"].set_color("#a3b0b7")
    axis.tick_params(axis="y", length=0, labelsize=10.5, pad=6)
    figure.text(.055, .059, "City estimates use M139. The weighted summary averages log contrasts using each city’s sample share.",
                fontsize=9.5, color=ink)
    figure.text(.055, .031, "Intervals use ordinary OLS and are pointwise. Residual dependence limits their nominal coverage.",
                fontsize=9.5, color=ink)
    fig_dir = here / "figures"
    fig_dir.mkdir(exist_ok=True)
    figure.savefig(fig_dir / "city_contrasts.png", dpi=185, facecolor="white")
    plt.close(figure)


if __name__ == "__main__":
    main()
