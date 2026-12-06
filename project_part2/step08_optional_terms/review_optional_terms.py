"""Reproduce Step 8 with the pinned Step 7.2 Python model from the repository root."""
import argparse
from hashlib import md5
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path.cwd()
STEP = ROOT / 'project_part2/step08_optional_terms'
STEP72 = STEP.parent / 'step07_2_constrained_selection'
sys.path.insert(0, str(STEP72))
from catalog import fit_candidate, _metrics
from models import FACTOR_LEVELS, load_offers


def term_columns(term, offers):
    """Construct the columns for a reviewed R formula term directly from the offers."""
    if term in FACTOR_LEVELS:
        return {term + level: offers[term].eq(level).astype(float)
                for level in FACTOR_LEVELS[term][1:]}
    if ':' in term:
        left, right = term.split(':')
        return {f'{a}:{b}': x * y for a, x in term_columns(left, offers).items()
                for b, y in term_columns(right, offers).items()}
    if term == '(Intercept)':
        values = np.ones(len(offers))
    elif term == 'log(rest_index_norm)':
        values = np.log(offers['rest_index_norm'])
    elif term.startswith('I((') and term.endswith(')^2)'):
        field, center = term[3:-4].split(' - ')
        values = (offers[field] - float(center)) ** 2
    else:
        values = offers[term]
    return {term: values}


def terms_from_formula(formula):
    lhs, rhs = formula.split(' ~ ')
    if lhs != 'log(realSum)':
        raise ValueError(f'Unexpected response: {lhs}')
    expanded = []
    for term in rhs.split(' + '):
        if ' * ' in term:
            left, right = term.split(' * ')
            expanded.extend([left, right, f'{left}:{right}'])
        else:
            expanded.append(term)
    return list(dict.fromkeys(['(Intercept)', *expanded]))


def reference_and_catalog(offers, fit, path, review, published):
    checks = []

    def check(metric, expected, observed, tolerance=None):
        error = None if tolerance is None else abs(expected - observed)
        passed = expected == observed if tolerance is None else error <= tolerance
        checks.append(dict(metric=metric, expected=expected, observed=observed,
                           absolute_error=error, tolerance=tolerance, passed=bool(passed),
                           engine='Python / Step 7.2 QR'))
        if not passed:
            raise ValueError(f'{metric}: expected {expected}, observed {observed}')

    check('processed_csv_md5', 'f7d6b14e061b29e3f19a88412b20d4e5', md5(path.read_bytes()).hexdigest())
    keys = ['analysis_row','source_file','source_row_index']
    original = pd.read_csv(path, usecols=keys)
    check('source_keys_match_pinned_order', True, original[keys].equals(offers[keys]))
    check('source_file_and_row_unique', True, not offers.duplicated(keys[1:]).any())
    check('analysis_row_is_original_sequence', True,
          np.array_equal(offers.analysis_row, np.arange(1, len(offers) + 1)))
    check('source_file_matches_city_and_day', True, offers.source_file.eq(
          offers.city.astype(str) + '_' + offers.day_type.astype(str) + '.csv').all())
    check('fitted_rows_in_source_order', True, np.array_equal(fit['analysis_rows'], offers.analysis_row))
    check('fitted_log_response_in_source_order', True, np.array_equal(fit['y'], np.log(offers.realSum)))
    expected_bedrooms = np.array(['Studio','1','2','3+'])[np.minimum(offers.bedrooms, 3)]
    check('bedroom_group_matches_source', True, np.array_equal(offers.bedroom_group, expected_bedrooms))
    design = pd.DataFrame(fit['X'], columns=fit['names'], index=offers.index)
    for field, levels in FACTOR_LEVELS.items():
        check(field + '_levels', ' | '.join(levels), ' | '.join(offers[field].cat.categories))
        treatment = term_columns(field, offers)
        check(field + '_treatment_coding', True, all(np.array_equal(design[k], v) for k,v in treatment.items())
              and field + levels[0] not in design)
    for field in ['lng', 'lat']:
        centering = offers.groupby('city', observed=True)[field].transform('mean')
        actual = offers[field + '_c']
        check(field + '_within_city_centering_max_error', 0, max(abs(actual - (offers[field] - centering))), 1e-12)
        check(field + '_max_abs_centered_city_mean', 0, actual.groupby(offers.city, observed=True).mean().abs().max(), 1e-12)
    check('terms_match_step72_formula', True, set(terms_from_formula(fit['formula'])) == set(terms_from_formula(published.formula)))
    check('full_rank', True, len(fit['names']) == fit['rank'] and np.isfinite(fit['beta']).all())
    check('coefficient_count', int(published['rank']), len(fit['beta']), 0)
    check('residual_df', published.n - published['rank'], len(offers) - fit['rank'], 0)
    for metric, actual in _metrics(fit).items():
        tolerance = 1e-7 if metric in ('aic','bic','sse') else 1e-10
        check(metric, published[metric], actual, 0 if metric in ('n','rank') else tolerance)

    block_terms = review.terms.str.split(' | ', regex=False)
    all_terms = block_terms.explode()
    if all_terms.duplicated().any() or set(all_terms) != set(terms_from_formula(fit['formula'])):
        raise ValueError('Term review does not cover each formula term exactly once.')
    if list(review.loc[review.disposition == 'candidate', 'terms']) != ['metro_dist']:
        raise ValueError('Optional terms differ from the frozen review.')
    for terms, count in zip(block_terms, review.coefficient_count):
        if sum(len(term_columns(t, offers)) for t in terms) != count:
            raise ValueError(f'Incorrect coefficient count for {terms}')

    # Independently expand both candidate formulas on these rows. Do not fit C1.
    rhs_tokens = fit['formula'].split(' + ')
    if rhs_tokens.count('metro_dist') != 1:
        raise ValueError('Expected one raw metro column.')
    reduced = ' + '.join(t for t in rhs_tokens if t != 'metro_dist')
    catalog = []
    for candidate, formula in [('F', fit['formula']), ('C1', reduced)]:
        columns = {}
        for term in terms_from_formula(formula):
            columns.update(term_columns(term, offers))
        target = design.drop(columns=['metro_dist']) if candidate == 'C1' else design
        if set(columns) != set(target) or any(not np.array_equal(target[k], v) for k,v in columns.items()):
            raise ValueError(f'{candidate} formula produced unexpected design values or columns.')
        full = candidate == 'F'
        catalog.append(dict(candidate_id=candidate, role='Fixed R3-I reference' if full else 'Admitted reduction',
                            removed_term='' if full else 'metro_dist', removed_df=len(design.columns)-len(columns),
                            expected_coefficients=len(columns), n=len(offers), exact_formula=formula,
                            step9_comparison='Full raw-metro reference for C1' if full else
                            'Compare with F and with the matched R3-I-L log-metro sensitivity'))
    return pd.DataFrame(checks), pd.DataFrame(catalog)


