# Legacy domain inventory

Input for designing the `fmavn-contracts` API. It describes what the legacy FixME system (`fixmeapp-backend`, Hasura + Go) actually stores and does, based on:

- the production database schema and row counts from the 2026-11-28 backup (aggregates only; no personal data is copied here);
- Hasura metadata in `fixmeapp-backend/services/controller/metadata` (actions, event triggers, cron triggers, roles);
- Go code in `fixmeapp-backend/pkg` and `services`.

The new system does **not** use Hasura. Everything Hasura did implicitly (CRUD endpoints, row permissions, event triggers, cron) must become explicit API endpoints, authorization rules and background jobs.

## 1. Scale at a glance

| Area | Size |
|---|---|
| Accounts | 22,195 (21,018 customers, 1,149 partners, 18 moderators, 1 finance admin, 9 `user`) |
| Partners verified | 470 of 1,149 |
| Bookings | 6,751 total: 4,774 completed, 1,422 canceled, 541 `new` (never taken), 9 `is_fake` |
| Bookings per year | 2022: 72, 2023: 1,393, 2024: 1,975, 2025: 1,703, 2026: 1,608 |
| Dispatch candidates (`booking_partner`) | 478,728 rows, about 71 partners notified per booking |
| Wallet transactions | 34,417 ledger rows, 21,585 transaction requests |
| Notifications | 66,417 sent, 340,074 recipient rows |
| Chat | 7,122 conversations, 4,719 messages (4,539 text, 180 photo) |
| Services | 30 defined, about 19 with bookings; top 3 = repairs, cleaning, electrical_refrigeration (85% of bookings) |

Traffic is small (roughly 5 bookings per day). The new design should favour simplicity over scale.

## 2. Legacy databases and what they hold

| Legacy DB | Tables (rows > 0) | Purpose |
|---|---|---|
| `postgres` (default) | account, account_address, account_otp, account_provider, api_key, app_setting, locale, gender, user_feedback | Identity, login, customer addresses |
| `ecommerce` | 59 tables | Service catalog, bookings, dispatch, pricing, invoices, payments, promotions, partner profiles, KPI |
| `wallet` | wallet, transaction, transaction_request(_user), wallet_type, payment_gateway | Partner and customer wallet ledger |
| `notification_api` | notification, notification_user, notification_template, email/sms templates, sms_request | Push (OneSignal), SMS (OTP), email |
| `conversation` | conversation, conversation_member, conversation_message, quick_message | Customer and partner chat per booking |
| `cms` | post (64), post_category (3), banner (3) | News and banners in the apps |
| `geo_api` | province (34), ward (3,321), province_old (63), ward_old (10,614), district (704), country | Vietnam administrative units |
| `metadata` | hdb_catalog only | Hasura internals: 1.4M cron log rows, nothing to migrate |

## 3. Domain areas

### 3.1 Identity and access

- One `account` table for every role. `role` values: `customer`, `partner`, `moderator`, `finance_admin`, `user`. Hasura also defines `staff_manager` and `anonymous`.
- Login is phone number + OTP (`account_otp`, 3-minute SMS code, wrong-attempt counter). Password login and reset also exist (`loginWithPassword`, `resetPassword`, `changePassword`).
- `account_provider` is `jwt` for all accounts; a `firebase` provider is defined but unused.
- `account_default_otp` holds fixed OTP codes for 6 accounts (test or review accounts). The new system should replace this with an explicit test-account mechanism.
- Soft delete via `status = deleted` (357 accounts); app-store account deletion is required (`deleteAccount`).
- `language` is mostly unset (17k null, 5k `vi`, 46 `en`).

### 3.2 Customer

- Addresses: `account_address` (1,106 rows) with free text plus province/ward codes and a map position.
- Favourite partners: `customer_reaction` (`favorited`, 32 rows), used in dispatch priority.
- Feedback: `user_feedback` (92 rows).

### 3.3 Partner (service provider)

- `partner_profile`: code, contact, bank account, referral code, online flag, last known position, verified/disabled/status.
- Onboarding: registration survey per service (`registration_survey`, 8 free-text questions), uploaded documents (`partner_file` types: `id`, `personal`, `certificate`, `judicial`, `conduct`), admin approval (`partner_approve` event sends `partner_approved` push).
- Skills: `partner_service` (2,658 partner–service links).
- Working area: `partner_district` (9,499) and `partner_ward` (37,526).
- Location tracking: `current_position` + `last_location_update`; partners silent for over 10 minutes should not receive job offers.
- Assistant: `booking_partner_assistant` (24 rows), a helper the partner brings to a job.
- `company` (B2B partner companies) exists but is empty.

### 3.4 Service catalog and pricing

