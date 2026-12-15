"""Local in-process ingest of Tulare County public documents (v3 -- Drupal).

v2 scraped the Questys CMX portal (publicdocs.co.tulare.ca.us/File.ashx?id=N).
That portal redirected permanently to tularecounty.ca.gov (Drupal 10) in late
2026. v3 reads direct download URLs from the manifest produced by the updated
_questys_harvest.py and downloads files from those URLs without needing a
Questys session cookie.

Backward-compatible: manifests from v2 that contain only integer IDs with no
'url' field are still accepted (the File.ashx URL is reconstructed from the ID
so old manifests can be retried, though those URLs will also 404 now).

v3 changes:
- No Questys session warmup required.
- Download URL read from manifest['ids'][key]['url'] field.
- Throttle maintained: 3 sec between downloads + 20 sec every 10.
- Same retry / login-page-rejection / dedup logic as v2.
"""

import hashlib
import json
import sys
import time
from pathlib import Path

# CRITICAL: init_db before importing webhook helpers
from oraculus_di_auditor.db.session import init_db

init_db()

import argparse as _argparse  # noqa: E402

from curl_cffi import requests  # noqa: E402

from oraculus_di_auditor.interface.routes.webhook import (  # noqa: E402
    _dedup_check,
    _persist_tier1_result,
    _record_seen_hash,
    _run_tier1_pipeline,
)

_ap = _argparse.ArgumentParser(description="Questys local ingest")
_ap.add_argument(
    "--manifest",
    default="_questys_harvested_ids.json",
    help=(
        "Harvested IDs manifest (default: BOS harvest; "
        "pass _questys_tcpd_ids.json for TCPD probation run)"
    ),
)
_ap.add_argument(
    "--jurisdiction",
    default="tulare-county",
    help="ODIA jurisdiction tag (use 'tcpd' for Probation Department docs)",
)
_ap.add_argument(
    "--log",
    default=None,
    help="Log file path (default: _questys_<jurisdiction>_ingest_log.json)",
)
_ARGS = _ap.parse_args()

UA = "chrome131"
# Retained for backward-compat reconstruction of old Questys File.ashx URLs
# (those 404 now but old manifests will at least not crash on startup).
_QUESTYS_LEGACY_BASE = "https://publicdocs.co.tulare.ca.us/questys.cmx.webclient/"
JURISDICTION = _ARGS.jurisdiction
MANIFEST = _ARGS.manifest
LOG_PATH = _ARGS.log or f"_questys_{JURISDICTION.replace('-', '_')}_ingest_log.json"
EXT_FILTER = {".pdf", ".doc", ".docx", ".html", ".htm", ".tif", ".tiff"}

PAUSE_BETWEEN_DOWNLOADS_SEC = 3.0
LONG_PAUSE_EVERY_N = 10
LONG_PAUSE_SEC = 20.0

RETRY_BACKOFF_SEC = 60.0
MAX_RETRIES = 3
LOGIN_PAGE_MAX_BYTES = 60_000
MIN_REAL_FILE_BYTES = 1000  # below this is suspicious for PDF/DOC/TIFF


def is_login_page(content_type: str, body: bytes) -> bool:
    ct = (content_type or "").lower()
    if "text/html" not in ct:
        return False
    if len(body) > LOGIN_PAGE_MAX_BYTES:
        return False
    head = body[:8000].lower()
    return any(
        m in head
        for m in (
            b"login.aspx",
            b"<title>login",
            b"questys solutions",
            b"sign in",
        )
    )


def looks_like_real_file(content_type: str, body: bytes) -> bool:
    """True iff this looks like a non-trivial document of the expected type."""
    if len(body) < MIN_REAL_FILE_BYTES:
        return False
    ct = (content_type or "").lower()
    # If server says it's HTML and it's small, it's probably an error
    if "text/html" in ct and not body.lower().lstrip().startswith(b"<!doctype html"):
        return False
    return True


