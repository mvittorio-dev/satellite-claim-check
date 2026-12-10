# Development results (protocol v0.2, 10 December 2026)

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
