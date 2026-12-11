# Benchmark protocol (draft v0.5, 11 December 2026)

This protocol is written so that it could serve as a pre-registration if the work becomes a paper. It is frozen by a tagged commit (`protocol-v1`) before any claim in the held-out set is scored. Changes after that date go in the deviations table at the end.

## 1. Questions

The design is kept linear: one engine with fixed rules, one main claim set built by fixed rules, one primary outcome.

The setting is checking physical claims in war reporting. A common line in state propaganda about the war in Ukraine is denial: a strike "did not happen", a building "is intact", the pictures "are staged". A tool that checks such claims against open satellite data does most harm if it tells a reader that destruction which really happened cannot be seen, because that output would echo the denial. The primary outcome measures exactly that error.

- **Primary (harm).** Among true claims that a building was destroyed, how often does the engine return *contradicted*? (False-contradiction rate.)
- **Secondary (coverage).** Among true claims, what share does open satellite data decide at site level (*supported* or *contradicted*), and why are the others *can't tell* or *area changed*?
- **Secondary (other hazards).** The same outcomes for mapped fires and floods (section 2.2), to show whether the results carry over to other kinds of change.
- **Descriptive.** On a small set of physical claims from published pro-Kremlin disinformation about the war in Ukraine, what does the engine return, set beside the independent damage records? Reported case by case, not as rates.

The study is descriptive. It tests no causal hypothesis. Comparing sources (for example Sentinel-2 alone against all sources) is exploratory and labelled as such.

## 2. Claims

The unit is one **claim**: a statement that a physical change happened at a place in a time window. Claim types: `destroyed`, `burned`, `flooded`, `built`, `untouched`.

### 2.1 Main set: destroyed buildings in Ukraine, 2022 (true claims)

Built automatically, with no hand choices, from the structure-level damage assessments of the United Nations Satellite Centre (UNOSAT) for Ukraine (activation CE20220223UKR) published on the Humanitarian Data Exchange (HDX). Each record is one structure with a damage class per imaging round (1 destroyed, 2 severely damaged, 3 moderately damaged, 4 possibly damaged), the satellite used and a confidence code. Raw files are downloaded by script; a per-structure table and its checksum are kept (`data/screening/unosat_ukraine_structures.csv`, `data/claims/ukr_flow.json`). Rules, in order:

1. Structures classed as destroyed (class 1) in some imaging round.
2. Confidence of that round "very high" or "medium"; "uncertain" is dropped.
3. Independent of this tool's evidence: the image is not from Sentinel-1, -2 or -3. (All structures retained were assessed on WorldView-2/3, Pléiades or Kompsat-2 imagery.)
4. Window: from 24 February 2022, or the day after the previous UNOSAT image of that structure if there was one, to the image on which it was first seen destroyed; at most 92 days.
5. Places are grouped into five clusters that share imagery and surroundings: Kyiv west (Bucha, Irpin, Hostomel, Vorzel), Borodyanka, Chernihiv, Kharkiv and Mariupol (including the Azovstal works). Within each cluster, structures are drawn in a fixed random order (seed 20261210) and kept only if at least 500 m from every structure already kept, up to 30 per cluster.

The site is a 100 m circle centred on the structure. Truth: true. Structures assessed on one date in one place share images and are spatially clustered, so claims are not independent; results are reported by cluster as well as pooled.

Kremenchuk (one destroyed structure, image 29 June 2022) fails rule 4. UNOSAT's later Ukraine assessments (Kherson, Kakhovka dam area, Oleshky) are not in the main set: they record mostly flooding or use Sentinel imagery (Oleshky) and are kept for the case series where relevant.

### 2.2 Secondary set: mapped fires and floods (true claims)

Built automatically, with no hand choices, from the Copernicus Emergency Management Service (EMS) Rapid Mapping records (public API; raw answers archived with retrieval date and checksums). The API covers activations from March 2023. Rules, in order:

1. Floods and wildfires (claim types `flooded`, `burned`).
2. The first delineation map of each mapped area (product DEL, monitoring number 0), finished (status F), with its observed-event polygons published.
3. Independent of this tool's evidence: at least one post-event image listed (by acquisition time) and no Sentinel-1 or Sentinel-2 image used for the map.
4. Event between 1 March 2023 and the data cut-off of 31 October 2026 (so every 30-day after-window has closed before scoring).
5. One mapped area per activation. The activation's areas are tried in a fixed random order (seed 20261209) and the first whose largest mapped polygon can hold the site circle is used; activations with no such area are excluded. The site is a 250 m circle wholly inside that polygon: its centre is the point farthest from any edge or unaffected hole (computed on a 25 m grid), and must be at least 275 m from the edge.
6. Period by event date: development before 1 January 2025, held-out from 1 January 2025.
7. At most 40 claims per hazard and period, chosen at random (same seed).

