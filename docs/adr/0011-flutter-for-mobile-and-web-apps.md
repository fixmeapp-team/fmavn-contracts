# 0011. Flutter for the customer and partner apps on mobile and web

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-32, FMG-35

## Context

The rebuild has test repositories for both mobile and web, for both sides of the marketplace (`fmavn-test-mobile-customer`, `fmavn-test-web-customer`, `fmavn-test-mobile-partner`, `fmavn-test-web-partner`), but only two app repositories (`fmavn-app-customer`, `fmavn-app-partner`). The legacy apps are already Flutter, and Flutter builds iOS, Android and web from one codebase.

## Decision

- `fmavn-app-customer` builds the customer app for iOS, Android **and web** from one Flutter codebase.
- `fmavn-app-partner` builds the partner app for iOS, Android **and web** from one Flutter codebase.
- There is no separate customer or partner web repository.
- The back-office stays in `fmavn-web-admin`; its framework is that repository's own decision.

## Consequences

- One code path per app: features, API client and business rules are written once for all platforms.
- Code that uses device features (push, camera, location, background location for partners, file system) needs a web fallback or must be hidden on web.
- Flutter web draws to a canvas, so:
  - the `fmavn-test-web-*` suites must drive the app through Flutter's semantics tree (enable semantics in test builds and give key widgets semantic labels) or use Flutter `integration_test` in a browser;
  - public pages that need search engine indexing (service landing pages, news) are poor fits for Flutter web and may need a separate static site later.
- First load on web is larger than a typical web app; measure it and use deferred loading for heavy screens.
- The API must allow the apps' web origins (CORS), and web sign-in must store tokens safely in the browser.
- The generated Dart API client from `fmavn-contracts` serves all platforms.
