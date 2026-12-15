# satellite-claim-check

**Someone says a building was destroyed, a town flooded or a base built. Can free satellite data confirm it, contradict it, or not tell?**

This library takes a claim about a physical event at a place and time, looks at four sources of open satellite data, and returns one of four verdicts, each with the pictures and a one-sentence reason:

| Verdict | Meaning |
|---|---|
| **Supported** | the claimed place stands out from its surroundings in the way the claim describes |
| **Area changed, site not confirmed** | the wider area clearly changed (a city under bombardment, a region-wide flood), but this specific place does not stand out, so it cannot be confirmed on its own |
| **Contradicted** | at least two independent sources show nothing happened there, both compared with the surroundings and in absolute terms |
| **Can't tell** | the open data cannot decide, and the reason is given: clouds, place too vague, object too small, too few images, sources disagree |

It is a triage tool for fact-checkers, analysts and researchers. It ranks claims worth a closer look and shows the pictures. It does not replace human verification.

> **Status, December 2026.** The engine works end to end on real imagery (examples below). Thresholds were set on development data ([results](docs/results_dev.md)); the method is about to be frozen and registered, and only then tested once on held-out claims. There are no final accuracy figures yet.

---

## For fact-checkers: the triage report

Give the tool a list of claims and it writes a ranked report: claims the satellites **contradict** come first (the ones most worth checking), then supported, then "area changed", then "can't tell". Each claim gets its before/after pictures, a change map, a one-sentence reason and a table of what each source saw.

**[See the example report](reports/demo/report.md)** (four claims: a destroyed theatre, a flooded town, a wildfire and an object too small to see). The same report as one self-contained file to download and share: [report.html](reports/demo/report.html).

```bash
satcheck report my_claims.jsonl --out reports/my-check --draw
```

## A real case: the Mariupol Drama Theatre

