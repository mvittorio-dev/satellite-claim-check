# Learning with satellite-claim-check

These are the questions and exercises I use when teaching with this repo. They are meant for students, but anyone learning open-source verification with satellite data is welcome to use them. Each question points to the code where the idea lives. The answer sketches are short and deliberately incomplete: try first, then open them. If you find a better answer or a mistake, please open an issue or a pull request.

**Before you start:** `pip install -e .`. The core needs only numpy and pandas, and the exercises below run offline. Read the three cases in the [README](README.md) (Mariupol theatre, Oleshky flood, a single vehicle) and the [protocol](docs/protocol.md) first.

**Levels:** ● foundations · ●● working with the code · ●●● open-ended

---

## 1. What free satellites can and cannot tell you

### 1.1 ● What makes a claim checkable with open satellite data?

*Look at:* `Claim` and the constants in [`src/satcheck/claims.py`](src/satcheck/claims.py), and the [writing a claim](README.md#writing-a-claim) section.

<details><summary>Answer sketch</summary>

A claim is checkable if it has:

- **A place**, with an honest uncertainty. A known building is about 50 m, a town 1-2 km. Beyond 5 km the tool says *can't tell*: the "site" would be a whole district.
- **A short time window** (at most 31 days), so before and after images bracket the event.
- **A physical change visible from above** (destroyed, burned, flooded, built, or untouched), at least about the size of a large building or a field. Below about 400 m², four Sentinel-2 pixels, the tool stops before looking.
- **An independent source for the truth**, if it is to be used for testing.

What it can never show: who did it, why, or how many people were hurt.
</details>

### 1.2 ● Which source fits which claim?

*Look at:* `APPLICABLE` in `claims.py` and the sources table in the README.

For each claim type, explain why these sources are used:

- *burned:* FIRMS and Sentinel-2;
- *flooded:* Sentinel-1 and Sentinel-2;
- *destroyed:* Sentinel-1 and Sentinel-2;
- *built:* Sentinel-1, Sentinel-2 and AlphaEarth.

Why is AlphaEarth not used for floods or fires? (Hint: it gives one summary per year.) And why was it dropped for destroyed buildings? (Hint: read `docs/alphaearth_check.md`.)

---

## 2. Fair comparison

### 2.1 ●● Why compare the site with patches around it, and not with scattered pixels?

*Look at:* `site_z()` in [`stats.py`](src/satcheck/stats.py) and [`geometry.py`](src/satcheck/geometry.py).

<details><summary>Answer sketch</summary>

- **The question is relative.** Is the claimed place unusual compared with places like it nearby, seen by the same satellite on the same dates? That controls for season, weather, sensor noise and regional events.
- **Whole patches, not scattered pixels.** Real landscapes are patchy: a field, a car park, a river bank. A site disc covers many correlated pixels, so its summary varies far less than single pixels do. Comparing the site's summary with single pixels underestimates the natural spread between patches and makes almost any site look unusual. The README reports this shortcut overstated how unusual a site was by a factor of 6 to 16 in simulations.
- **The site summary** is a high percentile (the 90th) of the per-pixel change, so a destroyed building inside a larger circle is not averaged away.
</details>

### 2.2 ●●● Build your own simulation

Make a synthetic change map with spatially correlated noise (smooth random noise, as in other repos of this portfolio). Place a site disc and 12 comparison discs. Compare:

- the z from `site_z()`;
- a z computed against all individual pixels outside the site.

Vary the correlation length of the noise. When does the pixel shortcut start to mislead, and by how much?

---

## 3. The decision rules

### 3.1 ● Why is "contradicted" so much harder to reach than "supported"?

*Look at:* `decide()` and `_quiet()` in [`verdict.py`](src/satcheck/verdict.py), and the Mariupol and Oleshky cases.

<details><summary>Answer sketch</summary>

- **The errors are not equal.** Wrongly "contradicting" a true atrocity is the most harmful mistake the tool can make: it hands a talking point to whoever wants the event denied. A wrong "can't tell" costs much less.
- **Two safeguards:**
  - *Contradicted* needs at least two independent sources, each quiet *relative to the surroundings and on an absolute scale*. In a city damaged everywhere (Mariupol), the site does not stand out from its neighbours, but the absolute change is large, so the radar is not "quiet".
  - An *opposite* signal (less water after a claimed flood) needs the raw signal to go the other way too. It never contradicts on its own: the water may already have receded.
- **Area-wide change is not proof about one place.** When the raw change is large but the site does not stand out, the verdict is *area changed, site not confirmed*, never *supported*. Otherwise a false claim about one building could ride on real destruction around it.
- **Know the blind spots.** In Oleshky, flooded streets did not darken the radar (the signal bounces off water and walls), so a darkening-only test saw nothing. The tool now counts radar change in both directions for floods.
</details>

### 3.2 ●● Play with the rules

```python
from satcheck.claims import Claim
from satcheck.verdict import Evidence, decide

c = Claim("x", "a building was destroyed", "destroyed", 47.1, 37.5, 0.1, "2022-03-10", "2022-03-20")
cases = {
    "damage everywhere": [Evidence("sentinel1", z=0.4, absolute=6.0, usable=True),
                          Evidence("sentinel2", z=0.5, absolute=0.4, usable=True)],
    "truly quiet x2":    [Evidence("sentinel1", z=0.4, absolute=1.5, usable=True),
                          Evidence("sentinel2", z=0.5, absolute=0.02, usable=True)],
    "one quiet, cloud":  [Evidence("sentinel1", z=0.4, absolute=1.5, usable=True),
                          Evidence("sentinel2", usable=False, reason="cloud")],
    "one clear":         [Evidence("sentinel1", z=0.4, absolute=6.0, usable=True),
                          Evidence("sentinel2", z=3.1, absolute=0.4, usable=True)],
}
for name, ev in cases.items():
    r = decide(c, ev)
    print(name, r.verdict.value, r.reason)
```

You should get, in order: *area changed, site not confirmed* (large raw change everywhere, but the site does not stand out), *contradicted* (quiet in both sources), *can't tell* (only one quiet source) and *supported* (the site stands out in Sentinel-2).

1. Explain each result from the code.
2. Change the claim type to `"untouched"` and run "truly quiet x2" again: the verdict becomes *supported*. Why?
3. Create a case where the sources disagree. What does the tool answer, and is that the right answer?

### 3.3 ●● Thresholds are frozen before the test

*Look at:* [`config/thresholds.toml`](config/thresholds.toml) and [docs/protocol.md](docs/protocol.md).

Why are the thresholds tuned on a development set and then frozen before the held-out claims are scored? What would go wrong if you adjusted them after seeing the held-out results? Compare this with pre-registration in medical trials.

---

## 4. Measuring how well it works

### 4.1 ●● Small numbers need intervals

*Look at:* `wilson()` and `Rate` in [`scoring.py`](src/satcheck/scoring.py).

```python
from satcheck.scoring import Rate
for k, n in ((3, 60), (0, 20), (0, 100)):
    print(Rate("false contradictions", k, n).plain())
```

Zero false contradictions out of 20 claims still allows a true rate of up to 16% (95% interval). How many claims would you need before you could say the rate is below 5%? Why is the Wilson interval preferred to "p ± 1.96 × standard error" for small counts?

### 4.2 ●●● Negative controls and circular labels

*Look at:* [`controls.py`](src/satcheck/controls.py) and the `circular` field of `Claim`.

1. Shifting a true claim to a nearby place, or to the same dates one year earlier, should produce *contradicted*, *can't tell* or (near a large event) *area changed, site not confirmed*, never *supported*. What does a *supported* verdict on a shifted claim tell you?
2. Why are claims whose truth label was itself made from Sentinel imagery (many flood maps, for example) reported separately?

---

## 5. Going further

- ●●● **Fix the town-flood blind spot.** Propose a radar test that also looks for *brightening* in built-up areas, and explain how you would avoid new false alarms.
- ●●● **Collect five test claims** from the sources in the README (EUvsDisinfo, Copernicus EMS, UNOSAT, fact-checkers). Write them as JSON Lines with an honest location radius and an independent truth source. Which ones fail the inclusion rules, and why?
- ●●● **Communicating a verdict.** Write the two-sentence summary you would give a newsroom for a *can't tell* result, so that it is not read as "the claim is false".

## Further reading

The [protocol](docs/protocol.md) and the method log in [docs/logs.md](docs/logs.md); the [Related work](README.md#related-work) section of the README: Ballinger (2024) on the Pixel-Wise T-Test for war damage, Dietrich et al. (2025) on Sentinel-1 damage mapping, and Anderson et al. (2026) on SkyScraper; and Amnesty International's report on the Mariupol theatre cited in the README.
