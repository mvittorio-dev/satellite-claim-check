# Geolocation brief: Kramatorsk dormitories, strike of 8 January 2023

**Annotator:** Michele Vittorio (second annotator role). Do this before looking at any output of the tool for Kramatorsk; none has been run.

## The claim (as published)
Russian Ministry of Defence, 8 January 2023: a "retaliation" strike hit two "temporary deployment points" in Kramatorsk, dormitories **No. 28** and **No. 47**, killing more than 600 Ukrainian soldiers. Catalogued by EUvsDisinfo (8 Jan 2023, "Russia kills over 600 Ukrainian troops in retaliation strike").
Physical part tested: *the dormitory buildings were destroyed (hit)*. Expected label from on-site reporting: **false** (buildings not destroyed).

## What reporters on site said (8 January 2023)
- Reuters: the Russian statement named the dormitory of College No. 47 and a dormitory affiliated with College No. 28. Some windows broken at the College No. 47 dormitory; a large crater in its courtyard; windows of the nearby college smashed. The College No. 28 dormitory entirely intact; a crater about 50 m away, closer to some garages.
- YLE (Antti Kuronen) and La Repubblica (Daniele Raineri): missiles missed; holes in soft ground in front of / near the buildings; second missile hit in front of old garages.
- Vazhnye Istorii (resident): strikes at the building of PTU (vocational school) No. 47 and near house 107 on Parkova Street, opposite a dormitory of the Donbas National Academy of Civil Engineering and Architecture; the two places roughly 1.5 km apart; a house opposite PTU No. 47 is on Yuvileina Street.
- City officials: 7 missiles; damage to 2 educational institutions, 8 apartment buildings and garages; no casualties.

## Photo sources to match
- Reuters photos by Clodagh Kilcoyne, Kramatorsk, 8 Jan 2023 (crater sites).
- Daniele Raineri, X, 8 Jan 2023: pic.twitter.com/um9Oh0CzlA (dormitory 28), pic.twitter.com/mgBT4Qpbtr (dormitory 47).
- Antti Kuronen (YLE), X, 8 Jan 2023: pic.twitter.com/YHGxVy1ca6 (thread 1/3 onwards).
- Kramatorsk mayor Oleksandr Honcharenko, Facebook, 8 Jan 2023 (damage photos).

## What to record (one row per object in `kramatorsk_geolocation.csv`)
For each dormitory building and each crater: latitude and longitude (WGS84, 6 decimals) of the building centroid / crater centre; the photo(s) matched; the features used to match (rooflines, garages, trees, street layout); the base map or imagery used (e.g. Google Earth Pro historical imagery, date); confidence (high / medium / low); time spent.

## How it will be used
Two claims of type `destroyed`, one per dormitory, site centred on the building, window 7–8 January 2023, truth **false** (on-site reporting). The craters lie inside a 100 m site, so the tool may show change at the site although the building stands: this is the expected limit at 10 m and will be reported as such. Results are reported case by case, not as rates.
