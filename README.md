# fmavn-contracts

The API contract for FixMeApp: what the API accepts and returns, written before any code. `fmavn-api` implements it; the customer and partner apps, the admin web and the test repositories are built and tested against it.

| Path | What it holds |
|---|---|
| `openapi/` | OpenAPI 3.1 source, split into files (edit these) |
| `dist/openapi.yaml` | The same contract bundled into one file (generated, committed; other repositories fetch this) |
| `docs/conventions/` | Naming and format rules every endpoint follows ([api-naming.md](docs/conventions/api-naming.md)) |
| `docs/adr/` | Architecture decisions that span repositories ([index](docs/adr/README.md)) |
| `docs/legacy-domain-inventory.md` | What the legacy system stores and does, as input for the contract |
| `scripts/` | Checks for the project's own conventions |

## Commands

Needs Node.js 20 or later, and Python 3 with PyYAML (`pip install pyyaml`) for `npm run check`.

```sh
npm ci              # install the pinned tools
npm run lint        # validate the OpenAPI source (Redocly, strict rules)
npm run bundle      # write dist/openapi.yaml; commit the result
npm run preview     # browse the docs at http://localhost:8080
npm run check       # bundle, lint both files and run the convention checks; run before every pull request
```

A pull request that changes `openapi/` must also commit the regenerated `dist/openapi.yaml`.

## Layout of `openapi/`

```
openapi/
├── openapi.yaml            root: info, servers, security, tags, paths, shared components
├── shared/                 building blocks every module reuses
│   ├── schemas/            ProblemDetails, FieldError, ResourceId, Timestamp, MoneyAmount,
│   │                       CurrencyCode, LanguageCode, LocalizedText, ListPage
│   ├── parameters/         Limit, Cursor, Sort, SearchQuery, Include, IncludeTotal,
│   │                       AcceptLanguage, IdempotencyKey
│   ├── responses/          BadRequest (400) … ServiceUnavailable (503), all problem+json
│   └── headers/            RetryAfter
└── <module>/               one folder per module (system today; identity, catalog, booking … next)
    ├── paths/              one file per path, lower-case with dashes (bookings.yaml, booking-cancel.yaml)
    └── schemas/            one file per schema, named exactly like the schema (Booking.yaml)
```

File names of schemas, parameters, responses and headers must equal their component name: the bundler names components after their files, and code generators turn those names into classes.

## Adding a module

1. Create `openapi/<module>/paths/` and `openapi/<module>/schemas/`.
2. Write each schema in its own file; reference shared parts with relative paths, for example `$ref: ../../shared/schemas/MoneyAmount.yaml`.
3. Write each path in `paths/`; reuse shared parameters and error responses instead of redefining them.
4. Add the paths under `paths:` and a tag under `tags:` in `openapi/openapi.yaml`.
5. Run `npm run check` and commit the regenerated `dist/openapi.yaml`.

## Rules in short

- Names and formats: [api-naming.md](docs/conventions/api-naming.md) (snake_case fields, `/v1` paths, problem+json errors, cursor lists, whole-đồng money with `currency`, `LocalizedText` for admin-written text).
- Every endpoint needs a bearer access token unless it sets `security: []` and is on the public list in `scripts/check_openapi_rules.py`.
- Changes within `/v1` are additive only (section 11 of the conventions).
