# 0012. Multi-language customer and partner apps, starting with Vietnamese and English

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-41

## Context

The legacy apps and data are bilingual: catalog names, notification templates, legal pages and quick replies are stored as `{ "vi": ..., "en": ... }`. In practice most accounts have no language set (17,059 of 22,195), 5,090 chose Vietnamese and 46 English. The product owner wants the customer and partner apps ready for more languages, starting with Vietnamese and English.

## Decision

- `fmavn-app-customer` and `fmavn-app-partner` are fully localizable on every platform (ADR 0011): no user-facing text is hard-coded; all app strings live in translation files.
- v1 languages: **Vietnamese (`vi`, default)** and **English (`en`)**. Adding a language must need no code change in the API and only translation files in the apps.
- Language codes are **BCP 47** tags (`vi`, `en`).
- Each account stores a preferred `language`; the apps send `Accept-Language` on every request; the API answers server-made text (errors, notifications, emails, SMS) in that language, falling back to `vi`.
- Content that admins write (service names and descriptions, notification templates, legal pages, vouchers) is stored and returned as a map keyed by language code; the admin edits every supported language.
- Numbers, dates and money are formatted on the device from the locale; the API sends raw values (see [`api-naming.md`](../conventions/api-naming.md)).

## Consequences

- The list of supported languages is configuration, returned by the API so the apps and admin can show the right language choices.
- Missing translations fall back to `vi`, then to the first available language; never to an empty string.
- Translation work becomes part of the definition of done for any user-facing feature.
- The web admin is not covered by this ADR; its language support is decided in `fmavn-web-admin`.
