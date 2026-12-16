"""Allocation / enrollment diagnostics for the dashboard notes (men 18-54, 2006-2024 excl. 2020)."""
import pandas as pd, numpy as np, glob, json
c = pd.concat([pd.read_parquet(f, columns=['year', 'sex', 'race6', 'nat', 'age', 'dur16', 'enr', 'gq', 'alloc', 'n', 'w'])
               for f in sorted(glob.glob('data/cells/cells_*.parquet'))])
c = c[c.age.between(18, 54) & (c.year != 2020) & (c.sex == 1)]
c['yoe'] = (c.alloc & 4) > 0; c['pob'] = (c.alloc & 1) > 0; c['cit'] = (c.alloc & 2) > 0
wm = lambda d, v: float((d.w * d[v]).sum() / d.w.sum() * 100)
inst, hh = c[c.gq == 1], c[c.gq == 0]
fb = lambda d: d[d.nat.isin([4, 5])]
rows = [
    ('yoe_alloc_inst_naturalized', 'Year of entry imputed: institutionalized naturalized men (%)', wm(inst[inst.nat == 4], 'yoe')),
    ('yoe_alloc_inst_noncitizen', 'Year of entry imputed: institutionalized non-citizen men (%)', wm(inst[inst.nat == 5], 'yoe')),
    ('yoe_alloc_hh_foreign_born', 'Year of entry imputed: foreign-born men in households (%)', wm(fb(hh), 'yoe')),
    ('yoe_alloc_inst_fb_2021_2024', 'Year of entry imputed: institutionalized foreign-born men, 2021-24 (%)', wm(fb(inst[inst.year >= 2021]), 'yoe')),
    ('pob_alloc_inst_us_born', 'Place of birth imputed: institutionalized US-born men (%)', wm(inst[inst.nat == 1], 'pob')),
    ('pob_alloc_hh_us_born', 'Place of birth imputed: US-born men in households (%)', wm(hh[hh.nat == 1], 'pob')),
    ('cit_alloc_inst_naturalized', 'Citizenship imputed: institutionalized naturalized men (%)', wm(inst[inst.nat == 4], 'cit')),
    ('inst_enrolled_pct', 'Institutionalized men reporting school enrollment (%)', wm(inst, 'enr')),
]
f = fb(inst).copy(); f['full'] = f.dur16 == f.age - 16
rows += [('full_share_inst_fb_reported', 'Arrived by 16, among institutionalized foreign-born men with reported year of entry (%)',
          float((f.w * f.full)[~f.yoe].sum() / f.w[~f.yoe].sum() * 100)),
         ('full_share_inst_fb_imputed', 'Arrived by 16, among institutionalized foreign-born men with imputed year of entry (%)',
          float((f.w * f.full)[f.yoe].sum() / f.w[f.yoe].sum() * 100))]
out = [{'key': k, 'label': l, 'value': round(v, 1)} for k, l, v in rows]
code = lambda s: {'label': s, 'value': open(f'scripts/{s}', encoding='utf-8').read(), 'type': 'code', 'lang': 'python'}
json.dump({'rows': out, 'meta': [code('01_build_cells.py'), code('06_diagnostics_json.py'),
           {'label': 'Input', 'value': 'ACS 1-year PUMS person files 2006-2024 (2020 excluded)'}]},
          open('web/diagnostics.json', 'w'), separators=(',', ':'))
pd.DataFrame(out).to_csv('data/diagnostics.csv', index=False)
print(pd.DataFrame(out).to_string())
