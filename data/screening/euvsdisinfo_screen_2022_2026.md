# EUvsDisinfo screen for the case series (protocol section 2.3)

Source: EUvsDisinfo database (https://euvsdisinfo.eu/disinformation-cases/), read on 15 December 2026, 19:26 UTC, in Michele Vittorio's browser after he passed the site's robot check. Filters: each of the 10 registered tags separately (`scripts/screen_euvsdisinfo.py`), disinformation date 24.02.2022 to 31.10.2026, nothing else. Search addresses and counts per tag: `euvsdisinfo_screen_2022_2026_log.txt`. Every tag: cases collected = cases shown.

| Tag | Cases |
|---|---|
| Military | 502 |
| War crimes | 499 |
| Terrorism | 389 |
| Nuclear issues | 301 |
| Chemical weapons/attack | 72 |
| Military exercise | 49 |
| Syrian War | 43 |
| Kakhovka dam | 19 |
| MH17 | 18 |
| Lithuanian military | 9 |
| **Rows / distinct cases** | **1,901 / 1,651** |

## Stage 1: titles (15 December 2026)

Every title was read. A case passes if its claim includes a physical change at a named place and date. 1,420 excluded (no such claim: intentions, people, weapons, policy or general statements); 231 passed, grouped into 54 distinct events (one claim per event). Decisions per case: `euvsdisinfo_screen_2022_2026_stage1.csv`.

## Stage 2: case pages (15 December 2026)

One case page per event was read (claim and EUvsDisinfo response, `euvsdisinfo_stage2_pages.json`) and the inclusion rules applied: place within 5 km, window of at most 31 days, one of the five claim types, a label from a source independent of Sentinel change detection. Decisions and reasons per event: `euvsdisinfo_screen_2022_2026_stage2.csv`.

21 events included (17 provisional label true, 4 false), 33 excluded. Main reasons for exclusion: change below resolution (drone hits, single aircraft, small craters), damage without destruction or fire (not one of the five claim types), claims about people only, place not given within 5 km, no specific event. Two pairs of events were merged (same physical event).

The provisional labels are the author's. A second annotator, who asked not to be named, checks every label without seeing the method's output; disagreements and how they were resolved will be listed here. Sites are then geolocated by the author with a confidence level, and all included events are run once.

## Note on events found outside the screen

The Kramatorsk dormitories claim (January 2023), run before this screen, is not under any registered tag, so the registered screen does not find it. It is reported in the case series, marked as chosen by hand before the screen. The same holds for the Mariupol drama theatre and Chaplyne station events on the list of 10 December 2026.
