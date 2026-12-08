# Satellite claim check: demonstration

*Generated 2026-12-08 with [satellite-claim-check](https://github.com/mvittorio-dev/satellite-claim-check).*

5 claims checked against free satellite data (Sentinel-1 radar, Sentinel-2 optical, NASA FIRMS fires, AlphaEarth yearly change). Claims the satellites contradict come first: they are the ones most worth a closer look. A verdict is evidence to weigh, not proof; confirm before publishing.

| Verdict | Claims |
|---|---|
| ✗ Contradicted | 0 |
| ✓ Supported | 3 |
| ◐ Area changed, site not confirmed | 1 |
| ? Can't tell | 1 |

> Thresholds are provisional until set on the benchmark. "Contradicted" means no change of the claimed kind is visible at 10 m in the open data; it does not prove the claim false. "Area changed" never confirms the specific site.

## ✓ The claimed change is visible at the site

### 1. Wildfire burned large areas of north Evia, Greece, from 3 August 2021

**✓ Supported. Far more fires were detected at the site than in the same weeks of earlier years (NASA FIRMS).**

38.8300, 23.3000 (within 5 km) · 2021-08-03 to 2021-08-13 · claimed: burned

[source](https://mapping.emergency.copernicus.eu/activations/EMSR527/) · known outcome: true — Copernicus EMS EMSR527 (activation 4 Aug 2021, event time 3 Aug 2021)

![Evidence pictures for smoke-evia-fire](figures/smoke-evia-fire.png)

| Source | Result | How unusual (z) | Raw change |
|---|---|---|---|
| fire detections (NASA FIRMS) | site stands out | 433.0 | 433 |
| optical images (Sentinel-2) | large change in the area | 0.7 | 0.863 |

### 2. The Donetsk Regional Academic Drama Theatre in Mariupol was destroyed by an air strike on 16 March 2022

**✓ Supported. In yearly change (AlphaEarth), the site changes more than the area around it.**

47.0960, 37.5487 (within 0.05 km) · 2022-03-16 · claimed: destroyed

[source](https://www.amnesty.org/en/documents/eur50/5713/2022/en/) · known outcome: true — Amnesty International, EUR 50/5713/2022 (coordinates from its satellite image caption)

![Evidence pictures for example-mariupol-theatre](figures/example-mariupol-theatre.png)

| Source | Result | How unusual (z) | Raw change |
|---|---|---|---|
| radar (Sentinel-1) | large change in the area | 0.0 | 8.19 |
| optical images (Sentinel-2) | quiet | 0.0 | 0.0447 |
| yearly change (AlphaEarth) | site stands out | 3.1 | 0.0728 |

### 3. Mariupol Drama Theatre destroyed in an air strike

**✓ Supported. In yearly change (AlphaEarth), the site changes more than the area around it.**

47.0960, 37.5487 (within 0.05 km) · 2022-03-16 · claimed: destroyed

known outcome: true — widely documented; smoke test only, not a benchmark claim

![Evidence pictures for smoke-mariupol-theatre](figures/smoke-mariupol-theatre.png)

| Source | Result | How unusual (z) | Raw change |
|---|---|---|---|
| radar (Sentinel-1) | large change in the area | 0.0 | 8.19 |
| optical images (Sentinel-2) | quiet | 0.0 | 0.0447 |
| yearly change (AlphaEarth) | site stands out | 3.1 | 0.0728 |

## ◐ The area changed; this site cannot be confirmed

### 4. The town of Oleshky was flooded after the Kakhovka dam breach on 6 June 2023

**◐ Area changed, site not confirmed. In radar (Sentinel-1), the wider area clearly changed, but the site does not stand out from its surroundings, so this specific place cannot be confirmed.**

46.6167, 32.7167 (within 1.5 km) · 2023-06-06 to 2023-06-10 · claimed: flooded

[source](https://en.wikipedia.org/wiki/Destruction_of_the_Kakhovka_Dam) · known outcome: true — Widely reported; town described as almost completely flooded

![Evidence pictures for example-oleshky-flood](figures/example-oleshky-flood.png)

| Source | Result | How unusual (z) | Raw change |
|---|---|---|---|
| radar (Sentinel-1) | large change in the area | -0.8 | 3.81 |
| optical images (Sentinel-2) | not usable |  | cloud over site |

## ? Free satellite data cannot decide

### 5. A single vehicle was destroyed outside the theatre on 16 March 2022 (illustrative claim)

**? Can't tell. The object is too small for free 10 m satellite images.**

47.0960, 37.5487 (within 0.05 km) · 2022-03-16 · claimed: destroyed

![Evidence pictures for example-single-vehicle](figures/example-single-vehicle.png)

| Source | Result | How unusual (z) | Raw change |
|---|---|---|---|
| radar (Sentinel-1) | large change in the area | 0.0 | 8.19 |
| optical images (Sentinel-2) | quiet | 0.0 | 0.0447 |
| yearly change (AlphaEarth) | site stands out | 3.1 | 0.0728 |

---

How to read this: *z* says how far the site stands out from same-size patches around it (for fires: from the same weeks of earlier years); above 3 = stands out. *Raw change* is the size of the change on each source's own scale. Method: [protocol](https://github.com/mvittorio-dev/satellite-claim-check/blob/main/docs/protocol.md). Contains modified Copernicus Sentinel data; NASA FIRMS; AlphaEarth Foundations embeddings by Google and Google DeepMind (CC BY 4.0).
