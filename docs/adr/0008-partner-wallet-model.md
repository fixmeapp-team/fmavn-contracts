# 0008. Partner wallet and platform fee model

- **Status**: Proposed
- **Date**: 2026-12-05
- **Tickets**: FMG-35

## Context

In the legacy system 97% of bookings are paid in **cash** to the partner. The platform collects its share from the partner's wallet: for each completed job it deducts a 20% platform fee, 8% VAT and 2% personal income tax. Partners top up the wallet by MoMo or VNPay (1,287 top-ups) and ask to withdraw (1,064 withdrawals, approved by finance). A partner without enough balance cannot take jobs. Online-paid bookings credit an `online` wallet; a `bonus_vnd` wallet holds promotional money.

The ledger is spread over `transaction_request`, `transaction_request_user` and `transaction`, with balances computed in SQL views.

## Options

1. **Keep the prepaid wallet**: same business rules, rebuilt as a clean double-entry ledger.
2. **Settle from online payments**: push customers to pay online; the platform keeps its share and pays partners out on a schedule; cash jobs still need the wallet.
3. **Invoice partners periodically**: no prepaid balance; partners are billed weekly for cash jobs; higher collection risk.

**Recommendation**: option 1 for v1, built as a double-entry ledger so option 2 can be added later without changing history.

## Decision

TBD by the product owner and finance.

## Consequences

To be written when accepted.
