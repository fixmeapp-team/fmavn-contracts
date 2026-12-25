# API naming and format conventions

Rules for everything on the wire: paths, query parameters, JSON fields, enum values, errors. Every endpoint in the OpenAPI contract follows them. Why these rules exist: [ADR 0003](../adr/0003-rest-with-openapi-and-realtime-channel.md) and [ADR 0004](../adr/0004-naming-rules-for-code-and-api.md).

Names in code follow the `naming-conventions` skill instead; names fixed by this contract are an exception there.

## 1. Field names

- `snake_case`, full English words. No abbreviations except `id`, `url`, `otp`, `vat`.
- Short where the resource gives the context; qualify only to tell two things apart.

| Do | Don't | Why |
|---|---|---|
| `status` on a booking | `booking_status` | the resource already says "booking" |
| `customer_id`, `partner_id` | `customer`, `cust_id` | two different references on one resource |
| `scheduled_at`, `started_at` | `time`, `start` | two different timestamps |
| `quantity` | `qty` | no abbreviations |

Suffixes and prefixes:

| Kind | Rule | Example |
|---|---|---|
| Reference to another resource | `<resource>_id` | `service_id` |
| Timestamp | `<event>_at` | `created_at`, `canceled_at` |
| Date without time | `<event>_on` | `birth_on` |
| Boolean | `is_` / `has_` / `can_` | `is_verified`, `has_certificate` |
| Array | plural noun | `items`, `files`, `addresses` |
| Count | `<thing>_count` | `rating_count` |

Wire names use normal English plurals (`categories`, `addresses`); the irregular-plural rule applies to code only.

## 2. Paths

- Prefix every path with the version: `/v1`.
- Collections are plural nouns; one resource is the collection plus its id.
- Path parameters are named `<resource>_id`, or `<resource>_code` for resources with an official code (section 3).
- Actions that are not plain create, update or delete are `POST` on a verb sub-path.
- The signed-in user's own resources live under `/v1/me`.

```
GET    /v1/bookings
POST   /v1/bookings
GET    /v1/bookings/{booking_id}
PATCH  /v1/bookings/{booking_id}
POST   /v1/bookings/{booking_id}/accept
POST   /v1/bookings/{booking_id}/cancel
GET    /v1/bookings/{booking_id}/files
GET    /v1/me
GET    /v1/me/addresses
```

Callbacks from payment gateways live under `/v1/webhooks/<provider>`.

## 3. IDs

- Every resource has an `id`: a UUID (version 7, so ids sort by creation time) as a string.
- Human-facing codes are separate fields with the `FMA-` prefix ([ADR 0005](../adr/0005-supported-brands.md)): `code` on a booking (`"FMA-2612-0042"`), never used as a key.
- Catalog items that admins name may use readable slugs as `id` only if they never change (`"cleaning"`); otherwise UUIDs.
- Provinces and wards have no `id`. Their key is the official `code` ([ADR 0006](../adr/0006-province-and-ward-geography.md)), and others refer to them with `province_code` and `ward_code`. Codes are strings, because they may start with 0.

## 4. Time

- Timestamps: RFC 3339 in UTC with `Z`: `"2026-12-05T08:30:00Z"`.
- Dates: `"2026-12-05"`. Times of day: `"06:00"` in the `Asia/Ho_Chi_Minh` zone, stated in the field description.
- Durations: integer minutes, named `<thing>_minutes`: `working_minutes`.

## 5. Money

Per [ADR 0007](../adr/0007-vnd-only-currency.md):

- Amounts are integers in đồng, no decimals.
- Every resource that carries amounts has one `currency` field with the ISO 4217 three-letter code, uppercase. All amounts in that resource share it. v1 only accepts `"VND"`.
- Percentages: number with up to two decimals, named `<thing>_rate`: `"vat_rate": 8`.
- Percentage-based amounts are rounded half up to the whole đồng when calculated.

```json
{
  "id": "01938b6e-7c1a-7d2e-9f00-5a1b2c3d4e5f",
  "code": "FMA-2612-0042",
  "currency": "VND",
  "subtotal": 350000,
  "discount": 50000,
  "vat_rate": 8,
  "vat": 24000,
  "total": 324000
}
```

## 6. Text in several languages

Per [ADR 0012](../adr/0012-multi-language-apps.md): v1 supports Vietnamese (`vi`, default) and English (`en`); more languages can be added without changing the contract.

- Text that admins write is an object keyed by BCP 47 language code. Missing languages are omitted, not empty. Clients pick the user's language, then fall back to `vi`.

```json
{
  "name": { "vi": "Vệ sinh sofa", "en": "Sofa cleaning" }
}
```

- The client sends `Accept-Language` on every request; server-made text (errors, notifications, emails, SMS) comes back in that language, or `vi` if it is not supported.
- `GET /v1/languages` returns the supported languages, so apps and admin never hard-code the list.

## 7. Enum values

Lowercase `snake_case` strings, never numbers or single letters:

