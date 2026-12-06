"""Course influence, coefficient-wise VIF and contrast-deletion diagnostics."""
from argparse import ArgumentParser
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from step8_models import CITIES, FOCAL, build_design, designs, fit_ols, load_data
from course_influence import contrast_dfbetas, course_cutoffs, influence_values


def focal_contrasts(offers, names):
    base = np.zeros(len(names))
    base[names.index(FOCAL)] = 1
    if "focal:" + CITIES[1] not in names:
        return ["common"], base[None, :]
    vectors = np.tile(base, (len(CITIES), 1))
    for idx, city in enumerate(CITIES[1:], 1):
        vectors[idx, names.index("focal:" + city)] = 1
    weights = offers.city.value_counts(normalize=True).reindex(CITIES).to_numpy()
    return list(CITIES) + ["equal_city", "offer_weighted"], np.vstack([
        vectors, vectors.mean(axis=0), weights @ vectors])


def extreme_record(offers, idx):
    row = offers.iloc[idx]
    return dict(analysis_row=int(row.analysis_row), source_file=row.source_file,
                source_row_index=int(row.source_row_index))


def readable_basis(names, power):
    """Keep a human-readable description of columns updated in the Box-Cox branch."""
    if power is None:
        return names
    from boxcox_sensitivity import ALIASES, CENTERS, FIELDS, LINEAR, QUADRATIC
    labels = [f"B_{power[key]:.5g}({key}/{center:g})" for key,center in zip(FIELDS[1:],CENTERS[1:])]
    renamed = dict(zip(LINEAR, labels))
    renamed.update(dict(zip(QUADRATIC, [f"({labels[j]})^2" for j in [1,3,4]])))
    for city in CITIES[1:]:
        for alias, label in zip(ALIASES, labels):
            renamed[f"{city}:{alias}"] = f"{city}:{label}"
    return [renamed.get(key,key) for key in names]


def collect(model, offers, fit, output, powers):
    basis = readable_basis(fit["names"], powers)
    n, k = fit["X"].shape
    v = influence_values(fit)
    cuts = course_cutoffs(n, k)
    design_vif = np.diag(fit["inv"]) * np.sum((fit["X"] - fit["X"].mean(axis=0))**2, axis=0)
    intercept = fit["names"].index("(Intercept)")
    design_vif[intercept] = np.nan
    if np.nanmin(design_vif) < 1 - 1e-6:
        raise ArithmeticError("An auxiliary-regression VIF fell below one.")
    for j, (coef, vif) in enumerate(zip(fit["names"], design_vif)):
        case = v["coef_case"][j]
        output["coefficient_screen"].append(dict(model=model, coefficient=coef, design_column=basis[j],
            vif=vif, absolute_dfbetas_max=v["coef_max"][j],
            n_absolute_dfbetas_over_cutoff=v["coef_count"][j], **extreme_record(offers,case)))

    indicators = np.zeros(n, dtype=bool)
    summary = dict(model=model, n=n, rank=k)
    for metric in ["leverage", "standardized", "cook", "dffits", "max_dfbetas"]:
        m = np.abs(v[metric])
        idx = int(np.argmax(m))
        cutoff = cuts["dfbetas" if metric == "max_dfbetas" else metric]
        flags = m > cutoff
        indicators |= flags
        summary.update({metric+"_abs_max":m[idx], metric+"_cutoff":cutoff,
                        metric+"_n_flagged":int(flags.sum())})
        output["extreme_cases"].append(dict(model=model, measure=metric, value=v[metric][idx],
                coefficient=(basis[v["max_dfbetas_column"][idx]] if metric=="max_dfbetas" else ""),
                **extreme_record(offers, idx)))
    summary.update(n_with_any_flag=int(indicators.sum()), max_vif=np.nanmax(design_vif),
                   max_vif_coefficient=basis[np.nanargmax(design_vif)],
                   n_design_columns_vif_over_5=int(np.count_nonzero(design_vif>5)),
                   focal_reference_column_vif=design_vif[fit["names"].index(FOCAL)])
    output["screen_summary"].append(summary)
    labels, c = focal_contrasts(offers, fit["names"])
    std_change = contrast_dfbetas(fit, v, c)
    for j, target in enumerate(labels):
        z = std_change[:,j]
        idx = np.argmax(abs(z))
        output["contrast_influence"].append(dict(model=model, contrast=target,
                dfbetas_at_max_abs=z[idx], n_absolute_dfbetas_over_cutoff=(abs(z)>cuts["dfbetas"]).sum(),
                cutoff=cuts["dfbetas"], **extreme_record(offers, idx)))


def candidates(offers, suite):
    if suite=="catalog":
        y = np.log(offers.realSum.to_numpy())
        for model, names, x in designs(offers):
            yield model, fit_ols(names, x, y), None
    else:
        sys.path.insert(0, str(ROOT / "boxcox"))
        from boxcox_sensitivity import transformed_design
        power_data = pd.read_csv(ROOT / "boxcox/tables/powers.csv").set_index("case")
        for model in ["M130","M139"]:
            names, x_ref = build_design(offers, model)
            for key in ("reference", "response_only", "predictors_only", "joint"):
                x, y = transformed_design(offers, names, x_ref, power_data.loc[key].to_dict())
                yield f"{model}_{key}", fit_ols(names, x, y), power_data.loc[key].to_dict()


def run(offers, suite):
    output = {name: [] for name in ("screen_summary", "coefficient_screen", "contrast_influence", "extreme_cases")}
    for model, fit, powers in candidates(offers, suite):
        collect(model, offers, fit, output, powers)
    tables = HERE / "tables"
    tables.mkdir(exist_ok=True)
    for name, records in output.items():
        pd.DataFrame(records).to_csv(tables / f"{suite}_{name}.csv", index=False)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--suite", choices=["catalog", "boxcox", "all"], default="all")
    args = parser.parse_args()
    data = load_data()
    for suite in (["catalog", "boxcox"] if args.suite == "all" else [args.suite]):
        run(data, suite)
