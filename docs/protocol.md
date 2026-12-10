# Benchmark protocol (draft v0.2, 9 December 2026)

This protocol is written so that it could serve as a pre-registration if the work becomes a paper. It is frozen by a tagged commit (`protocol-v1`) before any claim in the held-out set is scored. Changes after that date go in the deviations table at the end.

## 1. Questions

The design is kept linear: one engine with fixed rules, one main claim set built by fixed rules, one primary outcome.

- **Primary (harm).** Among true claims, how often does the engine return *contradicted*? (False-contradiction rate.)
- **Secondary (coverage).** Among true claims, what share does open satellite data decide at site level (*supported* or *contradicted*), and why are the others *can't tell* or *area changed*?
- **Descriptive.** On a small set of real published disinformation claims, what does the engine return? Reported case by case, not as rates.

The study is descriptive. It tests no causal hypothesis. Comparing sources (for example Sentinel-2 alone against all sources) is exploratory and labelled as such.

## 2. Claims

The unit is one **claim**: a statement that a physical change happened at a place in a time window. Claim types: `destroyed`, `burned`, `flooded`, `built`, `untouched`.

### 2.1 Main set: mapped emergencies (true claims)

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

### 2.2 Case series: published disinformation claims

EUvsDisinfo cases whose claim includes a physical change at a named place and date (any of the five types), screened by hand from the keyword list in `data/screening/`. Only the physical part of each claim is labelled (section 3). This set is small, chosen by hand and mixes true and false physical claims, so it is reported claim by claim, not pooled into rates.

**Inclusion (both sets):** a place located to within 5 km; a window of at most 31 days; one of the five claim types; a truth label from a source independent of Sentinel-1/2 change detection.
**Exclusion:** claims about people, intentions or numbers of casualties; events before Sentinel-1 coverage (October 2014).

## 3. Truth labels

**Only the physical part of a claim is labelled.** Each source statement is reduced to its physical component (place, window, change type). Many debunked statements are false about who acted or why, while the physical event did happen ("they shelled their own town": the town was shelled). In that case the physical claim is labelled *true*. Disinformation therefore supplies true as well as false physical claims; false ones come mainly from staged or invented events and from denials ("untouched").

**Independence.** A truth label must not rest on the same open imagery the engine uses. Copernicus EMS and UNOSAT products record the imagery they were mapped from; if that is Sentinel-1 or Sentinel-2 (common for flood maps), the claim is kept but flagged `circular`, and reported separately rather than in the main rates.

Each claim gets, before scoring: `truth` (true / false / unresolved), the source of that label, and a short note. Unresolved claims are reported but excluded from Q2 and Q3.

In the main set (2.1) every label comes from the EMS map by the fixed rules, with no hand judgement. In the case series (2.2) labels are assigned by Michele Vittorio and checked by a second annotator on all cases (the series is small); disagreements and their resolution are listed. Annotators do not see engine output.

## 4. Engine (registered settings)

**Location.** The claim's place is geocoded to a point plus an uncertainty radius. If the radius exceeds 5 km, the verdict is *can't tell* (reason: `location_too_vague`).

**Scale.** If the claimed object is smaller than four Sentinel-2 pixels (400 m²) and no larger site is named, the verdict is *can't tell* (reason: `below_resolution`).

**Evidence per source.** Each source returns a site statistic and a quality flag:

