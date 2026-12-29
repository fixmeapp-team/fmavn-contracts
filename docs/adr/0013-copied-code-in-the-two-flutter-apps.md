# 0013. The two Flutter apps keep the same code as a copy, not as a shared package

- **Status**: Proposed
- **Date**: 2026-12-29
- **Tickets**: FMA-92

## Context

The sign-in screens of FixMeApp (`fmavn-app-customer`) and FixMeApp - Partners (`fmavn-app-partner`) have the same layout, rules and errors. They differ in colours, a "Partners" label, some texts and the `app` value sent to the API. The theme, the languages and the API client setup are the same too.

Each app has its own repository ([ADR 0011](0011-flutter-for-mobile-and-web-apps.md)), so shared code must either be copied or be published as a package that both read. After sign-in, the two apps have different screens: customers book, partners receive jobs.

## Options

1. **A copy in each app.** The `lib/` folders are the same, and everything that differs is in one file, `lib/app_shell/app_brand.dart`, and in the texts of `lib/l10n`. Each app builds, tests and releases alone. A fix must be made twice, and the copies can drift apart.
2. **A shared package**, in its own repository or in one of the apps, that both read at a pinned version. A fix is made once. Every change to shared code then needs a pull request for the package, a new version, and a pull request in each app, and one app's need can break the other.

**Recommendation**: option 1. Only sign-in is shared today, it is small, and it will change rarely. Because all differences are in one place, the copy can become a package later without changing the screens.

## Decision

We will keep a copy of the shared code in each app:

- `lib/` is the same in both apps, except `lib/app_shell/app_brand.dart` and `lib/l10n/*.arb`, until an app gets screens of its own.
- A change to shared code is made in both repositories under the same ticket.
- We will look at this again when a third feature is shared, or when a fix was forgotten in one of the apps.

## Consequences

- Each app can be built and released without the other.
- Reviewers of a shared change compare the two pull requests. `diff -r` of the two `lib/` folders shows only the brand file and the texts.
- A fix costs a second pull request.
- Affected repositories: `fmavn-app-customer`, `fmavn-app-partner`.
