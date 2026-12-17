# Portal Metamorphisms Log

Catalog of changes observed in public records portals across the Visalia/Tulare area
during corpus collection (June 2026 through December 2026). Each entry records the
original access method, what changed, when the change was detected, and the adaptation
adopted or recommended.

---

## Visalia CivicPlus (City of Visalia)

| Field | Value |
|---|---|
| **Portal URL** | `https://www.visalia.gov/AgendaCenter/` |
| **Original method** | `curl` / `wget` on `AgendaCenter/Search/` page; extract `href="/AgendaCenter/ViewFile/..."` links |
| **Script** | `scripts/visalia_ingest.sh` (curl-based) |
| **Change detected** | 2026-12-17 |
| **Symptom** | Portal returns 90-byte Cloudflare JS-challenge page instead of HTML; 0 links extracted |
| **Root cause** | Cloudflare Bot Management added to visalia.gov CDN layer |
| **Adaptation** | `scripts/ingest_visalia_playwright.py` -- Playwright + Chromium browser session bypasses JS challenge; waits for `networkidle`, then extracts ViewFile links |
| **Status** | Script created 2026-12-17; pending live test run |

---

## Legistar API (Visalia, Tulare, Tulare County, TCDA)

| Field | Value |
|---|---|
| **Jurisdictions** | `visalia`, `tulare`, `tularecounty`, `tcda` |
| **Portal** | `webapi.legistar.com/v1/{client}/matters` |
| **Original method** | `scripts/ingest_legistar.py --client {client}` |
| **Change detected** | 2026-12-17 |
| **Symptom** | HTTP 403 Forbidden on all four clients |
| **Root cause** | None of these jurisdictions are on the public Legistar API; original Visalia ingest used CivicPlus, not Legistar |
| **Adaptation** | Use CivicPlus Playwright script for Visalia; use PrimeGov for TCPD; direct portal scraping for Tulare city |
| **Status** | Confirmed closed -- Legistar not applicable for these clients |

---

## Tulare City Agendas (City of Tulare)

| Field | Value |
|---|---|
| **Portal URL** | `https://www.tulare.ca.gov/government/agendas-staff-reports-minutes-audio-listing/-toggle-allpast` |
| **Original method** | `curl` / `WebFetch`; direct HTTP download of PDF links |
| **Change detected** | 2026-12-17 (HTTP 403 from automated client) |
| **Symptom** | HTTP 403 Forbidden returned to automated HTTP clients; human browser succeeds |
| **Root cause** | Akima anti-bot / WAF system deployed on tulare.ca.gov; detects and blocks non-browser traffic patterns |
| **History** | Prior successful ingest (pre-2026-12) adapted multiple times mid-run due to repeated Akima interference; corpus was ultimately collected manually |
| **Adaptation** | `scripts/ingest_tulare_playwright.py` -- Playwright + Chromium browser session mimics real browser; click expand-all toggles before collecting links |
| **Status** | Script created 2026-12-17; Akima may still block headless Chromium -- use `--no-headless` flag for visual debugging or collect manually for initial corpus |

---

## Tulare County PrimeGov (TCPD BOS Agendas)

| Field | Value |
|---|---|
| **Portal** | `primegov.com` / TCPD PrimeGov instance |
| **Script** | `scripts/ingest_tcpd.py` |
| **Change detected** | 2026-12-17 |
| **Symptom** | Old individual document links (from pre-2026 agendas) rotated/expired; direct PDF URLs return 404. Compiled packet links remain stable. |
| **Impact** | 155 of 1,281 historical documents returned download failures during Dec 2026 ingest run |
| **Adaptation** | Compiled packet approach stable for 94% of corpus; expired individual links skipped (documents already in DB from prior harvest). 19 new documents found in Dec 2026 run. |
| **Status** | Operational; individual link expiry is expected maintenance behavior |

---

## Visalia Police Department (VPD)

| Field | Value |
|---|---|
| **Portal** | Under Visalia city domain (`visalia.gov`) -- Departments tab |
| **Original method** | N/A -- no independent portal; documents accessed via parent Visalia site |
| **Status** | 337 docs / 4,571 findings in DB (collected through 2026-06-16). VPD does not have an independent domain. |
| **Notes** | CPRA-VPD-FLOCK-001 drafted 2026-10-17. For future ingest, navigate from Visalia CivicPlus Departments section. |

---

## Tulare County District Attorney (TCDA)

| Field | Value |
|---|---|
| **Portal** | Under Tulare County web domain -- tab within tularecounty.ca.gov |
| **Original method** | Direct HTTP access to county subdomain |
| **Status** | 97 docs / 102 findings in DB. Zero CRITICAL (compliance baseline anchor). |
| **Notes** | TCDA has no independent scraper; documents accessed via county portal navigation. Browser-based approach required if portal adds bot protection. |

---

## Pattern Summary

| Portal Type | Anti-Bot System | Current Approach |
|---|---|---|
| Cloudflare-protected (visalia.gov) | Cloudflare Bot Management | Playwright + Chromium |
| WAF-protected (tulare.ca.gov) | Akima anti-bot / WAF | Playwright + Chromium (may need manual fallback) |
| PrimeGov compiled packets (TCPD) | None detected | Direct HTTP + compiled packet URLs |
| Legistar API (not applicable) | 403 by policy | Direct portal scraping instead |
| CivicPlus (generic) | Varies | Playwright preferred for JS-rendered pages |

---

*Last updated: 2026-12-17*
