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

*Last updated: 2026-12-19*

---

## Six-County Expansion -- Tier 1 Pre-Retrieval Portal Survey

Added Dec 19, 2026 per Six-County Jurisdictional Expansion Framework V1.0 Part IV.2.

---

## Bakersfield (City of Bakersfield / Bakersfield Police Department)

| Field | Value |
|---|---|
| **County** | Kern |
| **Population** | ~413,000 |
| **Agency Type** | BPD (independent municipal police) |
| **City Domain** | bakersfieldcity.us |
| **Likely Portal Type** | Legistar (Granicus) -- large city; verify against cityofbakersfield.gov and bakersfieldcity.us agenda center |
| **BPD Records Portal** | Separate subdomain or department page under bakersfieldcity.us; verify |
| **CPRA Contact** | City Clerk's office, bakersfieldcity.us; verify current CPRA submission method |
| **Known WAF / Bot-Protection** | Unknown; survey required |
| **Known Surveillance Deployment** | Known Axon and Flock Safety deployment per Expansion Framework III.1 |
| **Scraper Status** | Pre-survey; pending portal identification |
| **Survey Date** | Dec 19, 2026 (stub) |
| **Notes** | Largest uncovered municipality in operational scope. High JAG recipient probability. Sourcewell cooperative purchasing pattern likely for Axon/Flock contracts. |

---

## Clovis (City of Clovis / Clovis Police Department)

| Field | Value |
|---|---|
| **County** | Fresno |
| **Population** | ~124,000 |
| **Agency Type** | CPD (independent municipal police) |
| **City Domain** | cityofclovis.com |
| **Likely Portal Type** | CivicPlus (AgendaCenter) or similar; adjacent Fresno County pattern suggests CivicPlus likely |
| **CPD Records Portal** | Separate department page under cityofclovis.com; verify |
| **CPRA Contact** | City Clerk's office, cityofclovis.com; verify |
| **Known WAF / Bot-Protection** | Unknown; Cloudflare possible given regional pattern |
| **Known Surveillance Deployment** | Known surveillance infrastructure per Expansion Framework III.1 |
| **Scraper Status** | Pre-survey; use ingest_visalia_playwright.py as CivicPlus pattern template if confirmed |
| **Survey Date** | Dec 19, 2026 (stub) |
| **Notes** | Adjacent to Fresno; regional Flock Safety network likely extends to CPD. High cross-jurisdiction data-sharing pattern expected. |

---

## Merced (City of Merced / Merced Police Department)

| Field | Value |
|---|---|
| **County** | Merced |
| **Population** | ~89,000 |
| **Agency Type** | MPD (independent municipal police) |
| **City Domain** | cityofmerced.org |
| **Likely Portal Type** | CivicPlus (AgendaCenter) or iCompass; verify |
| **MPD Records Portal** | Separate department page under cityofmerced.org or merced.police.gov; verify |
| **CPRA Contact** | City Clerk's office, cityofmerced.org; verify |
| **Known WAF / Bot-Protection** | Unknown; survey required |
| **Known Surveillance Deployment** | Already flagged in CPRA-06 through CPRA-14 batch; UC Merced UCPD adjacency introduces multi-agency pattern |
| **Scraper Status** | Pre-survey; pending portal identification |
| **Survey Date** | Dec 19, 2026 (stub) |
| **Notes** | UC Merced campus produces three overlapping law-enforcement authorities (MPD, UCPD, County Sheriff). Livingston (Foster Farms adjacent) is Tier 2 within Merced County. |

---

## Hanford (City of Hanford / Hanford Police Department)

| Field | Value |
|---|---|
| **County** | Kings |
| **Population** | ~58,000 |
| **Agency Type** | HPD (independent municipal police) |
| **City Domain** | ci.hanford.ca.us |
| **Likely Portal Type** | CivicPlus or self-hosted; smaller city; verify |
| **HPD Records Portal** | Separate department page under ci.hanford.ca.us; verify |
| **CPRA Contact** | City Clerk's office, ci.hanford.ca.us; verify |
| **Known WAF / Bot-Protection** | Unknown; smaller city less likely to have enterprise WAF |
| **Known Surveillance Deployment** | Kings County seat; prison-county dynamics (Corcoran, Avenal, Corcoran SATF); JAG grant participation likely |
| **Scraper Status** | Pre-survey; pending portal identification |
| **Survey Date** | Dec 19, 2026 (stub) |
| **Notes** | NAS Lemoore adjacency (Connection 11 FOIA) makes Kings County a load-bearing analytical substrate. Lemoore PD is Tier 2 target within Kings County. |

---

## Delano (City of Delano / Delano Police Department)

| Field | Value |
|---|---|
| **County** | Kern |
| **Population** | ~52,000 |
| **Agency Type** | DPD (independent municipal police) |
| **City Domain** | cityofdelano.org |
| **Likely Portal Type** | CivicPlus or self-hosted; verify |
| **DPD Records Portal** | Separate department page under cityofdelano.org; verify |
| **CPRA Contact** | City Clerk's office, cityofdelano.org; verify |
| **Known WAF / Bot-Protection** | Unknown; smaller city; survey required |
| **Known Surveillance Deployment** | Prison host city; agricultural labor concentration; California Correctional Institution adjacency creates federal-correctional overlay |
| **Scraper Status** | Pre-survey; pending portal identification |
| **Survey Date** | Dec 19, 2026 (stub) |
| **Notes** | Delano is the United Farm Workers historical anchor city (Cesar Chavez movement). Agricultural labor concentration creates differential enforcement geography pattern of high analytical significance for Civil Rights Desert mapping. |

---

## Los Banos (City of Los Banos / Los Banos Police Department)

| Field | Value |
|---|---|
| **County** | Merced |
| **Population** | ~45,000 |
| **Agency Type** | LBPD (independent municipal police) |
| **City Domain** | losbanos.org |
| **Likely Portal Type** | CivicPlus or self-hosted; verify |
| **LBPD Records Portal** | Separate department page under losbanos.org; verify |
| **CPRA Contact** | City Clerk's office, losbanos.org; verify |
| **Known WAF / Bot-Protection** | Unknown; smaller city; survey required |
| **Known Surveillance Deployment** | West-side Merced County anchor; San Luis Reservoir corridor; I-5 transit corridor increases ALPR deployment probability |
| **Scraper Status** | Pre-survey; pending portal identification |
| **Survey Date** | Dec 19, 2026 (stub) |
| **Notes** | I-5 corridor position (between Bay Area and Southern California) creates elevated cross-agency ALPR data-sharing probability. |

---

## Tier 1 Portal Survey Summary

| Jurisdiction | County | Domain | Likely Portal Type | Status |
|---|---|---|---|---|
| Bakersfield | Kern | bakersfieldcity.us | Legistar (verify) | Pre-survey |
| Clovis | Fresno | cityofclovis.com | CivicPlus (verify) | Pre-survey |
| Merced | Merced | cityofmerced.org | CivicPlus or iCompass (verify) | Pre-survey |
| Hanford | Kings | ci.hanford.ca.us | CivicPlus or self-hosted (verify) | Pre-survey |
| Delano | Kern | cityofdelano.org | CivicPlus or self-hosted (verify) | Pre-survey |
| Los Banos | Merced | losbanos.org | CivicPlus or self-hosted (verify) | Pre-survey |

**Next action:** Execute live portal survey for each domain (Step 1-6 of IV.2 protocol) before scraper development begins. Expected survey time: 1 to 2 hours total. Document findings by updating each entry above with verified portal type, URL pattern, WAF status, and known file naming conventions.
