# Architecture decision records

An ADR records one decision: the situation, what was decided, and what follows from it. ADRs explain *why* the system looks the way it does, so a decision is not argued again or lost.

## Where a decision goes

| Decision | Location |
|---|---|
| Affects more than one `fmavn-*` repository (API style, auth, money, geography, brands …) | here, `fmavn-contracts/docs/adr/` |
| Internal to one repository (framework, database layout, state management, Terraform layout …) | that repository's `docs/adr/` |

API rules that every client follows day to day live in [`../conventions/`](../conventions/README.md); an ADR explains why a rule exists, a convention states the rule.

## How to add or change one

1. Copy [`0000-template.md`](0000-template.md) to the next free number: `NNNN-short-title.md`.
2. Fill every section. Use status **Proposed** while the decision is open; list the options and a recommendation.
3. Open a pull request. When it is agreed, set status **Accepted** and the date.
4. Never delete or rewrite an accepted ADR. To change it, write a new ADR and set the old one to **Superseded by NNNN**.
5. Add the ADR to the index below.

## Index

| # | Title | Status |
|---|---|---|
| [0001](0001-rebuild-legacy-fixme-as-fmavn.md) | Rebuild the legacy FixMe system as the fmavn repositories | Accepted |
| [0002](0002-hand-written-api-without-hasura.md) | Write the API by hand, without Hasura | Accepted |
| [0003](0003-rest-with-openapi-and-realtime-channel.md) | REST with OpenAPI 3.1, plus a realtime channel described with AsyncAPI | Accepted |
| [0004](0004-naming-rules-for-code-and-api.md) | Naming rules: code follows the naming skill, the wire follows the API convention | Accepted |
| [0005](0005-supported-brands.md) | One brand, FixMeApp, with the `fma` prefix | Accepted |
| [0006](0006-province-and-ward-geography.md) | Geography: province and ward only, after the 2025 reform | Accepted |
| [0007](0007-vnd-only-currency.md) | Currency: VND as integer đồng, with an ISO 4217 code | Accepted |
| [0008](0008-partner-wallet-model.md) | Partner wallet and platform fee model | Accepted |
| [0009](0009-v1-scope.md) | Features in and out of v1 | Accepted |
| [0010](0010-payment-methods.md) | Payment methods for v1: cash, bank transfer, MoMo | Accepted |
| [0011](0011-flutter-for-mobile-and-web-apps.md) | Flutter for the customer and partner apps on mobile and web | Accepted |
| [0012](0012-multi-language-apps.md) | Multi-language customer and partner apps, starting with Vietnamese and English | Accepted |
| [0013](0013-copied-code-in-the-two-flutter-apps.md) | The two Flutter apps keep the same code as a copy, not as a shared package | Proposed |
| [0014](0014-refresh-token-in-the-web-apps.md) | The web apps keep the refresh token in the browser's local storage | Proposed |
