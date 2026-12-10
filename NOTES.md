# Notes
- **What broke:** Starter issue involved min-years parsing ("0-2 yrs", "1-3 years"), case-sensitive city aliases/dedupe, tracking params, and senior posts shadowing fresher duplicates.
- **Feed logic:** `jobfeed/feed.py` normalizes cities/aliases, takes lowest year (fresher <= 1), strips tracking params, filters freshers before `dedupe`, and provides `search()` + `export_feed()` (newest first).
- **Data & tests:** Generated `docs/jobs.json` (176 fresher jobs from 325 raw); added 9 tests in `tests/test_search.py` alongside unmodified `tests/test_feed.py` (12 passed).
- **Frontend:** Built mobile-first static UI in `docs/index.html`, `docs/styles.css`, and `docs/app.js` (no framework/build) with dynamic city filter, title/company search, and loading/error states.
- **Thrown away:** Dropped 149 rows from `docs/jobs.json` (non-fresher >1 yr, duplicate company+title+city, or tracking-param URLs); no backend HTTP server built (static frontend track chosen).
- **Known limits:** Static `docs/jobs.json` snapshot with client-side filtering; `file://` requires an HTTP server for `fetch`; no live headless browser screenshot check was run.
