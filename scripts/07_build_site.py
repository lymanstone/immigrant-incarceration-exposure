"""Build the standalone GitHub Pages site in site/ (repo root).

index.html is self-contained: d3, the page data (columnar) and web/app.js are inlined,
with a small shim standing in for the artifact runtime's `dash` API.
"""
import json, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB, DATA, SRC, OUT = ROOT / 'web', ROOT / 'data', ROOT / 'site_src', ROOT / 'site'

SETS = {  # id: (json file, key fields, columns kept)
    'sir': ('sir_by_exposure.json', ['sex', 'race', 'status', 'exposure'],
            ['sex', 'race', 'status', 'exposure', 'n_inst', 'rate_pct', 'sir_same_race', 'sir_same_race_lo', 'sir_same_race_hi',
             'sir_nh_white', 'sir_nh_white_lo', 'sir_nh_white_hi', 'sir_nation', 'sir_nation_lo', 'sir_nation_hi']),
    'robust': ('robustness.json', ['check', 'race', 'status', 'exposure'],
               ['check', 'race', 'status', 'exposure', 'n_inst', 'sir_same_race', 'se']),
    'grid_dur': ('grid_age_x_dur16.json', ['sex', 'race', 'status', 'age5', 'dur5'],
                 ['sex', 'race', 'status', 'age5', 'dur5', 'n', 'n_inst', 'pop_annual_avg', 'rate_pct', 'se_pct']),
    'grid_arr': ('grid_age_x_arrival.json', ['sex', 'race', 'status', 'age5', 'arrival'],
                 ['sex', 'race', 'status', 'age5', 'arrival', 'n', 'n_inst', 'pop_annual_avg', 'rate_pct', 'se_pct']),
    'diag': ('diagnostics.json', ['key'], ['key', 'value']),
}

raw = {}
for sid, (fn, kf, cols) in SETS.items():
    rows = json.loads((WEB / fn).read_text(encoding='utf-8'))['rows']
    for r in rows:
        assert r['key'] == '|'.join(str(r[f]) for f in kf), (sid, r['key'])
    raw[sid] = {'k': kf, 'c': cols, 'r': [[r.get(c) for c in cols] for r in rows]}

data_js = ('const RAW=' + json.dumps(raw, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/') + ';\n'
           'window.DATA={};for(const id in RAW){const {k,c,r}=RAW[id];'
           'window.DATA[id]=r.map(a=>{const o={};c.forEach((n,i)=>{o[n]=a[i];});o.key=k.map(f=>o[f]).join("|");return o;});}')

# robustness table body (72 drawn cells)
CHECKS = [('main', 'Main: 2006–24, ages 18–54, not enrolled'), ('incl_enrolled', 'Including school-enrolled'),
          ('ages_25_54', 'Ages 25–54'), ('ages_37_54', 'Ages 37–54'), ('p2006_2013', '2006–2013 only'),
          ('p2014_2019', '2014–2019 only'), ('p2021_2024', '2021–2024 only'),
          ('reported_yoe_only', 'Reported birthplace, citizenship &amp; entry year only (reweighted)')]
trs = []
for ck, lab in CHECKS:
    tds = ''.join(f"<td data-draw='num' data-source='robust' data-field='sir_same_race' data-where='key={ck}|{rc}|foreign_born|{ex}'></td>"
                  for rc in ['nh_white', 'nh_asian', 'other'] for ex in ['all', 'full_exposure', 'adult_dur_20plus'])
    trs.append(f"<tr><td class='l'>{lab}</td>{tds}</tr>")

page = (SRC / 'page.html').read_text(encoding='utf-8')
d3 = (WEB / 'd3.v7.min.js').read_text(encoding='utf-8')
app = (WEB / 'app.js').read_text(encoding='utf-8')
assert '</script' not in d3 and '</script' not in app
for ph, val in [('<!--ROBUST-->', '\n'.join(trs)), ('/*D3*/', d3), ('/*DATA*/', data_js), ('/*APP*/', app)]:
    assert page.count(ph) == 1, ph
    page = page.replace(ph, val)

OUT.mkdir(exist_ok=True)
(OUT / 'index.html').write_text(page, encoding='utf-8', newline='\n')

# data downloads
dd = OUT / 'data'; dd.mkdir(exist_ok=True)
for f in ['sir_by_exposure.csv', 'robustness.csv', 'grid_age_x_dur16.csv', 'grid_age_x_arrival.csv', 'single_age_x_dur16.csv']:
    shutil.copy2(WEB / f, dd / f)
for f in ['diagnostics.csv', 'summary_sir.csv', 'rates_age5_x_dur5.csv', 'rates_age5_x_arrival.csv']:
    shutil.copy2(DATA / f, dd / f)
with zipfile.ZipFile(dd / 'rates_single_age_x_dur16.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(DATA / 'rates_single_age_x_dur16.csv', 'rates_single_age_x_dur16.csv')

# scripts
sd = OUT / 'scripts'; sd.mkdir(exist_ok=True)
for p in sorted((ROOT / 'scripts').glob('*.py')):
    shutil.copy2(p, sd / p.name)

for p in sorted(OUT.rglob('*')):
    if p.is_file():
        print(f'{p.relative_to(OUT)!s:45} {p.stat().st_size/1024:9.0f} KB')
