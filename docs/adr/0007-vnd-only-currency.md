# 0007. Currency: VND as integer đồng, with an ISO 4217 code

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-35, FMG-41

## Context

All legacy amounts are integer Vietnamese đồng, but every booking row has `currency_code = USD` and the app setting says `USD`, a legacy bug. The `currency` table lists 112 currencies that are never used. Services, wallets and transactions are VND only. Tax rates (VAT 8%, personal income tax 2%) and the platform fee (20%) are percentages applied to đồng amounts.

## Options

1. **VND only**: amounts are integers in đồng; no currency field on resources.
2. **VND only, with a currency field**: same amounts plus `currency: "VND"` everywhere, to allow other currencies later without changing shapes.
3. **Multi-currency**: amounts in minor units with a currency per amount; conversion rules needed.

**Recommendation**: option 2. It costs one field and keeps responses self-describing.

## Decision

We will use option 2:

- Every amount is an **integer number of đồng** (VND has no minor unit in practice).
- Every resource that carries amounts has a **`currency`** field holding the **ISO 4217 three-letter code**, uppercase: `"VND"`. All amounts in one resource share that currency.
- v1 accepts and returns only `VND`; any other value is rejected with `422 unsupported_currency`.
- Percentage-based amounts (fees, taxes, percent discounts) are **rounded half up to the whole đồng**, per line, at the moment they are calculated, and the rounded value is stored.

## Consequences

- Response shapes are ready for another currency without a breaking change.
- Clients format amounts from the code (`350.000 ₫`), not from a hard-coded symbol.
- Data migration rewrites the legacy `USD` labels to `VND`; amounts do not change.
