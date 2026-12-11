# Performance log

Run times and compute problems, kept for the paper's reproducibility section and for anyone rerunning the benchmark. Per-claim, per-source times are in `data/perf/evidence_timings.csv` (parsed from the evidence logs by `scripts/perf_from_log.py`; new runs add to it automatically).

## Where the time goes

All imagery is read over the network from public catalogues (Microsoft Planetary Computer, Earth Search on AWS, source.coop, NASA FIRMS) on free GitHub-hosted runners (standard `ubuntu-latest` runner for public repositories: 4 CPU cores, 16 GB memory, per GitHub's documentation checked 10 December 2026), under the workflow's own 5-hour job limit. Nothing is downloaded in bulk; each claim reads only the pixels around its site.

Full development runs of the fires-and-floods set, 10 December 2026 (seconds per claim and source):

| Source | Calls | Median | Mean | Max |
|---|---|---|---|---|
| FIRMS (fires only) | 54 | 6 | 8 | 46 |
| Sentinel-1 (floods only) | 30 | 90 | 165 | 1,346 |
| Sentinel-2 | 84 | 114 | 133 | 490 |

Whole runs: 42 true claims took 2.0 hours, 42 controls 2.6 hours. Two Sentinel-1 calls took over 10 minutes each (long time series over large sites).

Ukraine development runs, 10 December 2026 (68 claims each; destroyed buildings use radar, optical and AlphaEarth): median per claim 164–185 s radar, 59–114 s optical, 4–5 s AlphaEarth. Summed time 5.6 h (true claims) and 5.1 h (controls), which confirms the projection in P3; with 4 parallel shards each run finished in about 1.5 h of wall-clock time.

## Issues and fixes

| No. | Date | Problem | Effect | Fix |
|---|---|---|---|---|
| P1 | 2026-12-08 | A 5 km site at 10 m meant about 3,200 × 3,200 pixels per image | Run cancelled after 15 min while loading imagery | Adaptive grid: at most 1,000 pixels across (protocol section 4) |
| P2 | 2026-12-10 | Copernicus EMS flood and burn maps of up to hundreds of MB | GitHub runner shut down (out of memory) several times while building the claim set | Areas preselected, files streamed and parsed piece by piece, site found on a raster distance map; polygon files no longer committed |
| P3 | 2026-12-10 | Evidence ran claims one after another in one job, and saved nothing until the end | Ukraine development set (68 claims, three sources each: about 5.5–6 h projected from the times above) would exceed the workflow's 5-hour job limit and lose all finished work | Claims split into parallel shards (default 4); each shard stops itself at 270 min and uploads what it finished; a final job merges, scores and opens the pull request. The first two Ukraine runs (started 15:12 UTC) were cancelled after about 3.5 h and rerun this way |
| P4 | 2026-12-10 | Occasional read errors from the catalogues (fires/floods: `RasterioIOError` in 1 of 30 Sentinel-1 and 3 of 84 Sentinel-2 calls; Ukraine: 7 of 136 Sentinel-1 calls (`RasterioIOError`, `APIError`) and 2 of 136 Sentinel-2 calls (`APIError`)) | Source marked unusable for that claim (a "can't tell" reason, never a quiet reading) | Retried on the next run; failures counted and reported. After retries (11 Dec 2026), 2 optical readings in the fires-and-floods controls still fail (`RasterioIOError`); they stay unusable and are reported as technical failures |
| P5 | 2026-12-11 | Each shard uploaded the whole evidence folder, so the merge step let a later shard's unchanged copy overwrite an earlier shard's new reading | After the radar rerun, only 35 of 252 Ukraine radar readings on the pull-request branches were new | Shards now upload only files they changed; the rerun was recovered from the shard artifacts by keeping, for each claim, the reading whose fingerprint matches the current method (all 282 radar readings recovered) |

## For the paper

- Report hardware (free GitHub runner, 4 cores, 16 GB), total run time per set, and median time per claim and source.
- Report how many source readings failed for technical reasons (P4), separately from readings that failed for physical reasons (cloud, too few images).
- State that a claim can be checked in roughly 2–6 minutes on free infrastructure, which matters for practical use by fact-checkers.
