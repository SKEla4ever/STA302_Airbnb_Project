"""Draw grouped residual profiles for the four Step 9 shortlist candidates."""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import Normalize, LogNorm
from matplotlib.lines import Line2D

MODELS = {"S_C1":"C1 (67)", "S_location_surface":"Location + surface (124)",
          "M130":"M130", "M139":"M139"}
COLORS = ["#394755", "#927320", "#207C82", "#A44842"]
STYLES = ["-", "--", "-.", ":"]
MARKERS = ["o", "s", "^", "x"]


def plot_series(ax, model, x, y):
    i = list(MODELS).index(model)
    ax.plot(x, y, color=COLORS[i], ls=STYLES[i], marker=MARKERS[i], lw=1.4, ms=3)


def legend(fig, y=.04):
    handles = [Line2D([], [], color=c, ls=ls, marker=mk, ms=4, label=label)
               for c,ls,mk,label in zip(COLORS, STYLES, MARKERS, MODELS.values())]
    fig.legend(handles=handles, loc="lower center", frameon=False, ncol=4,
               bbox_to_anchor=(.5,y), fontsize=9)


def title(fig, text, caption):
    fig.text(.075,.965, text, fontsize=17, weight="semibold", va="top", color="#192F3A")
    fig.text(.075,.916, caption, fontsize=9.5, va="top", color="#485762")


def overview(pdf, dec, cap, cells):
    fig, ax = plt.subplots(2,2,figsize=(11.7,8.3))
    fig.subplots_adjust(left=.09,right=.97,top=.815,bottom=.14,hspace=.55,wspace=.24)
    title(fig,"Where the residual patterns change",
          "The same offers enter each comparison. Each marker summarizes one group of training residuals on the log-price scale.")
    for m in MODELS:
        d = dec.loc[dec.model.eq(m)&dec.variable.eq("fixed_fitted")].sort_values("bin")
        plot_series(ax[0,0],m,d.bin,d.mean_resid_log)
        plot_series(ax[0,1],m,d.bin,d.sd_resid_log)
        for room, marker in [("Private room", "o"), ("Entire home/apt", "x")]:
            a = cap.loc[cap.model.eq(m)&cap.room_type.eq(room)].sort_values("person_capacity")
            i = list(MODELS).index(m)
            ax[1,0].plot(a.person_capacity, a.mean_resid_log,ls=STYLES[i],color=COLORS[i],
                         marker=marker, ms=4, lw=1.3)
        v = cells.loc[cells.model.eq(m)].copy()
        v["mass"] = v.n * v.mean_resid_log**2
        g = v.groupby("city").agg(n=("n","sum"),mass=("mass","sum"))
        plot_series(ax[1,1],m,np.arange(len(g)),np.sqrt(g.mass/g.n))
        ax[1,1].set_xticks(np.arange(len(g)),g.index.str.title(),rotation=36,ha="right",fontsize=8)
    for j,label in enumerate(["Mean residual by C1 fitted decile", "Residual SD by C1 fitted decile",
                             "Mean residual by room and capacity",
                             "RMS of the four day × room group means per city"]):
        a = ax.ravel()[j]
        a.set_title(label,loc="left", pad=8,fontsize=11)
        a.grid(axis="y",color="#DFE5E7",lw=.7)
        a.set_ylabel("Log-price units")
        if j in [0,2]:
            a.axhline(0,color="#83929A",lw=.65)
    for a in ax[0]:
        a.set_xticks(np.arange(1,11))
        a.set_xlabel("Fixed C1 fitted-value decile")
    ax[1,0].set_xlabel("Capacity     ○ Private room    × Entire home/apt")
    ax[1,0].set_xticks(np.arange(2,7))
    legend(fig, .02)
    pdf.savefig(fig)
    plt.close(fig)


def location_page(pdf, dec, variable,label):
    df = dec.loc[dec.model.isin(MODELS) & dec.scope.eq("within_city") & dec.variable.eq(variable)]
    fig,axes = plt.subplots(2,5,figsize=(11.7,7.9),sharey=True,sharex=True)
    fig.subplots_adjust(left=.083,right=.98,top=.81,bottom=.17,hspace=.35,wspace=.23)
    title(fig, f"Within-city residual profile by {label.lower()}",
          "Within each city, offers are sorted into ten groups by the indicated predictor. The same groups are used for every model.")
    for a, (city, city_df) in zip(axes.ravel(),df.groupby("city",sort=True)):
        for m in MODELS:
            group = city_df.loc[city_df.model.eq(m)].sort_values("bin")
            plot_series(a,m,group.bin,group.mean_resid_log)
        a.axhline(0,color="#83929A",lw=.8,zorder=0)
        a.grid(axis="y",color="#DFE5E7",lw=.6)
        a.set_xticks([1,5,10])
        a.set_title(city.title(),loc="left",fontsize=11)
    fig.text(.02,.49,"Mean residual (log-price units)",rotation=90,va="center",fontsize=10)
    fig.text(.53,.094,"Within-city predictor decile",ha="center",fontsize=10)
    legend(fig,.012)
    pdf.savefig(fig)
    plt.close(fig)