def metro_review(offers, fit):
    labels = ['[0,0.10)', '[0.10,0.25)', '[0.25,0.50)', '[0.50,1)', '[1,2)', '[2,Inf)']
    d = offers.assign(band=pd.cut(offers.metro_dist, [0, .1, .25, .5, 1, 2, np.inf], right=False, labels=labels),
                      residual_log=fit['resid'], residual_std=fit['stdresid'],
                      attr_centered_squared=(offers.attr_index_norm-13)**2, log_rest_index_norm=np.log(offers.rest_index_norm))
    profiles, overlap = [], []
    for city, group in [('pooled', d), *d.groupby('city', observed=True)]:
        for band, b in group.groupby('band', observed=False):
            profiles.append(dict(city=city, metro_band_km=band, n=len(b), mean_metro_km=b.metro_dist.mean(),
                                 mean_residual_log=b.residual_log.mean(), sd_residual_log=b.residual_log.std(ddof=1),
                                 mean_standardized_residual=b.residual_std.mean()))
        for name in ['dist','attr_index_norm','attr_centered_squared','log_rest_index_norm','lng_c','lat_c']:
            overlap.append(dict(city=city, n=len(group), location_term=name,
                                pearson_r_with_metro_dist=group[name].corr(group.metro_dist)))
    return pd.DataFrame(profiles), pd.DataFrame(overlap)


def superhost_review(offers):
    d = offers.assign(is_superhost=offers.host_is_superhost.eq('Superhost'))
    fields = ['cleanliness_rating', 'guest_satisfaction_overall', 'host_portfolio']
    d['shared_profile'] = d.groupby(fields, observed=True).is_superhost.transform('nunique').eq(2)
    prevalence, overlap = [], []
    for city, group in [('All cities', d), *d.groupby('city', observed=True)]:
        for (day, room), cell in group.groupby(['day_type','room_type'], observed=True):
            prevalence.append(dict(city=city, day_type=day, room_type=room, offers=len(cell),
                                   superhost_offers=cell.is_superhost.sum(), superhost_pct=100*cell.is_superhost.mean()))
    for portfolio, group in [('All portfolios', d), *d.groupby('host_portfolio', observed=True)]:
        for status, cell in group.groupby('host_is_superhost', observed=True):
            overlap.append(dict(host_portfolio=portfolio, host_is_superhost=status, offers=len(cell),
                                mean_cleanliness=cell.cleanliness_rating.mean(), mean_satisfaction=cell.guest_satisfaction_overall.mean(),
                                shared_rating_portfolio_profile_pct=100*cell.shared_profile.mean(),
                                status_pct_within_portfolio=100*len(cell)/len(group)))
    return pd.DataFrame(prevalence), pd.DataFrame(overlap)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--processed', type=Path, default=Path('project_part1_final/data/processed/part1_offers.csv'))
    parser.add_argument('--raw-dir', type=Path, help='defaults to the raw folder alongside processed')
    parser.add_argument('--out', type=Path, default=STEP/'tables', help='output tables directory')
    args = parser.parse_args()
    offers = load_offers(args.processed, args.raw_dir or args.processed.parent.parent/'raw')
    fit = fit_candidate(offers, 'R3', room_slope=True)
    prior = pd.read_csv(STEP72/'tables/catalog_comparison.csv').set_index('model_id').loc['R3-I']
    review = pd.read_csv(STEP/'tables/term_review.csv')
    checks, catalog = reference_and_catalog(offers, fit, args.processed, review, prior)
    profiles, locations = metro_review(offers, fit)
    prevalence, hosts = superhost_review(offers)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, table in [('reference_check',checks), ('candidate_catalog',catalog),
                        ('metro_residual_profiles',profiles), ('metro_location_overlap',locations),
                        ('superhost_prevalence',prevalence), ('superhost_overlap',hosts)]:
        table.to_csv(args.out/f'{name}.csv', index=False)
    print(f'{len(checks)} Python reference checks passed. Frozen models: F and C1.')


if __name__ == '__main__':
    main()
