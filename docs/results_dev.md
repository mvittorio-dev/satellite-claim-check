# Development results

Two claim sets: the main set (Ukraine destroyed buildings, below) and the secondary set (Copernicus EMS fires and floods, after it).

# Main set: Ukraine destroyed buildings, development part (protocol v0.3, 10 December 2026)

68 buildings recorded as destroyed by UNOSAT in Kyiv west (Bucha, Irpin, Hostomel, Vorzel), Borodyanka and Chernihiv, spring 2022, and the same 68 places one year earlier (2021) as controls. Every number below is printed by `scripts/results_ukr_dev.py` from the stored evidence and `config/thresholds.toml`. The held-out part (Kharkiv, Mariupol) has not been scored.

## Summary

- **Primary outcome: 0 of 68 true claims contradicted** (95% interval 0% to 5%).
- **The 2021 controls were never contradicted either.** In these towns radar always showed some change, so the engine never reached "no visible change". It therefore cannot support a denial ("nothing was hit") at any of these places: the harmful error in both directions was absent.
- **Site-level support: 11 of 68 true claims (16%) vs 1 of 68 controls.** In most cases the destroyed building did not stand out from its surroundings, because the surroundings were damaged too: 53 of 68 true claims were "area changed, site not confirmed".
- **Radar is the only useful open source at this scale.** The raw radar change at the site separated war-time true claims from peacetime controls almost perfectly (AUC 0.997). Optical change (Sentinel-2) did not (AUC 0.57), and AlphaEarth's raw year-to-year distance ran the wrong way (AUC 0.07; see notes).
- After the thresholds change below, clear change at or around the site: 64 of 68 true claims (94%) vs 12 of 68 controls (18%). The control figure is in-sample (the ceilings were set on these controls), so the held-out set is the real test.

## Threshold change on these data (before the held-out set)

With the provisional ceilings, 67 of 68 peacetime controls were marked "area changed": radar |t| at a 100 m urban site never fell below 3.9 in spring-versus-previous-year comparisons (the 3.3 default comes from PWTT, which uses a different statistic), and the general optical change index exceeded 0.10 at most controls (seasonal change). Following the rule already used for the flood index, both ceilings for `destroyed` claims were set to the 90th percentile of the development controls: Sentinel-1 5.7, Sentinel-2 0.40. Floors (the "quiet" levels) were not changed.

### Verdicts by cluster

|                           |   supported |   area_changed |   contradicted |   cant_tell |
|:--------------------------|------------:|---------------:|---------------:|------------:|
| ('control', 'borodyanka') |           0 |              1 |              0 |           7 |
| ('control', 'chernihiv')  |           0 |              7 |              0 |          23 |
| ('control', 'kyiv-west')  |           1 |              3 |              0 |          26 |
| ('true', 'borodyanka')    |           1 |              7 |              0 |           0 |
| ('true', 'chernihiv')     |           5 |             23 |              0 |           2 |
| ('true', 'kyiv-west')     |           5 |             23 |              0 |           2 |

- true: supported 11/68 (16%; 95% CI 9% to 27%)
- true: area_changed 53/68 (78%; 95% CI 67% to 86%)
- true: contradicted 0/68 (0%; 95% CI 0% to 5%)
- true: cant_tell 4/68 (6%; 95% CI 2% to 14%)
- true: clear change at or around the site 64/68 (94%; 95% CI 86% to 98%)
- control: supported 1/68 (1%; 95% CI 0% to 8%)
- control: area_changed 11/68 (16%; 95% CI 9% to 27%)
- control: contradicted 0/68 (0%; 95% CI 0% to 5%)
- control: cant_tell 56/68 (82%; 95% CI 72% to 90%)
- control: clear change at or around the site 12/68 (18%; 95% CI 10% to 28%)

### Raw readings and separation (usable readings)

| source     |   n_true |   n_control |   raw_median_true |   raw_median_control |   raw_p90_control |   auc_raw |   z_gt3_true |   z_gt3_control |   auc_z |
|:-----------|---------:|------------:|------------------:|---------------------:|------------------:|----------:|-------------:|----------------:|--------:|
| sentinel1  |       64 |          65 |             9.958 |                5.153 |             5.698 |     0.997 |           11 |               1 |   0.705 |
| sentinel2  |       66 |          68 |             0.242 |                0.21  |             0.399 |     0.573 |            0 |               0 |   0.445 |
| alphaearth |       68 |          68 |             0.062 |                0.121 |             0.164 |     0.073 |            0 |               0 |   0.506 |

### Unusable readings

|                                                   |   0 |
|:--------------------------------------------------|----:|
| ('control', 'sentinel1', 'error:RasterioIOError') |   3 |
| ('true', 'sentinel1', 'error:APIError')           |   2 |
| ('true', 'sentinel1', 'error:RasterioIOError')    |   2 |
| ('true', 'sentinel2', 'error:APIError')           |   2 |

## Notes for interpretation

- **Sentinel-1 revisit.** Sentinel-1B failed in December 2021, so the 2022 after-windows had 2–3 radar passes per track, the 2021 controls mostly 4–6 (counted from the stored evidence). Fewer passes make the t-statistic smaller, so the radar difference between true claims and controls is, if anything, understated.
- **AlphaEarth.** At the same places, the distance between the 2020 and 2021 annual embeddings (controls, median 0.12) was larger than between 2021 and 2022 (destroyed buildings, median 0.06), and the site did not stand out from its comparison patches in either case. This looks like a year-to-year shift of the embeddings that is larger than the signal of a destroyed house at 10 m. It has not been checked against other places or years and is not yet explained; until it is, AlphaEarth raw distances are not comparable across year pairs.
- **Single buildings at 10 m.** Most destroyed structures here are houses smaller than one Sentinel-2 pixel block; the 100 m site holds many undamaged pixels. Site-level confirmation is rare for that reason, not because the destruction did not happen.
- **Dependence.** Buildings within one cluster share images and surroundings; the interval assumes independence and is too narrow to that extent.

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
