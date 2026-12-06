# satellite-claim-check

**Claim in, satellite evidence and verdict out, including "can't tell from space".**

Someone says a bridge was destroyed, a village flooded, a base built or a plant left untouched. This library checks that kind of claim against free, open satellite data and returns one of three verdicts:

- **supported**: the satellites show the change the claim describes;
- **contradicted**: at least two independent sources show nothing happened there;
- **can't tell**: the data cannot decide (clouds, place too vague, object too small, too few images, sources disagree). This is expected to be the most common answer, and the library says why.

It is a triage tool for fact-checkers and analysts: it ranks what deserves a closer look and shows the before/after evidence. It does not replace human verification.

> **Status (December 2026):** engine and benchmark protocol in place; the benchmark claims are being collected. No accuracy figures yet. Findings will appear here first when they exist.

## What it can and cannot prove

| Can show | Cannot show |
|---|---|
| Large changes on the ground: destroyed buildings, burn scars, floods, new construction | Who did it, why, or how many people were hurt |
| That a large site looks unchanged in a time window | Small or brief things: a vehicle, one room, damage repaired within days |
| Through cloud, using radar (Sentinel-1) | Anything finer than about 10 m per pixel |

A "contradicted" verdict means the open data show no change of the claimed kind at that place and time. It is evidence, not proof that the claim is false.

## How it decides

1. **The claim** is a place (with how uncertain the location is), a time window and one of five change types: destroyed, burned, flooded, built, untouched.
2. **Four sources** look at the site and at a ring around it:
   - Sentinel-1 radar: before/after test of backscatter, in the style of the Pixel-Wise T-Test (Ballinger 2024); sees through cloud;
   - Sentinel-2 optical: burn, water or general change indices between cloud-free composites;
   - NASA FIRMS: active-fire detections compared with the same weeks in earlier years;
   - AlphaEarth Foundations embeddings: year-on-year change (annual, so year-level timing only).
3. **Each source** reports how unusual the site is compared with random patches of the same size from its surroundings, plus the raw size of the change.
4. **The verdict rules** are fixed in advance ([protocol](docs/protocol.md)). "Contradicted" needs two quiet sources, each quiet both relative to the surroundings and in absolute terms. This means a site in a city that was heavily hit all over is not wrongly cleared just because everything around it changed too.

The most harmful mistake is calling a true claim "contradicted"; the benchmark reports that rate first.

## Benchmark

Real claims with known outcomes, from three pools: debunked disinformation (EUvsDisinfo), mapped emergencies (Copernicus EMS, UNOSAT) and professional fact-checks. Claims about events before 2025 are used to set thresholds; claims about events from 2025 onwards are scored once, at the end. The full plan, including negative controls (same claim moved in place or in time), is in [docs/protocol.md](docs/protocol.md).

## Quick start (developers)

```bash
pip install -e ".[eo]"          # imagery access; core logic needs only numpy and pandas
satcheck gather data/claims/smoke.jsonl --sources alphaearth
satcheck score  data/claims/smoke.jsonl
```

Sentinel-1 and Sentinel-2 are read from public STAC catalogues (Microsoft Planetary Computer, Element 84 Earth Search) and FIRMS needs a free key (`FIRMS_MAP_KEY`). The `evidence` workflow runs these in GitHub Actions and opens a pull request with the cached results.

```
src/satcheck/
  claims.py      claim format, change types, which sources apply
  evidence/      sentinel1, sentinel2, firms, alphaearth
  stats.py       Welch t-test, same-size ring comparison, indices
  verdict.py     the fixed decision rules
  scoring.py     benchmark rates with 95% intervals
  controls.py    shifted-place and shifted-date negative controls
docs/protocol.md benchmark protocol (pre-registration style)
```

## Related work

- **SkyScraper** (Anderson et al. 2026, arXiv:2604.12772) finds news events that are visible in satellite imagery. This library instead judges claims, and says when it cannot.
- **Pixel-Wise T-Test** (Ballinger 2024, arXiv:2405.06323) and Dietrich et al. (2025, arXiv:2406.02506) map war damage from Sentinel-1; the radar test here follows the PWTT idea.
- [influence-ops-analytics](https://github.com/mvittorio-dev/influence-ops-analytics) (same author) studies the narratives and networks; this repo checks the physical claims inside them.

## Responsible use

Built to detect and explain influence operations, not to produce them. It works on places and events, never on individuals. Verdicts should be read with the evidence images and the "can't tell" reasons, and confirmed by people before publication.

## Data and licences

Code: MIT. Copernicus Sentinel-1 and Sentinel-2 data (free and open). NASA FIRMS (open). AlphaEarth Foundations Satellite Embedding dataset, CC BY 4.0: *"The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind."* EUvsDisinfo base list: Leite et al. 2024, Zenodo 10514307, CC BY 4.0. Claim texts are stored as short paraphrases with links to their sources.

AI assistance: developed with Claude (Anthropic), disclosed in commit trailers; the author is responsible for the content.
