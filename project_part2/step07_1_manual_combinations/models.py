"""Common analysis rows, Step 7 treatment contrasts and full-rank OLS fits."""

from hashlib import sha1
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import qr, solve_triangular


STEP7_COMMIT = "1b84118cc1087c3ee50c60cf7a00219d55831e77"
PROCESSED_BLOB = "7e0512660309b22577aa51ba3534902862270aa1"
FACTOR_LEVELS = {
    "city": ("amsterdam", "athens", "barcelona", "berlin", "budapest", "lisbon",
             "london", "paris", "rome", "vienna"),
    "day_type": ("weekdays", "weekends"),
    "room_type": ("Private room", "Entire home/apt"),
    "bedroom_group": ("Studio", "1", "2", "3+"),
    "host_is_superhost": ("Non-Superhost", "Superhost"),
    "host_portfolio": ("Single offer", "2-4 offers", "5+ offers"),
}
FOCAL = "day_typeweekends:room_typeEntire home/apt"
# One row for each prespecified combination: metro, restaurant, coordinates.
GRID = {
    "M0": ("raw", False, False), "M1": ("log", False, False),
    "M2": ("raw", True, False),  "M3": ("log", True, False),
    "M4": ("raw", False, True),  "M5": ("log", False, True),
    "M6": ("raw", True, True),   "M7": ("log", True, True),
}


def load_offers(processed, raw_dir):
    """Verify the pinned data and its original record keys before centering."""
    path = Path(processed)
    raw_bytes = path.read_bytes()
    digest = sha1(f"blob {len(raw_bytes)}\0".encode() + raw_bytes).hexdigest()
    if digest != PROCESSED_BLOB:
        raise ValueError(f"Processed CSV differs from pinned Step 7 blob: {digest}")
    offers = pd.read_csv(path)
    if not np.array_equal(offers.analysis_row, np.arange(1, len(offers) + 1)):
        raise ValueError("Historical analysis_row identifiers do not match Step 7 order.")

    raw_fields = ["realSum", "metro_dist", "rest_index_norm", "lng", "lat"]
    keys = ["source_file", "source_row_index"]
    parts = []
    for filename in offers.source_file.unique():
        raw = pd.read_csv(Path(raw_dir) / filename, usecols=["Unnamed: 0", "room_type", *raw_fields])
        eligible = raw.loc[raw.room_type.isin(FACTOR_LEVELS["room_type"])].copy()
        eligible = eligible.rename(columns={"Unnamed: 0": "source_row_index"})
        eligible["source_file"] = filename
        parts.append(eligible)
    source = pd.concat(parts, ignore_index=True).set_index(keys, verify_integrity=True)
    current = offers.set_index(keys, verify_integrity=True)
    if len(source) != len(current) or not current.index.isin(source.index).all():
        raise ValueError("Eligible original source keys differ from the common sample.")
    aligned = source.loc[current.index]
    if not current.room_type.equals(aligned.room_type) or not np.allclose(
        current[raw_fields], aligned[raw_fields], rtol=1e-12, atol=1e-12
    ):
        raise ValueError("The response, room type or candidate data differ at matched source keys.")

    numerical = ["realSum", "person_capacity", "bedrooms", "cleanliness_rating",
                 "guest_satisfaction_overall", "dist", "metro_dist", "attr_index_norm",
                 "rest_index_norm", "lng", "lat"]
    finite = np.isfinite(offers[numerical].to_numpy()).all()
    positive_log_inputs = (offers[["realSum", "metro_dist"]].to_numpy() > 0).all()
    if not finite or not positive_log_inputs:
        raise ValueError("A nonfinite predictor or an invalid log input requires a sample review.")
    if not (offers.lng.between(-180, 180).all() and offers.lat.between(-90, 90).all()):
        raise ValueError("Longitude or latitude lies outside its coordinate bounds.")

    bedroom_labels = np.asarray(FACTOR_LEVELS["bedroom_group"])
    offers["bedroom_group"] = bedroom_labels[np.minimum(offers.bedrooms, 3).to_numpy(dtype=int)]
    for column, levels in FACTOR_LEVELS.items():
        if offers[column].isna().any() or set(offers[column]) != set(levels):
            raise ValueError(f"Unexpected {column} levels.")
        offers[column] = pd.Categorical(offers[column], categories=levels)
    coords = ["lng", "lat"]
    centers = offers.groupby("city", observed=True)[coords].transform("mean")
    offers[["lng_c", "lat_c"]] = offers[coords] - centers
    return offers