Window: from the event date to the map's first post-event image (at most 31 days). Truth: true. The number of records left after each rule is reported as a flow diagram (`data/claims/ems_flow.json`).

This set contains only true claims, which is what the primary outcome needs. Its claims are *mapped events written as claims*, not statements found in the media; the results describe how the engine treats real, independently confirmed changes of these two kinds.

### 2.3 Case series: physical claims from pro-Kremlin disinformation about Ukraine

The selection is one-sided by design and stated as such: the study checks claims spread by the side that invaded, as catalogued by the EU's East StratCom Task Force (EUvsDisinfo). The engine itself is the same for every claim and knows nothing of who made it.

EUvsDisinfo cases about the war in Ukraine (from 24 February 2022) whose claim includes a physical change at a named place and date (any of the five types), screened by hand with the keyword list in `data/screening/`. One claim per distinct physical event (for example one for the Mariupol drama theatre, however many cases repeat it). Only the physical part of each claim is labelled (section 3). Where UNOSAT or another independent assessment covers the place, its record is shown beside the engine's verdict. This set is small, chosen by hand and mixes true and false physical claims, so it is reported claim by claim, not pooled into rates.

**Inclusion (all sets):** a place located to within 5 km; a window of at most 31 days (92 days for the main set, whose windows are fixed by UNOSAT's image dates); one of the five claim types; a truth label from a source independent of Sentinel-1/2 change detection.
**Exclusion:** claims about people, intentions or numbers of casualties; events before Sentinel-1 coverage (October 2014).

## 3. Truth labels

**Only the physical part of a claim is labelled.** Each source statement is reduced to its physical component (place, window, change type). Many debunked statements are false about who acted or why, while the physical event did happen ("they shelled their own town": the town was shelled). In that case the physical claim is labelled *true*. Disinformation therefore supplies true as well as false physical claims; false ones come mainly from staged or invented events and from denials ("untouched").

**Independence.** A truth label must not rest on the same open imagery the engine uses. UNOSAT and Copernicus EMS products record the imagery they were mapped from; in the main and secondary sets such claims are excluded by rule; in the case series a claim whose only label rests on Sentinel-1 or Sentinel-2 is kept but flagged `circular`, and reported separately rather than in the main rates.

Each claim gets, before scoring: `truth` (true / false / unresolved), the source of that label, and a short note. Unresolved claims are reported but excluded from Q2 and Q3.

In the main and secondary sets (2.1, 2.2) every label comes from the UNOSAT or EMS record by the fixed rules, with no hand judgement. In the case series (2.3) labels are assigned by Michele Vittorio and checked by a second annotator on all cases (the series is small); disagreements and their resolution are listed. Annotators do not see engine output.

## 4. Engine (registered settings)

**Location.** The claim's place is geocoded to a point plus an uncertainty radius. If the radius exceeds 5 km, the verdict is *can't tell* (reason: `location_too_vague`).

**Scale.** If the claimed object is smaller than four Sentinel-2 pixels (400 m²) and no larger site is named, the verdict is *can't tell* (reason: `below_resolution`).

**Evidence per source.** Each source returns a site statistic and a quality flag:

- **Sentinel-1:** Sentinel-1A only (the one satellite flying through the whole study period; mixing Sentinel-1A and -1B inflated change in 2022, see `docs/results_dev.md`); a pixel-wise Welch t-test of VV and VH backscatter, about 12 months before the claim window vs "after": from the last day of the window to 30 days later (for `flooded`, from the first day of the window to 6 days after it, because the peak is during the window and floods drain within days), in the style of the Pixel-Wise T-Test (Ballinger 2024). The site value is the 90th percentile of |t| over the site. It is compared with the same percentile in 6–24 comparison patches: copies of the site disc placed on a circle around it, each 1 km beyond the site edge (z-score = site minus the patches' mean, divided by their standard deviation). The site is a disc whose radius is the larger of the geocoding uncertainty, the claimed object's size and 100 m. Whole patches are used, not scattered pixels, because real landscapes are patchy: in simulations of spatially smooth noise, a scattered-pixel comparison gave z-scores with a spread of 6.5 (100 m site) to 16 (1.5 km site) where 1 is expected; the patch comparison gave 1.15 and 1.22. Quality: at least 10 pre-window and 2 post-window acquisitions per track. For `flooded` one post-window pass is enough (since Sentinel-1B failed in December 2021, each track repeats every 12 days); the statistic is then the pixel's after-value against its own before-history (mean and standard deviation).
- **Sentinel-2:** median composites before and after; the index depends on claim type (dNBR, NDWI change, or the mean absolute change of the 10 m bands). Standardised the same way. Quality: at least 1 cloud-free (< 20% cloud over site) scene on each side.
- **FIRMS:** count of VIIRS (Suomi NPP) and MODIS detections within the site radius plus the sensor's pixel size (375 m for VIIRS, 1 km for MODIS: a detection marks a pixel centre) in the window, compared with the same calendar window in the previous three years. For each sensor and day the standard-processing archive is used where it exists, otherwise the near-real-time product (recent months). An answer that is not a detections table (bad key, rate limit) is an error, never zero fires.
- **AlphaEarth:** cosine distance between annual embeddings, standardised the same way. The year before the event is compared with the event year if the event falls in January–June, otherwise with the following year (an annual layer for a late event is mostly pre-event imagery). If that layer is not yet published, the source is unusable (`late_in_year`). Used only for `built`. It was dropped for `destroyed` and `untouched` on development data: annual embeddings did not show single destroyed buildings, and their raw distance read "quiet" at real destruction, which would push towards contradicting true claims and supporting false denials (`docs/alphaearth_check.md`).

**After window.** The same "after" dates are used for every source and for the pictures: images taken while a fire was still spreading, or before a strike, are never counted as "after".

**Grid.** Imagery is loaded at 10 m, except where the site and its comparison patches span more than 10 km; the pixel size is then doubled until the window is at most 1,000 pixels wide (20 m for a 1.5 km site, 40 m for a 5 km site). This bounds memory and run time and affects site and patches alike.

**Caching.** Evidence is cached per claim and source with a fingerprint of the claim (place, radius, window, type, object size) and a method version. Scoring treats any mismatch as unusable (`stale_cache`), so edited claims or changed methods never reuse old results.

**Fusion.** For each claim type a source is *applicable* if it can carry that signal, and *usable* if its quality flag passes. Each usable source gives a z-score (how far the site stands out from its comparison patches) and a raw change on a fixed scale.

- **Supported:** at least one usable source shows the site standing out (z above `T_hi`), and no usable source shows a real opposite change (z below −`T_hi` **and** a raw change in the opposite direction; a site that changed in the claimed direction but less than its surroundings is not opposite).
- **Area changed, site not confirmed:** no source shows the site standing out, but at least one shows a large raw change (above the source's ceiling `A_hi`; for Sentinel-1, 3.3, the default damage threshold of the Pixel-Wise T-Test, for fires and floods, and 7.2 for destroyed buildings; see below). This is how a site inside a widely changed area is reported: the area clearly changed, but this specific place cannot be singled out. It is never counted as support for the specific claim.
- **Contradicted:** at least two usable sources are applicable, and every one of them is *quiet*: z below `T_lo` **and** raw change below the source's floor `A_lo`. Without the raw-change condition, true claims in heavily hit cities would be marked contradicted.
- **Can't tell:** everything else, with the reason recorded (sources disagree, values between thresholds, a single quiet source, an opposite signal alone, no usable source).

For `untouched`: change at the site (either direction) contradicts the claim; two or more quiet sources support it; area-wide change alone is *can't tell*, because it cannot say whether the site itself was hit.

**Floods** count radar change in both directions: open water darkens radar, but flooded built-up areas often brighten it (the signal bounces off water and walls). The Sentinel-2 water index stays one-directional.

Each verdict comes with one plain-language sentence giving its reason, for use in a triage list.

`T_hi`, `T_lo`, `A_lo` and `A_hi` are set per source, and for Sentinel-2 per claim type because each type uses a different index. Where a published scale exists it is used: for the burn index (dNBR), `A_lo` = 0.10 (top of "unburned") and `A_hi` = 0.27 (start of "moderate-low severity"), Key and Benson (2006), Table LA-2; for Sentinel-1, `A_hi` = 3.3 (the Pixel-Wise T-Test default) for fires and floods. For `destroyed`, both ceilings were set to the 90th percentile of all development controls pooled, one year earlier and same dates abroad (136 places): Sentinel-1 7.2, Sentinel-2 0.37. The provisional ceilings were exceeded at almost every peacetime control at 100 m urban sites. By construction about 10% of development controls exceed each ceiling, so the false area-change rate on development controls is not an estimate; the held-out controls give it. Radar uses Sentinel-1A only, so that every year has the same number and length of comparisons (Sentinel-1B stopped in December 2021). Others are set on the development set only, to keep the false-contradiction rate at or below 5% on true claims. They are then frozen in `config/thresholds.toml` with the protocol tag.

Claims are hand-structured (place, window, type) for the main analysis. This keeps geocoding errors from the language model out of the satellite evaluation. Automatic extraction is evaluated separately (section 7).

## 5. Split and replication

- **Main set, by place.** The five clusters are taken in a fixed random order (seed 20261210) into the held-out set until it holds at least 40% of the claims; the rest form the development set. Result: development = Kyiv west, Borodyanka, Chernihiv (68 claims); held-out = Kharkiv, Mariupol (47 claims). Splitting by place, not by structure, keeps nearby buildings seen on the same images out of both sets at once. Held-out results are reported for Kharkiv and Mariupol separately as well as pooled, because the two cities differ (Mariupol was damaged almost everywhere, so more claims there are expected to come out as *area changed*).
- **Secondary set, by time.** Development: events before 1 January 2025; held-out: 1 January 2025 to 31 October 2026.
- Thresholds are tuned on development sets only (section 4). Held-out sets are built by the same rules at the same time, checksummed (`ukr_flow.json`, `ems_flow.json`), and scored **once**, after the development results are written up and audited. The held-out run is never repeated.

## 6. Outcomes and analysis

For the main and secondary sets, development and held-out reported separately, each with Wilson 95% intervals, overall and by cluster (main set) or hazard (secondary set):

- **false-contradiction rate:** claims marked *contradicted* out of all true claims (primary);
- site-level coverage: claims marked *supported* or *contradicted* out of all claims;
- share marked *area changed, site not confirmed*, and share *can't tell*, with the reasons.

**Negative control** (main and secondary sets): each claim's window moved back one year, at the same place, where no event is expected (for the main set, February–May 2021, before the full-scale invasion). The share of controls marked *supported* estimates how often the engine supports a change that did not happen (false support); the share marked *contradicted* shows whether the engine can say "no visible change" when that is so. A control moved 5–20 km away was considered and dropped: large fires and floods, and dense urban damage, often cover the moved point too.

**Second negative control** (main set only): each claim's window kept, the place moved to within 1 km of the centre of a town in Poland, Slovakia, Hungary or Romania, none of them attacked (`scripts/build_abroad_controls.py`, seed 20261211; towns assigned in a fixed random order). It keeps the year, season and satellite coverage of the claim, which the one-year-earlier control cannot (Sentinel-1B stopped in December 2021); its weakness is a different landscape. The two control sets are reported separately and pooled for setting the `destroyed` ceilings (section 4).

**Held-out controls** are built by the same scripts at the time the held-out claims are scored.

**Precision.** With 47 held-out claims in the main set, a 95% interval around 0 of 47 runs from 0% to about 8%, and around 2 of 47 (4%) from about 1% to 14%. Results are reported with that uncertainty.

## 7. Not in this study

Automatic extraction of claims from text by a language model, and source-by-source comparisons, are left out to keep the design simple. The software keeps them for practical use.

## 8. What the design cannot show

- That a claim is false for reasons not visible from space (intent, casualties, who did it).
- Small or short-lived changes (single vehicles, a room in a building, damage repaired within the window).
- Anything under persistent cloud for Sentinel-2-only runs.
- That the claims studied represent all disinformation; the main set is documented destruction written as claims, and the disinformation case series is small, hand-picked and drawn from one side's claims.
- Damage below "destroyed": severely or moderately damaged buildings are not in the main set, and the engine is not expected to see most of them at 10 m.
- Anything about `built` or `untouched` claims beyond the case series.

## 9. Data and licences

Copernicus Sentinel-1 and Sentinel-2 (open data), NASA FIRMS (open, free key), AlphaEarth Foundations embeddings (CC BY 4.0, produced by Google and Google DeepMind), EUvsDisinfo base list (Leite et al. 2024, Zenodo 10514307, CC BY 4.0; full texts not redistributed), Copernicus EMS products (open, attribution), UNOSAT damage assessments (HDX: the multi-city Ukraine geodatabase under CC BY-IGO, the Mariupol update and Kremenchuk under CC BY-SA; claim files derived from them are shared under the same terms, as noted in `data/claims/README.md`). Claim texts are stored as short paraphrases plus source URLs, not as copies.

## Deviations

| No. | Date | Registered | Done | Why |
|---|---|---|---|---|
| | | | | |

## References (to verify before any submission)

- UNOSAT (2022). Damage assessments, Ukraine, activation CE20220223UKR. Humanitarian Data Exchange.
- Ballinger, O. (2024). Open access battle damage detection via pixel-wise t-test on Sentinel-1 imagery. arXiv:2405.06323.
- Brown, C. F. et al. (2025). AlphaEarth Foundations. arXiv:2507.22291.
- Key, C. H., Benson, N. C. (2006). Landscape Assessment (LA). In: Lutes, D. C. et al., FIREMON: Fire effects monitoring and inventory system. USDA Forest Service Gen. Tech. Rep. RMRS-GTR-164-CD, LA-1 to LA-55.
- Leite, J. A., Razuvayevskaya, O., Bontcheva, K., Scarton, C. (2024). EUvsDisinfo: a dataset for multilingual detection of pro-Kremlin disinformation in news articles. CIKM '24. arXiv:2406.12614.
- Anderson, M., Klassen, M., Hoover, A., Cahoy, K. (2026). A multi-agent feedback system for detecting and describing news events in satellite imagery (SkyScraper). arXiv:2604.12772.
