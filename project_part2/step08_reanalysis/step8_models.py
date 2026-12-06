"""Fit the revised Step 8 OLS catalog on the verified, ordered Airbnb offers."""
from hashlib import sha1, sha256
from pathlib import Path
import os
import sys

import numpy as np
import pandas as pd
from scipy import linalg, stats

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
ROOT = PART2.parent
sys.path.insert(0, str(PART2 / 'step07_1_manual_combinations'))
from models import FACTOR_LEVELS, FOCAL, PROCESSED_BLOB, design_matrix, load_offers

CITIES = FACTOR_LEVELS['city']
LOC = ('D', 'A', 'R')
SPECS = {
    'S_C1': (), 'S_dist': ('D',), 'S_attr': ('A',), 'S_rest': ('R',),
    'S_location': LOC, 'S_surface': ('Q',), 'S_capacity': ('K',),
    'S_location_surface': (*LOC, 'Q'), 'M130': (*LOC, 'Q', 'K'),
    'S_heterogeneity': ('H',), 'M139': (*LOC, 'Q', 'K', 'H'),
    'M130_metro_raw': (*LOC, 'Q', 'K', 'metro'),
    'M139_metro_raw': (*LOC, 'Q', 'K', 'H', 'metro'),
    'old_F': ('metro',), 'old_L': ('log_metro',),
}
EXPECTED = dict(zip(SPECS, (67,76,76,76,94,97,73,124,130,76,139,131,140,68,68)))


def load_data(processed=None, raw_dir=None):
    if processed is None:
        candidates = [ROOT / d / 'data/processed/part1_offers.csv' for d in (
            'project_part1_final', 'STA302_FinalProject_Group199 copy/part1_regression', 'part1_regression')]
        env = os.environ.get('STEP8_PROCESSED')
        processed = Path(env) if env else next((p for p in candidates if p.exists()), None)
    if processed is None:
        raise FileNotFoundError('Set STEP8_PROCESSED to the canonical part1_offers.csv path.')
    processed = Path(processed).resolve()
    raw_dir = raw_dir or os.environ.get('STEP8_RAW_DIR') or processed.parents[1] / 'raw'
    offers = load_offers(processed, raw_dir)
    content = processed.read_bytes()
    offers.attrs['git_blob'] = sha1(f'blob {len(content)}\0'.encode() + content).hexdigest()
    if len(offers) != 51341 or not (offers.rest_index_norm > 0).all():
        raise ValueError('Unexpected common sample or restaurant index outside log domain.')
    if not (offers[['biz','multi']].isin([0,1]).all().all() and (offers.biz + offers.multi <= 1).all()):
        raise ValueError('Host flags do not match the pinned portfolio definition.')
    host = np.select([offers.biz == 1, offers.multi == 1], ['5+ offers', '2-4 offers'], default='Single offer')
    np.testing.assert_array_equal(offers.host_portfolio, host)
    offers['u'] = 111.32 * np.cos(np.deg2rad(offers.groupby('city', observed=True).lat.transform('mean'))) * offers.lng_c
    offers['v'] = 111.32 * offers.lat_c
    return offers


def _columns(offers):
    names, values = design_matrix(offers, 'M6')
    base = dict(zip(names, values.T))
    raw_metro = base.pop('metro_dist')
    log_rest = np.log(base.pop('rest_index_norm'))
    base['log(rest_index_norm)'] = log_rest
    room = base['room_typeEntire home/apt']
    base['room_typeEntire home/apt:person_capacity'] = room * offers.person_capacity
    city_flags = {city: (offers.city == city).to_numpy(dtype=float) for city in CITIES}
    extra = {}
    for block, alias, x in [('D', 'dist', offers.dist), ('A', 'attr', offers.attr_index_norm), ('R', 'log_rest', log_rest)]:
        extra[block] = {f'{city}:{alias}': city_flags[city] * x for city in CITIES[1:]}
    surface = {'u2': offers.u**2, 'uv': offers.u * offers.v, 'v2': offers.v**2}
    extra['Q'] = {f'{city}:{term}': flag * x for city, flag in city_flags.items() for term, x in surface.items()}
    # With intercept and linear capacity by room, indicators for 4,5,6 complete
    # the five means in each room (levels 2 and 3 identify each straight line).
    if set(offers.person_capacity) != {2,3,4,5,6}:
        raise ValueError('Unexpected capacity levels.')
    extra['K'] = {}
    for level in (4,5,6):
        flag = np.asarray(offers.person_capacity == level, dtype=float)
        extra['K'][f'capacity={level}'] = flag
        extra['K'][f'entire:capacity={level}'] = room * flag
    extra['H'] = {f'focal:{city}': base[FOCAL] * city_flags[city] for city in CITIES[1:]}
    extra['metro'] = {'metro_dist': raw_metro}
    extra['log_metro'] = {'log(metro_dist)': np.log(raw_metro)}
    return base, extra


