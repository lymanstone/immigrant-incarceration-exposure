"""Age-standardised incarceration ratios (indirect: observed / expected at US-born single-age rates),
by exposure group, ages 18-54 (and 25-54), with replicate SEs.

exposure groups for foreign-born:
  all               every duration
  full_exposure     arrived at or before 16 -> years in US since 16 = age - 16 (same age AND same duration as US-born)
  arr_0_5, arr_6_11, arr_12_16   full-exposure split by arrival age
  adult_arrival     arrived after 16 (partial exposure), all durations
  adult_dur_0_1, adult_dur_2_4, adult_dur_5_9, adult_dur_10_14, adult_dur_15_19, adult_dur_20plus
  adult_dur_2plus   adult arrivals excluding first two years (border / ICE detention)
reference:
  ref = 'us_born_same_race'  US-born of the same race group (and sex, universe)
  ref = 'us_born_nh_white'   US-born NH white (same sex, universe)
  ref = 'us_born_all'        all US-born (same sex, universe)
  ref = 'nationwide'         everyone in the sample: all races, US-born and foreign-born (incl. PR/territory-born
                             and born abroad to US parents), same sex and universe
Output: data/summary_sir.csv
"""
import numpy as np, pandas as pd, itertools, warnings
warnings.filterwarnings('ignore')
import glob
R = [f'r{i}' for i in range(1, 81)]
KEYS = ['period', 'nat_alloc', 'sex', 'race6', 'nat', 'age', 'dur16', 'arrbin', 'enr', 'gq']
def period(y): return '2006-2013' if y <= 2013 else ('2014-2019' if y <= 2019 else '2021-2024')
parts = []
for f in sorted(glob.glob('data/cells/cells_*.parquet')):
    c = pd.read_parquet(f)
    y = int(c.year.iloc[0])
    if y == 2020: continue
    c['period'] = period(y)
    c['nat_alloc'] = ((c.alloc & 7) > 0).astype('int8')     # POB, citizenship or year of entry allocated
    parts.append(c.drop(columns=['year', 'alloc']).groupby(KEYS, as_index=False).sum())
