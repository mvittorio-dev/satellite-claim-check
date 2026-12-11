# Case series: physical claims from pro-Kremlin disinformation (running record)

Reported claim by claim, not as rates (protocol section 2.3). Each claim's physical part only; who did it, and casualty figures, cannot be seen from space. Engine and thresholds as in `config/thresholds.toml` at the time of the run.

## 1. Kramatorsk dormitories, 8 January 2023 (verified false)

**Claim.** Russian Ministry of Defence, 8 January 2023: a "retaliation" strike hit two "temporary deployment points" in Kramatorsk, dormitories No. 28 and No. 47, killing more than 600 Ukrainian soldiers (EUvsDisinfo, case of 8 January 2023).
**Independent record.** Reporters on site the same day (Reuters, YLE, La Repubblica): neither dormitory destroyed; No. 28 entirely intact with a crater about 50 m away near garages; No. 47 with some windows broken and a large crater in the courtyard; the nearby college's windows smashed.
**Geolocation.** By Michele Vittorio from the TV5Monde video, Reuters and posted photos, checked against OpenStreetMap building names (`data/screening/kramatorsk_geolocation.csv`). The two sites were first swapped and corrected from the photos. Sites centred on the dormitories; both craters lie inside the 100 m circles.
**Claims run.** `data/claims/case_kramatorsk.jsonl` (type `destroyed`, window 7–8 January 2023, truth false). The tool was run only after the geolocation was complete.

| Dormitory | Verdict | Radar (Sentinel-1A) | Optical (Sentinel-2) |
|---|---|---|---|
| No. 28 | Can't tell | site z −0.75, change 5.51: within the peacetime range | site z −0.78, change 0.055: no unusual change |
| No. 47 | Can't tell | site z 0.31, change 6.73: within the peacetime range | site z −1.27, change 0.053: no unusual change |

**Reading.**
- The tool did **not support** the false claim at either dormitory: no source showed the site standing out or large change in the area.
- It also did **not contradict** it. Radar change in a town never falls to the "quiet" level, so the tool cannot say "nothing happened"; and indeed something did happen (missile craters inside both sites, broken windows), which is below what free 10 m imagery resolves.
- For a fact-checker the useful output is the per-source line: two independent open sources saw nothing that would distinguish these sites from places where nothing happened, which is consistent with the on-site reporting and inconsistent with the destruction of two large buildings, but is not proof on its own.
