"""Counter-archive writer (v3.9.3).

Every document that passes through the ingest pipeline is preserved in a
human-navigable local archive tree so that every evidence artifact, its
extracted metadata, and all findings can be reviewed and cross-referenced
independently of the SQLite database.

Archive layout:
    data/archive/{jurisdiction}/{YYYY-MM-DD}/{sha256[:12]}/
        original.{ext}      -- raw file bytes, bit-for-bit copy of what was ingested
        manifest.json       -- chain-of-custody record
        manifest.json.sig   -- detached Ed25519+ML-DSA-87 signature (when key present)
        findings.json       -- complete findings dict from the analysis pass

manifest.json fields:
    sha256          -- SHA-256 of original bytes
    ingest_at       -- ISO-8601 UTC timestamp
    jurisdiction    -- jurisdiction_id passed to the pipeline
    matter_id       -- portal-native matter identifier (Legistar file number,
                       PrimeGov matter ID, Questys File.ashx ID, etc.)
    portal_url      -- canonical public URL this document was fetched from
    corpus_path     -- human-navigable relative path {jurisdiction}/{date}/{filename}
    source_filename -- original filename as reported by the portal
    file_size_bytes -- byte length of the original file
    audit_pass      -- which pass of analysis produced this archive entry
    engine_version  -- ODIA_VERSION env var at ingest time

manifest.json.sig fields (HybridSignature JSON):
    algorithm       -- "ed25519+ml-dsa-87" | "ed25519"
    ed25519_sig     -- hex-encoded Ed25519 signature over manifest.json bytes
    ml_dsa_sig      -- hex-encoded ML-DSA-87 signature (None when liboqs absent)

The archive is append-only. Each re-analysis (audit pass N+1) writes a new
audit_pass-N+1 subdirectory suffix rather than overwriting the original, so
the delta between passes is preserved.

Usage:
    from oraculus_di_auditor.ingestion.archive import write_archive_entry

    write_archive_entry(
        file_bytes=raw_pdf_bytes,
        filename="AGENDA 14 MAR 2006.pdf",
        jurisdiction="tcpd",
        sha256="abc123...",
        findings={"anomalies": [...]},
        matter_id="164293",
        portal_url="https://publicdocs.co.tulare.ca.us/questys.cmx.webclient/File.ashx?id=164293",
        corpus_path="tcpd/2026-12-15/AGENDA_14_MAR_2006.pdf",
        audit_pass=1,
    )
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Root of the archive tree, relative to the repository root.
# Scripts may override via ODIA_ARCHIVE_DIR env var.
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_DEFAULT_ARCHIVE_ROOT = _REPO_ROOT / "data" / "archive"


def _archive_root() -> Path:
    env = os.environ.get("ODIA_ARCHIVE_DIR", "")
    return Path(env) if env else _DEFAULT_ARCHIVE_ROOT


def _safe_filename(name: str) -> str:
    """Strip characters that are illegal on Windows/Linux filesystems."""
    return re.sub(r'[\\/:*?"<>|]', "_", name)


def _sign_manifest(manifest_bytes: bytes, sig_path: Path) -> None:
    """Write a detached HybridSignature over manifest_bytes to sig_path.

    Best-effort: silently skipped when no signing key is configured.
    """
    try:
        from oraculus_di_auditor.legal.saber.signing import SigningKey  # noqa: PLC0415

        key = SigningKey.from_env()
        sig = key.sign(manifest_bytes)
        sig_path.write_text(
            json.dumps(sig.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        logger.debug("manifest signed: %s algorithm=%s", sig_path, sig.algorithm)
    except FileNotFoundError:
        logger.debug("no SABER signing key configured; manifest unsigned")
    except Exception as exc:  # noqa: BLE001
        logger.warning("manifest signing failed: %s", exc)


def write_archive_entry(
    *,
    file_bytes: bytes,
    filename: str,
    jurisdiction: str | None,
    sha256: str,
    findings: dict[str, Any],
    matter_id: str | None = None,
    portal_url: str | None = None,
    corpus_path: str | None = None,
    audit_pass: int = 1,
) -> Path | None:
    """Write a counter-archive entry for one ingested document.

    Returns the archive directory Path on success, None on failure.
    Never raises -- the archive is advisory; a write failure must not
    block the ingest pipeline.
    """
    try:
        root = _archive_root()
        juris = jurisdiction or "unknown"
        date_str = datetime.now(UTC).strftime("%Y-%m-%d")
        sha_prefix = sha256[:12]

        # Pass suffix: first pass has no suffix; subsequent passes are -pass2, -pass3...
        pass_suffix = "" if audit_pass <= 1 else f"-pass{audit_pass}"
        entry_dir = root / juris / date_str / f"{sha_prefix}{pass_suffix}"
        entry_dir.mkdir(parents=True, exist_ok=True)

        # Original file bytes
        ext = Path(filename).suffix or ".bin"
        original_path = entry_dir / f"original{ext}"
        original_path.write_bytes(file_bytes)

        # Chain-of-custody manifest
        manifest = {
            "sha256": sha256,
            "ingest_at": datetime.now(UTC).isoformat(),
            "jurisdiction": juris,
            "matter_id": matter_id,
            "portal_url": portal_url,
            "corpus_path": corpus_path,
            "source_filename": filename,
            "file_size_bytes": len(file_bytes),
            "audit_pass": audit_pass,
            "engine_version": os.environ.get("ODIA_VERSION", "3.9.3"),
        }
        manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode(
            "utf-8"
        )
        manifest_path = entry_dir / "manifest.json"
        manifest_path.write_bytes(manifest_bytes)

        # Detached signature over manifest bytes (S.A.B.E.R. M3)
        _sign_manifest(manifest_bytes, entry_dir / "manifest.json.sig")

        # Findings
        (entry_dir / "findings.json").write_text(
            json.dumps(findings, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        logger.debug("archive entry written: %s", entry_dir)
        return entry_dir

    except Exception as exc:  # noqa: BLE001
        logger.warning("archive write failed for sha256=%s: %s", sha256[:12], exc)
        return None


def verify_archive_entry(entry_dir: Path) -> dict[str, Any]:
    """Verify the integrity of a counter-archive entry.

    Returns a result dict:
        valid        -- True if all checks pass
        checks       -- list of {name, passed, detail} dicts
        entry_dir    -- str path of the checked entry
    """
    checks: list[dict[str, Any]] = []

    def _check(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"name": name, "passed": passed, "detail": detail})

    # 1. Required files present
    manifest_path = entry_dir / "manifest.json"
    _check("manifest_exists", manifest_path.exists())
    if not manifest_path.exists():
        return {"valid": False, "checks": checks, "entry_dir": str(entry_dir)}

    findings_path = entry_dir / "findings.json"
    _check("findings_exists", findings_path.exists())

    # 2. Manifest is valid JSON
    try:
        manifest_text = manifest_path.read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        _check("manifest_json_valid", True)
    except Exception as exc:  # noqa: BLE001
        _check("manifest_json_valid", False, str(exc))
        return {"valid": False, "checks": checks, "entry_dir": str(entry_dir)}

    # 3. Original file SHA-256 matches manifest
    recorded_sha = manifest.get("sha256", "")
    ext = Path(manifest.get("source_filename", "x.bin")).suffix or ".bin"
    original_path = entry_dir / f"original{ext}"
    if original_path.exists():
        import hashlib

        actual_sha = hashlib.sha256(original_path.read_bytes()).hexdigest()
        sha_ok = actual_sha == recorded_sha
        _check(
            "sha256_matches",
            sha_ok,
            f"recorded={recorded_sha[:16]} actual={actual_sha[:16]}",
        )
    else:
        _check("sha256_matches", False, f"original{ext} not found")

    # 4. Detached signature verification (optional -- only when .sig file present)
    sig_path = entry_dir / "manifest.json.sig"
    if sig_path.exists():
        try:
            from oraculus_di_auditor.legal.saber.signing import (  # noqa: PLC0415
                HybridSignature,
                VerifyKey,
            )

            sig_dict = json.loads(sig_path.read_text(encoding="utf-8"))
            sig = HybridSignature.from_dict(sig_dict)
            vk = VerifyKey.load(Path("~/.odia/saber/signing.key").expanduser())
            sig_ok = vk.verify(manifest_text.encode("utf-8"), sig)
            _check("signature_valid", sig_ok, f"algorithm={sig.algorithm}")
        except FileNotFoundError:
            _check("signature_valid", False, "public key not found at default path")
        except Exception as exc:  # noqa: BLE001
            _check("signature_valid", False, str(exc))
    else:
        _check("signature_present", False, "manifest.json.sig not written (unsigned)")

    all_passed = all(c["passed"] for c in checks)
    return {"valid": all_passed, "checks": checks, "entry_dir": str(entry_dir)}