- `service`: 30 services with random 8-character ids (except `cleaning`, `repairs`, `electrical_refrigeration`), base `service_charge`, active `locations` (province codes), `working_days`, a JSON `metadata` (`cancel_status`, `max_booking`, `max_working_hour`, `min_start_hour`, broadcast radius) and `broadcast_priority` rules.
- `service_content`: name, slug and description per language (`vi`, `en`).
- `service_item` (2,182 rows): price lines per service, mostly `surcharge` rows that vary by property type (`booking_address_type`: villa, townhouse, apartment, company …) and time frame (week days and hours). 914 are `deleted`.
- `additional_service`: add-ons (cooking, laundry, cleaning tools …) with per-unit cost.
- `booking_address_type`: property types with an hourly charge.
- `commitment`: trust badges shown per service (documents verified, background checks, insurance …).
- `term_of_use`: legal pages (dispute resolution, policies, privacy, operating rules).

### 3.5 Booking (the core)

Lifecycle (`pkg/booking_util`), with transition counts from `booking_status_history`:

```
new ──accept / force-assign──▶ assigned ──▶ confirming ──▶ in_progress ──▶ completed
 │                               │              │               │
 └──────────── canceled ◀────────┴──────────────┴───────────────┘
 (also: expired, is_fake)
```

- `confirming` is the partner's on-site survey and quote step (used by repair services: "partner is examining the job").
- Which statuses a customer may cancel from is configured per service (`metadata.cancel_status`).
- Dispatch: on create, the booking is broadcast to nearby eligible partners (`booking_partner`, `rebroadcastBooking`, `broadcast_duration_time` 5 min, `max_distance`). Priority rules: registered district, online, distance, favourite partner, rating, partner age. Moderators can `forceAssignBooking`.
- Start requires a check-in photo and position (`partner_checkin_image`, `partner_checkin_position`) inside a time window around `scheduled_at`.
- During the job the partner adds costs (`booking_cost`: free-text lines typed `material` or `reference` labour), files (`booking_file`: photos and videos), and notes (`booking_note`).
- Completion: partner completes, customer confirms (`confirmCompleteBooking`), customer rates the partner (1–5) and the partner can rate the customer.
- Price fields on `booking` (all integer VND): service charge, hourly charge, additional charge and cost, surcharge, promotion amount, VAT, fee, personal tax, total, refund. `currency_code` is `USD` on every row although amounts are VND; this is a legacy bug.

### 3.6 Payments

- `invoice` per booking: `cash` 6,457, `momo` 182, `vn_pay` 30. Cash dominates (97%).
- Online payment via MoMo and VNPay: `payment_request` (1,287 wallet top-ups, 146 booking payments) and `payment_log` (deep link / payment URL creation and IPN callbacks).
- Payment methods defined: wallet, cod, cash, bank, momo, vn_pay.

### 3.7 Wallet and partner earnings

- Wallet types: `default` (main account wallet), `bonus_vnd` (promotional), `online` (online-paid booking money).
- Ledger: `transaction_request` (header) + `transaction_request_user` (per-user debit or credit with balance before and after) + `transaction` (per-wallet entries). Balance is the sum of entries.
- What moves money (`transaction_payment_type` counts): `booking_tax` 7,628, `booking_fee` 4,684, `booking_payment` 4,647, `top_up` 2,178, `booking_promotion` 1,356, `with_draw` 1,064, `bonus` 5.
- Business rules from `booking_setting`: platform fee 20% of each completed job, VAT 8%, personal income tax 2%. Partners pay these from their wallet, so a partner needs enough balance to take jobs. Partners top up by MoMo or VNPay and request withdrawals that finance approves (`acceptRequestWalletWithdraw`).
- KPI bonuses (`kpi_setting`, 5 rows; daily, weekly, monthly targets by bookings or income) pay into wallets. Penalties (`penalty_criteria`) exist but all are inactive.

### 3.8 Promotions

- `promotion` (208, voucher codes): fixed or percent value, max value, minimum order, quota and quota per user, validity window, new-user only, per service (`promotion_service`) or per user (`promotion_user`, 20,711 rows).
- Applied per booking via `booking_promotion`; validated by `verifyPromotions`.

### 3.9 Messaging and calls

- One conversation per booking between customer and partner; text and photo messages; read state per member; quick replies per role (`quick_message`).
- Voice calls via Stringee (`stringeeToken`, `stringeeCallEvent`); Twilio token endpoint also exists.

### 3.10 Notifications

- Push via OneSignal, SMS for OTP, email for password and booking-completed receipts.
- 18 push templates, bilingual, Go-template placeholders. Main ones: `booking_new`, `booking_assigned`, `booking_force_assigned`, `booking_reassigned`, `booking_confirming`, `booking_starting`, `booking_completed`, `booking_canceled_partner`, `booking_canceled_moderator`, `booking_reminder_customer` and `booking_reminder_partner` (30 min before), `booking_payment_request`, `booking_payment_online_success` and `_failed`, `booking_note_added`, `new_chat_message`, `new_promotion`, `partner_approved`.
- In-app inbox: `notification_user` with read and deleted flags, plus "mark all read".

