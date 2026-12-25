# fmavn-contracts

The API contract for FixMeApp: what the API accepts and returns, written before any code. `fmavn-api` implements it; the customer and partner apps, the admin web and the test repositories are built and tested against it.

| Path | What it holds |
|---|---|
| `openapi/` | OpenAPI 3.1 source, split into files (edit these) |
| `asyncapi/` | AsyncAPI 3.0 source of the realtime channel: connecting, authentication, events |
| `dist/` | `openapi.yaml` and `asyncapi.yaml`, each bundled into one file (generated, committed; other repositories fetch these) |
| `CHANGELOG.md` | What changed in each version |
| `docs/conventions/` | Naming and format rules every endpoint follows ([api-naming.md](docs/conventions/api-naming.md)) |
| `docs/adr/` | Architecture decisions that span repositories ([index](docs/adr/README.md)) |
| `docs/legacy-domain-inventory.md` | What the legacy system stores and does, as input for the contract |
| `.spectral.yaml`, `spectral/` | The naming and format rules a machine can check, and a file that breaks each of them |
| `scripts/` | The other checks: bundle, shared components, docs, generated clients |

## Commands

Needs Node.js 24.11 or later, Python 3 with the packages in `scripts/requirements.txt` (`pip install -r scripts/requirements.txt`), and Docker for `check:clients`.

```sh
npm ci              # install the pinned tools
npm run bundle      # write dist/; commit the result
npm run preview     # browse the docs at http://localhost:8080
npm run check       # every check below; run before every pull request
```

A pull request that changes `openapi/` or `asyncapi/` must also commit the regenerated files in `dist/`.

## Checks on every pull request

The GitHub Actions workflow [`contract-checks`](.github/workflows/contract-checks.yml) runs the same steps as `npm run check`:

| Command | Fails when |
|---|---|
| `npm run check:bundle` | a file in `dist/` is not what `npm run bundle` writes |
| `npm run lint:openapi` | the contract is not valid OpenAPI, or an example does not match its schema (Redocly) |
| `npm run lint:asyncapi` | the realtime contract is not valid AsyncAPI (AsyncAPI CLI) |
| `npm run lint:names` | a name or shape breaks [api-naming.md](docs/conventions/api-naming.md) (Spectral) |
| `npm run check:rules` | a Spectral rule no longer finds its own mistake in `spectral/tests/broken-openapi.yaml`, a shared component or a sign-in rule changed its meaning, a request carries an amount, an endpoint is public without being on the list, or a realtime message lacks the envelope, a correct name or a valid example |
| `npm run check:docs` | an ADR lacks a section or its row in the index, a relative link is dead, or a JSON example is not valid JSON |
| `npm run check:versions` | the version differs between the contracts, `package.json` and `CHANGELOG.md` |
| `npm run check:clients` | the Dart (`dart-dio`) or TypeScript (`typescript-fetch`) client cannot be generated or does not compile |

A second workflow, [`contract-changes`](.github/workflows/contract-changes.yml), compares the pull request with its base branch. Locally: `npm run check:changes`, which compares with `origin/main`. It fails when:

