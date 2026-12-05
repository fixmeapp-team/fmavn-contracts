# 0007. Currency: VND only, as integer đồng

- **Status**: Proposed
- **Date**: 2026-12-05
- **Tickets**: FMG-35

## Context

All legacy amounts are integer Vietnamese đồng, but every booking row has `currency_code = USD` and the app setting says `USD`, a legacy bug. The `currency` table lists 112 currencies that are never used. Services, wallets and transactions are VND only. Tax rates (VAT 8%, personal income tax 2%) and the platform fee (20%) are percentages applied to đồng amounts.

## Options

1. **VND only**: amounts are integers in đồng; no currency field on resources.
2. **VND only, with a currency field**: same amounts plus `currency: "VND"` everywhere, to allow other currencies later without changing shapes.
3. **Multi-currency**: amounts in minor units with a currency per amount; conversion rules needed.

**Recommendation**: option 2. It costs one field and keeps responses self-describing.

## Decision

TBD by the product owner.

## Consequences

To be written when accepted. Rounding rules for percentage-based fees and taxes must be stated (round half up to whole đồng is the usual choice).
