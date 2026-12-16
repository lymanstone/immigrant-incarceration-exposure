"""Compact CSVs for the dashboard (web/)."""
import pandas as pd, numpy as np
RACES = ['nh_white', 'nh_asian', 'other', 'hispanic', 'nh_black', 'all']
STAT = ['us_born', 'naturalized', 'noncitizen', 'foreign_born']
AGE5 = ['18-19', '20-24', '25-29', '30-34', '35-39', '40-44', '45-49', '50-54']
s = pd.read_csv('data/summary_sir.csv')
m = s[(s.variant == 'main') & (s.universe == 'not_enrolled') & (s.ages == '18-54') & s.race.isin(RACES) & s.status.isin(STAT)].copy()
m = m[(m.status != 'us_born') | (m.exposure == 'all')]
out = pd.DataFrame({
    'key': m.sex + '|' + m.race + '|' + m.status + '|' + m.exposure,
    'sex': m.sex, 'race': m.race, 'status': m.status, 'exposure': m.exposure,
    'n_inst': m.n_inst, 'rate_pct': m.rate_pct.round(4),
    'sir_same_race': m.sir_us_born_same_race.round(4),
    'sir_same_race_lo': (m.sir_us_born_same_race - 1.96 * m.sir_us_born_same_race_se).clip(lower=0).round(4),
    'sir_same_race_hi': (m.sir_us_born_same_race + 1.96 * m.sir_us_born_same_race_se).round(4),
    'sir_nh_white': m.sir_us_born_nh_white.round(4),
    'sir_nh_white_lo': (m.sir_us_born_nh_white - 1.96 * m.sir_us_born_nh_white_se).clip(lower=0).round(4),
    'sir_nh_white_hi': (m.sir_us_born_nh_white + 1.96 * m.sir_us_born_nh_white_se).round(4),
    'sir_nation': m.sir_nationwide.round(4),
    'sir_nation_lo': (m.sir_nationwide - 1.96 * m.sir_nationwide_se).clip(lower=0).round(4),
    'sir_nation_hi': (m.sir_nationwide + 1.96 * m.sir_nationwide_se).round(4),
    'usborn_same_race_rate_pct_at_this_age_mix': m.exp_rate_pct_us_born_same_race.round(4),
    'nationwide_rate_pct_at_this_age_mix': m.exp_rate_pct_nationwide.round(4),
})
out.to_csv('web/sir_by_exposure.csv', index=False)
# robustness: men, foreign-born and by status, key exposures
r = s[(s.sex == 'male') & s.race.isin(RACES) & s.status.isin(['naturalized', 'noncitizen', 'foreign_born'])
      & s.exposure.isin(['all', 'full_exposure', 'adult_arrival', 'adult_dur_20plus'])].copy()
r['check'] = np.select([(r.variant == 'main') & (r.universe == 'not_enrolled') & (r.ages == '18-54'),
                        (r.variant == 'main') & (r.universe == 'all') & (r.ages == '18-54'),
                        (r.variant == 'main') & (r.universe == 'not_enrolled') & (r.ages == '25-54'),
                        (r.variant == 'main') & (r.universe == 'not_enrolled') & (r.ages == '37-54'),
                        r.variant == 'period_2006-2013', r.variant == 'period_2014-2019', r.variant == 'period_2021-2024',
                        r.variant == 'reported_only_reweighted'],
                       ['main', 'incl_enrolled', 'ages_25_54', 'ages_37_54', 'p2006_2013', 'p2014_2019', 'p2021_2024', 'reported_yoe_only'], '')
r = r[r.check != '']
r = r[['check', 'race', 'status', 'exposure', 'n_inst', 'sir_us_born_same_race', 'sir_us_born_same_race_se']].rename(
    columns={'sir_us_born_same_race': 'sir_same_race', 'sir_us_born_same_race_se': 'se'})
r['key'] = r.check + '|' + r.race + '|' + r.status + '|' + r.exposure
r[['key', 'check', 'race', 'status', 'exposure', 'n_inst', 'sir_same_race', 'se']].round(4).to_csv('web/robustness.csv', index=False)
# grids
for name, col in [('rates_age5_x_dur5', 'dur5'), ('rates_age5_x_arrival', 'arrival')]:
    g = pd.read_csv(f'data/{name}.csv')
    g = g[(g.universe == 'not_enrolled') & g.race.isin(RACES) & g.age5.isin(AGE5)
          & (g.status.isin(STAT) | ((g.status == 'everyone') & (g.race == 'all')))]
    g = g[['sex', 'race', 'status', 'age5', col, 'n', 'n_inst', 'pop_annual_avg', 'rate_pct', 'se_pct']].copy()
    g['pop_annual_avg'] = g.pop_annual_avg.round(0).astype(int)
    g['rate_pct'] = g.rate_pct.round(4); g['se_pct'] = g.se_pct.round(4)
    g.insert(0, 'key', g.sex + '|' + g.race + '|' + g.status + '|' + g.age5 + '|' + g[col].astype(str))
    g.to_csv(f'web/{"grid_age_x_dur16" if col == "dur5" else "grid_age_x_arrival"}.csv', index=False)
# single-year download table (not enrolled, 3 race groups asked for + hispanic/black, 3 statuses + foreign_born)
t = pd.read_csv('data/rates_single_age_x_dur16.csv')
t = t[(t.universe == 'not_enrolled') & t.race.isin(RACES) & (t.status.isin(STAT) | ((t.status == 'everyone') & (t.race == 'all')))]
t = t[['sex', 'race', 'status', 'age', 'dur16', 'n', 'n_inst', 'pop_annual_avg', 'rate_pct', 'se_pct']]
t['pop_annual_avg'] = t.pop_annual_avg.round(0).astype(int)
t['rate_pct'] = t.rate_pct.round(4); t['se_pct'] = t.se_pct.round(4)
t.to_csv('web/single_age_x_dur16.csv', index=False)

# JSON versions with the code that made them (dashboard datasets)
import json
code = lambda f: {'label': f, 'value': open(f'scripts/{f}', encoding='utf-8').read(), 'type': 'code', 'lang': 'python'}
inp = {'label': 'Input', 'value': 'ACS 1-year PUMS person files (csv_pus.zip), 2006-2024, 2020 excluded: '
       'https://www2.census.gov/programs-surveys/acs/data/pums/'}
for f, scripts in [('sir_by_exposure', ['01_build_cells.py', '04_summary.py', '05_web_data.py']),
                   ('robustness', ['01_build_cells.py', '04_summary.py', '05_web_data.py']),
                   ('grid_age_x_dur16', ['01_build_cells.py', '03_rates.py', '05_web_data.py']),
                   ('grid_age_x_arrival', ['01_build_cells.py', '03_rates.py', '05_web_data.py'])]:
    d = pd.read_csv(f'web/{f}.csv', dtype={'dur5': str, 'arrival': str, 'age5': str})
    rows = json.loads(d.to_json(orient='records'))
    json.dump({'rows': rows, 'meta': [code(s_) for s_ in scripts] + [inp]}, open(f'web/{f}.json', 'w'), separators=(',', ':'))