- a file in `dist/` changed and `CHANGELOG.md` did not;
- the REST contract has a breaking change (found by [oasdiff](https://github.com/oasdiff/oasdiff)), unless the pull request has the label `breaking-change` **and** raises the version as described below. oasdiff cannot read AsyncAPI, so the reviewer looks for breaking changes in the realtime contract.

To add a naming rule: write it in `.spectral.yaml`, and add a line that breaks it to `spectral/tests/broken-openapi.yaml` with a `# breaks: <rule>` comment.

Every tool version is pinned: `package-lock.json`, `scripts/requirements.txt`, and the image tags at the top of `scripts/check_clients.sh` and `scripts/check_changes.py`. After changing the generator's version, generate the Dart client once, run `dart pub get` in it, and copy its `pubspec.lock` to `scripts/clients/dart-dio.pubspec.lock`.

## Using the contract in another repository

Pin a released version; never read `main`, which can change at any time. Every release has the two bundled files attached:

```sh
CONTRACT_VERSION=v0.1.0
curl -fsSLO "https://github.com/fixmeapp-team/fmavn-contracts/releases/download/$CONTRACT_VERSION/openapi.yaml"
curl -fsSLO "https://github.com/fixmeapp-team/fmavn-contracts/releases/download/$CONTRACT_VERSION/asyncapi.yaml"
```

Commit the version, or the files, in your repository. To move to a newer version, read [CHANGELOG.md](CHANGELOG.md), change the version and generate your client again.

## Versions and releases

Both contracts share one version, `info.version`:

| Raise | When | Example |
|---|---|---|
| patch | only descriptions or examples changed | 1.2.0 → 1.2.1 |
| minor | something was added | 1.2.1 → 1.3.0 |
| major | something was removed, renamed or made stricter; only together with a new API version | 1.3.0 → 2.0.0 |

While the version is 0.x, a breaking change raises the minor version (0.1.0 → 0.2.0).

**In every pull request that changes a contract**, add a line under `## [Unreleased]` in `CHANGELOG.md`, in `Added`, `Changed`, `Deprecated`, `Removed` or `Fixed`.

**To release**, normally done by whoever merges the contract change:

1. Open a pull request that sets the new version in `openapi/openapi.yaml`, `asyncapi/asyncapi.yaml` and `package.json` (`npm version --no-git-tag-version 0.2.0`), and in `CHANGELOG.md` puts `## [0.2.0] - <date>` between `## [Unreleased]` and its entries. Run `npm run bundle`. A breaking change does this in its own pull request.
2. After the merge, run the [`release`](.github/workflows/release.yml) workflow on `main`. It runs every check, creates the tag `v0.2.0` and a GitHub release with the changelog section and both files.

## Layout of `openapi/`

```
openapi/
├── openapi.yaml            root: info, servers, security, tags, paths, shared components
├── shared/                 building blocks every module reuses
│   ├── schemas/            ProblemDetails, FieldError, ResourceId, Timestamp, MoneyAmount,
│   │                       CurrencyCode, LanguageCode, LocalizedText, ListPage,
│   │                       ProvinceCode, WardCode
│   ├── parameters/         Limit, Cursor, Sort, SearchQuery, Include, IncludeTotal,
│   │                       AcceptLanguage, IdempotencyKey
│   ├── responses/          BadRequest (400) … ServiceUnavailable (503), all problem+json
│   └── headers/            RetryAfter, CacheControl
└── <module>/               one folder per module (system, identity, geo, catalog, customer, booking)
    ├── paths/              one file per path, lower-case with dashes (bookings.yaml, booking-cancel.yaml)
    └── schemas/            one file per schema, named exactly like the schema (Booking.yaml)
```

File names of schemas, parameters, responses and headers must equal their component name: the bundler names components after their files, and code generators turn those names into classes.

## Adding a module

1. Create `openapi/<module>/paths/` and `openapi/<module>/schemas/`.
2. Write each schema in its own file; reference shared parts with relative paths, for example `$ref: ../../shared/schemas/MoneyAmount.yaml`.
3. Write each path in `paths/`; reuse shared parameters and error responses instead of redefining them.
4. Add the paths under `paths:` and a tag under `tags:` in `openapi/openapi.yaml`.
5. Run `npm run bundle`, then `npm run check`, and commit the regenerated `dist/openapi.yaml`.

## Adding a realtime event

1. Write its payload in `asyncapi/schemas/<EventName>.yaml`, joined with `EventEnvelope.yaml`. `AccountUpdated.yaml` shows how to reuse fields from `openapi/`.
2. Add the message with an example under `components.messages` in `asyncapi/asyncapi.yaml`, and list it in the channel and in an operation.
3. Run `npm run bundle`, then `npm run check`.

## Rules in short

- Names and formats: [api-naming.md](docs/conventions/api-naming.md) (snake_case fields, `/v1` paths, problem+json errors, cursor lists, whole-đồng money with `currency`, `LocalizedText` for admin-written text).
- Every endpoint needs a bearer access token unless it sets `security: []` and is on the public list in `scripts/check_openapi_rules.py`.
- Changes within `/v1` are additive only (section 11 of the conventions), and every change has a line in `CHANGELOG.md`.