def _assemble(base, extra, model):
    columns = base.copy()
    for block in SPECS[model]:
        columns.update(extra[block])
    return list(columns), np.column_stack(list(columns.values()))


def designs(offers):
    base, extra = _columns(offers)
    for model in SPECS:
        names, x = _assemble(base, extra, model)
        yield model, names, x


def build_design(offers, model):
    return _assemble(*_columns(offers), model)


def fit_ols(names, X, y):
    y = np.asarray(y, dtype=float)
    if X.shape != (len(y), len(names)) or not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError('OLS requires aligned, finite design and response.')
    q, r = linalg.qr(X, mode='economic', check_finite=False)
    rank = int(np.linalg.matrix_rank(r))
    if rank != len(names):
        raise ValueError(f'Design has {len(names)} columns and rank {rank}.')
    beta = linalg.solve_triangular(r, q.T @ y)
    rinv = linalg.solve_triangular(r, np.eye(rank))
    fitted = X @ beta
    resid = y - fitted
    sigma = np.sqrt((resid @ resid) / (len(y) - rank))
    hat = np.einsum('ij,ij->i', q, q)
    return dict(names=names, X=X, y=y, rank=rank, beta=beta, fitted=fitted, resid=resid,
                sigma=sigma, inv=rinv @ rinv.T, hat=hat, stdresid=resid / (sigma * np.sqrt(1-hat)))


PARENTS = dict(zip(SPECS, ('', 'S_C1', 'S_C1', 'S_C1', 'S_C1', 'S_C1', 'S_C1',
                          'S_location', 'S_location_surface', 'S_C1', 'M130', 'M130', 'M139', 'S_C1', 'S_C1')))
BLOCK_DESCRIPTIONS = {'D':'city-specific centre-distance slopes', 'A':'city-specific attraction slopes',
    'R':'city-specific log-restaurant slopes', 'LOC':'all three city-specific location slopes',
    'Q':'city-specific quadratic coordinate surface', 'K':'five-level room-specific capacity',
    'H':'city-specific weekend by room interaction', 'metro':'common raw metro distance',
    'log_metro':'common log metro distance'}
PAIRS = [
    ('S_C1','S_dist','D',9), ('S_C1','S_attr','A',9), ('S_C1','S_rest','R',9),
    ('S_C1','S_location','LOC',27), ('S_C1','S_surface','Q',30), ('S_C1','S_capacity','K',6),
    ('S_surface','S_location_surface','LOC',27), ('S_location','S_location_surface','Q',30),
    ('S_location_surface','M130','K',6), ('S_C1','S_heterogeneity','H',9), ('M130','M139','H',9),
    ('M130','M130_metro_raw','metro',1), ('M139','M139_metro_raw','metro',1),
    ('M130_metro_raw','M139_metro_raw','H',9), ('S_C1','old_F','metro',1), ('S_C1','old_L','log_metro',1),
]


def formula(model):
    blocks = SPECS[model]
    terms = ['city * day_type + city * room_type + day_type * room_type',
             'room_type * ' + ('factor(person_capacity, levels = 2:6)' if 'K' in blocks else 'person_capacity'),
             'bedroom_group', 'cleanliness_rating + I((cleanliness_rating - 9)^2)',
             'guest_satisfaction_overall + I((guest_satisfaction_overall - 93)^2)',
             'host_is_superhost + host_portfolio', 'dist + attr_index_norm + I((attr_index_norm - 13)^2)',
             'log(rest_index_norm)', 'city * (lng_c + lat_c)']
    extras = {'D':'city:dist','A':'city:attr_index_norm','R':'city:log(rest_index_norm)',
              'Q':'city:(I(u^2) + I(u*v) + I(v^2))','H':'city:day_type:room_type',
              'metro':'metro_dist','log_metro':'log(metro_dist)'}
    terms += [extras[b] for b in blocks if b in extras]
    return 'log(realSum) ~ ' + ' + '.join(terms)