def formula_for(model_id):
    metro, restaurant, spatial = GRID[model_id]
    metro_term = "metro_dist" if metro == "raw" else "log(metro_dist)"
    formula = (
        "log(realSum) ~ city * day_type + city * room_type + day_type * room_type + "
        "person_capacity + bedroom_group + cleanliness_rating + I((cleanliness_rating - 9)^2) + "
        "guest_satisfaction_overall + I((guest_satisfaction_overall - 93)^2) + host_is_superhost + "
        f"dist + {metro_term} + attr_index_norm + I((attr_index_norm - 13)^2) + host_portfolio"
    )
    if restaurant:
        formula += " + rest_index_norm"
    if spatial:
        formula += " + lng_c + lat_c + city:lng_c + city:lat_c"
    return formula


def design_matrix(offers, model_id):
    metro, restaurant, spatial = GRID[model_id]
    columns = {"(Intercept)": np.ones(len(offers))}
    indicators = {
        var: {var + level: (offers[var] == level).to_numpy(dtype=float) for level in levels[1:]}
        for var, levels in FACTOR_LEVELS.items()
    }
    for var in ("city", "day_type", "room_type"):
        columns.update(indicators[var])
    columns["person_capacity"] = offers.person_capacity
    columns.update(indicators["bedroom_group"])
    for var, center in [("cleanliness_rating", 9), ("guest_satisfaction_overall", 93)]:
        columns[var] = offers[var]
        columns[f"I(({var} - {center})^2)"] = (offers[var] - center) ** 2
    columns.update(indicators["host_is_superhost"])
    columns["dist"] = offers.dist
    if metro == "log":
        columns["log(metro_dist)"] = np.log(offers.metro_dist)
    else:
        columns["metro_dist"] = offers.metro_dist
    columns["attr_index_norm"] = offers.attr_index_norm
    columns["I((attr_index_norm - 13)^2)"] = (offers.attr_index_norm - 13) ** 2
    columns.update(indicators["host_portfolio"])
    if restaurant:
        columns["rest_index_norm"] = offers.rest_index_norm
    if spatial:
        columns.update(lng_c=offers.lng_c, lat_c=offers.lat_c)

    # R's default terms() orders the interaction terms after the main effects.
    for left, right in [("city", "day_type"), ("city", "room_type"), ("day_type", "room_type")]:
        for name, a in indicators[left].items():
            for other, b in indicators[right].items():
                columns[f"{name}:{other}"] = a * b
    if spatial:
        for coord in ["lng_c", "lat_c"]:
            for name, dummy in indicators["city"].items():
                columns[f"{name}:{coord}"] = dummy * offers[coord]
    return list(columns), np.column_stack(list(columns.values()))


def fit_model(offers, model_id):
    """Fit by economy QR and use its orthonormal columns for exact leverages."""
    names, X = design_matrix(offers, model_id)
    y = np.log(offers.realSum.to_numpy())
    q, r = qr(X, mode="economic", check_finite=False)
    rank = int(np.linalg.matrix_rank(r))
    if rank != X.shape[1]:
        raise ValueError(f"{model_id} rank {rank} < {X.shape[1]} design columns")
    beta = solve_triangular(r, q.T @ y)
    inverse_r = solve_triangular(r, np.eye(rank))
    inv = inverse_r @ inverse_r.T
    hat = np.einsum("ij,ij->i", q, q)
    fitted = X @ beta
    resid = y - fitted
    sigma = np.sqrt(resid @ resid / (len(y) - rank))
    stdresid = resid / (sigma * np.sqrt(1 - hat))
    return dict(model_id=model_id, formula=formula_for(model_id), names=names, X=X, y=y,
                beta=beta, inv=inv, fitted=fitted, resid=resid, stdresid=stdresid, hat=hat,
                rank=rank, sigma=sigma)
