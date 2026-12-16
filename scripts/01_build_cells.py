"""ACS 1-year PUMS person files, 2006-2024 -> per-year cell sums.

Cell keys
  year, sex (1 m, 2 f), race6, nat, age (16-64), dur16, arrbin, enr, gq, alloc
    race6 : 1 NH white alone, 2 NH Asian alone, 3 Hispanic (any race),
            4 NH Black alone, 5 NH other (AIAN, NHPI, other, two+)
    nat   : 1 born in 50 states/DC (CIT=1), 2 born PR/territories (CIT=2),
            3 born abroad to US-citizen parent(s) (CIT=3), 4 naturalized (CIT=4),
            5 not a citizen (CIT=5)
    dur16 : years lived in the US since age 16 = age - max(16, age at arrival);
            US-born: age - 16.  Age at arrival = age - (survey year - YOEP), floored at 0.
    arrbin: 0 US-born; for nat 2-5: 1 arrived 0-5, 2 6-11, 3 12-15, 4 16+
    enr   : 1 enrolled in school/college in past 3 months (SCH 2,3), 0 not (SCH 1)
    gq    : 0 household, 1 institutional GQ, 2 non-institutional GQ
            (REL 13/14 in 2006-07, REL 16/17 in 2008-09, RELP 16/17 in 2010-18,
             RELSHIPP 37/38 2019+)
    alloc : bitmask of allocation flags. 1 = place of birth (FPOBP), 2 = citizenship (FCITP),
            4 = year of entry (FYOEP), 8 = race or Hispanic origin (FRACP|FHISP),
            16 = age or sex (FAGEP|FSEXP), 32 = school enrollment (FSCHP)
Values
  n (unweighted persons), w (PWGTP sum), r1..r80 (replicate-weight sums)
"""
import sys, zipfile, os
import numpy as np, pandas as pd
import pyarrow.csv as pacsv, pyarrow as pa
from concurrent.futures import ProcessPoolExecutor

DL = r'C:/Users/lyman/Downloads'
OUT = f'{DL}/immigrant_incarceration/data/cells'
def zpath(y):
    if y <= 2007: return f'{DL}/bedroom_elasticity/raw/pums/{y}/csv_pus.zip'
    if y <= 2014: return f'{DL}/acs_marital_asfr/raw/{y}/csv_pus.zip'
    return f'{DL}/remote_work_fertility/raw/pums/{y}/csv_pus.zip'

BASE = ['PWGTP', 'AGEP', 'SEX', 'RAC1P', 'HISP', 'CIT', 'YOEP', 'SCH',
        'FPOBP', 'FCITP', 'FYOEP', 'FHISP', 'FRACP', 'FAGEP', 'FSEXP', 'FSCHP']
KEYS = ['sex', 'race6', 'nat', 'age', 'dur16', 'arrbin', 'enr', 'gq', 'alloc']

def read_year(y):
    z = zipfile.ZipFile(zpath(y))
    parts = []
    for name in [n for n in z.namelist() if n.lower().endswith('.csv')]:
        with z.open(name) as f:
            hdr = f.readline().decode().strip().split(',')
        rel = 'REL' if 'REL' in hdr else ('RELP' if 'RELP' in hdr else 'RELSHIPP')
        reps = [c for c in hdr if c.lower().startswith('pwgtp') and c.upper() != 'PWGTP']
        assert len(reps) == 80, (y, len(reps))
        cols = BASE + [rel] + reps
        types = {c: pa.float64() for c in cols}
        with z.open(name) as f:
            t = pacsv.read_csv(f, convert_options=pacsv.ConvertOptions(include_columns=cols, column_types=types,
                                                                          null_values=["", " ", "NA", "b", "bb", "bbbb"],
                                                                          quoted_strings_can_be_null=True))
        d = t.to_pandas()
        d = d.rename(columns={rel: 'REL'})
        d = d.rename(columns={c: f'r{c.lower().replace("pwgtp", "")}' for c in reps})
        d['RELVAR'] = rel
        parts.append(d)
    return pd.concat(parts, ignore_index=True)

def build(y):
    d = read_year(y)
    ntot = len(d)
    d = d[(d.AGEP >= 16) & (d.AGEP <= 64)].copy()
    relvar = d.RELVAR.iloc[0]
    if relvar == 'REL' and y <= 2007:   # 2006-07: REL 0-14, 13 = inst GQ, 14 = noninst GQ
        gq = np.select([d.REL == 13, d.REL == 14], [1, 2], 0)
    elif relvar in ('REL', 'RELP'):     # 2008-09 REL, 2010-18 RELP: 16 inst, 17 noninst
        gq = np.select([d.REL == 16, d.REL == 17], [1, 2], 0)
    else:
        gq = np.select([d.REL == 37, d.REL == 38], [1, 2], 0)
    d['gq'] = gq
    d['sex'] = d.SEX.astype(int)
    nh = d.HISP == 1
    d['race6'] = np.select([nh & (d.RAC1P == 1), nh & (d.RAC1P == 6), ~nh, nh & (d.RAC1P == 2)], [1, 2, 3, 4], 5)
    d['nat'] = d.CIT.astype(int)
    d['age'] = d.AGEP.astype(int)
    fb = d.nat > 1
    yrs = (y - d.YOEP).where(fb)
    bad_yoep = int((fb & d.YOEP.isna()).sum())
    arr = (d.AGEP - yrs).clip(lower=0)
    dur = np.where(fb, d.AGEP - np.maximum(16, arr), d.AGEP - 16)
    d['dur16'] = np.clip(dur, 0, None).astype(int)
    d['arrbin'] = np.where(~fb, 0, np.select([arr <= 5, arr <= 11, arr <= 15], [1, 2, 3], 4)).astype(int)
    d['enr'] = d.SCH.isin([2, 3]).astype(int)
    f = lambda c: (d[c].fillna(0) > 0)
    d['alloc'] = (f('FPOBP') * 1 + f('FCITP') * 2 + f('FYOEP') * 4 + (f('FRACP') | f('FHISP')) * 8 +
                  (f('FAGEP') | f('FSEXP')) * 16 + f('FSCHP') * 32).astype(int)
    d['n'] = 1
    d['w'] = d.PWGTP
    rcols = [f'r{i}' for i in range(1, 81)]
    g = d.groupby(KEYS, as_index=False)[['n', 'w'] + rcols].sum()
    g.insert(0, 'year', y)
    for c in ['w'] + rcols:
        g[c] = g[c].astype('float32')
    g['n'] = g['n'].astype('int32')
    for c in KEYS:
        g[c] = g[c].astype('int16')
    os.makedirs(OUT, exist_ok=True)
    g.to_parquet(f'{OUT}/cells_{y}.parquet', index=False)
    inst = d.gq == 1
    return (y, relvar, ntot, len(d), len(g), bad_yoep, int(inst.sum()),
            round(d.loc[inst, 'w'].sum() / d.w.sum() * 100, 3), int(d.SCH.isna().sum()))

if __name__ == '__main__':
    years = [int(a) for a in sys.argv[1:]] or list(range(2006, 2025))
    with ProcessPoolExecutor(max_workers=6) as ex:
        for r in ex.map(build, years):
            print('year %d rel=%s persons=%d age16-64=%d cells=%d fb_missing_yoep=%d inst_n=%d inst_pct=%.3f sch_na=%d' % r, flush=True)
