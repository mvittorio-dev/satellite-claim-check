# OSF Preregistration: text for each field

Registered on 15 December 2026, 16:41 UTC: https://doi.org/10.17605/OSF.IO/FGKMY. The registered text is the record; this file is the working copy.

Prepared 15 December 2026 for the OSF Preregistration form. Copy each block into the matching field. If a field allows files, attach `docs/protocol.md` (version 1.0). If this text and the protocol differ, the protocol applies. For the journal (double-blind review), share the registration through an anonymised view-only link.

Fixed version of the protocol and code:
https://github.com/mvittorio-dev/satellite-claim-check/tree/483d69f1aa45016e726335133ff4c273f44cfae6

---

## Registration metadata

**Title**
Checking physical claims in war reporting with open satellite data: a preregistered test on destroyed buildings in Ukraine

**Description**
Claims about the war in Ukraine often depend on a physical fact: a building was destroyed, or it was not. This study tests whether free satellite data can check such claims without causing harm. An open-source method compares Sentinel-1 radar and Sentinel-2 optical images of the claimed site with its surroundings. It returns one of four verdicts: supported; area changed, site not confirmed; contradicted; can't tell. Buildings recorded as destroyed by the UN Satellite Centre (UNOSAT) in 2022 are the true claims. The same places one year earlier, and the same dates in towns outside the war zone, are the controls. The main outcome is the share of real destruction marked contradicted, because that error would support denial propaganda. Rules and thresholds were set on the Kyiv region and Chernihiv and will be tested once on Kharkiv and Mariupol. A small case series checks physical claims from pro-Kremlin disinformation catalogued by EUvsDisinfo. Protocol and code: https://github.com/mvittorio-dev/satellite-claim-check/tree/483d69f1aa45016e726335133ff4c273f44cfae6

**License:** CC-BY 4.0.
**Subjects:** Geographic Information Sciences (or Remote Sensing); Journalism Studies (or Communication); International Relations (or Peace and Conflict Studies).
**Tags:** satellite imagery, Sentinel-1, Sentinel-2, disinformation, fact-checking, OSINT, Ukraine, war damage, UNOSAT, preregistration, verification

---

## Study information

**Hypotheses**
The study is descriptive. It estimates rates with 95% intervals and tests no causal hypothesis.

Primary estimate: the false-contradiction rate, i.e. the share of true held-out claims of destroyed buildings that the method marks contradicted. Expected below 5% (0 of 68 in the development set).

Secondary estimates:
- the share of true claims decided at site level (supported or contradicted);
- the shares marked "area changed, site not confirmed" and "can't tell", with reasons;
- the false-support rate in the negative controls (controls marked supported);
- the same outcomes for fires and floods mapped by Copernicus EMS.

Expected: the method will rarely single out one destroyed building at 10 m (15 of 68 in development). Most true claims will be marked "area changed, site not confirmed".

## Design plan

**Study type**
Observational. A fixed method is compared with independent reference records. No intervention, no human participants.

**Blinding**
No participants to blind. The method runs automatically and is frozen before the test. Reference labels come from UNOSAT and Copernicus EMS records by fixed rules, with no hand judgement. In the case series, annotators label each claim before seeing the method's output.

**Study design**
One method, with rules and thresholds fixed in `config/thresholds.toml` (git tag `protocol-v1`), is applied to:
1. Main set: buildings recorded as destroyed by UNOSAT in Ukraine in 2022. Each becomes the claim "this building was destroyed between date A and date B". The site is a 100 m circle.
2. Negative controls: (a) the same places and windows one year earlier (2021); (b) the same windows at places within 1 km of town centres in Poland, Slovakia, Hungary and Romania, none of them attacked.
3. Secondary set: areas burned or flooded and mapped by Copernicus EMS, 2023–2026, with one-year-earlier controls.
4. Case series: the physical part of claims catalogued by EUvsDisinfo, labelled from independent records.

For each source, the site is compared with 6–24 surrounding patches of the same size, and the raw change is recorded. The verdict follows the rules in section 4 of the protocol.

**Randomization**
The main set was split by place. Five clusters (Kyiv west, Borodyanka, Chernihiv, Kharkiv, Mariupol) were drawn in a fixed random order (seed 20261210) into the held-out set until it held at least 40% of the claims. Within each cluster, buildings were drawn in a fixed random order (same seed), at least 500 m apart, up to 30 per cluster. Control towns abroad were assigned in a fixed random order (seed 20261211).

## Sampling plan

**Existing data**
Registration before analysis of the held-out data. The UNOSAT and EMS records and the satellite archives already exist. The held-out claim files were built and checksummed on 10 December 2026. No satellite evidence has been computed or looked at for any held-out claim.

**Explanation of existing data**
The development sets were analysed and used to set thresholds and correct the method. Every change is logged in `docs/logs.md`, and the repository history is public.

Held-out files, unchanged since they were built:
- `data/claims/ukr_heldout.jsonl`: 47 claims, SHA-256 82c0b5c641aaf4a65ecf1bb6b3bdc98643e3314b22f25e7c827a9b98baa09a08
- `data/claims/ems_heldout.jsonl`: 41 claims, SHA-256 8b27a57f3d227ff14a0e6443532097f226a8f27b6bbc384b9f38212da393dc9e

No evidence for these claims exists in the repository or its history.

Prior exposure:
1. The Mariupol Drama Theatre was run as a worked example before the split. It is not a held-out claim, but its comparison area overlaps held-out Mariupol claims (the nearest is about 500 m away).
2. One case-series event, the Kramatorsk dormitories (January 2023), was run before registration, after independent geolocation. The case series is reported case by case and is not part of the rates.