- **Sentinel-1:** a pixel-wise Welch t-test of VV and VH backscatter, about 12 months before the claim window vs "after": from the last day of the window to 30 days later (for `flooded`, from the first day of the window to 6 days after it, because the peak is during the window and floods drain within days), in the style of the Pixel-Wise T-Test (Ballinger 2024). The site value is the 90th percentile of |t| over the site. It is compared with the same percentile in 6–24 comparison patches: copies of the site disc placed on a circle around it, each 1 km beyond the site edge (z-score = site minus the patches' mean, divided by their standard deviation). The site is a disc whose radius is the larger of the geocoding uncertainty, the claimed object's size and 100 m. Whole patches are used, not scattered pixels, because real landscapes are patchy: in simulations of spatially smooth noise, a scattered-pixel comparison gave z-scores with a spread of 6.5 (100 m site) to 16 (1.5 km site) where 1 is expected; the patch comparison gave 1.15 and 1.22. Quality: at least 10 pre-window and 2 post-window acquisitions per track. For `flooded` one post-window pass is enough (since Sentinel-1B failed in December 2021, each track repeats every 12 days); the statistic is then the pixel's after-value against its own before-history (mean and standard deviation).
- **Sentinel-2:** median composites before and after; the index depends on claim type (dNBR, NDWI change, or the mean absolute change of the 10 m bands). Standardised the same way. Quality: at least 1 cloud-free (< 20% cloud over site) scene on each side.
- **FIRMS:** count of VIIRS (Suomi NPP) and MODIS detections within the site radius plus the sensor's pixel size (375 m for VIIRS, 1 km for MODIS: a detection marks a pixel centre) in the window, compared with the same calendar window in the previous three years. For each sensor and day the standard-processing archive is used where it exists, otherwise the near-real-time product (recent months). An answer that is not a detections table (bad key, rate limit) is an error, never zero fires.
- **AlphaEarth:** cosine distance between annual embeddings, standardised the same way. The year before the event is compared with the event year if the event falls in January–June, otherwise with the following year (an annual layer for a late event is mostly pre-event imagery). If that layer is not yet published, the source is unusable (`late_in_year`). Used only for `built` and `destroyed`.

**After window.** The same "after" dates are used for every source and for the pictures: images taken while a fire was still spreading, or before a strike, are never counted as "after".

**Grid.** Imagery is loaded at 10 m, except where the site and its comparison patches span more than 10 km; the pixel size is then doubled until the window is at most 1,000 pixels wide (20 m for a 1.5 km site, 40 m for a 5 km site). This bounds memory and run time and affects site and patches alike.

**Caching.** Evidence is cached per claim and source with a fingerprint of the claim (place, radius, window, type, object size) and a method version. Scoring treats any mismatch as unusable (`stale_cache`), so edited claims or changed methods never reuse old results.

**Fusion.** For each claim type a source is *applicable* if it can carry that signal, and *usable* if its quality flag passes. Each usable source gives a z-score (how far the site stands out from its comparison patches) and a raw change on a fixed scale.

- **Supported:** at least one usable source shows the site standing out (z above `T_hi`), and no usable source shows a real opposite change (z below −`T_hi` **and** a raw change in the opposite direction; a site that changed in the claimed direction but less than its surroundings is not opposite).
- **Area changed, site not confirmed:** no source shows the site standing out, but at least one shows a large raw change (above the source's ceiling `A_hi`; for Sentinel-1, 3.3, the default damage threshold of the Pixel-Wise T-Test). This is how a site inside a widely changed area is reported: the area clearly changed, but this specific place cannot be singled out. It is never counted as support for the specific claim.
- **Contradicted:** at least two usable sources are applicable, and every one of them is *quiet*: z below `T_lo` **and** raw change below the source's floor `A_lo`. Without the raw-change condition, true claims in heavily hit cities would be marked contradicted.
- **Can't tell:** everything else, with the reason recorded (sources disagree, values between thresholds, a single quiet source, an opposite signal alone, no usable source).

For `untouched`: change at the site (either direction) contradicts the claim; two or more quiet sources support it; area-wide change alone is *can't tell*, because it cannot say whether the site itself was hit.

**Floods** count radar change in both directions: open water darkens radar, but flooded built-up areas often brighten it (the signal bounces off water and walls). The Sentinel-2 water index stays one-directional.

Each verdict comes with one plain-language sentence giving its reason, for use in a triage list.

`T_hi`, `T_lo`, `A_lo` and `A_hi` are set per source, and for Sentinel-2 per claim type because each type uses a different index. Where a published scale exists it is used: for the burn index (dNBR), `A_lo` = 0.10 (top of "unburned") and `A_hi` = 0.27 (start of "moderate-low severity"), Key and Benson (2006), Table LA-2; for Sentinel-1, `A_hi` = 3.3 (the Pixel-Wise T-Test default). Others are set on the development set only, to keep the false-contradiction rate at or below 5% on true claims. They are then frozen in `config/thresholds.toml` with the protocol tag.

Claims are hand-structured (place, window, type) for the main analysis. This keeps geocoding errors from the language model out of the satellite evaluation. Automatic extraction is evaluated separately (section 7).

## 5. Split and replication

- **Development set:** main-set claims about events before 1 January 2025. Thresholds are tuned here (section 4).
- **Held-out set:** main-set claims about events from 1 January 2025 to 31 October 2026. Built by the same rules at the same time, checksummed (`ems_flow.json`), and scored **once**, after the development results are written up and audited. The held-out run is never repeated.

## 6. Outcomes and analysis

For the main set, development and held-out reported separately, each with Wilson 95% intervals, overall and by hazard:

- **false-contradiction rate:** claims marked *contradicted* out of all true claims (primary);
- site-level coverage: claims marked *supported* or *contradicted* out of all claims;
- share marked *area changed, site not confirmed*, and share *can't tell*, with the reasons.

**Negative control** (main set): each claim's window moved back one year, at the same place, where no event is expected. The share of controls marked *supported* estimates how often the engine supports a change that did not happen (false support). A control moved 5–20 km away was considered and dropped: large fires and floods often cover the moved point too.

**Precision.** With about 60–80 held-out claims, a 95% interval around an observed 5% rate spans roughly 2% to 12–14%. Results are reported with that uncertainty.

## 7. Not in this study

Automatic extraction of claims from text by a language model, and source-by-source comparisons, are left out to keep the design simple. The software keeps them for practical use.

## 8. What the design cannot show

- That a claim is false for reasons not visible from space (intent, casualties, who did it).
- Small or short-lived changes (single vehicles, a room in a building, damage repaired within the window).
- Anything under persistent cloud for Sentinel-2-only runs.
- That the claims studied represent all disinformation; the main set is mapped emergencies (fires and floods), and the disinformation case series is small and hand-picked.
- Anything about `destroyed`, `built` or `untouched` claims beyond the case series: the main set has only fires and floods.

## 9. Data and licences

Copernicus Sentinel-1 and Sentinel-2 (open data), NASA FIRMS (open, free key), AlphaEarth Foundations embeddings (CC BY 4.0, produced by Google and Google DeepMind), EUvsDisinfo base list (Leite et al. 2024, Zenodo 10514307, CC BY 4.0; full texts not redistributed), Copernicus EMS products (open, attribution). Claim texts are stored as short paraphrases plus source URLs, not as copies.

## Deviations

| No. | Date | Registered | Done | Why |
|---|---|---|---|---|
| | | | | |

## References (to verify before any submission)

- Ballinger, O. (2024). Open access battle damage detection via pixel-wise t-test on Sentinel-1 imagery. arXiv:2405.06323.
- Brown, C. F. et al. (2025). AlphaEarth Foundations. arXiv:2507.22291.
- Key, C. H., Benson, N. C. (2006). Landscape Assessment (LA). In: Lutes, D. C. et al., FIREMON: Fire effects monitoring and inventory system. USDA Forest Service Gen. Tech. Rep. RMRS-GTR-164-CD, LA-1 to LA-55.
- Leite, J. A., Razuvayevskaya, O., Bontcheva, K., Scarton, C. (2024). EUvsDisinfo: a dataset for multilingual detection of pro-Kremlin disinformation in news articles. CIKM '24. arXiv:2406.12614.
- Anderson, M., Klassen, M., Hoover, A., Cahoy, K. (2026). A multi-agent feedback system for detecting and describing news events in satellite imagery (SkyScraper). arXiv:2604.12772.
