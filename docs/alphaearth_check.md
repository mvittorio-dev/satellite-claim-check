# Why AlphaEarth "ran the wrong way" at destroyed buildings (check of 10–11 December 2026)

**Question.** In the Ukraine development set, the AlphaEarth distance between annual embeddings was *smaller* at destroyed buildings (2021→2022, median 0.062) than at the same places one year earlier (2020→2021, median 0.121). Is this a bug in our reader, a property of the dataset, or a real finding?

**Method.** `scripts/check_alphaearth_years.py` reads a window of about 300 × 300 m for every annual layer (2017–2025) and takes the median per-pixel cosine distance between consecutive years, at three kinds of place:

- 24 of the 68 development sites (buildings destroyed in spring 2022), drawn in seeded random order;
- 10 reference places away from the fighting (city centres and countryside in western Ukraine, Poland, Austria, Italy and Connecticut);
- 1 positive check with a documented large change: the Tesla factory near Berlin, where forest was cleared from February 2020 and construction was under way by May 2020 (Wikipedia, "Gigafactory Berlin-Brandenburg", consulted 11 December 2026).

Output: `data/screening/alphaearth_year_pairs.csv`.

**Results (median distance between consecutive years).**

| Years | Positive check | Reference places | Destroyed sites (Ukraine) |
|---|---|---|---|
| 2017–2018 | 0.024 | 0.019 | 0.048 |
| 2018–2019 | 0.012 | 0.017 | 0.070 |
| 2019–2020 | **0.618** | 0.017 | 0.082 |
| 2020–2021 | **0.439** | 0.018 | 0.100 |
| 2021–2022 | 0.032 | 0.023 | 0.045 |
| 2022–2023 | 0.026 | 0.018 | 0.037 |
| 2023–2024 | 0.014 | 0.014 | 0.025 |
| 2024–2025 | 0.009 | 0.016 | 0.042 |

**Reading.**

1. **Not a reader bug.** At the positive check the jump falls exactly on the documented years (forest cleared in 2020, factory built 2020–21) and is an order of magnitude above the background. Years are read in the right order and the dequantisation is right.
2. **Not a dataset-wide jump.** Reference city centres show no jump in any year.
3. **The destroyed sites look like vegetated places.** Their distances are high in every year, before the war as well (0.05–0.10), like the vegetated reference places in the same region (Lviv countryside 0.10–0.11 and Polish farmland 0.07–0.08 in 2019–2021), and unlike city centres (about 0.01–0.02). Most of these sites are houses with gardens; a 100 m circle is mostly vegetation.
4. **The war year does not stand out.** At 0 of 24 destroyed sites was the 2021→2022 distance larger than the 2020→2021 distance, or larger than the median of the pre-war years. The one-year-earlier controls happened to use a pair of years (2020→2021) with unusually large change in vegetated land in this region; the cause of that (weather, image availability) was not established.

**Implications.**

- AlphaEarth annual embeddings detect large land-cover change (0.4–0.6 here), but a destroyed house in a garden suburb (about 0.05) is within normal year-to-year variation of vegetated land. At this scale the source carries no information about destruction (separation AUC of the site-versus-surroundings score 0.51).
- Raw distances are not comparable across different pairs of years. Any control that uses a different year pair from the claim (as the one-year-earlier control does) is confounded for AlphaEarth, and for radar too, since Sentinel-1B stopped in December 2021. This is why a second control was added: same dates, places outside the war zone (`data/claims/ukr_dev_abroad.jsonl`).
- Because its raw distance is usually below the "quiet" floor (0.10) at real destroyed buildings, AlphaEarth counts as a quiet source there, which pushes towards a false contradiction whenever radar is missing. **Proposal (for Michele's decision): do not use AlphaEarth for `destroyed` claims**; keep it for `built` claims, where the change is large. This makes the method simpler, not more complex.
- For the paper: a short, concrete negative result about foundation-model embeddings for damage checking, of interest because such embeddings are often promoted for change detection.
