# Study protocol, version 1.0 (15 December 2026)

This protocol is registered on OSF before any held-out claim is scored: https://doi.org/10.17605/OSF.IO/FGKMY (registered 15 December 2026, 16:41 UTC). The code that implements it is frozen at git tag `protocol-v1`. Any later change is listed in the deviations table at the end.

## 1. Questions

The design is kept simple: one method with fixed rules, one main set of claims built by fixed rules, one primary outcome.

The setting is the checking of physical claims in war reporting. Denial is a common line in state propaganda about the war in Ukraine: a strike "did not happen", a building "is intact", the pictures "are staged". A tool that checks such claims with open satellite data does most harm when it tells readers that real destruction cannot be seen, because that answer echoes the denial. The primary outcome measures this error.

1. Primary (harm). Among true claims that a building was destroyed, how often does the method return "contradicted"? This is the false-contradiction rate.
2. Secondary (coverage). Among true claims, how many does open satellite data decide at site level ("supported" or "contradicted")? Why are the others "area changed, site not confirmed" or "can't tell"?
3. Secondary (other hazards). The same outcomes for mapped fires and floods (section 2.2), to see whether the results hold for other kinds of change.
4. Descriptive. For a small set of physical claims from published pro-Kremlin disinformation about the war in Ukraine, what does the method return, compared with independent damage records? Reported case by case, not as rates.

The study is descriptive and tests no causal hypothesis. Comparisons between sources (for example Sentinel-2 alone against all sources) are exploratory and labelled as such.

## 2. Claims

The unit is a claim: a statement that a physical change happened at a place within a time window. There are five claim types: `destroyed`, `burned`, `flooded`, `built` and `untouched`.

### 2.1 Main set: destroyed buildings in Ukraine, 2022 (true claims)

The main set is built automatically, with no hand choices, from the building-level damage assessments of the UN Satellite Centre (UNOSAT) for Ukraine (activation CE20220223UKR), published on the Humanitarian Data Exchange (HDX). Each record is one structure, with a damage class for each imaging round (1 destroyed, 2 severely damaged, 3 moderately damaged, 4 possibly damaged), the satellite used and a confidence code. The raw files are downloaded by script. A table of all structures and its checksum are kept (`data/screening/unosat_ukraine_structures.csv`, `data/claims/ukr_flow.json`). The rules, in order:

1. The structure is classed as destroyed (class 1) in at least one imaging round.
2. The confidence of that round is "very high" or "medium"; "uncertain" is dropped.
3. The label is independent of the method's own data: the image is not from Sentinel-1, -2 or -3. All retained structures were assessed on WorldView-2/3, Pléiades or Kompsat-2 images.
4. The window runs from 24 February 2022, or from the day after the previous UNOSAT image of the structure, to the image on which it was first seen destroyed. It is at most 92 days long.
5. Places are grouped into five clusters that share images and surroundings: Kyiv west (Bucha, Irpin, Hostomel, Vorzel), Borodyanka, Chernihiv, Kharkiv and Mariupol (including the Azovstal works). Within each cluster, structures are drawn in a fixed random order (seed 20261210). A structure is kept only if it is at least 500 m from every structure already kept, up to 30 per cluster.

The site is a 100 m circle centred on the structure. The label is true. Structures assessed on the same date in the same place share images and lie close together, so the claims are not independent. Results are therefore reported by cluster as well as pooled.

Kremenchuk (one destroyed structure, image of 29 June 2022) fails rule 4. Later UNOSAT assessments in Ukraine (Kherson, the Kakhovka dam area, Oleshky) are not in the main set: they record mostly flooding, or use Sentinel images (Oleshky). They are kept for the case series where relevant.

### 2.2 Secondary set: mapped fires and floods (true claims)

The secondary set is built automatically, with no hand choices, from Copernicus Emergency Management Service (EMS) Rapid Mapping records (public API; raw answers archived with retrieval date and checksums). The API covers activations from March 2023. The rules, in order:

