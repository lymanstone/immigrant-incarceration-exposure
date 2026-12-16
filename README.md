# Immigrant incarceration by age and years in the US since 16

**Interactive page:** https://lymanstone.github.io/immigrant-incarceration-exposure/

The Manhattan Institute argues that age-specific comparisons flatter immigrants, because many arrive after the peak crime ages and so are less exposed to the hazard. Cato argues that age-specific rates are the right test. This analysis conditions on both: age, and years lived in the US since age 16. It compares foreign-born and US-born men of the same race, and splits the foreign-born into naturalized citizens and non-citizens.

## Headline: men 18–54, age-standardized ratio to US-born men of the same race

| | All foreign-born | Arrived by 16 (same age and same duration as US-born) | Arrived after 16 | Arrived after 16, 20+ years in US |
|---|---|---|---|---|
| Non-Hispanic white | 0.35 | 0.66 | 0.23 | 0.31 |
| Non-Hispanic Asian | 0.45 | 0.97 | 0.25 | 0.38 |
| All other races | 0.26 | 0.34 | 0.22 | 0.21 |
| Hispanic | 0.46 | 0.57 | 0.41 | 0.37 |
| Non-Hispanic Black | 0.16 | 0.31 | 0.10 | 0.15 |
| All races | 0.42 | 0.58 | 0.34 | 0.38 |

1.00 means the same rate as US-born men of the same race at the same ages.

Against the **nationwide average** (everyone of the same sex and age: all races, US-born and foreign-born), foreign-born men who arrived by 16 are at 0.65: 0.41 for NH whites, 0.27 for NH Asians and 0.80 for other races. All foreign-born men are at 0.47, and US-born men at 1.12.

## Method

- **Data.** ACS 1-year PUMS person files for 2006–2024, pooled, from the Census Bureau (`csv_pus.zip`). 2020 is excluded because of its experimental weights and disrupted group-quarters collection.
- **"Incarcerated"** means living in institutional group quarters. The relationship variable gives GQ type: REL 13 in 2006–07, REL 16 in 2008–09, RELP 16 in 2010–18 and RELSHIPP 37 from 2019.
- **Universe.** People not enrolled in school (SCH = 1), in both numerator and denominator.
- **Race.** NH white alone; NH Asian alone; everyone else as "other", also split into Hispanic, NH Black and NH other.
- **Status.** US-born (CIT 1), naturalized (CIT 4) and not a citizen (CIT 5). People born in Puerto Rico or the territories, or abroad to US-citizen parents, are kept in the full files but left out of the comparisons.
- **Years in the US since 16** = age − max(16, age at arrival), with age at arrival = age − (survey year − year of entry). For the US-born it is age − 16, so "arrived by 16" is the group matched to the US-born on both age and duration.
- **Ratios** are indirect standardization: observed institutionalized ÷ expected at the benchmark's single-year-of-age rates for the same sex. There are three benchmarks:
  - US-born people of the same race (the default);
  - US-born NH whites;
  - the nationwide average, which is everyone in the sample: all races, and US-born, foreign-born, Puerto Rico/territory-born and born abroad to US-citizen parents. It therefore includes the immigrants being compared.
- **Standard errors** use successive-difference replication with the 80 replicate weights, summed across years.
- **Rates are prevalence (a stock), not admission hazards.**

## Files

- `index.html` is the interactive page. It is self-contained: d3 v7, the chart code and the data it draws are all inlined.
- `data/` holds tidy CSVs:
  - Page tables: `sir_by_exposure.csv`, `robustness.csv`, `grid_age_x_dur16.csv`, `grid_age_x_arrival.csv`, `single_age_x_dur16.csv` and `diagnostics.csv`.
  - Full outputs: `summary_sir.csv` (ratios against four benchmarks — same-race US-born, NH-white US-born, all US-born and the nationwide average — with period, age-range and imputation variants), `rates_age5_x_dur5.csv`, `rates_age5_x_arrival.csv` and `rates_single_age_x_dur16.zip`. These include the school-enrolled universe, all citizenship codes, and an `everyone` status that pools them.
- `scripts/` holds the pipeline:
  - `01_build_cells.py` turns the raw PUMS zips into weighted cells by year. It needs the zips on local disk; set `DL` and the paths in `zpath()`.
  - `03_rates.py` computes the rates.
  - `04_summary.py` computes the ratios and the robustness variants.
  - `05_web_data.py` and `06_diagnostics_json.py` produce the page tables.
  - `07_build_site.py` builds `index.html`.
  - `00`, `02` and `02b` are exploratory checks.

## Caveats

- **Imputation.** Year of entry is imputed for 30.7% of institutionalized naturalized men and 23.8% of institutionalized non-citizen men, against 15.2% of foreign-born men in households. The share rises to 51.7% in 2021–24. Imputed records have about the same arrived-by-16 share as reported ones (47% vs 44%), and dropping them with reweighting leaves the ratios unchanged.
- **Detention.** For adult arrivals, the first 0–1 years include immigration detention, which counts as institutional group quarters.
- **Deportation** after a sentence removes non-citizens from later counts.
- **Citizenship is endogenous.** A conviction bars naturalization, so the naturalized vs non-citizen split is partly reverse causation. The all-foreign-born comparison is the clean one.
- **Arrival age is not random.** Comparing child and adult arrivals mixes exposure with who migrates when.

## Sources

- Manhattan Institute, [A Better Way to Measure Immigrant Crime Rates](https://manhattan.institute/article/a-better-way-to-measure-immigrant-crime-rates)
- Cato Institute, [How the Manhattan Institute comparison of immigrant incarceration rates is rhetorically misleading](https://www.cato.org/blog/how-manhattan-institute-comparison-immigrant-incarceration-rates-rhetorically-misleading)
- U.S. Census Bureau, [ACS PUMS](https://www.census.gov/programs-surveys/acs/microdata.html)
