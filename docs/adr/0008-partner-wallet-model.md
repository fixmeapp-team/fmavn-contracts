# 0008. Partner wallet and platform fee model

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-35, FMG-41

## Context

In the legacy system 97% of bookings are paid in **cash** to the partner. The platform collects its share from the partner's wallet: for each completed job it deducts a 20% platform fee, 8% VAT and 2% personal income tax. Partners top up the wallet by MoMo or VNPay (1,287 top-ups) and ask to withdraw (1,064 withdrawals, approved by finance). A partner without enough balance cannot take jobs. Online-paid bookings credit an `online` wallet; a `bonus_vnd` wallet holds promotional money.

The ledger is spread over `transaction_request`, `transaction_request_user` and `transaction`, with balances computed in SQL views.

## Options

1. **Keep the prepaid wallet**: same business rules, rebuilt as a clean double-entry ledger.
2. **Settle from online payments**: push customers to pay online; the platform keeps its share and pays partners out on a schedule; cash jobs still need the wallet.
3. **Invoice partners periodically**: no prepaid balance; partners are billed weekly for cash jobs; higher collection risk.

**Recommendation**: option 1 for v1, built as a double-entry ledger so option 2 can be added later without changing history.

## Decision

We will keep the **prepaid partner wallet** (option 1), built on a **double-entry ledger**:

- Every money movement is one journal entry with balanced debit and credit lines; entries are never updated or deleted, only reversed by a new entry.
- Balances are derived from the ledger (cached for reads, never edited directly).
- Partner accounts: **main** (top-ups, deductions, earnings from online payments) and **bonus** (promotional credit, not withdrawable).
- On a completed cash job the platform fee, VAT and personal income tax are deducted from the partner's main account; on a completed online-paid job the partner's earning minus the same deductions is credited.
- A partner may accept jobs only while the main balance covers the expected deductions for the job (minimum balance configurable).
- Top-ups use the payment methods of ADR 0010 except cash; withdrawals are requested by the partner and approved by finance.
- Rates (fee 20%, VAT 8%, PIT 2% today) are settings, recorded on each entry at the time it is made.

## Consequences

- Finance gets an auditable history; a wrong entry is fixed by a reversing entry.
- Moving to option 2 later only adds new entry types.
- KPI bonuses (out of v1 per ADR 0009) can later credit the bonus account without model changes.
- The legacy `online` wallet is merged into main during migration; opening balances are migrated as one entry per partner.
