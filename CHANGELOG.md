# Changelog

What changed in the FixMeApp contract, for the people who build against it. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). The README says how to [add an entry](README.md#versions-and-releases) and how to [pin a version](README.md#using-the-contract-in-another-repository).

## [Unreleased]

### Added

- `booking`: `GET` and `POST /v1/bookings`, `GET /v1/bookings/{booking_id}` and `POST /v1/bookings/{booking_id}/cancel`. Booking needs an `Idempotency-Key`, and the total the customer saw, only to compare.
- `catalog`: a service shows its working hours, `earliest_start_time` and `latest_end_time`. A start time outside them is `422` with the code `outside_working_hours`.
- `customer`: the person's saved addresses, `GET` and `POST /v1/me/addresses`, and `GET`, `PATCH` and `DELETE /v1/me/addresses/{address_id}`. Requests carry province and ward codes, never names.
- `geo`: `GET /v1/provinces` and `GET /v1/provinces/{province_code}/wards`, readable without signing in. `ProvinceCode` and `WardCode` are shared schemas for other modules.
- `catalog`: `GET /v1/services`, `GET /v1/services/{service_id}` and `POST /v1/services/{service_id}/price`, readable without signing in. Apps show the calculated price and never send or add up amounts.
- `identity`: optional `test_code` in the answer of `POST /v1/auth/otp`. Only environments without real SMS send it, so the apps can show the code next to the code field. Staging and production never do.

## [0.1.0] - 2026-12-24

First version. While the version is 0.x, the contract is still being shaped, and a new minor version may contain breaking changes.

### Added

- Shared building blocks: problem details for errors, ids, timestamps, money, localized text, list pages and their parameters.
- `system`: `GET /v1/health` and `GET /v1/languages`.
- `identity`: sign-in with a phone number and an SMS code (`POST /v1/auth/otp`, `POST /v1/auth/otp/verify`), `POST /v1/auth/token/refresh`, `POST /v1/auth/sign-out`, and the person's own account (`GET`, `PATCH` and `DELETE /v1/me`).
- Realtime channel `/v1/realtime`: connecting, authentication, heartbeat, reconnecting, and the first event, `account.updated`.
