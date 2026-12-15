# OSF Preregistration: text for each field

Prepared 15 December 2026 for the "OSF Preregistration" template. Copy each block into the matching field. Attach `docs/protocol.md` (draft v0.5) as the full plan; if anything here differs from it, the protocol governs. For journal review (double-blind), share the registration through an **anonymised** view-only link.

---

## Study information

**Title**
Can open satellite data check physical claims in war reporting? A preregistered test on destroyed buildings in Ukraine

**Authors**
Michele Vittorio (University of New Haven). Second annotator for the case series: to be named before any further case is labelled.

**Description**
Claims about the war in Ukraine often turn on a physical fact: a building was destroyed, or it was not. This study tests a fixed, open-source method that checks such claims with free satellite data (Sentinel-1 radar and Sentinel-2 optical imagery) and returns one of four verdicts: *supported*, *area changed, site not confirmed*, *contradicted* or *can't tell*. The main test uses buildings recorded as destroyed in 2022 by the UN Satellite Centre (UNOSAT), written as claims. The main concern is harm: a tool that says real destruction cannot be seen would echo denial propaganda. The method and thresholds were developed on one set of places; this registration fixes them before a single test on held-out places (Kharkiv and Mariupol). Mapped fires and floods serve as a secondary set, and physical claims from catalogued pro-Kremlin disinformation are reported case by case.

**Hypotheses**
The study is descriptive and tests no causal hypothesis; it estimates rates with 95% intervals.
- Primary estimate: the false-contradiction rate, i.e. the share of true held-out claims of destroyed buildings that the method marks *contradicted*. Expectation (directional, from development data, where it was 0 of 68): below 5%.
- Secondary estimates: the share of true claims decided at site level (*supported* or *contradicted*); the shares marked *area changed, site not confirmed* and *can't tell* (with reasons); the false-support rate in negative controls (controls marked *supported*); the same outcomes for mapped fires and floods.
- Expectation: site-level confirmation of single destroyed buildings will be uncommon at 10 m resolution (22% in development), most true claims coming out as *area changed*.

## Design plan

**Study type**
Observational study: evaluation of a fixed measurement method against independent reference records (no manipulation, no human participants).

**Blinding**
No blinding involving human participants. The method is fully automatic and frozen before scoring; reference labels come from UNOSAT and Copernicus EMS records by fixed rules, with no hand judgement. For the case series, annotators do not see the method's output before labelling.

**Study design**
One automatic method, fixed rules and thresholds (`config/thresholds.toml`, frozen with git tag `protocol-v1`), applied to:
1. *Main set:* buildings UNOSAT recorded as destroyed in Ukraine in 2022, each written as the claim "this building was destroyed between date A and date B"; site = 100 m circle.
2. *Negative controls:* (a) the same places and windows moved back one year (2021); (b) the same windows at places within 1 km of town centres in Poland, Slovakia, Hungary and Romania, none attacked.
3. *Secondary set:* areas burned or flooded, mapped by Copernicus EMS (2023–2026), with one-year-earlier controls.
4. *Case series:* physical parts of claims catalogued by EUvsDisinfo, labelled from independent records.
Each claim receives one verdict from the evidence of each usable source (site compared with 6–24 surrounding patches of the same size, plus the raw change), by the rules in protocol section 4.

**Randomization**
The main set was split by place: five place clusters (Kyiv west, Borodyanka, Chernihiv, Kharkiv, Mariupol) were drawn in a fixed random order (seed 20261210) into the held-out set until it held at least 40% of claims. Within clusters, buildings were drawn in seeded random order (seed 20261210), at least 500 m apart, up to 30 per cluster. Control towns abroad were assigned in seeded random order (seed 20261211).

## Sampling plan

**Existing data**
Registration prior to analysis of the data (held-out sets). The reference records (UNOSAT, Copernicus EMS) and satellite archives already exist. The held-out claim files were built and checksummed on 10 December 2026, but no satellite evidence has been computed or viewed for any held-out claim.

**Explanation of existing data**
- Development sets were analysed and used to set thresholds and to correct the method; every change is logged in `docs/logs.md` (repository commit history is public).
- Held-out files, unchanged since built: `data/claims/ukr_heldout.jsonl` (47 claims, SHA-256 82c0b5c641aaf4a65ecf1bb6b3bdc98643e3314b22f25e7c827a9b98baa09a08); `data/claims/ems_heldout.jsonl` (41 claims, SHA-256 8b27a57f3d227ff14a0e6443532097f226a8f27b6bbc384b9f38212da393dc9e). No evidence for them exists in the repository or its history.
- Prior exposure to disclose: (1) a worked example, the Mariupol Drama Theatre, was run before the split for the project's landing page; it is not a held-out claim, but its comparison area overlaps held-out Mariupol claims (nearest about 500 m away). (2) One case-series event (Kramatorsk dormitories, January 2023) was run before registration, after independent geolocation; the case series is descriptive and not part of the rates.