**The claim.** On 16 March 2022 an air strike destroyed the Donetsk Regional Academic Drama Theatre in Mariupol, Ukraine, where hundreds of civilians were sheltering. Amnesty International documented the attack ([report EUR 50/5713/2022](https://www.amnesty.org/en/documents/eur50/5713/2022/en/)). In the tool, the claim is one line: a point (47.0960 N, 37.5487 E, from Amnesty's satellite image caption), a date, the type *destroyed* and an approximate building size.

![Mariupol Drama Theatre: Sentinel-2 before and after, Sentinel-1A radar change, AlphaEarth year-on-year change (reference only)](docs/img/example-mariupol-theatre.png)

**What each panel shows**

1. **Before, 14 November 2021** (Sentinel-2, 10 m pixels). The theatre's red roof is visible inside the orange circle.
2. **After, 19 March 2022**, three days after the strike. The roof is gone.
3. **Radar change** (Sentinel-1, before vs after). Darker blue means a bigger change in the radar echo. The whole city is dark: Mariupol was under siege and damaged everywhere, so the theatre does **not** stand out from the patches around it (dashed circles).
4. **Year-on-year change** (AlphaEarth embeddings, 2021 to 2022). Shown for reference only: AlphaEarth is no longer used for destroyed buildings, because on 68 test buildings it did not tell destroyed houses from normal year-to-year change ([check](docs/alphaearth_check.md)). Here the theatre, a large building, does stand out.

**Verdict: area changed, site not confirmed.** The radar change at the site is large (7.3, above the 7.2 ceiling set on peaceful places), but the site does not stand out from the patches around it (z = 0.2; z measures how many "typical spreads" the site sits above its neighbours), because the whole city was damaged. The optical change index over the 100 m circle is small (0.045): the lost roof is clear to the eye but covers only part of the circle. So the tool reports that the area clearly changed without claiming it can single out the theatre.

**Why this case matters.** A tool that only asked "does the site look different from its neighbours?" would see the radar panel and conclude *nothing special happened here*. In a city destroyed everywhere, it could then "contradict" a true claim. That is the most harmful mistake this tool can make, so the rules forbid it: a *contradicted* verdict needs every source to be quiet both relative to the surroundings **and** in absolute terms. Here the raw radar change is large, so contradiction is impossible.

## A second case: the Kakhovka dam flood

**The claim.** After the Kakhovka dam was breached on 6 June 2023, the town of Oleshky (Kherson region) was almost completely flooded.

![Oleshky: Sentinel-2 before and after the Kakhovka dam breach, and Sentinel-1A radar change](docs/img/example-oleshky-flood.png)

**What each panel shows**

1. **Before, 3 June 2023**: the town (orange circle), green fields and the river plain.
2. **After, 18 June 2023**, the first mostly cloud-free image: dark, waterlogged ground south of the town and across the plain. Clouds hid the peak of the flood from optical satellites.
3. **Radar change** in the first days after the breach (one pass on each of four tracks), compared with each pixel's own history over the previous year. Change shows up across the whole plain and inside the town.

**Verdict: area changed, site not confirmed.** The radar change is large (3.8 on the scale where 3.3 is the usual damage threshold), but the town changed about as much as the flooded land around it, and the optical view was 41% cloud. So the tool confirms a flood across the area without claiming it can single out the town.

**What this case teaches.**
- *Floods look different in towns.* Open water darkens radar, but flooded streets often brighten it, because the signal bounces off the water and then off walls. The tool counts radar change in both directions for flood claims. A darkening-only test, tried first, saw nothing in the town.
- *A big event can swallow the site.* When everything around a place changed, the honest answer is about the area, not the place. Reporting it as "supported" would let a false claim about one spot ride on a real disaster nearby.

## A third case: too small to see

**The claim** (illustrative). "A single vehicle was destroyed outside the theatre on 16 March 2022."

**Verdict: can't tell (below resolution).** A car covers about 15 m², a fraction of one 10 m pixel. The tool stops before looking at any imagery. It never "confirms" or "contradicts" something free satellites cannot resolve.

---

## What it can and cannot show

| Can show | Cannot show |
|---|---|
| Large changes on the ground: destroyed buildings, burn scars, floods, new construction | Who did it, why, or how many people were hurt |
| That a large site looks unchanged in a time window | Small or brief things: a vehicle, one room, damage repaired within days |
| Changes under cloud, using radar (Sentinel-1) | Anything much finer than 10 m per pixel |
| The same check for anyone, anywhere, with free data | A legal finding. A verdict is evidence to weigh, not proof |

A *contradicted* verdict means the open data show no change of the claimed kind at that place and time. It does not prove the claim false.

## How it decides

1. **The claim** is a place (with how uncertain the location is), a time window and one of five change types: *destroyed*, *burned*, *flooded*, *built*, *untouched*.
2. **Four open sources** look at the site:

   | Source | What it measures | Strength | Limit |
   |---|---|---|---|
   | Sentinel-1 radar | change in radar echo, before vs after (in the style of the Pixel-Wise T-Test, Ballinger 2025); Sentinel-1A only, so every year is compared the same way | sees through cloud and at night | noisy; one pass every 12 days per track |
   | Sentinel-2 optical | burn, water or colour change between cloud-free images | easy to read, 10 m | blocked by cloud |
   | NASA FIRMS | satellite fire detections vs the same weeks in earlier years (archive, or near-real-time for recent months) | daily | fires only |
   | AlphaEarth Foundations | how much the yearly "fingerprint" of each 10 m pixel changed (used for new construction only) | sums up a whole year of imagery | annual: no date within the year; does not see single destroyed buildings |

3. **Fair comparison.** Each source compares the claimed site with 6 to 24 patches of the same size and shape around it (the dashed circles). Whole patches are used, not scattered pixels, because real landscapes are patchy. In simulations, the scattered-pixel shortcut overstated how unusual a site was by a factor of 6 to 16.
4. **Fixed rules** turn the evidence into a verdict ([protocol, section 4](docs/protocol.md)). They are set on past events and frozen before the final test. Two rules matter most in practice:
   - a large change across a whole area is reported as *area changed, site not confirmed*, never as proof about one building in it;
   - floods count radar change in both directions, because flooded streets often brighten radar instead of darkening it.

Example output for a list of claims:

```
mariupol-theatre: Area changed, site not confirmed. In radar (Sentinel-1), the wider area clearly changed, but the site does not stand out from its surroundings, so this specific place cannot be confirmed.
evia-fire:        Supported. Far more fires were detected at the site than in the same weeks of earlier years (NASA FIRMS).
single-vehicle:   Can't tell. The object is too small for free 10 m satellite images.
```

## Test it yourself: where to find claims

Good test claims have a **named place**, a **date or short window**, a **physical change** visible from above (at least the size of a large building or a field), and an **independent source** for whether it happened.

| Source | What you get | Good for | Notes |
|---|---|---|---|
| [EUvsDisinfo database](https://euvsdisinfo.eu/disinformation-cases/) | debunked pro-Kremlin claims since 2015, with the disproof | false claims, and true events wrapped in false stories | The research file by Leite et al. (2024, [Zenodo 10514307](https://zenodo.org/records/10514307), CC BY 4.0) lists cases to July 2023; this repo screens it with `scripts/screen_euvsdisinfo.py`. Label only the physical part: "they shelled their own town" still means the town was shelled. |
| [Copernicus EMS Rapid Mapping](https://mapping.emergency.copernicus.eu/) | floods, fires, earthquakes and storms mapped by the EU service, with dates and outlines; public [activations API](https://mapping.emergency.copernicus.eu/about/how-to-harvest-cems-mapping-data/) | true events with mapped extent | Many flood maps are themselves made from Sentinel-1 or Sentinel-2. Note the source imagery; such claims are not independent tests. |
| [UNOSAT on HDX](https://data.humdata.org/organization/unosat) | UN damage assessments and flood extents | true events, often building by building | Mostly from very high resolution imagery; check each product's source. |
| [Google Fact Check Explorer](https://toolbox.google.com/factcheck/explorer) and the [Claim Search API](https://developers.google.com/fact-check/tools/api) | professional fact-checks in many languages | real-world claims with verdicts | API needs a free key. Keep claims whose verdict rests on evidence other than the same satellite data. |
| [SkyScraper](https://source.coop/planet/skyscraper) (Anderson et al. 2026) | about 5,000 image series of news events (PlanetScope, Sentinel-2) | events known to be visible from space | CC BY-NC 4.0 (non-commercial). Visibility is not truth: use as positives, not as a truth label. |
| Investigations by [Amnesty International's Evidence Lab](https://citizenevidence.org/), [Bellingcat](https://www.bellingcat.com/) and newsrooms | well-documented single events with exact places and times | careful test cases | Cite the investigation; copy coordinates only from the source. |

### Writing a claim

One claim per line in a [JSON Lines](https://jsonlines.org/) file:

```json
{"claim_id": "oleshky-flood", "text": "Oleshky flooded after the Kakhovka dam breach",
 "change": "flooded", "lat": 46.6167, "lon": 32.7167, "radius_km": 1.5,
 "start": "2023-06-06", "end": "2023-06-10", "object_m2": null,
 "truth": "true", "truth_source": "widely reported", "source_url": "https://...",
 "pool": "true_event"}
```

- `radius_km`: how uncertain the place is (a town: 1–2 km; a known building: 0.05). Above 5 km the verdict is *can't tell*.
- `object_m2`: size of the thing claimed, if known. Under 400 m² the verdict is *can't tell*.
- `start`, `end`: at most 31 days apart.

## Quick start (developers)

```bash
pip install -e ".[eo]"            # imagery access; the core needs only numpy and pandas
satcheck gather data/claims/examples.jsonl --sources alphaearth
satcheck score  data/claims/examples.jsonl
```

Sentinel-1 and Sentinel-2 come from public catalogues (Microsoft Planetary Computer and Element 84 Earth Search). FIRMS needs a free key in `FIRMS_MAP_KEY`. In this repository the GitHub Actions workflows do the downloading:

- `evidence`: gathers evidence for a claims file and opens a pull request with the results;
- `report`: gathers evidence for claims files, draws the pictures and writes a triage report;
- `figures`: redraws the pictures on this page;
- `probe`: checks that every data source answers.

```
src/satcheck/
  claims.py      claim format, change types, which sources apply
  evidence/      sentinel1, sentinel2, firms, alphaearth
  stats.py       radar test, patch comparison, indices
  verdict.py     the fixed decision rules
  report.py      ranked triage report (Markdown + self-contained HTML)
  figures.py     before/after pictures and change maps
  scoring.py     benchmark rates with 95% intervals
  controls.py    shifted-place and shifted-date negative controls
docs/protocol.md benchmark protocol (pre-registration style)
docs/logs.md     data provenance, checks, and every change to the method
docs/performance.md  run times on free runners, compute problems and fixes
```

## Learning with this repo

If you are studying open-source verification, this repo doubles as a course module: what makes a claim checkable, fair comparison with the surroundings, why "contradicted" is deliberately hard to reach, and how to measure a tool honestly with small numbers. The questions and exercises are in [LEARNING.md](LEARNING.md), with answer sketches you can open after trying them. Corrections and better answers are welcome.

## Related work

- **SkyScraper** (Anderson et al. 2026, [arXiv:2604.12772](https://arxiv.org/abs/2604.12772)) finds news events visible in satellite imagery. This library instead judges claims, and says when it cannot.
- **Pixel-Wise T-Test** (Ballinger 2025, Remote Sensing of Environment, [doi:10.1016/j.rse.2025.115025](https://doi.org/10.1016/j.rse.2025.115025); preprint [arXiv:2405.06323](https://arxiv.org/abs/2405.06323)) and Dietrich et al. (2025, [arXiv:2406.02506](https://arxiv.org/abs/2406.02506)) map war damage from Sentinel-1; the radar test here follows the PWTT idea.
- [influence-ops-analytics](https://github.com/mvittorio-dev/influence-ops-analytics) (same author) studies the narratives and networks behind influence operations; this repository checks the physical claims inside them.

## Responsible use

Built to detect and explain influence operations, not to produce them. It works on places and events, never on individuals. Verdicts should be read with the pictures and the *can't tell* reasons, and confirmed by people before anything is published. The examples above concern events in which people were killed; they are used because they are well documented, not to make a point about them.

## Data and licences

Code: MIT. Contains modified Copernicus Sentinel data (free and open). NASA FIRMS (open). AlphaEarth Foundations Satellite Embedding dataset, CC BY 4.0: *"The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind."* EUvsDisinfo research list: Leite et al. 2024, CC BY 4.0. Claim texts are stored as short paraphrases with links to their sources.

AI assistance: developed with Claude (Anthropic), disclosed in commit trailers; the author is responsible for the content.