def fetch_with_retry(sess, url, ext_hint=""):
    """GET with retry on suspicious tiny responses."""
    last_resp = None
    for attempt in range(MAX_RETRIES):
        try:
            r = sess.get(url, timeout=60, allow_redirects=True)
        except Exception as exc:
            return None, f"network error: {exc}"
        last_resp = r
        ct = r.headers.get("content-type", "")
        if r.status_code != 200:
            return r, f"http {r.status_code}"
        if is_login_page(ct, r.content):
            return r, "login_page"
        if looks_like_real_file(ct, r.content):
            return r, "ok"
        # Suspicious tiny response — back off and retry
        print(
            f"    retry {attempt+1}/{MAX_RETRIES}: got {len(r.content)}B "
            f"ct={ct} — sleeping {RETRY_BACKOFF_SEC}s"
        )
        time.sleep(RETRY_BACKOFF_SEC)
    return (
        last_resp,
        f"persistent_tiny_response ({len(last_resp.content) if last_resp else 0}B)",
    )


def load_manifest():
    return json.loads(Path(MANIFEST).read_text(encoding="utf-8-sig"))["ids"]


def load_log():
    if Path(LOG_PATH).exists():
        try:
            return json.loads(Path(LOG_PATH).read_text(encoding="utf-8-sig"))
        except Exception:
            return {}
    return {}


def save_log(log):
    Path(LOG_PATH).write_text(json.dumps(log, indent=2), encoding="utf-8")