def contrast_vectors(model, names, offers):
    c = np.zeros(len(names))
    c[names.index(FOCAL)] = 1.
    if 'H' not in SPECS[model]:
        yield 'common', c
        return
    by_city = []
    for city in CITIES:
        local = c.copy()
        if city != CITIES[0]:
            local[names.index(f'focal:{city}')] = 1.
        by_city.append(local)
        yield city, local
    shares = offers.city.value_counts(normalize=True).reindex(CITIES).to_numpy()
    yield 'sample_offer_weighted', shares @ np.array(by_city)


def contrast_table(model, fit, offers):
    df = len(offers) - fit['rank']
    critical = stats.t.ppf(.975, df)
    for target, c in contrast_vectors(model, fit['names'], offers):
        theta = c @ fit['beta']
        se = fit['sigma'] * np.sqrt(c @ fit['inv'] @ c)
        lo, hi = theta + np.array([-1,1]) * critical * se
        yield dict(model=model,target=target,estimate_log=theta,se_log=se,df=df,low_log=lo,high_log=hi,
                   ratio_of_ratios=np.exp(theta),low_ratio=np.exp(lo),high_ratio=np.exp(hi),
                   estimate_pct=100*np.expm1(theta),low_pct=100*np.expm1(lo),high_pct=100*np.expm1(hi),
                   interval='ordinary pointwise 95% t', target_city_n=(int((offers.city==target).sum()) if target in CITIES else len(offers)))


def metrics(fit):
    n = len(fit['y'])
    k = fit['rank']
    sse = fit['resid'] @ fit['resid']
    neg2ll = n * (np.log(2*np.pi) + 1 + np.log(sse/n))
    return dict(n=n,rank=k,coefficients=len(fit['names']),residual_df=n-k,ic_parameters=k+1,sse=sse,
                rse=fit['sigma'],adjusted_r2=1-fit['sigma']**2/np.var(fit['y'],ddof=1),
                aic=neg2ll+2*(k+1),bic=neg2ll+np.log(n)*(k+1))


def digest(x):
    return sha256(np.ascontiguousarray(x).tobytes()).hexdigest()


