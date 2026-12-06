"""Sensitivity to the two power bounds and to train/holdout coordinate overlap."""
import numpy as np
import pandas as pd

from boxcox_sensitivity import (CENTERS, FIELDS, REFERENCE, TABLES, ConditionalProfile,
    build_design, estimate, fit_ols, fixed_bins, inverse_log_price, load_data,
    stratified_holdout, transformed_design)
from step8_models import FOCAL


def grouped_holdout(offers):
    """Randomly permute distinct coordinates within city and assign ~20% to test."""
    rng = np.random.default_rng(30208)
    keys = pd.MultiIndex.from_frame(offers[['city', 'lng', 'lat']])
    code, unique = keys.factorize(sort=True)
    take = np.zeros(len(unique), dtype=bool)
    cities = unique.get_level_values(0)
    for city in cities.unique():
        ids = np.flatnonzero(cities == city)
        take[rng.permutation(ids)[:round(.2*len(ids))]] = True
    return code, ~take[code]


def bound_check(offers, names, x):
    full = pd.read_csv(TABLES/'powers.csv').set_index('case')
    prior = full.loc['joint',list(FIELDS)].to_numpy(dtype=float)
    profile = ConditionalProfile(offers,names,x)
    reference = fit_ols(names,x,np.log(offers.realSum.to_numpy()))
    bins = fixed_bins(reference['fitted'])
    records = []
    for limit in (2.,4.,8.):
        if limit > 2.:
            bounds = [(-2.,2.)]*4 + [(-2.,limit)]*2
            result, _ = estimate(profile, f'rating_bound_{limit}', ['joint'], bounds, prior)
            prior = result['joint']
        lookup = dict(zip(FIELDS,prior))
        xp,y = transformed_design(offers,names,x,lookup)
        fit = fit_ols(names,xp,y)
        z = fit['stdresid']
        sd = pd.Series(z).groupby(bins).std()
        records.append(dict(rating_upper_bound=limit,**lookup,
                            mean_original_scale_negloglik=profile.evaluate(prior)[0]+.5*(1+np.log(2*np.pi)),
                            fixed_bin_sd_ratio=sd.max()/sd.min(),q999=np.quantile(z,.999),
                            abs_standardized_gt4=np.sum(np.abs(z)>4),
                            transformed_DID=fit['beta'][names.index(FOCAL)]))
    pd.DataFrame(records).to_csv(TABLES/'rating_boundary.csv',index=False)


def holdout_check(offers, names, x):
    keys, training = grouped_holdout(offers)
    plain = stratified_holdout(offers)
    splits = []
    for label,mask in [('stratified_offers',plain),('grouped_coordinates',training)]:
        shared = np.intersect1d(keys[mask], keys[~mask])
        splits.append(dict(split=label,n_train=mask.sum(),n_holdout=(~mask).sum(),
                           n_training_coordinate_keys=np.unique(keys[mask]).size,
                           n_holdout_coordinate_keys=np.unique(keys[~mask]).size,
                           n_shared_coordinate_keys=len(shared),
                           holdout_rows_at_training_coordinates=np.isin(keys[~mask],shared).sum()))
    pd.DataFrame(splits).to_csv(TABLES/'holdout_overlap.csv',index=False)
    pr = ConditionalProfile(offers.iloc[training], names, x[training])
    ref, _ = estimate(pr,'grouped_coordinates', ['joint'])
    records = []
    actual = np.log(offers.realSum.to_numpy()[~training])
    for branch in ('M130','M139'):
        names, base = build_design(offers,branch)
        for case,powers in ref.items():
            lookup = dict(zip(FIELDS,powers))
            xp,y = transformed_design(offers,names,base,lookup)
            fit = fit_ols(names,xp[training],y[training])
            pred = xp[~training] @ fit['beta']
            a = powers[0]
            recovered = inverse_log_price(pred,a)
            if not np.isfinite(recovered).all():
                raise ValueError('Invalid inverse in grouped holdout.')
            variance = np.mean(fit['resid']**2)
            nll = .5*(np.log(2*np.pi*variance)+(y[~training]-pred)**2/variance)
            nll -= (a-1)*(actual-np.log(CENTERS[0]))-np.log(CENTERS[0])
            records.append(dict(branch=branch,case=case,n_train=training.sum(),n_holdout=(~training).sum(),
                                **lookup,mean_original_scale_neglogscore=nll.mean(),
                                mean_abs_log_price_error=np.mean(np.abs(actual-recovered)),
                                median_abs_log_price_error=np.median(np.abs(actual-recovered))))
    pd.DataFrame(records).to_csv(TABLES/'holdout_grouped_coordinates.csv',index=False)


if __name__=='__main__':
    data = load_data()
    design_names, design = build_design(data,'M130')
    bound_check(data,design_names,design)
    holdout_check(data,design_names,design)
