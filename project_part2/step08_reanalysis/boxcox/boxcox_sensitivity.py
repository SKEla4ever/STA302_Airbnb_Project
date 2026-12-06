"""Conditional Box–Cox sensitivity on the revised Step 8 designs.

Run from any directory. Both branches use powers learned using M130. All operations
that learn powers for the holdout experiment use training responses exclusively.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import linalg, optimize, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from step8_models import CITIES, FOCAL, build_design, fit_ols, load_data

FIELDS = ('response', 'dist', 'attr_index_norm', 'rest_index_norm',
          'cleanliness_rating', 'guest_satisfaction_overall')
CENTERS = np.array([200., 2., 13., 15., 9., 93.])
REFERENCE = np.array([0., 1., 1., 0., 1., 1.])
FREE = {'reference': [], 'response_only': [0], 'predictors_only': [1, 2, 3, 4, 5],
        'joint': list(range(6))}
LINEAR = ('dist', 'attr_index_norm', 'log(rest_index_norm)', 'cleanliness_rating',
          'guest_satisfaction_overall')
QUADRATIC = ('I((attr_index_norm - 13)^2)', 'I((cleanliness_rating - 9)^2)',
             'I((guest_satisfaction_overall - 93)^2)')
ALIASES = ('dist', 'attr', 'log_rest')
TABLES = HERE / 'tables'


def log_inputs(offers):
    variables = offers[['realSum', *FIELDS[1:]]].to_numpy(dtype=float)
    if not (np.isfinite(variables).all() and (variables > 0).all()):
        raise ValueError('Nonpositive or nonfinite Box–Cox input; review the common sample.')
    return np.log(variables / CENTERS)


def values_and_derivatives(logs, powers):
    """B_a(x/c) and its partial derivative with respect to a, continuous at zero."""
    values = np.empty_like(logs)
    derivative = np.empty_like(logs)
    for j, a in enumerate(powers):
        l = logs[:, j]
        if abs(a) < 1e-5:
            values[:, j] = l + a*l**2/2 + a*a*l**3/6
            derivative[:, j] = l*l/2 + a*l**3/3 + a*a*l**4/8
        else:
            em = np.expm1(a*l)
            values[:, j] = em / a
            derivative[:, j] = (a*l*(em+1) - em) / a**2
    return values, derivative


def changed_columns(names):
    modified = set(LINEAR + QUADRATIC)
    modified.update(f'{city}:{alias}' for city in CITIES[1:] for alias in ALIASES)
    if not modified.issubset(names):
        raise ValueError(f'Main enhanced design required; missing {modified.difference(names)}')
    return modified


def transformed_design(offers, names, X_reference, powers):
    """Return (X, y) on the passed rows. powers is a mapping with the six FIELDS."""
    changed_columns(names)
    w, _ = values_and_derivatives(log_inputs(offers), [powers[k] for k in FIELDS])
    x = X_reference.copy()
    for j, name in enumerate(LINEAR, 1):
        x[:, names.index(name)] = w[:, j]
    for j, name in zip((2, 4, 5), QUADRATIC):
        x[:, names.index(name)] = w[:, j]**2
    for city in CITIES[1:]:
        flag = (offers.city == city).to_numpy()
        for j, alias in enumerate(ALIASES, 1):
            x[:, names.index(f'{city}:{alias}')] = w[:, j] * flag
    return x, w[:, 0]


class ConditionalProfile:
    """Partial out all unchanged columns once. The city-specific slope basis is equivalent
    to the archived common slope plus nine city interactions. Small cross-products use
    only occupied city blocks. The final SSE and fit are independently checked via QR."""
    def __init__(self, offers, names, x):
        changed = changed_columns(names)
        keep = [j for j, name in enumerate(names) if name not in changed]
        q, r = linalg.qr(x[:, keep], mode='economic', check_finite=False)
        if np.linalg.matrix_rank(r) != len(keep):
            raise ValueError('Fixed design is singular.')
        logs = log_inputs(offers)
        self.mean_log_price = logs[:, 0].mean()
        self.n = len(q)
        self.nfixed = len(keep)
        self.groups = []
        for i, city in enumerate(CITIES):
            mask = np.asarray(offers.city == city)
            if not mask.any():
                raise ValueError(f'No observations in {city}')
            # Global columns 0:5 hold attr squared and both rating polynomials.
            # 5:35 hold the 3 slopes for each city. Column 35 is the response.
            idx = np.r_[np.arange(5), np.arange(5+3*i, 8+3*i), 35]
            self.groups.append((logs[mask], np.ascontiguousarray(q[mask].T), idx))

    def evaluate(self, powers):
        cross = np.zeros((36, 36))
        projection = np.zeros((self.nfixed, 36))
        group_values = []
        for logs, qt, idx in self.groups:
            w, dw = values_and_derivatives(logs, powers)
            z = np.column_stack((w[:, 2]**2, w[:, 4], w[:, 4]**2, w[:, 5],
                                 w[:, 5]**2, w[:, 1:4], w[:, 0]))
            cross[np.ix_(idx, idx)] += z.T @ z
            projection[:, idx] += qt @ z
            group_values.append((w, dw, z, qt, idx))
        partial = cross - projection.T @ projection
        beta = linalg.solve(partial[:-1, :-1], partial[:-1, -1], assume_a='pos')
        fixed = projection[:, -1] - projection[:, :-1] @ beta
        grad = np.zeros(6)
        sse = 0.
        for w, dw, z, qt, idx in group_values:
            b = beta[idx[:-1]]
            e = z[:, -1] - z[:, :-1] @ b - qt.T @ fixed
            sse += e @ e
            grad[0] += e @ dw[:, 0]
            grad[1] -= e @ dw[:, 1] * b[5]
            grad[2] -= e @ (dw[:, 2]*(b[6] + 2*b[0]*w[:, 2]))
            grad[3] -= e @ dw[:, 3] * b[7]
            grad[4] -= e @ (dw[:, 4]*(b[1] + 2*b[2]*w[:, 4]))
            grad[5] -= e @ (dw[:, 5]*(b[3] + 2*b[4]*w[:, 5]))
        # Average negative profile log likelihood (constant 0.5*(1+log(2*pi)) omitted).
        loss = .5*np.log(sse/self.n) - (powers[0]-1)*self.mean_log_price + np.log(CENTERS[0])
        grad /= sse
        grad[0] -= self.mean_log_price
        return loss, grad


def estimate(profile, sample, cases=None, bounds=None, previous=None):
    fits, logs = {'reference': REFERENCE.copy()}, []
    bounds = bounds or [(-2., 2.)]*len(FIELDS)
    for case, free in FREE.items():
        if not free or (cases is not None and case not in cases):
            continue

        def objective(par):
            powers = REFERENCE.copy()
            powers[free] = par
            loss, grad = profile.evaluate(powers)
            return loss, grad[free]

        starts = [REFERENCE[free], np.zeros(len(free))]
        if case == 'joint' and 'response_only' in fits and 'predictors_only' in fits:
            starts[1] = np.r_[fits['response_only'][0], fits['predictors_only'][1:]]
        if previous is not None:
            starts.append(previous[free])
        trials = []
        for seed, start in enumerate(starts):
            if seed and np.array_equal(start, starts[0]):
                continue
            opt = optimize.minimize(objective, start, jac=True, method='L-BFGS-B',
                                    bounds=[bounds[j] for j in free],
                                    options={'ftol': 1e-14, 'gtol': 1e-9, 'maxiter': 220, 'maxls': 45})
            if not opt.success:
                raise RuntimeError(f'{sample}/{case}: {opt.message}')
            trials.append(opt)
            logs.append(dict(sample=sample, case=case, start=seed+1, iterations=opt.nit,
                             objective=opt.fun, converged=opt.success, reason=opt.message))
        best = min(trials, key=lambda trial: trial.fun)
        powers = REFERENCE.copy()
        powers[free] = best.x
        fits[case] = powers
    return fits, logs


def stratified_holdout(offers):
    rng = np.random.default_rng(30208)
    training = np.ones(len(offers), dtype=bool)
    groups = offers.groupby(['city','room_type','day_type'], observed=True, sort=True).indices
    for group in groups.values():
        training[rng.permutation(group)[:int(round(len(group)*.2))]] = False
    return training


def fixed_bins(values):
    return np.searchsorted(np.quantile(values, np.arange(1, 10)/10.), values, side='left')


def inverse_log_price(fitted, a):
    if a == 0.:
        return np.log(CENTERS[0]) + fitted
    out = np.full(len(fitted), np.nan)
    mask = 1. + a*fitted > 0
    out[mask] = np.log(CENTERS[0]) + np.log1p(a*fitted[mask])/a
    return out


def main():
    TABLES.mkdir(exist_ok=True)
    offers = load_data()
    training = stratified_holdout(offers)
    names130, x130 = build_design(offers, 'M130')
    power_records, audit = [], []
    fitted_powers = {}
    for subset, mask in [('full', np.ones(len(offers), dtype=bool)), ('train', training)]:
        profile = ConditionalProfile(offers.iloc[mask], names130, x130[mask])
        fits, details = estimate(profile, subset)
        fitted_powers[subset] = fits
        audit.extend(details)
        for case, powers in fits.items():
            power_records.append(dict(sample=subset, case=case, n=int(mask.sum()),
                                      **dict(zip(FIELDS, powers))))
        if subset == 'full':
            pd.DataFrame(power_records).to_csv(TABLES/'powers.csv', index=False)
        print(f'Estimated {subset} powers.', flush=True)
    pd.DataFrame(power_records).to_csv(TABLES/'powers_by_sample.csv', index=False)
    pd.DataFrame(audit).to_csv(TABLES/'optimization.csv', index=False)
    del profile
    summaries, effects, held, plotting = [], [], [], []
    for branch in ('M130', 'M139'):
        names, base = (names130, x130) if branch == 'M130' else build_design(offers, branch)
        for case in FREE:
            powers = fitted_powers['full'][case]
            x, y = transformed_design(offers, names, base, dict(zip(FIELDS, powers)))
            fit = fit_ols(names, x, y)
            z = fit['stdresid']
            a = powers[0]
            logprice = np.log(offers.realSum.to_numpy() / CENTERS[0])
            residual = fit['resid']
            s2 = np.mean(residual**2)
            jac = (a-1.) * logprice - np.log(CENTERS[0])
            nll = .5*(1. + np.log(2*np.pi*s2)) - jac.mean()
            if branch == 'M130':
                target = min((row['objective'] for row in audit if row['sample']=='full' and
                              row['case']==case), default=None)
                if target is not None and abs(nll - .5*(1.+np.log(2*np.pi)) - target) > 1e-6:
                    raise ValueError('Profiled objective does not match independent final QR.')
            if case == 'reference':
                bins = fixed_bins(fit['fitted'])
            by = pd.Series(z).groupby(bins)
            sd = by.std()
            group = pd.DataFrame({'city':offers.city, 'std':z}).groupby('city', observed=True)['std'].std()
            qq = np.quantile(z, [.001, .01, .25, .75, .99, .999])
            counts = by.size()
            summaries.append(dict(branch=branch, case=case, n=len(y), linear_rank=fit['rank'],
                                  estimated_powers_M130=len(FREE[case]), transformed_sse=s2*len(y),
                                  mean_original_scale_negloglik=nll,
                                  standardized_fixed_bin_mean_rms=np.sqrt(np.average(by.mean()**2, weights=counts)),
                                  fixed_bin_sd_ratio=sd.max()/sd.min(), city_sd_ratio=group.max()/group.min(),
                                  q001=qq[0], q01=qq[1], q99=qq[-2], q999=qq[-1],
                                  abs_standardized_gt4=np.sum(abs(z)>4), max_leverage=max(fit['hat'])))
            for k in range(10):
                take = bins == k
                plotting.append(dict(branch=branch, case=case, display='fixed_deciles', x=k+1,
                                     n=take.sum(), y1=z[take].mean(), y2=z[take].std(ddof=1)))
            probs = np.unique(np.r_[np.linspace(.001,.999,199),.0001,.0005,.9995,.9999])
            for theoretical, observed in zip(stats.norm.ppf(probs), np.quantile(z,probs)):
                plotting.append(dict(branch=branch, case=case, display='qq', x=theoretical,
                                     n=len(z), y1=observed, y2=np.nan))
            contrast = np.zeros(len(names))
            contrast[names.index(FOCAL)] = 1.
            vectors = [('common', contrast)]
            if branch == 'M139':
                vectors = []
                for city in CITIES:
                    c = contrast.copy()
                    if city != CITIES[0]:
                        c[names.index('focal:'+city)] = 1.
                    vectors.append((city, c))
                weights = [(offers.city==city).mean() for city in CITIES]
                vectors.append(('offer_weighted', np.average([v for _,v in vectors],axis=0,weights=weights)))
            for label, c in vectors:
                val = c @ fit['beta']
                se = fit['sigma']*np.sqrt(c @ fit['inv'] @ c)
                lo, hi = val + np.array([-1,1])*stats.t.ppf(.975,len(y)-len(names))*se
                effects.append(dict(branch=branch,case=case,target=label,response_power=a,
                                    transformed_DID=val,conditional_SE=se,conditional_lo=lo,conditional_hi=hi,
                                    ratio_of_geometric_price_ratios=np.exp(val) if a==0 else np.nan))
            del fit, x
            powers = fitted_powers['train'][case]
            a = powers[0]
            x, y = transformed_design(offers, names, base, dict(zip(FIELDS, powers)))
            fit = fit_ols(names,x[training],y[training])
            predicted = x[~training] @ fit['beta']
            actual = logprice[~training] + np.log(CENTERS[0])
            plugin = inverse_log_price(predicted,a)
            ok = np.isfinite(plugin)
            variance = np.mean(fit['resid']**2)
            err_t = y[~training] - predicted
            held_nll = .5*(np.log(2*np.pi*variance) + err_t**2/variance)
            held_nll -= (a-1)*logprice[~training] - np.log(CENTERS[0])
            held.append(dict(branch=branch,case=case,n_train=training.sum(),n_holdout=(~training).sum(),
                             inverse_domain_failures=int((~ok).sum()), mean_original_scale_neglogscore=held_nll.mean(),
                             mean_abs_log_price_error=np.mean(abs(actual[ok]-plugin[ok])),
                             median_abs_log_price_error=np.median(abs(actual[ok]-plugin[ok]))))
            del fit, x
        print(f'Checked full and held-out {branch}.', flush=True)
    nested = []
    by_spec = {(row['branch'],row['case']):row for row in summaries}
    for case in FREE:
        reduced, full = (by_spec[(branch,case)] for branch in ('M130','M139'))
        delta = reduced['transformed_sse'] - full['transformed_sse']
        q = full['linear_rank'] - reduced['linear_rank']
        df = full['n'] - full['linear_rank']
        f = (delta/q) / (full['transformed_sse']/df)
        nested.append(dict(case=case,power_fixed_at_M130=fitted_powers['full'][case][0],
                           df_added=q,df_residual=df,F=f,ordinary_conditional_p=stats.f.sf(f,q,df),
                           partial_r_squared=delta/reduced['transformed_sse']))
    for filename, records in [('heterogeneity_fixed_powers',nested),('diagnostics',summaries), ('contrasts',effects), ('holdout',held),
                              ('figure_data',plotting)]:
        pd.DataFrame(records).to_csv(TABLES/(filename+'.csv'),index=False)


if __name__ == '__main__':
    main()
