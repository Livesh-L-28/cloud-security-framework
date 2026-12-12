# Browser Error Root-Cause Report

## Root Cause of 22 Console Errors and 11 Failed Requests in Initial T6 Run
In the initial `run_t6_browser.py` run, Playwright visited all 12 routes (`/`, `/findings`, `/cloud`, etc.) **without authenticating first**. Protected API calls (`/api/findings`, `/api/governance`, etc.) returned HTTP `401 Unauthorized` (expected fail-closed backend behavior) before the client redirected to `/login`.
