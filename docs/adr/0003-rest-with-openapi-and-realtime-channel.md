# 0003. REST with OpenAPI 3.1, plus a realtime channel described with AsyncAPI

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-32, FMG-35

## Context

With Hasura gone (ADR 0002) the API style is open again. Considerations:

- Most of the API is commands with business rules: accept, start, add cost, complete, confirm and cancel a booking; top up and withdraw from a wallet. The legacy system already modelled these as actions.
- Traffic is small (about 5 bookings per day in 2024–2026), so flexibility in querying matters less than simplicity.
- Payment gateways (MoMo, VNPay) call back over plain HTTP, and uploads and health checks are HTTP too.
- Clients are two Flutter apps, a web admin and five test repositories; all need generated, typed clients.
- Live updates are needed for chat, booking status and job offers to partners.

## Options

1. **REST + OpenAPI**: simple per-endpoint authorization, caching and logging; strong code generation for Dart and TypeScript; more endpoints for admin list screens.
2. **GraphQL, hand-written**: flexible reads for admin screens; but resolvers, N+1 prevention, per-field authorization and query cost limits must be built; payment callbacks still need REST.
3. **Mix of both**: two auth layers, two contracts, two client stacks; too costly for the team size.

**Recommendation**: option 1.

## Decision

We will expose a REST API described with **OpenAPI 3.1** in `fmavn-contracts`, and a **WebSocket** channel for server-to-client events described with **AsyncAPI**. Events tell clients what changed (for example `booking.status_changed`, `chat.message_created`, `partner.offer_received`); clients apply the event or re-read the resource over REST.

## Consequences

- One contract file set generates the Dart clients, the TypeScript client and the contract tests.
- Admin list screens rely on one shared list convention (filters, sort, cursor pagination, `include`), defined in [`api-naming.md`](../conventions/api-naming.md).
- No GraphQL client libraries (urql, `graphql_flutter`) in the new apps.
