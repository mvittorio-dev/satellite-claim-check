# Benchmark protocol (draft v0.1, 6 December 2026)

This protocol is written so that it could serve as a pre-registration if the work becomes a paper. It is frozen by a tagged commit (`protocol-v1`) before any claim in the held-out set is scored. Changes after that date go in the deviations table at the end.

## 1. Questions

- **Q1 (coverage).** For real, published claims about a physical change at a named place, what share can open satellite data (Sentinel-1, Sentinel-2, NASA FIRMS, AlphaEarth) decide at all?
- **Q2 (harm).** Among claims that independent sources show to be true, how often does the engine wrongly return *contradicted*? This is the primary outcome.
- **Q3 (accuracy).** Among decided claims, how often does the verdict agree with the independent truth label?
- **Q4 (fusion).** Does combining sources lower the *can't tell* rate compared with Sentinel-2 alone, without raising the false-contradiction rate?

The study is descriptive. It tests no causal hypothesis.

## 2. Unit and sources of claims

The unit is one **claim**: a statement that a physical change did or did not happen at a place in a time window.

Claim types (fixed list):

| Type | Example | Expected signal |
|---|---|---|
| `destroyed` | "The bridge at X was destroyed on 3 May" | Sentinel-1 backscatter change at structures; Sentinel-2 change |
| `burned` | "Fields near X were set on fire" | FIRMS detections; Sentinel-2 burn index (dNBR) |
| `flooded` | "The dam breach flooded X" | Sentinel-1 backscatter drop; Sentinel-2 water index up |
| `built` | "A new base was built at X" | Sentinel-1 increase; Sentinel-2 change; AlphaEarth year-on-year change |
| `untouched` | "The plant at X was not hit" | Absence of all the above |

Claims come from three pools, collected and labelled before any engine output is seen:

1. **Disinformation pool:** EUvsDisinfo cases (2015 onwards) tagged with military, war-crime, chemical-attack, dam or similar keywords, screened by hand for a physical change at a named place and date. Expected yield: tens to low hundreds. The published research file (Leite et al. 2024) ends in July 2023, so held-out cases (events from 2025) are taken from the EUvsDisinfo database itself.
2. **True-event pool:** Copernicus Emergency Management Service rapid-mapping activations and UNOSAT damage assessments, rewritten as claims ("X was flooded between d1 and d2"). These carry mapped outlines and dates.
3. **Fact-check pool:** professional fact-checks whose verdict rests on evidence independent of satellite change detection (for example ground photos, official statements, later reporting).

**Inclusion:** a named place that can be geocoded to within 5 km; a date or window no longer than 31 days; one of the five claim types; an independent truth label.
**Exclusion:** claims about people, intentions or numbers of casualties; claims whose only evidence is the satellite imagery under test; events before Sentinel-1 coverage (October 2014).

## 3. Truth labels

**Only the physical part of a claim is labelled.** Each source statement is reduced to its physical component (place, window, change type). Many debunked statements are false about who acted or why, while the physical event did happen ("they shelled their own town": the town was shelled). In that case the physical claim is labelled *true*. Disinformation therefore supplies true as well as false physical claims; false ones come mainly from staged or invented events and from denials ("untouched").

**Independence.** A truth label must not rest on the same open imagery the engine uses. Copernicus EMS and UNOSAT products record the imagery they were mapped from; if that is Sentinel-1 or Sentinel-2 (common for flood maps), the claim is kept but flagged `circular`, and reported separately rather than in the main rates.

Each claim gets, before scoring: `truth` (true / false / unresolved), the source of that label, and a short note. Unresolved claims are reported but excluded from Q2 and Q3.

