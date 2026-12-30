# 0014. The web apps keep the refresh token in the browser's local storage

- **Status**: Proposed
- **Date**: 2026-12-29
- **Tickets**: FMA-99, FMA-94, FMA-95

## Context

- FixMeApp and FixMeApp - Partners also run in a browser (ADR 0011). Mobile comes first, and some limits on web are acceptable.
- Signing in returns the tokens in the JSON body. The access token lasts 15 minutes, the refresh token 30 days. A refresh token works once; using an old one again ends the session.
- On phones the refresh token is in the Keychain or encrypted with a Keystore key. A browser has no such place for a script. Whatever our page can read, another script running in our page can read too.
- Without storage, people would need a new SMS code after every reload. Each SMS costs money.

## Options

1. **Local storage of the browser**, with the tokens in the JSON body as today.
   - Pros: works now; one way of signing in for all platforms; no cookies, so other websites cannot make requests in the person's name (CSRF).
   - Cons: a foreign script in our page could copy the refresh token and use it elsewhere for up to 30 days, or until the person signs out.
2. **`HttpOnly` cookie**, set by the API.
   - Pros: no script can read the token.
   - Cons: the contract and the API get a second way of signing in, for web only. It needs CORS with credentials and protection against CSRF. App and API must be under the same main domain, because browsers block cookies of other sites. A foreign script could still act for the person while the page is open.
3. **Memory only.** Safest, but every reload asks for a new SMS code.

**Recommendation**: option 1 now. Look at option 2 again before the web apps handle online payment or partner wallets, because a stolen session is worth more then.

## Decision

We will keep the refresh token in local storage on web, and the access token in memory only. The API sends no cookies, and its CORS rules allow none.

## Consequences

- The web apps must not load scripts of other companies, such as trackers or chat widgets, into the page that holds the session. Serve the apps with a `Content-Security-Policy` header that enforces this. This is work for hosting (`fmavn-infra`).
- All tabs of a browser share one refresh token. When two tabs refresh at the same moment, the API sees a token used twice and signs the person out. Before the apps renew tokens while they run, they need a lock across tabs (Web Locks API), and must read the stored token again just before they use it.
- Safari deletes local storage after seven days without a visit to the site. The person then signs in again.
- Signing out must delete the stored token as well as end the session.
- A change to option 2 needs a new ADR, a contract change and its own ticket.
