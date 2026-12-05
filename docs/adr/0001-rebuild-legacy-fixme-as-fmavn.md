# 0001. Rebuild the legacy FixMe system as the fmavn repositories

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-32, FMG-35

## Context

The running FixMe system is made of three legacy repositories:

- `fixmeapp-backend`: Go 1.17 services behind Hasura 2.19 on PostgreSQL/PostGIS, deployed on GCP with Kubernetes.
- `fixmeapp-admin-portal`: Vue 3 and Quasar 2 admin, talking to Hasura over GraphQL.
- `fixmeapp-flutter-apps`: customer and partner (provider) Flutter apps sharing a `core` package.

The code started as an agency project (the backend README still says "Nexlab core backend"). Dependencies are dated (Go 1.17, Node 16, axios 0.21), secrets and release keystores are committed to git, business rules are spread between Hasura metadata, SQL views and Go services, and the schema holds many unused tables (see [legacy domain inventory](../legacy-domain-inventory.md)).

## Decision

We will build a new system in the `fmavn-*` repositories instead of refactoring the legacy code:

| Repository | Role |
|---|---|
| `fmavn-contracts` | API contract (OpenAPI, AsyncAPI), shared conventions, cross-repository ADRs |
| `fmavn-api` | Backend API and background jobs |
| `fmavn-app-customer`, `fmavn-app-partner` | Customer and partner apps, mobile and web ([ADR 0011](0011-flutter-for-mobile-and-web-apps.md)) |
| `fmavn-web-admin` | Back-office web app |
| `fmavn-infra` | Infrastructure as code and deployment |
| `fmavn-test-api`, `fmavn-test-mobile-customer`, `fmavn-test-mobile-partner`, `fmavn-test-web-customer`, `fmavn-test-web-partner` | End-to-end and contract test suites |

The legacy repositories and the production database backup are reference material only. Their behaviour is the starting point for requirements, not a specification to copy.

## Consequences

- The legacy system keeps running until the new one replaces it; a data migration and cut-over plan is needed later.
- Requirements come from the legacy inventory plus product decisions (ADRs 0005–0010).
- Secrets exposed in the legacy repositories must be rotated and must not be copied into the new ones.
- No personal data from the production backup may be committed to any repository.
