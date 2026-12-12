# Browser E2E

**FAIL** for hydration and mobile layout. **PARTIALLY VERIFIED** for interaction coverage.

Chromium reached all 11 authenticated routes, logged in and out, and fetched real data from isolated Uvicorn. The first attempt connected to an unexpected listener and was preserved separately. The successful run used the cached production build via isolated loopback host mappings. Twelve 1920×1080 screenshots and one mobile screenshot are under ../screenshots/.

- React error 418 appeared during authenticated navigation. A likely contributing cause is the session provider reading browser session storage on first render while the server initializes unauthenticated. [React 418](https://react.dev/errors/418)
- At 390px viewport width, the findings document extended to 505px.
- Synthetic fixtures appeared in Findings, AWS and API views. The report captures actual response statuses, frontend text and backend risk metrics.
- The investigations page lists agent names statically. It showed the no-analysis state, so populated citation interactions were not established.
- Exhaustive button and filter checks and automated accessibility were outside the browser sample. The frontend graph is reconstructed separately from persisted findings and incidents. There is no backend graph endpoint to compare its serialized edges.

A second isolated pass verified five interaction groups with real HTTP responses: overview totals, finding source/search/reset and drawer, displayed citation links, authorized rejection and expanded audit JSON, and incident selection. Citation display used the actual S08 recorded analysis loaded as a fixture. The incident and a valid pending local approval were seeded for the browser interaction. The initial interaction locator failed because it omitted the synthetic badge from the visible row name. The corrected check passed. See ../security/browser_interactive.json and ../screenshots/interactive/.