### 3.11 Content

- News posts (64) in categories `featured`, `customer`, `partner`; bilingual fields.
- Banners (3) in group `featured`, linking to an app screen.

### 3.12 Geography

- Vietnam's July 2025 reform is already loaded: **34 provinces and 3,321 wards, no districts**. The pre-reform data (63 provinces, 704 districts, 10,614 wards) is kept as `*_old`.
- Legacy data still mixes both: addresses and partner areas carry `district_code`, and service `locations` use both new numeric codes (`79`, `01`, `75`) and old ISO codes (`VN-SG`, `VN-HN`).
- Geocoding and address search via Google Maps (`parseAddressToPosition`, `searchPlace`).

### 3.13 Back office

- Staff roles: moderator, finance_admin, staff_manager.
- Exports to Excel (`export`, 330 jobs: customers, bookings, partners, transactions, top-ups, withdrawals).
- Global settings: `booking_setting` key/value (fee, taxes, broadcast timing, working hours, reminder time), `app_setting`, `app_ecommerce_setting`.

### 3.14 Background jobs (legacy cron and events)

| Job | Legacy schedule or trigger |
|---|---|
| Send scheduled notifications and booking reminders | every minute |
| KPI check and bonus payout | daily 00:01 |
| Expire surcharges and penalty criteria | daily 00:00 |
| On booking insert → broadcast to partners | event `booking_insert` |
| On booking paid → wallet entries | event `booking_paid_at_update` |
| On booking note / chat message → push | events `booking_note_insert`, `conversation_message_insert` |
| On partner approved → push | event `partner_approve` |
| On promotion created → push | event `promotion_insert` |
| On wallet entry → balance tracking | event `tracking_wallet` |

## 4. Unused or dead in production

Empty or effectively unused: `company`, `material`, `convenience_store_material`, `kpi_target`, `reference_cost`, `feedback_suggestion`, `page`, `post_comment`, `post_reaction`, `tools`, `device_info`, `place`, `user_position_status`, `conversation_message_mention`, `conversation_message_reaction`, `vykhoi`, `account.test_colum`, `evaluate`, all `penalty_criteria` (inactive). `convenience_store` has 25 rows with no linked materials.

Placeholder views returning zeros (`booking_stats`, `promotion_stats`, `partner_distance`) were Hasura tricks for computed fields; they become real queries in the new API.

## 5. Proposed modules for the new API

| Module | Covers |
|---|---|
| `identity` | accounts, phone OTP login, tokens, roles, account deletion |
| `customer` | profile, saved addresses, favourite partners, feedback |
| `partner` | onboarding, documents, approval, skills, working wards, availability and location |
| `catalog` | services, localized content, price items and surcharges, add-ons, property types, commitments, legal pages |
| `booking` | create, quote, dispatch, accept, start, cost lines, files, notes, complete, confirm, cancel, rating |
| `payment` | invoices, MoMo and VNPay checkout and IPN callbacks, cash confirmation |
| `wallet` | ledger, balances, platform fee and tax deduction, top-up, withdrawal approval, bonuses |
| `promotion` | vouchers, eligibility check, usage |
| `messaging` | booking chat, quick replies, call tokens |
| `notification` | push, SMS, email, templates, in-app inbox |
| `content` | news posts, banners |
| `geo` | provinces and wards (post-2025 only), address search and geocoding |
| `admin` | staff users and permissions, settings, exports, KPI programmes |

## 6. Decisions needed before writing the contract

All open questions are now decided in [`adr/`](adr/README.md):

1. **Brands**: one brand, FixMeApp, prefix `fma` ([ADR 0005](adr/0005-supported-brands.md)).
2. **Geography**: province and ward only ([ADR 0006](adr/0006-province-and-ward-geography.md)).
3. **Currency**: VND as integer đồng, ISO 4217 code in the API ([ADR 0007](adr/0007-vnd-only-currency.md)).
4. **Partner wallet model**: prepaid wallet on a double-entry ledger ([ADR 0008](adr/0008-partner-wallet-model.md)).
5. **v1 scope**: core marketplace ([ADR 0009](adr/0009-v1-scope.md)).
6. **Payments**: cash, bank transfer, MoMo ([ADR 0010](adr/0010-payment-methods.md)).
7. **Naming in the API**: decided in [ADR 0004](adr/0004-naming-rules-for-code-and-api.md): short, descriptive wire names (`status`, not `booking_status`); the code naming skill does not apply to the wire.
