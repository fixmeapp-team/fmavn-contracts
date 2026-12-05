# 0009. Features in and out of v1

- **Status**: Proposed
- **Date**: 2026-12-05
- **Tickets**: FMG-35

## Context

The legacy system has features with very different usage (from the production backup):

| Feature | Usage | Proposed for v1 |
|---|---|---|
| Accounts, phone OTP login | 22,195 accounts | In |
| Service catalog, surcharges, add-ons | 30 services, 2,182 price items | In |
| Booking lifecycle and dispatch | 6,751 bookings | In |
| Cash and online payment (MoMo, VNPay) | 6,669 invoices | In |
| Partner wallet | 34,417 entries | In (see ADR 0008) |
| Promotions and vouchers | 208 vouchers, 1,834 uses | In |
| Booking chat | 4,719 messages | In |
| Push, SMS OTP, email | 66,417 notifications | In |
| Partner onboarding with documents | 1,149 partners | In |
| News posts and banners | 64 posts, 3 banners | Out, or a simple version |
| KPI bonus programmes | 5 programmes, 5 payouts | Out |
| Penalties | all inactive | Out |
| Voice calls (Stringee) | not measured | Out; phone call via the device |
| Materials and convenience stores | 0 materials, 25 stores | Out |
| B2B partner companies | 0 rows | Out |
| Excel exports in admin | 330 exports | In, for bookings, partners, customers, transactions |

## Options

1. **Core marketplace only**: the rows marked "In" above; everything else waits for v2.
2. **Full parity with legacy**: rebuild every feature, including unused ones; slower, carries dead weight forward.
3. **Core plus content**: option 1 plus news posts and banners, which marketing uses in the apps.

**Recommendation**: option 1, adding news and banners only if marketing needs them at launch.

## Decision

TBD by the product owner.

## Consequences

To be written when accepted. Features left out are not migrated; their legacy data stays in the backup.