**Data collection procedures**
- Main set: UNOSAT structure-level damage assessments for Ukraine (activation CE20220223UKR, Humanitarian Data Exchange): 10,720 structures, 1,192 classed destroyed. Rules: destroyed; confidence very high or medium; image not from Sentinel-1/2/3 (all retained use WorldView-2/3, Pléiades or Kompsat-2); window from 24 February 2022 (or the previous UNOSAT image) to the first image showing it destroyed, at most 92 days. 1,185 structures passed; 115 sampled (Kyiv west 30, Chernihiv 30, Mariupol 30, Kharkiv 17, Borodyanka 8). Scripts: `scripts/harvest_unosat_ukraine.py`, `scripts/build_unosat_claims.py`.
- Secondary set: Copernicus EMS Rapid Mapping activations, fires and floods, March 2023–October 2026, excluding products made from Sentinel-1/2 imagery (`scripts/harvest_ems_claims.py`).
- Satellite evidence: Sentinel-1A radar (Microsoft Planetary Computer), Sentinel-2 L2A (Earth Search, Planetary Computer as fallback), NASA FIRMS for fires; run on GitHub Actions; evidence cached with fingerprints of claim and method version.
- Case series: EUvsDisinfo cases about the war since 24 February 2022 with a physical part, one claim per distinct event; labels from independent records (UNOSAT, UN, on-site reporting); geolocation recorded with sources and confidence.

**Sample size**
Main set held-out: 47 true claims (Mariupol 30, Kharkiv 17), plus 47 one-year-earlier controls and 47 same-dates controls abroad. Secondary held-out: 41 claims (10 floods, 31 fires) plus 41 controls. Development (already analysed): 68 + 136 controls (main), 42 + 42 controls (secondary).

**Sample size rationale**
Fixed by the available reference records and the sampling rules (spacing, per-cluster cap), not by a power analysis. With 47 held-out claims, a 95% Wilson interval around 0 of 47 runs from 0% to about 8%; around 2 of 47, from about 1% to 14%.

**Stopping rule**
None needed: all held-out claims are scored in one run. The held-out run is done once and never repeated; technical read failures are retried, and any still failing are reported as technical failures.

## Variables

**Manipulated variables**
None.

**Measured variables**
- Verdict per claim: *supported*, *area changed, site not confirmed*, *contradicted*, *can't tell* (with reason).
- Per source: site z-score (site vs. surrounding patches), raw change on a fixed scale, usability and reason if unusable (e.g. cloud, too few images, technical error).
- Reference label per claim: true / false / unresolved, with its source.

**Indices**
- False-contradiction rate = *contradicted* / all true claims (primary).
- Site-level coverage = (*supported* + *contradicted*) / all claims.
- Area-level change = (*supported* + *area changed*) / all claims.
- False-support rate = *supported* / all negative controls.

## Analysis plan

**Statistical models**
No models. Proportions with Wilson 95% intervals, for development and held-out separately; main set overall and by city (Kharkiv, Mariupol); secondary set overall and by hazard (fire, flood); each control set separately.

**Transformations**
None beyond the registered method: Sentinel-1 Welch t-statistics per orbit (Sentinel-1A only), 90th percentile over the site; Sentinel-2 change indices (dNBR for fires, water index for floods, mean band change otherwise); site z-scores against 6–24 same-size patches.

**Inference criteria**
No significance tests. Results are interpreted from estimates and intervals. Frozen thresholds (`config/thresholds.toml` at tag `protocol-v1`): z above 3 = site stands out; z below 1 = site quiet; at least two quiet sources needed to contradict; ceilings for *area changed*: Sentinel-1 3.3 (fires, floods) and 7.2 (destroyed buildings); Sentinel-2 0.27 (burn index), 0.25 (water index), 0.37 (destroyed buildings), 0.10 otherwise; FIRMS 3.0.

**Data exclusion**
By the registered claim rules only (protocol sections 2–3). Claims smaller than 400 m² or located less precisely than 5 km are reported as *can't tell* by rule, not excluded. Unresolved labels are reported but excluded from the true-claim rates.

**Missing data**
A source that cannot read a site (cloud, too few images, technical error) is marked unusable with its reason; the verdict uses the remaining sources; a claim with no usable source is *can't tell*. Technical failures are counted and reported separately from physical ones.

**Exploratory analysis**
Labelled as exploratory: comparisons between sources (e.g. radar alone vs. optical alone), separation of true claims from controls by each source's raw change (AUC), the radar year diagnostic (2021–2023), and the AlphaEarth embedding check (dropped for destroyed buildings on development data).

## Other

- Full plan: `docs/protocol.md` (draft v0.5); development results: `docs/results_dev.md`; change log and audit: `docs/logs.md`; performance log: `docs/performance.md`. Code and data: public GitHub repository (MIT code; claim files under the licences of their sources).
- Method changes made on development data before registration (all logged): AlphaEarth dropped for destroyed and untouched claims; radar restricted to Sentinel-1A after mixing Sentinel-1A and -1B was found to inflate 2022 change; ceilings for destroyed buildings set to the 90th percentile of the pooled development controls; a second control set (same dates abroad) added.
- AI use: the software, analyses and documents were prepared with the help of an AI assistant (Claude, Anthropic), under the author's direction; the author checked the results and is responsible for the content.
