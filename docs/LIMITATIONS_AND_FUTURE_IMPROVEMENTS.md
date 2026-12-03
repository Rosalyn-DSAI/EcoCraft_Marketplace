# Limitations and future improvements

[Back to README](../README.md) · [Documentation index](README.md)

- Checkout and estimated payouts do not transfer real money; refunds and returns are not implemented.
- Sign-out clears browser session storage but does not centrally revoke issued JWTs before expiry. Session and page recovery are tab-scoped; temporary UI state is not fully restored.
- Artist verification and carrier tracking depend on manual or external processes. Password recovery and production audit logging are not implemented.
- MarketPulse counts can differ from storefront availability; current-state analytics cannot reconstruct all historical changes.
- Live concurrency and transaction scenarios require further integration testing.
- Customer and artist Orders count badges are deferred UI enhancements.
