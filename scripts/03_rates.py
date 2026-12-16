"""Pooled ACS 2006-2024 (excl. 2020) institutional-GQ rates by age x years-in-US-since-16.

Outputs (data/):
  base_pooled.parquet                 pooled cells (sum over years != 2020, over alloc), with replicate sums
  rates_single_age_x_dur16.csv        tidy long: sex x race x status x universe x age (16-64) x dur16
  rates_age5_x_dur5.csv               same, 5-year age x duration bands (natives sit on the diagonal)
  rates_age5_x_arrival.csv            age band x age-at-arrival band (MI-style parameterisation)
SEs: successive-difference replicate (80 ACS replicate weights), var = 4/80 * sum (R_r - R)^2.
"""
import glob, numpy as np, pandas as pd, itertools, warnings
warnings.filterwarnings('ignore')
D = 'data'
R = [f'r{i}' for i in range(1, 81)]
YEARS_EXCL = [2020]
NYEARS = len([y for y in range(2006, 2025) if y not in YEARS_EXCL])

def load_base():
    parts = []
    for f in sorted(glob.glob(f'{D}/cells/cells_*.parquet')):
        c = pd.read_parquet(f)
        if c.year.iloc[0] in YEARS_EXCL: continue
        parts.append(c.drop(columns=['year', 'alloc']).groupby(
            ['sex', 'race6', 'nat', 'age', 'dur16', 'arrbin', 'enr', 'gq'], as_index=False).sum())
    b = pd.concat(parts).groupby(['sex', 'race6', 'nat', 'age', 'dur16', 'arrbin', 'enr', 'gq'], as_index=False).sum()
    for col in ['w'] + R: b[col] = b[col].astype('float64')
    return b

SEX = {'male': [1], 'female': [2], 'both': [1, 2]}
RACE = {'nh_white': [1], 'nh_asian': [2], 'other': [3, 4, 5],
        'hispanic': [3], 'nh_black': [4], 'nh_other': [5], 'all': [1, 2, 3, 4, 5]}
STATUS = {'us_born': [1], 'naturalized': [4], 'noncitizen': [5], 'foreign_born': [4, 5],
          'pr_territory_born': [2], 'born_abroad_us_parent': [3], 'everyone': [1, 2, 3, 4, 5]}
UNIV = {'not_enrolled': [0], 'all': [0, 1]}

def rate_table(b, by):
    """b: filtered base. Returns by-keys with n, n_inst, pop_w, inst_w, rate, se and replicate rates."""
    g = b.groupby(by + ['gq'])[['n', 'w'] + R].sum()
    pop = g.groupby(level=by).sum()
    inst = g.xs(1, level='gq') if 1 in g.index.get_level_values('gq') else pop * 0
    inst = inst.reindex(pop.index, fill_value=0)
    out = pd.DataFrame(index=pop.index)
    out['n'] = pop.n.astype(int); out['n_inst'] = inst.n.astype(int)
    out['pop_w'] = pop.w; out['inst_w'] = inst.w
    out['rate'] = inst.w / pop.w
    rr = inst[R].values / np.where(pop[R].values > 0, pop[R].values, np.nan)
    out['se'] = np.sqrt(4 / 80 * np.nansum((rr - out.rate.values[:, None]) ** 2, axis=1))
    return out.reset_index(), pop, inst

def band_age(a):
    return np.select([a <= 17, a <= 19], ['16-17', '18-19'], (5 * (a // 5)).astype(str) + '-' + (5 * (a // 5) + 4).astype(str))

def band_dur(d):
    edges = [(0, 1), (2, 4), (5, 9), (10, 14), (15, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 48)]
    lab = np.full(len(d), '', dtype=object)
    for lo, hi in edges:
        lab[(d >= lo) & (d <= hi)] = f'{lo}-{hi}' if hi < 48 else f'{lo}+'
    return lab

def arrival_band(row_age, dur16, arrbin):
    arr = row_age - dur16  # exact for arrivals at 16+
    lab = np.select([arrbin == 0, arrbin == 1, arrbin == 2, arrbin == 3,
                     arr <= 19, arr <= 24, arr <= 29, arr <= 34, arr <= 44],
                    ['us_born', '0-5', '6-11', '12-15', '16-19', '20-24', '25-29', '30-34', '35-44'], '45+')
    return lab

def main():
    b = load_base()
    b.to_parquet(f'{D}/base_pooled.parquet', index=False)
    b['age5'] = band_age(b.age.values)
    b['dur5'] = band_dur(b.dur16.values)
    b['arrival'] = arrival_band(b.age.values, b.dur16.values, b.arrbin.values)
    single, banded, arr = [], [], []
    for (sx, sv), (rc, rv), (st, stv), (un, uv) in itertools.product(SEX.items(), RACE.items(), STATUS.items(), UNIV.items()):
        m = b.sex.isin(sv) & b.race6.isin(rv) & b.nat.isin(stv) & b.enr.isin(uv)
        bb = b[m]
        if bb.empty: continue
        lab = dict(sex=sx, race=rc, status=st, universe=un)
        t, _, _ = rate_table(bb, ['age', 'dur16'])
        single.append(t.assign(**lab))
        t, _, _ = rate_table(bb, ['age5', 'dur5'])
        banded.append(t.assign(**lab))
        t, _, _ = rate_table(bb, ['age5', 'arrival'])
        arr.append(t.assign(**lab))
        # age-band totals over all durations (dur5 = 'all')
        t, _, _ = rate_table(bb, ['age5'])
        banded.append(t.assign(dur5='all', **lab))
    cols0 = ['sex', 'race', 'status', 'universe']
    for name, parts, keys in [('rates_single_age_x_dur16', single, ['age', 'dur16']),
                              ('rates_age5_x_dur5', banded, ['age5', 'dur5']),
                              ('rates_age5_x_arrival', arr, ['age5', 'arrival'])]:
        t = pd.concat(parts)
        t['pop_annual_avg'] = t.pop_w / NYEARS
        t['inst_annual_avg'] = t.inst_w / NYEARS
        t['rate_pct'] = 100 * t.rate
        t['se_pct'] = 100 * t.se
        t = t[cols0 + keys + ['n', 'n_inst', 'pop_annual_avg', 'inst_annual_avg', 'rate_pct', 'se_pct']]
        t.to_csv(f'{D}/{name}.csv', index=False, float_format='%.6g')
        print(name, len(t))

if __name__ == '__main__':
    main()
