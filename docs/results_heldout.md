# Held-out results (registered analysis)

Scored once on 15 December 2026, after registration on OSF (https://doi.org/10.17605/OSF.IO/FGKMY, 15 December 2026, 16:41 UTC), with the method at tag `protocol-v1` (commit 483d69f). Evidence from GitHub Actions runs 49600155105, 49600170356, 49600187375, 49600202712 and 49600220360. All evidence fingerprints were current and there were no technical failures, so nothing was retried. Every number below is printed by `scripts/results_heldout.py`; verdicts per claim are in `data/results/heldout_verdicts.csv`.

## Summary

- Primary outcome (Q1): no true claim was marked contradicted. Ukraine 0/47 (95% CI 0% to 8%); EMS 0/41 (0% to 9%).
- Site level (Q2): Ukraine 4/47 true claims decided at the site (9%); 36 more were "area changed, site not confirmed". EMS 23/41 (56%).
- False support (Q3): Ukraine 0/47 one year earlier, 1/47 same dates abroad; EMS 1/41. In both supported controls the signal came from optical change alone (z 4.8 and 3.1), with radar quiet (z −0.86 and −0.82).
- Fires and floods (Q4): no true claim contradicted; change at or around the site in 39/41.
- Area changed at controls: Ukraine 5/47 one year earlier, 7/47 abroad (11% and 15%, near the 10% expected from how the ceilings were set); EMS 3/41.

## Output

## ukraine: verdicts by group

|                                            |   supported |   area_changed |   contradicted |   cant_tell |   total |
|:-------------------------------------------|------------:|---------------:|---------------:|------------:|--------:|
| ('control: one year earlier', 'kharkiv')   |           0 |              4 |              0 |          13 |      17 |
| ('control: one year earlier', 'mariupol')  |           0 |              1 |              0 |          29 |      30 |
| ('control: same dates abroad', 'kharkiv')  |           0 |              2 |              0 |          15 |      17 |
| ('control: same dates abroad', 'mariupol') |           1 |              5 |              0 |          24 |      30 |
| ('true', 'kharkiv')                        |           3 |             11 |              0 |           3 |      17 |
| ('true', 'mariupol')                       |           1 |             25 |              0 |           4 |      30 | 

## ukraine: registered outcomes

- true, pooled: contradicted (Q1, primary) 0/47 (0%; 95% CI 0% to 8%)
- true, pooled: site level, supported or contradicted (Q2) 4/47 (9%; 95% CI 3% to 20%)
- true, pooled: change at or around the site 40/47 (85%; 95% CI 72% to 93%)
- true, kharkiv: contradicted (Q1, primary) 0/17 (0%; 95% CI 0% to 18%)
- true, kharkiv: site level, supported or contradicted (Q2) 3/17 (18%; 95% CI 6% to 41%)
- true, kharkiv: change at or around the site 14/17 (82%; 95% CI 59% to 94%)
- true, mariupol: contradicted (Q1, primary) 0/30 (0%; 95% CI 0% to 11%)
- true, mariupol: site level, supported or contradicted (Q2) 1/30 (3%; 95% CI 1% to 17%)
- true, mariupol: change at or around the site 26/30 (87%; 95% CI 70% to 95%)
- control: one year earlier, pooled: supported (Q3, false support) 0/47 (0%; 95% CI 0% to 8%)
- control: one year earlier, pooled: area changed 5/47 (11%; 95% CI 5% to 23%)
- control: one year earlier, kharkiv: supported (Q3, false support) 0/17 (0%; 95% CI 0% to 18%)
- control: one year earlier, kharkiv: area changed 4/17 (24%; 95% CI 10% to 47%)
- control: one year earlier, mariupol: supported (Q3, false support) 0/30 (0%; 95% CI 0% to 11%)
- control: one year earlier, mariupol: area changed 1/30 (3%; 95% CI 1% to 17%)
- control: same dates abroad, pooled: supported (Q3, false support) 1/47 (2%; 95% CI 0% to 11%)
- control: same dates abroad, pooled: area changed 7/47 (15%; 95% CI 7% to 28%)
- control: same dates abroad, kharkiv: supported (Q3, false support) 0/17 (0%; 95% CI 0% to 18%)
- control: same dates abroad, kharkiv: area changed 2/17 (12%; 95% CI 3% to 34%)
- control: same dates abroad, mariupol: supported (Q3, false support) 1/30 (3%; 95% CI 1% to 17%)
- control: same dates abroad, mariupol: area changed 5/30 (17%; 95% CI 7% to 34%)

## ukraine: reasons for can't tell

|                                                      |   0 |
|:-----------------------------------------------------|----:|
| ('control: one year earlier', 'between_thresholds')  |  42 |
| ('control: same dates abroad', 'between_thresholds') |  39 |
| ('true', 'between_thresholds')                       |   7 | 

## ukraine: unusable readings

|                                                                |   0 |
|:---------------------------------------------------------------|----:|
| ('control: one year earlier', 'sentinel2', 'cloud_over_site')  |   3 |
| ('control: one year earlier', 'sentinel2', 'no_scenes')        |   6 |
| ('control: same dates abroad', 'sentinel2', 'cloud_over_site') |   3 |
| ('true', 'sentinel2', 'cloud_over_site')                       |   3 | 

## ems: verdicts by group

|                                           |   supported |   area_changed |   contradicted |   cant_tell |   total |
|:------------------------------------------|------------:|---------------:|---------------:|------------:|--------:|
| ('control: one year earlier', 'flood')    |           1 |              2 |              0 |           7 |      10 |
| ('control: one year earlier', 'wildfire') |           0 |              1 |             21 |           9 |      31 |
| ('true', 'flood')                         |           3 |              7 |              0 |           0 |      10 |
| ('true', 'wildfire')                      |          20 |              9 |              0 |           2 |      31 | 

## ems: registered outcomes

- true, pooled: contradicted (Q1, primary) 0/41 (0%; 95% CI 0% to 9%)
- true, pooled: site level, supported or contradicted (Q2) 23/41 (56%; 95% CI 41% to 70%)
- true, pooled: change at or around the site 39/41 (95%; 95% CI 84% to 99%)
- true, flood: contradicted (Q1, primary) 0/10 (0%; 95% CI 0% to 28%)
- true, flood: site level, supported or contradicted (Q2) 3/10 (30%; 95% CI 11% to 60%)
- true, flood: change at or around the site 10/10 (100%; 95% CI 72% to 100%)
- true, wildfire: contradicted (Q1, primary) 0/31 (0%; 95% CI 0% to 11%)
- true, wildfire: site level, supported or contradicted (Q2) 20/31 (65%; 95% CI 47% to 79%)
- true, wildfire: change at or around the site 29/31 (94%; 95% CI 79% to 98%)
- control: one year earlier, pooled: supported (Q3, false support) 1/41 (2%; 95% CI 0% to 13%)
- control: one year earlier, pooled: area changed 3/41 (7%; 95% CI 3% to 19%)
- control: one year earlier, flood: supported (Q3, false support) 1/10 (10%; 95% CI 2% to 40%)
- control: one year earlier, flood: area changed 2/10 (20%; 95% CI 6% to 51%)
- control: one year earlier, wildfire: supported (Q3, false support) 0/31 (0%; 95% CI 0% to 11%)
- control: one year earlier, wildfire: area changed 1/31 (3%; 95% CI 1% to 16%)

## ems: reasons for can't tell

|                                                        |   0 |
|:-------------------------------------------------------|----:|
| ('control: one year earlier', 'between_thresholds')    |  14 |
| ('control: one year earlier', 'only_one_quiet_source') |   2 |
| ('true', 'between_thresholds')                         |   2 | 

## ems: unusable readings

|                                                               |   0 |
|:--------------------------------------------------------------|----:|
| ('control: one year earlier', 'sentinel2', 'cloud_over_site') |   2 |
| ('control: one year earlier', 'sentinel2', 'no_scenes')       |   1 |
| ('true', 'sentinel1', 'too_few_acquisitions')                 |   1 |
| ('true', 'sentinel2', 'cloud_over_site')                      |   8 |
| ('true', 'sentinel2', 'no_scenes')                            |   2 | 