1. Floods and wildfires (claim types `flooded` and `burned`).
2. The first delineation map of each mapped area (product DEL, monitoring number 0), finished (status F), with its observed-event polygons published.
3. The label is independent of the method's own data: at least one post-event image is listed (by acquisition time), and no Sentinel-1 or Sentinel-2 image was used for the map.
4. The event falls between 1 March 2023 and the data cut-off of 31 October 2026, so every 30-day after-window has closed before scoring.
5. One mapped area per activation. The areas of each activation are tried in a fixed random order (seed 20261209), and the first whose largest polygon can hold the site circle is used. Activations with no such area are excluded. The site is a 250 m circle that lies wholly inside the polygon. Its centre is the point farthest from any edge or unaffected hole (computed on a 25 m grid) and must be at least 275 m from the edge.
6. Period by event date: development before 1 January 2025, held-out from 1 January 2025.
7. At most 40 claims per hazard and period, drawn at random (same seed).

The window runs from the event date to the first post-event image of the map (at most 31 days). The label is true. The number of records left after each rule is reported as a flow table (`data/claims/ems_flow.json`).

This set contains only true claims, which is what the primary outcome needs. Its claims are mapped events written as claims, not statements found in the media. The results describe how the method treats real, independently confirmed changes of these two kinds.

### 2.3 Case series: physical claims from pro-Kremlin disinformation about Ukraine

The selection is one-sided by design, and this is stated openly: the study checks claims spread by the invading side, as catalogued by the EU's East StratCom Task Force (EUvsDisinfo). The method is the same for every claim and does not know who made it.

Included are EUvsDisinfo cases about the war in Ukraine from 24 February 2022 whose claim includes a physical change at a named place and date (any of the five types). They are screened by hand with the keyword list in `data/screening/`. There is one claim per distinct physical event (for example one for the Mariupol drama theatre, however many cases repeat it). Only the physical part of each claim is labelled (section 3). Where UNOSAT or another independent assessment covers the place, its record is shown next to the method's verdict. The set is small, chosen by hand and mixes true and false physical claims, so it is reported claim by claim and not pooled into rates.

