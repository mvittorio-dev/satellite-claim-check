# Development results

Two claim sets: the main set (Ukraine destroyed buildings, below) and the secondary set (Copernicus EMS fires and floods, after it).

# Main set: Ukraine destroyed buildings, development part (11 December 2026)

The radar method was corrected on 11 December (Sentinel-1A only; see below) and the `destroyed` ceilings were reset the same day (Sentinel-1 7.2, Sentinel-2 0.37; approved by Michele). The tables below use both. Every number is printed by `scripts/results_ukr_dev.py`. The held-out part (Kharkiv, Mariupol) has not been scored.

Three sets of 68: buildings UNOSAT recorded as destroyed in spring 2022 (Kyiv west, Borodyanka, Chernihiv); the same places one year earlier (2021); and the same dates at places within 1 km of town centres in Poland, Slovakia, Hungary and Romania (2022).

## What changed on 11 December

1. **Same-dates controls abroad** showed that the near-perfect radar separation reported on 10 December was mostly a 2022 effect: at peaceful places, spring 2022 read about 50% higher than spring 2021 or 2023.
2. **Cause:** "before" images from two satellites (Sentinel-1A and -1B) were compared with "after" images from Sentinel-1A only, because Sentinel-1B stopped in December 2021. The two instruments differ by about 0.3 dB, which a t-statistic over many images turns into "change". Comparing each satellite with itself removed the 2022 excess but made 2021 read high (twice as many comparisons, larger maximum by chance).
3. **Fix:** radar uses **Sentinel-1A only**, the satellite flying through the whole period, so every year has the same number and length of comparisons. Year diagnostic at 24 peaceful places (median radar change): 7.0 (2021), 6.2 (2022), 5.8 (2023). The remaining year-to-year variation is of the size expected from season and weather.
4. AlphaEarth is no longer used for `destroyed` claims (`docs/alphaearth_check.md`); its numbers below are for the record only.

## Summary (corrected radar, ceilings 7.2 / 0.37)

- **0 of 68 true claims contradicted** (95% interval 0% to 5%); no control was contradicted either.
- **Building-level support: 15 of 68 true claims (22%)** vs 2 of 68 one-year-earlier controls and 1 of 68 controls abroad.
- **Radar raw change separates true claims from both control sets** (AUC 0.95 against one year earlier, 0.89 against same dates abroad); the site-versus-surroundings score is weaker (0.69 and 0.76).
- **Clear change at or around the site: 57 of 68 true claims (84%)** vs 15 of 68 (22%) one year earlier and 13 of 68 (19%) abroad. The control rates are in-sample: the ceilings were set on these controls (about 10% per source by construction), so they are not estimates of the false area-change rate; the held-out controls are.

## Ceilings: options considered (decision 11 December: pooled 90th percentile)

Same rule as before (90th percentile of development controls), applied to **both control sets pooled** (136 places):

| Ceilings (Sentinel-1 / Sentinel-2) | True: supported / area / contradicted / can't tell | One year earlier | Same dates abroad |
|---|---|---|---|
| Current 5.7 / 0.40 | 15 / 53 / 0 / 0 | 2 / 48 / 0 / 18 | 1 / 56 / 0 / 11 |
| **Chosen: pooled 90th percentile 7.2 / 0.37** | 15 / 42 / 0 / 11 | 2 / 13 / 0 / 53 | 1 / 12 / 0 / 55 |
| Abroad only, 90th percentile 7.4 / 0.28 | 15 / 40 / 0 / 13 | 2 / 27 / 0 / 39 | 1 / 13 / 0 / 54 |

With the proposed ceilings, clear change at or around the site: 57 of 68 true claims (84%) vs 15 of 68 (22%) and 13 of 68 (19%) controls. These control rates are in-sample by construction; the held-out set is the test.

### Verdicts by cluster

|                           |   supported |   area_changed |   contradicted |   cant_tell |
|:--------------------------|------------:|---------------:|---------------:|------------:|
| ('abroad', 'borodyanka')  |           0 |              1 |              0 |           7 |
| ('abroad', 'chernihiv')   |           1 |              7 |              0 |          22 |
| ('abroad', 'kyiv-west')   |           0 |              4 |              0 |          26 |
| ('control', 'borodyanka') |           0 |              1 |              0 |           7 |
| ('control', 'chernihiv')  |           1 |             11 |              0 |          18 |
| ('control', 'kyiv-west')  |           1 |              1 |              0 |          28 |
| ('true', 'borodyanka')    |           2 |              5 |              0 |           1 |
| ('true', 'chernihiv')     |           7 |             16 |              0 |           7 |
| ('true', 'kyiv-west')     |           6 |             21 |              0 |           3 |

- true: supported 15/68 (22%; 95% CI 14% to 33%)
- true: area_changed 42/68 (62%; 95% CI 50% to 72%)
- true: contradicted 0/68 (0%; 95% CI 0% to 5%)
- true: cant_tell 11/68 (16%; 95% CI 9% to 27%)
- true: clear change at or around the site 57/68 (84%; 95% CI 73% to 91%)
- control: supported 2/68 (3%; 95% CI 1% to 10%)
- control: area_changed 13/68 (19%; 95% CI 12% to 30%)
- control: contradicted 0/68 (0%; 95% CI 0% to 5%)
- control: cant_tell 53/68 (78%; 95% CI 67% to 86%)
- control: clear change at or around the site 15/68 (22%; 95% CI 14% to 33%)
- abroad: supported 1/68 (1%; 95% CI 0% to 8%)
- abroad: area_changed 12/68 (18%; 95% CI 10% to 28%)
- abroad: contradicted 0/68 (0%; 95% CI 0% to 5%)
- abroad: cant_tell 55/68 (81%; 95% CI 70% to 88%)
- abroad: clear change at or around the site 13/68 (19%; 95% CI 12% to 30%)