**Data collection procedures**
Main set: UNOSAT building-level damage assessments for Ukraine (activation CE20220223UKR, Humanitarian Data Exchange), 10,720 structures, 1,192 classed destroyed. Rules:
- classed destroyed;
- confidence very high or medium;
- image not from Sentinel-1, -2 or -3 (all retained buildings were assessed on WorldView-2/3, Pléiades or Kompsat-2 images);
- window from 24 February 2022, or the previous UNOSAT image, to the first image showing the building destroyed; at most 92 days.

1,185 structures met the rules. 115 were sampled: Kyiv west 30, Chernihiv 30, Mariupol 30, Kharkiv 17, Borodyanka 8. Scripts: `scripts/harvest_unosat_ukraine.py`, `scripts/build_unosat_claims.py`.

Secondary set: Copernicus EMS Rapid Mapping activations for fires and floods, March 2023 to October 2026, excluding maps made from Sentinel-1 or -2 images (`scripts/harvest_ems_claims.py`).

Satellite evidence: Sentinel-1A radar (Microsoft Planetary Computer), Sentinel-2 L2A (Earth Search, with Planetary Computer as fallback) and NASA FIRMS for fires. Runs on GitHub Actions. Evidence is cached with a fingerprint of the claim and the method version.

Case series: EUvsDisinfo cases about the war since 24 February 2022 with a physical part, one claim per event. Labels come from independent records (UNOSAT, UN, on-site reporting). Geolocation is recorded with sources and confidence.

**Sample size**
Main set, held out: 47 true claims (Mariupol 30, Kharkiv 17), 47 one-year-earlier controls and 47 same-date controls abroad. Secondary set, held out: 41 claims (10 floods, 31 fires) and 41 controls. Development, already analysed: 68 claims and 136 controls (main); 42 claims and 42 controls (secondary).

**Sample size rationale**
Set by the available records and the sampling rules (spacing and the cap per cluster), not by a power analysis. With 47 held-out claims, the 95% Wilson interval for 0 of 47 runs from 0% to about 8%, and for 2 of 47 from about 1% to 14%.

**Stopping rule**
Not needed. All held-out claims are scored in one run, once. Technical read failures are retried; any that still fail are reported as technical failures.

## Variables

**Manipulated variables**
None.

**Measured variables**
- Verdict for each claim: supported; area changed, site not confirmed; contradicted; can't tell (with the reason).
- For each source: the site z-score (site compared with the surrounding patches), the raw change on a fixed scale, and whether the source could be used (if not, why: cloud, too few images, technical error).
- Reference label for each claim: true, false or unresolved, with its source.

**Indices**
- False-contradiction rate = contradicted / all true claims (primary).
- Site-level coverage = (supported + contradicted) / all claims.
- Change at or around the site = (supported + area changed) / all claims.
- False-support rate = supported / all negative controls.

## Analysis plan

**Statistical models**
None. Proportions with Wilson 95% intervals, reported separately for development and held-out data: the main set overall and by city (Kharkiv, Mariupol); the secondary set overall and by hazard (fire, flood); each control set separately.

**Transformations**
Only those in the registered method: Sentinel-1 Welch t-statistics per orbit (Sentinel-1A only), 90th percentile over the site; Sentinel-2 change indices (dNBR for fires, a water index for floods, mean band change otherwise); site z-scores against 6–24 patches of the same size.

**Inference criteria**
No significance tests. Results are read from estimates and intervals. Thresholds frozen in `config/thresholds.toml` at tag `protocol-v1`:
- z above 3: the site stands out; z below 1: the site is quiet;
- at least two quiet sources are needed to contradict a claim;
- "area changed" ceilings: Sentinel-1 3.3 (fires, floods) and 7.2 (destroyed buildings); Sentinel-2 0.27 (burn index), 0.25 (water index), 0.37 (destroyed buildings), 0.10 otherwise; FIRMS 3.0.

**Data exclusion**
Only by the registered claim rules (protocol sections 2 and 3). Claims smaller than 400 m², or located less precisely than 5 km, are marked "can't tell" by rule rather than dropped. Claims with unresolved labels are reported but left out of the true-claim rates.

**Missing data**
A source that cannot read a site (cloud, too few images, technical error) is marked unusable, with the reason. The verdict uses the other sources. A claim with no usable source is "can't tell". Technical failures are counted separately from physical ones.

**Exploratory analysis**
Labelled as exploratory:
- comparisons between sources (radar alone, optical alone);
- how well each source's raw change separates true claims from controls (AUC);
- the radar year diagnostic (2021–2023);
- the AlphaEarth embedding check (dropped for destroyed buildings on development data).

## Other

Documents in the repository: full plan `docs/protocol.md` (version 1.0); development results `docs/results_dev.md`; change log and audit `docs/logs.md`; performance log `docs/performance.md`. Code is MIT-licensed; claim files keep the licences of their sources.

Changes made on development data before registration (all logged):
- AlphaEarth dropped for destroyed and untouched claims;
- radar limited to Sentinel-1A, after mixing Sentinel-1A and -1B was found to inflate change in 2022;
- "area changed" ceilings for destroyed buildings set to the 90th percentile of the pooled development controls;
- a second control set added (same dates, towns outside the war zone).

AI use: the software, analyses and documents were prepared with an AI assistant (Claude, Anthropic) under the author's direction. The author checked the results and is responsible for the content.