def maps(pdf, cells, mid):
    df = cells.loc[cells.model.eq(mid)&cells.n.ge(5)]
    fig, axes = plt.subplots(2,5,figsize=(11.7,7.9))
    fig.subplots_adjust(left=.075,right=.98,top=.80,bottom=.24,wspace=.36,hspace=.42)
    title(fig,"Within-city residual maps  |  "+MODELS[mid],
          "Each colored square is a 1 km cell with at least five offers. Empty cells have fewer than five observed offers, including zero.")
    cmap = plt.get_cmap("RdBu_r")
    norm = Normalize(-.25,.25)
    for ax, (city, d) in zip(axes.ravel(),df.groupby("city",sort=True)):
        u0,u1=d.u_cell.min(), d.u_cell.max()
        v0,v1=d.v_cell.min(), d.v_cell.max()
        grid = np.full((v1-v0+1,u1-u0+1),np.nan)
        grid[(d.v_cell-v0).to_numpy(),(d.u_cell-u0).to_numpy()] = d.mean_resid_log
        im = ax.imshow(grid, extent=(u0,u1+1,v0,v1+1),origin="lower",interpolation="nearest",
                       cmap=cmap,norm=norm,aspect="equal")
        ax.set_title(city.title(),loc="left",fontsize=11)
        ax.tick_params(labelsize=7)
    cax = fig.add_axes([.33,.095,.34,.017])
    cb=fig.colorbar(im,cax=cax,orientation="horizontal",extend="both")
    cb.set_label("Cell mean residual (log-price units)",fontsize=9)
    fig.text(.53,.151,"Horizontal and vertical axes show east and north offsets from the city centroid (km).",
             fontsize=9,color="#485762",ha="center")
    pdf.savefig(fig)
    plt.close(fig)


def paired_page(pdf, matched):
    fig, axes = plt.subplots(2, 2, figsize=(10.6, 8.4))
    fig.subplots_adjust(left=.09,right=.86,top=.81,bottom=.12,hspace=.46,wspace=.29)
    title(fig, "Cross-day residual association among matched offers",
          "Each pair contains exactly one weekday and one weekend offer with the same location and recorded profile. Both axes are in log-price units.")
    extent = np.vstack(list(matched.values()))
    edge = (np.floor(extent.min()*2)/2, np.ceil(extent.max()*2)/2)
    for i, (limits, view) in enumerate([(edge, "Full range"), ((-1.25,1.25), "Central detail")]):
        hexes = []
        lo,hi = limits
        for ax, (model, pair) in zip(axes[i], matched.items()):
            keep = ((pair>=lo)&(pair<=hi)).all(axis=1)
            z = ax.hexbin(*pair[keep].T,gridsize=52,extent=(lo,hi,lo,hi),mincnt=1,
                          cmap="viridis",linewidths=0,rasterized=True)
            hexes.append(z)
            ax.plot([lo,hi],[lo,hi],ls="--",color="#AD4C31",lw=.8)
            ax.set(xlim=(lo,hi),ylim=(lo,hi),aspect="equal",xlabel="Weekday residual",ylabel="Weekend residual")
            ax.set_title(f"{model}  |  {view}  ·  {keep.sum():,} pairs",fontsize=10,loc="left")
            corr = np.corrcoef(pair.T)[0,1]
            ax.text(.035,.94,f"All-pair r = {corr:.4f}",transform=ax.transAxes,fontsize=8,va="top",
                    bbox={"facecolor":"white","edgecolor":"none","alpha":.88,"pad":1.5})
        norm = LogNorm(1,max(z.get_array().max() for z in hexes))
        for h in hexes:
            h.set_norm(norm)
        cax = fig.add_axes([.875,.568 if i==0 else .159,.014,.182])
        cb=fig.colorbar(hexes[0],cax=cax)
        cb.set_label("Pairs per hexagon",fontsize=8)
    fig.text(.5,.038,"The dashed line marks equal residuals. Exact matches are proxies because listing and host identifiers are unavailable.",
             ha="center",fontsize=9,color="#485762")
    pdf.savefig(fig)
    plt.close(fig)


def render(here, paired_residuals):
    dec = pd.read_csv(here/"binned_profiles.csv")
    cap = pd.read_csv(here/"room_capacity_profiles.csv")
    cells = pd.read_csv(here/"city_day_room_profiles.csv")
    space = pd.read_csv(here/"cell_profiles.csv")
    with plt.rc_context({"axes.spines.top":False,"axes.spines.right":False,
                         "axes.labelsize":9,"xtick.labelsize":8,"ytick.labelsize":8,"pdf.fonttype":42}):
        with PdfPages(here/"shortlist_profiles.pdf",metadata={"Title":"Step 8 | Grouped residual profiles"}) as pdf:
            overview(pdf,dec,cap,cells)
            for name,label in [("dist","Centre distance"),("attr_index_norm","Attraction index"),
                               ("log_rest","Log restaurant index"),("metro_dist","Metro distance")]:
                location_page(pdf,dec,name,label)
            for m in ["S_C1","M139"]:
                maps(pdf,space,m)
            paired_page(pdf,paired_residuals)

