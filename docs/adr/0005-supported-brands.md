# 0005. Supported brands (FixMe, Wow)

- **Status**: Proposed
- **Date**: 2026-12-05
- **Tickets**: FMG-35

## Context

The legacy code serves two brands. The admin portal has separate env files and deploy branches for **FixMe** and **Wow**, and the Flutter packages are named `wow_core`, `wow_customer`, `wow_provider`. The production data seen in the backup is FixMe only. Supporting several brands affects the data model (every record needs a brand or tenant), configuration, app builds and pricing.

## Options

1. **FixMe only**: simplest; adding a brand later needs a migration.
2. **Several brands in one API**: a `brand` (tenant) on accounts, services, bookings, settings; per-brand app builds.
3. **One deployment per brand**: same code, separate databases and configuration; no tenant field, but more infrastructure.

**Recommendation**: option 1 unless Wow is planned within the next year; then option 3.

## Decision

TBD by the product owner.

## Consequences

To be written when accepted.