B = pd.concat(parts)
for col in ['w'] + R: B[col] = B[col].astype('float64')
B['age5'] = (B.age // 5) * 5
# reported-only, reweighted: scale reported records up to all records within year-period x sex x race6 x nat x gq x age5
g = ['period', 'sex', 'race6', 'nat', 'gq', 'age5']
tot = B.groupby(g)[['w']].sum().rename(columns={'w': 'W'})
rep = B[B.nat_alloc == 0].groupby(g)[['w']].sum().rename(columns={'w': 'Wr'})
fac = (tot.W / rep.Wr).rename('fac').reset_index()
RW = B[B.nat_alloc == 0].merge(fac, on=g, how='left')
for col in ['w'] + R: RW[col] = RW[col] * RW.fac
NYP = {'2006-2013': 8, '2014-2019': 6, '2021-2024': 4}
VARIANTS = {'main': (B, None, 18), 'reported_only_reweighted': (RW, None, 18)}
for p_ in NYP: VARIANTS[f'period_{p_}'] = (B, p_, NYP[p_])
SEX = {'male': [1], 'female': [2], 'both': [1, 2]}
RACE = {'nh_white': [1], 'nh_asian': [2], 'other': [3, 4, 5], 'hispanic': [3], 'nh_black': [4], 'nh_other': [5],
        'all': [1, 2, 3, 4, 5]}
STATUS = {'naturalized': [4], 'noncitizen': [5], 'foreign_born': [4, 5], 'us_born': [1]}
UNIV = {'not_enrolled': [0], 'all': [0, 1]}
AGES = {'18-54': (18, 54), '25-54': (25, 54), '37-54': (37, 54)}

def exp_masks(d):
    fb = d.nat > 1
    adult = fb & ~d.full
    m = {'all': np.ones(len(d), bool)}
    if fb.any():
        m.update({
            'full_exposure': (fb & d.full).values,
            'arr_0_5': (fb & (d.arrbin == 1)).values,
            'arr_6_11': (fb & (d.arrbin == 2)).values,
            'arr_12_16': (fb & d.full & d.arrbin.isin([3, 4])).values,
            'adult_arrival': adult.values,
            'adult_dur_2plus': (adult & (d.dur16 >= 2)).values,
        })
        for lo, hi, nm in [(0, 1, '0_1'), (2, 4, '2_4'), (5, 9, '5_9'), (10, 14, '10_14'), (15, 19, '15_19'), (20, 99, '20plus')]:
            m[f'adult_dur_{nm}'] = (adult & d.dur16.between(lo, hi)).values
    return m

def by_age(d):
    """pop and inst sums by single age, full + replicate (arrays age x 81)."""
    cols = ['w'] + R
    pop = d.groupby('age')[cols].sum()
    inst = d[d.inst].groupby('age')[cols].sum().reindex(pop.index, fill_value=0)
    n = d.groupby('age').n.sum(); ni = d[d.inst].groupby('age').n.sum().reindex(pop.index, fill_value=0)
    return pop, inst, n, ni

rows = []
for (vname, (b0, per, NY)), (sx, sv), (un, uv), (ag, (a0, a1)) in itertools.product(VARIANTS.items(), SEX.items(), UNIV.items(), AGES.items()):
    if vname != 'main' and (ag != '18-54' or un != 'not_enrolled'): continue
    b = b0 if per is None else b0[b0.period == per]
    b = b.groupby(['sex', 'race6', 'nat', 'age', 'dur16', 'arrbin', 'enr', 'gq'], as_index=False)[['n', 'w'] + R].sum()
    b['inst'] = b.gq == 1
    b['full'] = b.dur16 == b.age - 16
    base = b[b.sex.isin(sv) & b.enr.isin(uv) & b.age.between(a0, a1)]
    # reference age-specific rates
    refs = {}
    for rname, rmask in [('us_born_nh_white', (base.nat == 1) & (base.race6 == 1)),
                         ('us_born_all', base.nat == 1),
                         ('nationwide', np.ones(len(base), bool))]:
        p, i, _, _ = by_age(base[rmask]); refs[rname] = i / p
    for (rc, rv), (st, stv) in itertools.product(RACE.items(), STATUS.items()):
        d = base[base.race6.isin(rv) & base.nat.isin(stv)]
        if d.empty: continue
        p_ref, i_ref, _, _ = by_age(base[base.race6.isin(rv) & (base.nat == 1)])
        refs['us_born_same_race'] = i_ref / p_ref
        for ex, m in exp_masks(d).items():
            dd = d[m]
            if dd.empty: continue
            pop, inst, n, ni = by_age(dd)
            O = inst.sum()                      # series over w + R
            P = pop.sum()
            out = dict(variant=vname, sex=sx, universe=un, ages=ag, race=rc, status=st, exposure=ex,
                       n=int(n.sum()), n_inst=int(ni.sum()), pop_annual_avg=P['w'] / NY,
                       rate_pct=100 * O['w'] / P['w'])
            rr = (O[R].values / P[R].values)
            out['rate_se_pct'] = 100 * np.sqrt(4 / 80 * np.sum((rr - O['w'] / P['w']) ** 2))
            for rname in ['us_born_same_race', 'us_born_nh_white', 'us_born_all', 'nationwide']:
                ref = refs[rname].reindex(pop.index)
                E = (pop * ref).sum()               # expected, full + replicates
                sir = O['w'] / E['w']
                sr = O[R].values / E[R].values
                out[f'sir_{rname}'] = sir
                out[f'sir_{rname}_se'] = np.sqrt(4 / 80 * np.sum((sr - sir) ** 2))
                out[f'exp_rate_pct_{rname}'] = 100 * E['w'] / P['w']
            rows.append(out)
s = pd.DataFrame(rows)
s.to_csv('data/summary_sir.csv', index=False, float_format='%.6g')
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
v = s[(s.sex == 'male') & (s.status == 'foreign_born') & s.race.isin(['nh_white', 'nh_asian', 'other', 'hispanic', 'all'])
      & s.exposure.isin(['all', 'full_exposure', 'adult_arrival', 'adult_dur_20plus'])]
v = v[(v.universe == 'not_enrolled') & (v.ages == '18-54') | (v.variant == 'main')]
print(v.pivot_table(index=['race', 'exposure'], columns=['variant', 'universe', 'ages'], values='sir_us_born_same_race').round(2).to_string())
