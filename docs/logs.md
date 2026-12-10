# Provenance, audit and deviations log

## Provenance (downloads)

| Date | File | Source | SHA-256 | Notes |
|---|---|---|---|---|
| 2026-12-06 | euvsdisinfo_base.csv | https://zenodo.org/records/10514307 (CC BY 4.0) | d80c30120cdf7e2f48b36d5bfadc97187d4c6aee8aa149dd446abacd9b56cab3 | 18,249 rows, 8,522 debunks; debunk dates up to 30 July 2023, so this pool feeds the development set only |

## Audit log

| Date | What | Result |
|---|---|---|
| 2026-12-06 | Unit tests (27), including: Welch t vs SciPy; same-size ring null unbiased on pure noise (mean z near 0, sd near 1 over 200 simulations); verdict rules; Wilson interval 3/60 = 1.7% to 13.7% | All pass |
| 2026-12-06 | Smoke test, AlphaEarth only: Mariupol Drama Theatre (destroyed 16 March 2022; coordinates 47.0959, 37.5491 to be checked against a mapped source before benchmark use) | 2022 vs 2021: z = 16.6. Shifted date (2021 vs 2020): z = -0.3. Shifted place (12 km away): z = -23.0. Development use only |
| 2026-12-06 | Design check: site percentile vs ring pixels would bias towards "change"; replaced by a same-size null before any benchmark data | Protocol updated |
| 2026-12-06 | Design check: city-wide damage could make a destroyed site look normal relative to its ring, causing false contradictions; contradiction now also needs a low absolute signal | Protocol updated |
| 2026-12-06 | Referee re-read of protocol v0.1 | Three fixes: label only the physical part of a claim; flag truth labels mapped from Sentinel imagery as circular and report apart; report every rate by pool |
| 2026-12-06 | First Actions runs (smoke and README example claims, development period) | Sentinel-1 works on Planetary Computer (3–4 orbits, about 30–53 pre and 2–3 post acquisitions). Sentinel-2: Earth Search had no post-window scenes for the theatre; fallback to Planetary Computer added |
| 2026-12-06 | Oleshky flood example gave z = 85 (radar) and -89 (optical): the scattered-pixel comparison has almost no spread for large sites | Replaced by same-shape comparison patches. Simulation with spatially smooth noise: spread of z was 6.5 (100 m site) and 16.0 (1.5 km site) with the old method, 1.15 and 1.22 with patches (expected 1). Protocol updated |
| 2026-12-06 | Same example: optical index rose at the town but more in the surrounding flood plain, and the rule read this as an opposite signal | "Opposite" now also needs a raw change in the opposite direction. Protocol updated |
| 2026-12-06 | Oleshky flood example: a 30-day after-window mixes the flood peak with draining | After-window for `flooded` shortened to claim window + 6 days (others stay at + 30). Protocol updated |
| 2026-12-06 | With the shorter flood window, no track had two after-passes (12-day repeat since Sentinel-1B failed) | Floods may use one after-pass, scored against the pixel's own history. Protocol updated |
| 2026-12-06 | Decided (Michele, 6 Dec 2026): region-wide change is reported as a separate verdict, "area changed, site not confirmed", never as support for the specific site | Verdict rules, scoring and protocol updated |
| 2026-12-06 | Oleshky flood example with the single-pass rule: radar quiet over the town (z = -0.9, raw 2.3), optical 41% cloud over site | Can't tell (only one quiet source). Likely cause: flooded built-up areas often brighten radar (double bounce), so a darkening-only test is blind in towns. Decided (Michele, 6 Dec 2026): flood claims count radar change in both directions |
| 2026-12-08 | Code review | Bugs fixed: (1) cache keyed only by claim id, so edited claims or method changes reused old evidence; now fingerprinted, stale entries unusable. (2) FIRMS used archive products only, so recent fires would read as zero (a quiet source that could help contradict a true claim), and an error message would also have read as zero fires; now archive or near-real-time per day, non-CSV answers raise. (3) A partial threshold table replaced all defaults; now merged, unknown keys rejected. (4) Sentinel-2 before/after could come from different catalogues; now always the same one. (5) AlphaEarth compared the event year even for events late in the year (mostly pre-event imagery); now the following year in that case. Learning guide exercise 3.2 updated for the area-level verdict. 39 tests |
| 2026-12-08 | Live run on the Evia smoke claim (5 km site) cancelled after 15 min while loading imagery: a 32 km window at 10 m is about 3,200 x 3,200 pixels per image | Adaptive grid (at most 1,000 pixels across: 10 m normally, 20 m for 1.5 km sites, 40 m for 5 km sites); per-source progress log. Protocol updated |
| 2026-12-08 | Triage report on the theatre example: the Sentinel-2 general change index reads quiet at the site (raw 0.045 < provisional floor 0.05, z 0.0), although the photos show the roof gone. A single building fills part of the 100 m site, and the index uses multi-month median composites | Known issue for threshold tuning on development data: a weak optical reading plus one more quiet source could contradict a true single-building claim. Candidates: lower `abs_lo` for Sentinel-2 on `destroyed`, use the clearest single dates instead of composites, or exclude Sentinel-2 from contradiction for sites under 1 ha |
| 2026-12-08 | Triage report, Evia picture: the "after" photo was from 3 August (the fire's first day) and the burn map lit up the sea | Bug: "after" started at the claim's first day, so images from during a multi-day event were averaged in. Now "after" starts on the last day of the window (floods keep the first day, to catch the peak), the same for all sources and pictures. Water masked in the burn map. Method version bumped |
| 2026-12-10 | First build of the EMS main set (500 m site, one random area per activation): 78 of 119 sampled areas could not hold a 500 m circle; only 41 claims (24 dev, 17 held-out), 5 floods. Sentinel-made maps: 159 of 428 excluded for independence | Design changed before any claim was scored: 250 m site, and areas within an activation tried in fixed random order until one fits. On the 119 downloaded areas, a 250 m site fitted 15 of 49 flood and 51 of 70 fire areas (500 m: 5 and 36). Polygon files no longer committed (manifest with URL, size and SHA-256) |
| 2026-12-10 | EMS main set built (rules in protocol 2.1, data cut-off 31 Oct 2026) | 268 independent areas, 128 activations, 83 with an area that fits. Development: 42 claims (15 flood, 27 fire), SHA-256 fc6fc8e9...5d003d44. Held-out: 41 claims (10 flood, 31 fire), SHA-256 8b27a57f...a393dc9e; not to be scored until the development write-up is audited. A December 2026 event was removed by adding the cut-off rule (its after-window had not closed) |
| 2026-12-10 | Negative control simplified to "same place, one year earlier" (moved-place control dropped: large fires and floods often cover the moved point) | Protocol updated; `satcheck controls --kind date` |
| 2026-12-10 | Development scoring, first pass (42 true claims, 42 one-year-earlier controls). True: 3 supported, 31 area changed, 0 contradicted, 8 can't tell. Controls: 2 supported, 7 area changed, 14 contradicted, 19 can't tell | Primary outcome 0/42 (95% CI 0 to 8%). Case review found FIRMS reading 0 at most fire sites (incl. Valparaiso, Feb 2024): detections are pixel centres (VIIRS 375 m, MODIS 1 km) and fall outside a 250 m site. Fix: count within site radius + pixel size; only FIRMS re-fetched (per-source method version) |
| 2026-12-10 | Raw readings, development: burn index true median 0.73 vs controls 0.05 (90th pct 0.19); NDWI change true median 0.57 vs controls 0.05 (90th pct 0.25); radar (floods) true median 3.35 vs controls 2.02 | Sentinel-2 thresholds now per claim type. Burn index from the published USGS scale (Key and Benson 2006, Table LA-2, verified): quiet < 0.10, clear >= 0.27. NDWI change clear >= 0.25 (90th percentile of development controls). Radar unchanged (3.3, PWTT) |

## To verify on the first Actions run

- ~~Planetary Computer `sentinel-1-rtc`~~ confirmed working (6 Dec 2026).
- Earth Search `sentinel-2-c1-l2a` reflectance scale and offset as loaded by odc-stac (the code guesses from value range).
- FIRMS area API: maximum day range per request (`MAX_DAYS`) and archive source names.

## Deviations from the protocol

None yet (protocol not frozen).