def run(processed=None, raw_dir=None, out=HERE/'tables'):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    offers = load_data(processed, raw_dir)
    y = np.log(offers.realSum.to_numpy())
    row_digest = sha256(pd.util.hash_pandas_object(offers[['analysis_row','source_file','source_row_index']],index=False).to_numpy().tobytes()).hexdigest()
    response_digest = digest(y)
    signatures, results = {}, {}
    catalog, contrasts, checks = [], [], []
    # Numerical references from archived mean/diagnostics.csv and Step 9 model_comparison.csv.
    rse_reference = dict(zip(list(SPECS)[:11], [0.32759246816221343,0.32595669254528065,0.32531484441176506,
        0.3248435009465798,0.32403254990622277,0.32473548737722285,0.32742570508431346,
        0.3220640977590117,0.32188048351479553,0.3274939457204664,0.3217834930989569]))
    rse_reference.update(old_F=0.3275951527986577,old_L=0.3275907447746823)

    def verify(label,observed,expected,tol=0):
        if isinstance(expected, (str,bool)):
            passed = expected == observed
        else:
            passed = abs(observed-expected) <= tol
        if not passed:
            raise ValueError(f'{label}: got {observed}, expected {expected}')
        checks.append(dict(check=label,expected=expected,observed=observed,absolute_tolerance=tol,passed=bool(passed)))

    verify('processed CSV equals pinned Git blob',offers.attrs['git_blob'],PROCESSED_BLOB)
    verify('whole eligible raw-source key set and source fields aligned (load_data verified)',True,True)
    verify('ordered analysis_row contiguous from 1',np.array_equal(offers.analysis_row,np.arange(1,len(offers)+1)), True)
    for model,names,x in designs(offers):
        fit = fit_ols(names,x,y)
        m = metrics(fit)
        results[model] = m
        # An equal digest certifies the actual common ordered column, beyond a name match.
        signatures[model] = {name:digest(x[:,j]) for j,name in enumerate(names)}
        verify(model+' expected full design rank',m['rank'],EXPECTED[model])
        verify(model+' sample size',m['n'],51341)
        if model in rse_reference:
            verify(model+' archived RSE',m['rse'],rse_reference[model],1e-10)
        if model == 'old_F':
            union = np.column_stack((x, np.log(offers.metro_dist)))
            r = linalg.qr(union, mode='r', check_finite=False)[0]
            union_rank = np.linalg.matrix_rank(r[:union.shape[1]])
            verify('old_F plus log metro full rank; old_F and old_L nonnested',int(union_rank),69)
        role = ('historical reference' if model.startswith('old_') else 'matched sensitivity' if 'metro' in model else
                'main shortlist' if model in ('S_C1','S_location_surface','M130','M139') else 'block construction')
        source = ('new matched fit' if model=='M139_metro_raw' else 'archived staged_review; refit' if model=='M130_metro_raw'
                  else 'old Step 9; refit' if model in ('S_C1','old_F','old_L') else 'archived mean experiment; refit')
        catalog.append(dict(model=model,parent=PARENTS[model],role=role,source=source,blocks='+'.join(SPECS[model]) or 'base',
                            exact_formula=formula(model),response='log(realSum)',
                            estimand=('city-specific' if 'H' in SPECS[model] else 'common')+' weekend by room log contrast',
                            n=m['n'],rank=m['rank'],coefficients=m['coefficients'],residual_df=m['residual_df'],
                            ordered_row_key_sha256=row_digest,ordered_response_sha256=response_digest))
        contrasts.extend(contrast_table(model,fit,offers))

    nested, plan = [], []
    for reduced,full,block,df_num in PAIRS:
        sm,lg = results[reduced],results[full]
        contained = all(signatures[full].get(col) == value for col,value in signatures[reduced].items())
        verify(f'{reduced} to {full}: ordered reduced design columns equal columns in full',contained,True)
        verify(f'{reduced} to {full}: difference in ranks',lg['rank']-sm['rank'],df_num)
        delta = sm['sse'] - lg['sse']
        f = (delta/df_num)/(lg['sse']/lg['residual_df'])
        record = dict(reduced=reduced,full=full,block=block,description=BLOCK_DESCRIPTIONS[block],
                      df_num=df_num,df_den=lg['residual_df'],sse_reduced=sm['sse'],sse_full=lg['sse'],
                      delta_sse=delta,partial_f=f,ordinary_p=stats.f.sf(f,df_num,lg['residual_df']),
                      partial_r2=delta/sm['sse'],aic_full_minus_reduced=lg['aic']-sm['aic'],bic_full_minus_reduced=lg['bic']-sm['bic'])
        nested.append(record)
        plan.append(dict(model_a=reduced,model_b=full,nesting='nested',block=block,df_added=df_num,
                         purpose=BLOCK_DESCRIPTIONS[block],method='ordinary partial F and partial R2',
                         check='ordered column equality by SHA-256, common response and rows, observed rank increment'))
    for a,b,reason in [('old_F','old_L','adding log metro to old_F raises rank to 69; both individual ranks are 68'),
                       ('old_F','M130','adding raw metro to M130 raises rank to 131; old_F is smaller'),
                       ('old_F','M139','adding raw metro to M139 raises rank to 140; old_F is smaller')]:
        plan.append(dict(model_a=a,model_b=b,nesting='nonnested',block='',df_added=None,purpose='historical reference',
                         method='same-scale IC and diagnostics only',check=reason))
    verify('M130 to M139 ordinary F archived',next(r['partial_f'] for r in nested if r['reduced']=='M130' and r['full']=='M139'),4.430688199404514,1e-8)
    ctab=pd.DataFrame(contrasts).set_index(['model','target'])
    for model,target,expected in [('M130','common',.1556),('M139','sample_offer_weighted',.8396),('M130_metro_raw','common',.14969909197029366)]:
        verify(model+' '+target+' reference percent',ctab.loc[(model,target),'estimate_pct'],expected,5e-5)
    for name,rows in [('reference_checks',checks),('candidate_catalog',catalog),('nested_comparisons',nested),
                      ('comparison_plan',plan),('focal_contrasts',contrasts)]:
        pd.DataFrame(rows).to_csv(out / (name+'.csv'),index=False)
    pd.DataFrame.from_dict(results,orient='index').rename_axis('model').to_csv(out/'model_comparison.csv')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--processed', type=Path)
    parser.add_argument('--raw-dir', type=Path)
    parser.add_argument('--out', type=Path, default=HERE/'tables')
    args=parser.parse_args()
    run(args.processed,args.raw_dir,args.out)
