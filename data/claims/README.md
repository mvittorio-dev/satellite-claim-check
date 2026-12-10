# Claim files

One claim per line (JSON). Fields are described in `src/satcheck/claims.py`; how each set is built is in `docs/protocol.md`.

| File | What it is | Built by |
|---|---|---|
| `ukr_dev.jsonl` | Main set, development: 68 buildings UNOSAT recorded as destroyed in Kyiv west, Borodyanka and Chernihiv, 2022 | `scripts/build_unosat_claims.py` |
| `ukr_heldout.jsonl` | Main set, held out: 47 destroyed buildings in Kharkiv and Mariupol, 2022. **Scored once, after the development write-up** | same |
| `ukr_dev_controls.jsonl` | Same places as `ukr_dev`, one year earlier (2021) | `satcheck controls --kind date` |
| `ukr_flow.json` | Records left after each rule, seed, checksums | `scripts/build_unosat_claims.py` |
| `ems_dev.jsonl`, `ems_heldout.jsonl`, `ems_dev_controls.jsonl`, `ems_flow.json` | Secondary set: Copernicus EMS fires and floods, 2023–2026 | `scripts/harvest_ems_claims.py` |
| `examples.jsonl` | Worked examples for the landing page | by hand |
| `smoke.jsonl` | Tiny file for quick tests | by hand |

## Sources and licences

- **UNOSAT** damage assessments for Ukraine (activation CE20220223UKR), from the Humanitarian Data Exchange. The multi-city geodatabase (Mariupol, Bucha, Irpin, Hostomel, Vorzel, Borodyanka, Chernihiv, Kharkiv, Azovstal) is licensed CC BY-IGO; the Mariupol update of May 2022 is CC BY-SA. The `ukr_*` files contain coordinates and dates derived from these records and are shared under the same terms, with attribution to UNITAR-UNOSAT. UNOSAT's assessments are preliminary and not field-validated, as UNOSAT itself states.
- **Copernicus Emergency Management Service** Rapid Mapping products (open, with attribution to the Copernicus programme).
