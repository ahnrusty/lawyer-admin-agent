---
jurisdiction: OTHER
title: Generic Consult-Local-Rules Notice (non-SG, non-EW)
short_name: Generic Fallback
source_url: ""
accessed: 2026-05-23
tags: [fallback, jurisdiction_unknown, disclaimer]
---

# Generic Fallback — When Jurisdiction Is Not Singapore or England and Wales

This MVP ships authoritative knowledge for **Singapore (SG)** and **England and Wales (EW)** only.

For any other jurisdiction, the system must:

1. Surface a clear warning to the user that the bundled knowledge does not cover the requested jurisdiction.
2. Refuse to compute a deadline / limitation date deterministically. Decline rather than guess.
3. Recommend the user consult locally-qualified counsel.
4. Where a generic clause (e.g., a confidentiality clause not specific to local statute) is requested, generate it but explicitly mark it as generic and not jurisdiction-tailored.

## Common limitation periods worldwide (informational only — verify locally)

| Jurisdiction | Contract claim | Tort claim | Notes |
| --- | --- | --- | --- |
| US (varies by state) | 3-6 yrs (state-specific) | 1-6 yrs | UCC §2-725 (sale of goods) generally 4 yrs |
| Australia (varies by state) | 6 yrs (most states) | 6 yrs | NT and ACT differ |
| Canada (varies by province) | 2 yrs (most provinces) | 2 yrs | Ontario / BC / Alberta = 2-yr basic limitation |
| Hong Kong | 6 yrs | 6 yrs | Limitation Ordinance Cap 347 |
| Malaysia | 6 yrs | 6 yrs | Limitation Act 1953 |

These figures are widely cited but are NOT a substitute for primary statute. The system surfaces a warning whenever a jurisdiction outside SG/EW is selected.

---

**Note**: To extend this MVP to a new jurisdiction, add a corresponding `*_limitation_act.md` file under `knowledge/statutes/` and add the matching rows to `knowledge/limitation_periods.yaml`. The retrieval and validation layers will pick them up automatically.