Labels are assigned by Michele Vittorio. A second annotator (to be named before the protocol is frozen) labels a random 20% sample; agreement (Cohen's kappa) is reported. Annotators do not see engine output.

## 4. Engine (registered settings)

**Location.** The claim's place is geocoded to a point plus an uncertainty radius. If the radius exceeds 5 km, the verdict is *can't tell* (reason: `location_too_vague`).

**Scale.** If the claimed object is smaller than four Sentinel-2 pixels (400 m²) and no larger site is named, the verdict is *can't tell* (reason: `below_resolution`).

**Evidence per source.** Each source returns a site statistic and a quality flag:

- **Sentinel-1:** a pixel-wise Welch t-test of VV and VH backscatter, about 12 months before the claim window vs "after": from the last day of the window to 30 days later (for `flooded`, from the first day of the window to 6 days after it, because the peak is during the window and floods drain within days), in the style of the Pixel-Wise T-Test (Ballinger 2024). The site value is the 90th percentile of |t| over the site. It is compared with the same percentile in 6–24 comparison patches: copies of the site disc placed on a circle around it, each 1 km beyond the site edge (z-score = site minus the patches' mean, divided by their standard deviation). The site is a disc whose radius is the larger of the geocoding uncertainty, the claimed object's size and 100 m. Whole patches are used, not scattered pixels, because real landscapes are patchy: in simulations of spatially smooth noise, a scattered-pixel comparison gave z-scores with a spread of 6.5 (100 m site) to 16 (1.5 km site) where 1 is expected; the patch comparison gave 1.15 and 1.22. Quality: at least 10 pre-window and 2 post-window acquisitions per track. For `flooded` one post-window pass is enough (since Sentinel-1B failed in December 2021, each track repeats every 12 days); the statistic is then the pixel's after-value against its own before-history (mean and standard deviation).
- **Sentinel-2:** median composites before and after; the index depends on claim type (dNBR, NDWI change, or the mean absolute change of the 10 m bands). Standardised the same way. Quality: at least 1 cloud-free (< 20% cloud over site) scene on each side.
- **FIRMS:** count of VIIRS (Suomi NPP) and MODIS detections within the site in the window, compared with the same calendar window in the previous three years. For each sensor and day the standard-processing archive is used where it exists, otherwise the near-real-time product (recent months). An answer that is not a detections table (bad key, rate limit) is an error, never zero fires.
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

`T_hi`, `T_lo`, `A_lo` and `A_hi` are chosen on the development set only, to keep the false-contradiction rate at or below 5% on true claims. They are then frozen in `config/thresholds.toml` with the protocol tag.

Claims are hand-structured (place, window, type) for the main analysis. This keeps geocoding errors from the language model out of the satellite evaluation. Automatic extraction is evaluated separately (section 7).

## 5. Split and replication

- **Development set:** claims about events before 1 January 2025.
- **Held-out set:** claims about events from 1 January 2025 onwards. These are collected and labelled with the rest, checksummed, and scored **once**, after the development results are written up and audited. The held-out run is never repeated.

## 6. Outcomes and analysis

For each set, with Wilson 95% intervals:

- coverage: share of claims decided at site level (*supported* or *contradicted*);
- share of claims at *area changed, site not confirmed*, and how many of those are false claims;
- **false-contradiction rate:** P(contradicted | true) (primary);
- false-support rate: P(supported | false);
- accuracy on decided claims;
- *can't tell* reasons, by claim type;
- all of the above by pool (disinformation, true-event, fact-check), because mapped emergencies are likely easier cases than claims from disinformation, and a pooled rate could hide that.

Q4 compares two engine settings on the same claims: Sentinel-2 alone vs all sources.

**Negative controls.**
- *Shifted place:* each true claim moved to a random point 5–20 km away on similar land cover. Expected: almost never *supported*.
- *Shifted date:* each true claim's window moved back one year. Expected: almost never *supported*.

**Precision.** With about 60 true claims in the held-out set, a 95% interval around an observed 5% rate spans roughly 2% to 14%. The results are reported with that uncertainty and are not described as precise.

## 7. Secondary analysis: automatic claim extraction

A language model extracts place, window and type from the raw claim text. Reported: geocoding error in km, date-window overlap, type accuracy, and the end-to-end verdicts compared with the hand-structured run. All secondary results are labelled as such.

## 8. What the design cannot show

- That a claim is false for reasons not visible from space (intent, casualties, who did it).
- Small or short-lived changes (single vehicles, a room in a building, damage repaired within the window).
- Anything under persistent cloud for Sentinel-2-only runs.
- That the claims studied represent all disinformation; they are the subset about physical change at named places.

## 9. Data and licences

Copernicus Sentinel-1 and Sentinel-2 (open data), NASA FIRMS (open, free key), AlphaEarth Foundations embeddings (CC BY 4.0, produced by Google and Google DeepMind), EUvsDisinfo base list (Leite et al. 2024, Zenodo 10514307, CC BY 4.0; full texts not redistributed), Copernicus EMS products (open, attribution). Claim texts are stored as short paraphrases plus source URLs, not as copies.

## Deviations

| No. | Date | Registered | Done | Why |
|---|---|---|---|---|
| | | | | |

## References (to verify before any submission)

- Ballinger, O. (2024). Open access battle damage detection via pixel-wise t-test on Sentinel-1 imagery. arXiv:2405.06323.
- Brown, C. F. et al. (2025). AlphaEarth Foundations. arXiv:2507.22291.
- Leite, J. A., Razuvayevskaya, O., Bontcheva, K., Scarton, C. (2024). EUvsDisinfo: a dataset for multilingual detection of pro-Kremlin disinformation in news articles. CIKM '24. arXiv:2406.12614.
- Anderson, M., Klassen, M., Hoover, A., Cahoy, K. (2026). A multi-agent feedback system for detecting and describing news events in satellite imagery (SkyScraper). arXiv:2604.12772.
