# 0002. Write the API by hand, without Hasura

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-32, FMG-35

## Context

In the legacy system Hasura generates a GraphQL API directly from the database. Clients query tables, Hasura enforces row and column permissions for seven roles (`anonymous`, `user`, `customer`, `partner`, `moderator`, `finance_admin`, `staff_manager`), and business actions (161 entries in `actions.yaml`) are forwarded to Go services. Event triggers and cron triggers start background work.

This made early development fast, but:

- business rules are split across Hasura metadata, SQL views and Go code, so no single place explains a behaviour;
- clients depend on the database schema, so every schema change can break an app;
- permissions are hard to review and test;
- several "views" are placeholders that return zeros so Hasura can expose computed fields.

## Decision

We will not use Hasura (or any database-to-API generator) in the new system. `fmavn-api` exposes a hand-written API defined first in `fmavn-contracts`. Everything Hasura did implicitly becomes explicit:

| Hasura feature | Replacement |
|---|---|
| Generated queries and mutations | Endpoints defined in the OpenAPI contract |
| Row and column permissions | Authorization checks in the API, tested per role |
| Actions | Endpoints |
| Event triggers | Domain events and background jobs inside `fmavn-api` |
| Cron triggers | Scheduled jobs inside `fmavn-api` |
| Subscriptions | Realtime channel (ADR 0003) |

## Consequences

- The database schema is private to `fmavn-api` and can change without breaking clients.
- More code to write: every list, filter and permission is implemented and tested.
- Background jobs found in the legacy system must each get an owner: booking reminders, KPI payout, surcharge expiry, dispatch on new booking, wallet entries on payment, push on chat message and note, partner approval push, promotion push.
