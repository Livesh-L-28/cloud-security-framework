# Frontend runtime remediation

The provider previously read session storage on initial browser render while the server initialized unauthenticated. The new external store exposes the same initial snapshot to server and hydration, then resolves the browser session. The sidebar uses compact navigation at small widths and the findings table scrolls within its container. The investigation panel displays the persisted terminal status.

The production build passed. Chromium checked all eleven authenticated routes, and four representative routes at each of 1920×1080, 1440×900, 1280×720, 768×1024 and 390×844. Document overflow was zero in 20/20 viewport-route checks and no hydration error was recorded. Five interaction groups passed on recheck, including persisted unverified status and the expected absence of citations. A few navigation requests were canceled during route changes. Screenshots and raw records are available in screenshots/ and security/.
