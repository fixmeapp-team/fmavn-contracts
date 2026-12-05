# 0010. Payment methods for v1: cash, bank transfer, MoMo

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-35, FMG-41

## Context

Legacy invoices: cash 6,457, MoMo 182, VNPay 30. Online payments are mostly partner wallet top-ups (1,287) rather than booking payments (146). Payment methods defined but unused: `wallet`, `cod`, `bank`. Bank transfer by VietQR is now common in Vietnam and can be confirmed automatically through bank or aggregator webhooks.

## Options

1. **Cash, MoMo, VNPay** (same as legacy).
2. **Cash, MoMo, VNPay, VietQR bank transfer**: adds the most used online method in Vietnam.
3. **Cash and VietQR only**: fewer integrations; drops wallets that some users prefer.

**Recommendation**: option 2, with VietQR used for both booking payments and partner top-ups.

## Decision

v1 supports three payment methods:

| Method (`payment_method`) | Booking payment by customer | Partner wallet top-up |
|---|---|---|
| `cash` | Yes, paid to the partner on completion | No |
| `bank_transfer` | Yes | Yes |
| `momo` | Yes | Yes |

- Bank transfer shows a VietQR code with the exact amount and a reference code (`FMA-` prefix, ADR 0005); how a transfer is confirmed (bank or aggregator webhook, or finance confirming by hand) is decided in the payment module design.
- VNPay and other methods come later; the `payment_method` enum is open, so adding them is not a breaking change (see the enum rule in [`api-naming.md`](../conventions/api-naming.md)).

## Consequences

- Two integrations to build and certify: MoMo, and the bank transfer confirmation channel.
- Each provider callback becomes a public endpoint under `/v1/webhooks/<provider>`, with signature verification and idempotent handling.
- Legacy VNPay records are migrated as historical payments only.
