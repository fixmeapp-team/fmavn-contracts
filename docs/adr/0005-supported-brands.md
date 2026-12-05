# 0005. One brand, FixMeApp, with the `fma` prefix

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-35, FMG-41

## Context

The legacy code serves two brands. The admin portal has separate env files and deploy branches for **FixMe** and **Wow**, and the Flutter packages are named `wow_core`, `wow_customer`, `wow_provider`. The production data seen in the backup is FixMe only. Supporting several brands affects the data model (every record needs a brand or tenant), configuration, app builds and pricing.

## Options

1. **One brand only**: simplest; adding a brand later needs a migration.
2. **Several brands in one API**: a `brand` (tenant) on accounts, services, bookings, settings; per-brand app builds.
3. **One deployment per brand**: same code, separate databases and configuration; no tenant field, but more infrastructure.

**Recommendation**: option 1 unless Wow is planned within the next year; then option 3.

## Decision

We will build for **one brand: FixMeApp**. There is no brand or tenant field.

Where a short brand prefix is needed, it is **`fma`**:

| Where | Form | Example |
|---|---|---|
| Database names (every database, no exceptions) | `fma_<name>` | `fma_identity`, `fma_booking`, `fma_wallet` |
| Human-facing codes | `FMA-` | booking `FMA-2612-0042` |
| Packages, cloud resources, queues, buckets | `fma` / `fma-` / `fma_` per the tool's naming rules | `fma_core` (Dart package), `fma-api` (service), `fma-uploads` (bucket) |

## Consequences

- No multi-tenant logic in the API, contract or apps.
- Supporting another brand later means a new ADR, likely one deployment per brand (option 3), which the prefix rule makes straightforward.
- The legacy `wow_*` package names are not carried over.
- Database prefix applies to every environment and every database, including test databases (`fma_identity_test`).