Inclusion (all sets): a place located to within 5 km; a window of at most 31 days (92 days for the main set, whose windows are fixed by UNOSAT's image dates); one of the five claim types; a label from a source independent of Sentinel-1 or Sentinel-2 change detection.

Exclusion: claims about people, intentions or numbers of casualties; events before Sentinel-1 coverage began (October 2014).

## 3. Reference labels

Only the physical part of a claim is labelled. Each statement is reduced to its physical content: place, window and type of change. Many debunked statements are false about who acted or why, while the physical event did happen ("they shelled their own town": the town was shelled). In that case the physical claim is labelled true. Disinformation therefore supplies true as well as false physical claims. False ones come mainly from staged or invented events and from denials ("untouched").

Independence. A label must not rest on the same open images the method uses. UNOSAT and Copernicus EMS products record the images they were mapped from. In the main and secondary sets, claims mapped from Sentinel-1 or Sentinel-2 are excluded by rule. In the case series, a claim whose only label rests on Sentinel-1 or Sentinel-2 is kept but flagged `circular`, and reported separately from the rest.

Before scoring, each claim gets a label (true, false or unresolved), the source of that label and a short note. Unresolved claims are reported but excluded from the rates in questions 1–3.

In the main and secondary sets (2.1, 2.2), every label comes from the UNOSAT or EMS record by fixed rules, with no hand judgement. In the case series (2.3), the author assigns the labels and a second annotator checks all of them, because the series is small. Disagreements and how they were resolved are listed. Annotators do not see the method's output before labelling.

## 4. Method (registered settings)

Location. The place in a claim is geocoded to a point with an uncertainty radius. If the radius is larger than 5 km, the verdict is "can't tell" (reason: `location_too_vague`).

Scale. If the claimed object is smaller than four Sentinel-2 pixels (400 m²) and no larger site is named, the verdict is "can't tell" (reason: `below_resolution`).

Evidence for each source. Each source returns a value for the site and a quality flag.

- Sentinel-1 radar. Sentinel-1A only: it is the one satellite flying through the whole study period, and mixing Sentinel-1A and -1B inflated change in 2022 (`docs/results_dev.md`). A pixel-by-pixel Welch t-test compares VV and VH backscatter in the 12 months before the claim window with the "after" period, in the style of the Pixel-Wise T-Test (Ballinger, 2024). The after period runs from the last day of the window to 30 days later. For `flooded`, it runs from the first day of the window to 6 days after it, because floods peak during the window and drain within days. The site value is the 90th percentile of |t| over the site. It is compared with the same percentile in 6–24 comparison patches: copies of the site circle placed on a ring around it, each 1 km beyond the site edge. The z-score is the site value minus the mean of the patches, divided by their standard deviation. The site circle has a radius equal to the largest of the geocoding uncertainty, the size of the claimed object and 100 m. Whole patches are used rather than scattered pixels, because real landscapes are patchy. In simulations of spatially smooth noise, a scattered-pixel comparison gave z-scores with a spread of 6.5 (100 m site) to 16 (1.5 km site) where 1 is expected; the patch comparison gave 1.15 and 1.22. Quality: at least 10 before-window and 2 after-window images per orbit track. For `flooded`, one after-window image is enough, since each track repeats only every 12 days; the value is then the pixel's after-value against the mean and standard deviation of its own history.
- Sentinel-2 optical. Median images before and after. The index depends on the claim type: burn index change (dNBR), water index change (NDWI), or the mean absolute change of the 10 m bands. The z-score is computed in the same way. Quality: at least one scene on each side with less than 20% cloud over the site.
- NASA FIRMS fire detections. The number of VIIRS (Suomi NPP) and MODIS detections within the site radius plus the sensor's pixel size (375 m for VIIRS, 1 km for MODIS, because a detection marks a pixel centre) during the window, compared with the same calendar window in the three previous years. For each sensor and day, the standard-processing archive is used where it exists, otherwise the near-real-time product (recent months). An answer that is not a table of detections (wrong key, rate limit) counts as an error, never as zero fires.
- AlphaEarth embeddings. The cosine distance between annual embeddings, with a z-score computed in the same way. The year before the event is compared with the event year if the event falls in January–June, otherwise with the following year, because the annual layer of a late event is mostly made of pre-event images. If that layer is not yet published, the source is unusable (`late_in_year`). Used only for `built`. It was dropped for `destroyed` and `untouched` on development data: the annual embeddings did not show single destroyed buildings, and their raw distance read "quiet" at real destruction, which would push the method towards contradicting true claims and supporting false denials (`docs/alphaearth_check.md`).

After window. All sources, and the pictures in reports, use the same "after" dates. Images taken while a fire was still spreading, or before a strike, never count as "after".

Grid. Images are loaded at 10 m unless the site and its comparison patches span more than 10 km. In that case the pixel size is doubled until the window is at most 1,000 pixels wide (20 m for a 1.5 km site, 40 m for a 5 km site). This limits memory and run time, and applies to the site and the patches alike.

Caching. Evidence is stored for each claim and source with a fingerprint of the claim (place, radius, window, type, object size) and of the method version. Scoring treats any mismatch as unusable (`stale_cache`), so edited claims or a changed method never reuse old results.

Verdict rules. A source is applicable to a claim type if it can carry that signal, and usable if its quality flag passes. Each usable source gives a z-score (how far the site stands out from its comparison patches) and a raw change on a fixed scale.

- Supported: at least one usable source shows the site standing out (z above `T_hi`), and no usable source shows a real opposite change (z below −`T_hi` and a raw change in the opposite direction). A site that changed in the claimed direction, but less than its surroundings, is not an opposite change.
- Area changed, site not confirmed: no source shows the site standing out, but at least one shows a large raw change, above the source's ceiling `A_hi` (for Sentinel-1: 3.3, the default damage threshold of the Pixel-Wise T-Test, for fires and floods; 7.2 for destroyed buildings; see below). This is how a site inside a widely changed area is reported: the area clearly changed, but this place cannot be singled out. It never counts as support for the claim.
- Contradicted: at least two usable sources are applicable, and every one of them is quiet: z below `T_lo` and raw change below the source's floor `A_lo`. Without the raw-change condition, true claims in heavily damaged cities would be marked contradicted.
- Can't tell: every other case, with the reason recorded (sources disagree, values between thresholds, a single quiet source, an opposite signal alone, no usable source).

For `untouched` claims, change at the site (in either direction) contradicts the claim, and two or more quiet sources support it. Area-wide change alone gives "can't tell", because it cannot show whether the site itself was hit.

For floods, radar change counts in both directions. Open water darkens radar, but flooded built-up areas often brighten it, because the signal bounces off the water and then off walls. The Sentinel-2 water index stays one-directional.

Each verdict comes with one plain sentence giving its reason, and one line saying what each source saw, for use in a triage list.

Thresholds. `T_hi`, `T_lo`, `A_lo` and `A_hi` are set for each source, and for Sentinel-2 for each claim type, because each type uses a different index. Where a published scale exists, it is used. For the burn index (dNBR), `A_lo` = 0.10 (top of "unburned") and `A_hi` = 0.27 (start of "moderate-low severity"), from Key and Benson (2006), Table LA-2. For Sentinel-1, `A_hi` = 3.3 (the Pixel-Wise T-Test default) for fires and floods. For `destroyed`, both ceilings were set to the 90th percentile of all development controls pooled (one year earlier and same dates abroad, 136 places): Sentinel-1 7.2, Sentinel-2 0.37. The provisional ceilings had been exceeded at almost every peacetime control at 100 m urban sites. By construction, about 10% of development controls exceed each ceiling, so the false area-change rate on development controls is not an estimate; the held-out controls give it. The other thresholds were set on the development sets only, to keep the false-contradiction rate at or below 5% on true claims. All thresholds are frozen in `config/thresholds.toml` at the protocol tag: z above 3 means the site stands out, z below 1 means it is quiet, and at least two quiet sources are needed to contradict a claim.

Claims are structured by hand (place, window, type) for the main analysis. This keeps place-finding errors of a language model out of the satellite evaluation. Automatic extraction of claims from text is not part of this study (section 7).

## 5. Split and replication

- Main set, by place. The five clusters are drawn in a fixed random order (seed 20261210) into the held-out set until it holds at least 40% of the claims; the rest form the development set. Result: development = Kyiv west, Borodyanka and Chernihiv (68 claims); held-out = Kharkiv and Mariupol (47 claims). Splitting by place rather than by building keeps nearby buildings seen on the same images out of both sets at once. Held-out results are reported for Kharkiv and Mariupol separately as well as pooled, because the two cities differ: Mariupol was damaged almost everywhere, so more of its claims are expected to come out as "area changed, site not confirmed".
- Secondary set, by time. Development: events before 1 January 2025. Held-out: 1 January 2025 to 31 October 2026.
- Thresholds are set on the development sets only (section 4). The held-out sets were built by the same rules at the same time and checksummed (`ukr_flow.json`, `ems_flow.json`). They are scored once, after the development results are written up and checked. The held-out run is never repeated.

## 6. Outcomes and analysis

For the main and secondary sets, development and held-out results are reported separately, each with Wilson 95% intervals, overall and by cluster or city (main set) or by hazard (secondary set):

- false-contradiction rate: claims marked "contradicted" out of all true claims (primary);
- site-level coverage: claims marked "supported" or "contradicted" out of all claims;
- shares marked "area changed, site not confirmed" and "can't tell", with the reasons. Technical failures (read errors) are counted separately from physical ones (cloud, too few images).

Negative control (main and secondary sets). Each claim's window is moved back one year at the same place, where no event is expected (for the main set, February–May 2021, before the full-scale invasion). The share of controls marked "supported" estimates how often the method supports a change that did not happen (false support). The share marked "contradicted" shows whether the method can say "no visible change" when that is true. A control moved 5–20 km away was considered and dropped, because large fires and floods, and dense urban damage, often cover the moved point too.

Second negative control (main set only). Each claim's window is kept, and the place is moved to within 1 km of the centre of a town in Poland, Slovakia, Hungary or Romania, none of them attacked (`scripts/build_abroad_controls.py`, seed 20261211; towns assigned in a fixed random order). This control keeps the year, the season and the satellite coverage of the claim, which the one-year-earlier control cannot do (Sentinel-1B stopped in December 2021). Its weakness is a different landscape. The two control sets are reported separately, and were pooled to set the `destroyed` ceilings (section 4).

Held-out controls are built with the same scripts when the held-out claims are scored.

Precision. With 47 held-out claims in the main set, the 95% interval for 0 of 47 runs from 0% to about 8%, and for 2 of 47 (4%) from about 1% to 14%. Results are reported with this uncertainty.

## 7. Not in this study

Automatic extraction of claims from text by a language model, and source-by-source comparisons as a main outcome, are left out to keep the design simple. The software keeps them for practical use.

## 8. What the design cannot show

- That a claim is false for reasons not visible from space (intent, casualties, who did it).
- Small or short-lived changes (a single vehicle, one room in a building, damage repaired within the window).
- Anything under persistent cloud when only Sentinel-2 is usable.
- That the claims studied represent all disinformation. The main set is documented destruction written as claims, and the case series is small, chosen by hand and drawn from one side's claims.
- Damage short of "destroyed". Severely or moderately damaged buildings are not in the main set, and the method is not expected to see most of them at 10 m.
- Anything about `built` or `untouched` claims beyond the case series.

## 9. Data and licences

Copernicus Sentinel-1 and Sentinel-2 (open data); NASA FIRMS (open, free key); AlphaEarth Foundations embeddings (CC BY 4.0, produced by Google and Google DeepMind); EUvsDisinfo base list (Leite et al., 2024, Zenodo 10514307, CC BY 4.0; full texts not redistributed); Copernicus EMS products (open, with attribution); UNOSAT damage assessments (HDX: the multi-city Ukraine geodatabase under CC BY-IGO; the Mariupol update and Kremenchuk under CC BY-SA). Claim files derived from UNOSAT records are shared under the same terms (`data/claims/README.md`). Claim texts are stored as short paraphrases with source links, not as copies.

## Deviations

| No. | Date | Registered | Done | Why |
|---|---|---|---|---|
| | | | | |

## References (to be checked against their sources before submission)

- Anderson, M., Klassen, M., Hoover, A., Cahoy, K. (2026). A multi-agent feedback system for detecting and describing news events in satellite imagery (SkyScraper). arXiv:2604.12772.
- Ballinger, O. (2025). Open access battle damage detection via Pixel-Wise T-Test on Sentinel-1 imagery. Remote Sensing of Environment, 331, 115025. https://doi.org/10.1016/j.rse.2025.115025 (preprint 2024, arXiv:2405.06323). The default damage threshold T > 3.3 is from the PWTT code repository (https://github.com/oballinger/PWTT); the paper itself uses 2.9 and 3.2.
- Brown, C. F. et al. (2025). AlphaEarth Foundations. arXiv:2507.22291.
- Key, C. H., Benson, N. C. (2006). Landscape Assessment (LA). In: Lutes, D. C. et al., FIREMON: Fire effects monitoring and inventory system. USDA Forest Service Gen. Tech. Rep. RMRS-GTR-164-CD, LA-1 to LA-55.
- Leite, J. A., Razuvayevskaya, O., Bontcheva, K., Scarton, C. (2024). EUvsDisinfo: a dataset for multilingual detection of pro-Kremlin disinformation in news articles. CIKM '24. arXiv:2406.12614.
- UNOSAT (2022). Damage assessments, Ukraine, activation CE20220223UKR. Humanitarian Data Exchange.
