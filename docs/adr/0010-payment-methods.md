# 0010. Payment methods for v1

- **Status**: Proposed
- **Date**: 2026-12-05
- **Tickets**: FMG-35

## Context

Legacy invoices: cash 6,457, MoMo 182, VNPay 30. Online payments are mostly partner wallet top-ups (1,287) rather than booking payments (146). Payment methods defined but unused: `wallet`, `cod`, `bank`. Bank transfer by VietQR is now common in Vietnam and can be confirmed automatically through bank or aggregator webhooks.

## Options

1. **Cash, MoMo, VNPay** (same as legacy).
2. **Cash, MoMo, VNPay, VietQR bank transfer**: adds the most used online method in Vietnam.
3. **Cash and VietQR only**: fewer integrations; drops wallets that some users prefer.

**Recommendation**: option 2, with VietQR used for both booking payments and partner top-ups.

## Decision

TBD by the product owner and finance.

## Consequences

To be written when accepted. Each gateway's callback becomes a public REST endpoint with signature verification and idempotent handling.
