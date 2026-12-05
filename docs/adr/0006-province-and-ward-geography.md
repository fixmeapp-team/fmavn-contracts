# 0006. Geography: province and ward only, after the 2025 reform

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-35, FMG-41

## Context

Vietnam's administrative reform of July 2025 removed districts: there are now 34 provinces and 3,321 wards. The legacy geo database already holds the new units, and keeps the old ones (63 provinces, 704 districts, 10,614 wards) as `*_old`. The legacy data still mixes both:

- customer and booking addresses store `district_code`;
- partners choose their working area by district (9,499 rows) and ward (37,526 rows);
- services list active locations with both new numeric codes (`79`, `01`, `75`) and old ISO codes (`VN-SG`, `VN-HN`).

## Options

1. **New units only**: addresses are province + ward + street + map position; partner areas are wards; service areas are provinces. Legacy data is mapped old → new during migration.
2. **Both, with a version field**: keeps legacy data as is; every consumer must handle two code sets.

**Recommendation**: option 1.

## Decision

We will use **only the post-2025 administrative units**: province and ward, identified by the official codes.

- An address is: street (free text), `ward_code`, `province_code`, optional note, and a map position.
- Partner working areas are lists of wards.
- Service availability is a list of provinces.
- There is no district anywhere in the contract.

## Consequences

- One code set for every client; simpler address forms (two pickers instead of three).
- Data migration needs a mapping table from old ward and district codes to new wards; addresses that cannot be mapped automatically are flagged for the user to re-confirm.
- Geocoding results must be mapped to new codes.
- Old units are not exposed by the API.