### Raw readings and separation (usable readings)

| source     | controls   |   n_true |   n_control |   raw_median_true |   raw_median_control |   raw_p90_control |   auc_raw |   z_gt3_true |   z_gt3_control |   auc_z |
|:-----------|:-----------|---------:|------------:|------------------:|---------------------:|------------------:|----------:|-------------:|----------------:|--------:|
| sentinel1  | control    |       68 |          68 |             8.239 |                6.03  |             6.96  |     0.95  |           15 |               2 |   0.686 |
| sentinel1  | abroad     |       68 |          68 |             8.239 |                6.648 |             7.425 |     0.892 |           15 |               1 |   0.759 |
| sentinel2  | control    |       66 |          68 |             0.242 |                0.21  |             0.399 |     0.573 |            0 |               0 |   0.445 |
| sentinel2  | abroad     |       66 |          65 |             0.242 |                0.098 |             0.282 |     0.857 |            0 |               0 |   0.469 |
| alphaearth | control    |       68 |          68 |             0.062 |                0.121 |             0.164 |     0.073 |            0 |               0 |   0.506 |
| alphaearth | abroad     |       68 |          68 |             0.062 |                0.031 |             0.063 |     0.822 |            0 |               0 |   0.535 |

### Unusable readings

|                                            |   0 |
|:-------------------------------------------|----:|
| ('abroad', 'sentinel2', 'cloud_over_site') |   3 |
| ('true', 'sentinel2', 'error:APIError')    |   2 |

## Notes for interpretation

- **Single buildings at 10 m.** Most destroyed structures are houses smaller than a 100 m site; site-level confirmation is rare for that reason, not because the destruction did not happen.
- **Controls abroad differ in landscape** (Polish, Slovak, Hungarian and Romanian towns): optical change in particular is lower there (median 0.10 vs 0.21 in the same Ukrainian places a year earlier), which is why the two control sets are pooled.
- **Dependence.** Buildings within one cluster share images and surroundings; intervals assume independence and are too narrow to that extent.

# Secondary set: fires and floods (protocol v0.2, 10 December 2026)

Scored on the development set only: 42 true claims from Copernicus EMS maps (events 1 March 2023 to 31 December 2024; 27 wildfires, 15 floods) and 42 negative controls (the same places, one year earlier). Thresholds as in `config/thresholds.toml` at commit of this file. The held-out set has not been scored.

## Primary outcome

- True claims marked *contradicted*: 0 of 42 (0%; 95% CI 0% to 8%).

## Secondary outcomes

- Decided at site level (*supported*): 19 of 42 (45%; 95% CI 31% to 60%).
- *Area changed, site not confirmed*: 16 of 42 (38%; 95% CI 25% to 53%).
- *Can't tell*: 7 of 42 (17%; 95% CI 8% to 31%).
- Clear change at or around the site (*supported* or *area changed*): true claims 35 of 42 (83%; 95% CI 69% to 92%); controls 4 of 42 (10%; 95% CI 4% to 22%).
- Controls marked *supported* (estimate of false support): 2 of 42 (5%; 95% CI 1% to 16%).

## By hazard

| Hazard | Group | Supported | Area changed | Contradicted | Can't tell | n |
|---|---|---|---|---|---|---|
| Wildfire | true claims | 17 | 8 | 0 | 2 | 27 |
| Wildfire | controls | 1 | 1 | 19 | 6 | 27 |
| Flood | true claims | 2 | 8 | 0 | 5 | 15 |
| Flood | controls | 1 | 1 | 1 | 12 | 15 |

## Can't tell, by reason (true claims)

| Hazard | Reason | Claims |
|---|---|---|
| burned | between thresholds | 1 |
| burned | only one quiet source | 1 |
| flooded | between thresholds | 3 |
| flooded | no usable source | 1 |
| flooded | only one quiet source | 1 |

## Changes made on development data (all before the held-out set was scored)

1. NASA FIRMS detections are counted within the site radius plus the sensor's pixel size (VIIRS 375 m, MODIS 1 km). Before this, detections, which mark pixel centres, mostly fell outside the 250 m sites: 12 of 27 true fire sites read zero (including the February 2024 Valparaíso fire) and none read more than 3, so the fire source could rarely support a claim. After it: 3 of 27 read zero (median 9 detections); all 27 controls read zero.
2. Sentinel-2 thresholds were set per claim type, because each type uses a different index. Burn index (dNBR): quiet below 0.10, clear change from 0.27, from the published USGS severity scale (Key and Benson 2006, Table LA-2). Water-index change (floods): clear change from 0.25, the 90th percentile of development controls.

## Notes for interpretation

- Large fires and floods usually cover the comparison patches too, so the site often does not stand out from them: the result is then *area changed*, not *supported*. For fires, FIRMS compares the site with earlier years instead, which is why most fire claims are *supported*.
- One control marked *supported* (San Pedro Columbia, Belize, May 2023) shows a strong burn signal in Sentinel-2 (dNBR 0.55) with no FIRMS detections; May is a burning season in the region, so it may be a real, smaller burn rather than an error. It is counted as false support all the same.
- With 42 claims, intervals are wide (see each rate).