def main():  # noqa: C901
    manifest = load_manifest()
    log = load_log()

    # Resume: only skip rows that are TRULY done (completed + non-tiny bytes)
    todo = []
    for did, meta in manifest.items():
        prev = log.get(did)
        if (
            prev
            and prev.get("status") == "completed"
            and prev.get("bytes", 0) > MIN_REAL_FILE_BYTES
        ):
            continue
        ext = "." + (meta.get("ext") or "").lower()
        if ext not in EXT_FILTER:
            continue
        todo.append((did, meta))

    print(f"manifest: {len(manifest)} IDs  |  resume log: {len(log)} entries")
    done_count = sum(1 for d, _ in todo if d in log)
    print(f"to ingest: {len(todo)} (skipped {len(log) - done_count} truly-done)")

    if not todo:
        return

    sess = requests.Session(impersonate=UA)
    # No session warmup needed -- Drupal serves direct URLs without cookies.

    start = time.time()
    completed = 0
    findings_total = 0
    rejected_login = 0
    download_failed = 0

    for i, (did, meta) in enumerate(todo, 1):
        fn = meta.get("filename") or f"tulare_{did}.{meta.get('ext', 'bin')}"
        ext = meta.get("ext", "")
        # v3 manifests carry a direct 'url' field; v2 (legacy Questys) manifests
        # do not -- fall back to reconstructed File.ashx URL for backward compat.
        url = meta.get("url") or f"{_QUESTYS_LEGACY_BASE}File.ashx?id={did}&v=1"
        # matter_id: use URL path for v3 manifests, integer key for v2
        matter_id = meta.get("url", "").split("tularecounty.ca.gov")[-1] or str(did)

        # Throttling between downloads
        if i > 1:
            time.sleep(PAUSE_BETWEEN_DOWNLOADS_SEC)
            if (i - 1) % LONG_PAUSE_EVERY_N == 0:
                print(f"  -- long pause {LONG_PAUSE_SEC}s after {i-1} downloads --")
                time.sleep(LONG_PAUSE_SEC)

        r, status = fetch_with_retry(sess, url, ext_hint=ext)
        if status != "ok":
            if status == "login_page":
                rejected_login += 1
                log[did] = {
                    "status": "rejected_login_page",
                    "bytes": len(r.content) if r else 0,
                    "filename": fn,
                    "ext": ext,
                }
            else:
                download_failed += 1
                log[did] = {
                    "status": "download_failed",
                    "reason": status,
                    "bytes": len(r.content) if r else 0,
                    "filename": fn,
                    "ext": ext,
                }
            print(f"  [{i:>3}/{len(todo)}] id={did} fn={fn[:50]:<50}  FAIL: {status}")
            save_log(log)
            continue

        sha256 = hashlib.sha256(r.content).hexdigest()
        if _dedup_check(sha256):
            log[did] = {
                "status": "already_seen",
                "sha256": sha256,
                "filename": fn,
                "ext": ext,
                "bytes": len(r.content),
            }
            nb = len(r.content)
            print(f"  [{i:>3}/{len(todo)}] id={did} fn={fn[:50]:<50}  dedup ({nb}B)")
            continue

        portal_url = url  # direct Drupal URL (or legacy File.ashx for v2 manifests)
        from datetime import UTC, datetime

        _today = datetime.now(UTC).strftime("%Y-%m-%d")
        corpus_path = f"{JURISDICTION}/{_today}/{fn}"

        try:
            result = _run_tier1_pipeline(
                file_bytes=r.content,
                filename=fn,
                jurisdiction_id=JURISDICTION,
                matter_id=matter_id,
                portal_url=portal_url,
                corpus_path=corpus_path,
            )
        except Exception as exc:
            log[did] = {
                "status": "pipeline_failed",
                "error": str(exc)[:200],
                "bytes": len(r.content),
                "filename": fn,
                "ext": ext,
            }
            print(
                f"  [{i:>3}/{len(todo)}] id={did} fn={fn[:50]:<50}  PIPELINE ERR: {exc}"
            )
            save_log(log)
            continue

        try:
            doc_id = (result.get("document") or {}).get("document_id")
            _record_seen_hash(
                sha256=sha256, document_id=doc_id, jurisdiction_id=JURISDICTION
            )
            _persist_tier1_result(
                sha256=sha256,
                filename=fn,
                jurisdiction_id=JURISDICTION,
                result=result,
                matter_id=matter_id,
                portal_url=portal_url,
                corpus_path=corpus_path,
            )
            # Counter-archive: write raw bytes + manifest + findings to
            # data/archive/{jurisdiction}/{date}/{sha256[:12]}/
            try:
                from oraculus_di_auditor.ingestion.archive import write_archive_entry

                write_archive_entry(
                    file_bytes=r.content,
                    filename=fn,
                    jurisdiction=JURISDICTION,
                    sha256=sha256,
                    findings=result.get("findings") or {},
                    matter_id=matter_id,
                    portal_url=portal_url,
                    corpus_path=corpus_path,
                )
            except Exception as arc_exc:
                print(f"  [{i:>3}/{len(todo)}] id={did}  archive warn: {arc_exc}")
        except Exception as exc:
            print(f"  [{i:>3}/{len(todo)}] id={did}  persist warn: {exc}")

        findings_count = (result.get("findings") or {}).get("count", 0)
        score = result.get("recursive_scalar_score", 1.0)
        completed += 1
        findings_total += findings_count
        log[did] = {
            "status": "completed",
            "sha256": sha256,
            "filename": fn,
            "ext": ext,
            "bytes": len(r.content),
            "findings": findings_count,
            "score": score,
        }
        print(
            f"  [{i:>3}/{len(todo)}] id={did} fn={fn[:50]:<50}  "
            f"OK {len(r.content):>9}B findings={findings_count} score={score:.3f}"
        )

        if i % 5 == 0:
            save_log(log)

    save_log(log)
    elapsed = time.time() - start
    print()
    print("=== DONE ===")
    print(f"  completed:         {completed}")
    print(f"  download failed:   {download_failed}")
    print(f"  login-page reject: {rejected_login}")
    print(f"  total findings:    {findings_total}")
    print(f"  elapsed:           {elapsed:.0f}s ({elapsed/60:.1f} min)")


if __name__ == "__main__":
    sys.exit(main() or 0)