```json
{ "status": "in_progress", "payment_method": "vn_pay" }
```

New values may be added within a version, so clients must handle unknown values (show a neutral state, do not crash).

## 8. Lists

Every list endpoint uses the same query parameters and response shape.

| Parameter | Meaning | Example |
|---|---|---|
| `limit` | page size, default 20, maximum 100 | `limit=50` |
| `cursor` | opaque cursor from the previous page | `cursor=eyJpZCI6...` |
| `sort` | field name, `-` for descending, comma for several | `sort=-created_at` |
| `filter[<field>]` | exact match; comma means "any of" | `filter[status]=new,assigned` |
| `filter[<field>][gte]` / `[lte]` | range | `filter[scheduled_at][gte]=2026-12-01T00:00:00Z` |
| `q` | free-text search | `q=nguyen` |
| `include` | related resources to embed | `include=partner,service` |

```json
{
  "items": [
    { "id": "01938b6e-7c1a-7d2e-9f00-5a1b2c3d4e5f", "code": "FMA-2612-0042", "status": "assigned" }
  ],
  "next_cursor": "eyJpZCI6IjAxOTM4YjZlIn0",
  "has_more": true
}
```

No total count by default; endpoints that need one (admin tables) offer `include_total=true` and return `"total_count"`.

Rules every list endpoint follows:

- **Default sort**: `-created_at` (newest first), unless the endpoint's OpenAPI description states another default. `id` is always added as the last sort key, so pages are stable.
- **Allowed fields**: each endpoint lists in OpenAPI which fields can be used in `sort`, `filter[...]` and `include`. Anything else is rejected, never ignored: `400 bad_request` with the parameter named in `errors[].field`.
- **Invalid values**: a filter value of the wrong type or an unknown enum value is `400 bad_request`; a `limit` above 100 or below 1 is `400 bad_request`.
- **Cursors**: opaque and tied to the same `sort` and filters; reusing a cursor with different ones, or an expired or tampered cursor, is `400 invalid_cursor`.
- **Visibility**: lists only return what the caller may see; filters narrow that set and never widen it (a customer listing bookings sees only their own).

```json
{
  "type": "/problems/bad_request",
  "title": "Invalid query parameter",
  "status": 400,
  "code": "bad_request",
  "errors": [
    { "field": "sort", "code": "not_sortable", "message": "Cannot sort by total" }
  ]
}
```

## 9. Errors

Errors use RFC 9457 problem details, `Content-Type: application/problem+json`, with a stable machine-readable `code`.

```json
{
  "type": "/problems/validation_failed",
  "title": "Some fields are invalid",
  "status": 422,
  "code": "validation_failed",
  "detail": "2 fields are invalid",
  "errors": [
    { "field": "scheduled_at", "code": "too_early", "message": "Choose a time at least 2 hours from now" }
  ]
}
```

| HTTP | `code` examples | When |
|---|---|---|
| 400 | `bad_request`, `invalid_cursor` | malformed JSON or parameter; unknown sort, filter or include field; bad list cursor |
| 401 | `unauthenticated`, `token_expired` | no or invalid token |
| 403 | `forbidden` | signed in but not allowed |
| 404 | `not_found` | resource missing or not visible to the caller |
| 409 | `invalid_state`, `already_taken`, `price_changed` | action not allowed in the current status, lost a race, or no longer true |
| 422 | `validation_failed` | input breaks a business rule |
| 429 | `rate_limited` | too many requests (OTP, login) |
| 500 | `internal_error` | server fault; includes a `trace_id` |

`message` is in the request language and safe to show to users; `code` is what clients branch on.

## 10. Requests and writes

- `PATCH` updates only the fields sent; `null` clears a nullable field.
- Writes that move money or create bookings accept an `Idempotency-Key` header; repeating a request with the same key returns the first result. The same key with another request is `409 idempotency_key_reused`.
- The API calculates every amount. A request never sets one; `expected_total` on a booking is only compared.
- Authentication: `Authorization: Bearer <access token>`.

## 11. Versioning

- Within `/v1` only additive changes: new endpoints, new optional fields, new enum values.
- Removing or renaming anything, or changing a type, needs `/v2` for that endpoint, announced in the contract changelog.
- Deprecated fields are marked `deprecated: true` in OpenAPI and kept for at least one app release cycle.

## 12. Realtime events

Every message has the same four fields. Event names are `<resource>.<past_tense_verb>`; `id` identifies the message, so clients can drop a repeated one; `data` carries the resource id and the changed fields:

```json
{
  "event": "booking.status_changed",
  "id": "01938b6f-0a2b-7c3d-8e4f-6a7b8c9d0e1f",
  "occurred_at": "2026-12-05T08:30:00Z",
  "data": { "id": "01938b6e-7c1a-7d2e-9f00-5a1b2c3d4e5f", "status": "in_progress" }
}
```

Event payloads follow the same field rules as REST responses and are defined with AsyncAPI in `asyncapi/`. Messages about the connection itself are named `connection.<state>` and `token.expired`.
