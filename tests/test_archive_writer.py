"""Tests for ingestion/archive.py counter-archive writer (v3.9.3)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from oraculus_di_auditor.ingestion.archive import write_archive_entry

_SHA = "a" * 64
_SHA_PREFIX = "a" * 12


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _call(tmp_path: Path, **overrides) -> Path | None:
    kwargs = dict(
        file_bytes=b"%PDF-1.4 test content",
        filename="test.pdf",
        jurisdiction="test-juris",
        sha256=_SHA,
        findings={"count": 2, "anomalies": [{"id": "f:1", "severity": "low"}]},
        matter_id="MATTER-001",
        portal_url="https://example.gov/doc/1",
        corpus_path="test-juris/2026-12-15/test.pdf",
        audit_pass=1,
    )
    kwargs.update(overrides)
    old_env = os.environ.get("ODIA_ARCHIVE_DIR")
    os.environ["ODIA_ARCHIVE_DIR"] = str(tmp_path)
    try:
        return write_archive_entry(**kwargs)
    finally:
        if old_env is None:
            os.environ.pop("ODIA_ARCHIVE_DIR", None)
        else:
            os.environ["ODIA_ARCHIVE_DIR"] = old_env


# ---------------------------------------------------------------------------
# Basic write tests
# ---------------------------------------------------------------------------


def test_returns_path_on_success(tmp_path):
    result = _call(tmp_path)
    assert result is not None
    assert isinstance(result, Path)
    assert result.exists()


def test_original_file_written(tmp_path):
    _call(tmp_path)
    entry = list(tmp_path.glob("**/*.pdf"))
    assert len(entry) == 1
    assert entry[0].read_bytes() == b"%PDF-1.4 test content"


def test_original_file_named_original(tmp_path):
    result = _call(tmp_path)
    assert (result / "original.pdf").exists()


def test_manifest_written(tmp_path):
    result = _call(tmp_path)
    manifest_path = result / "manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["sha256"] == _SHA
    assert manifest["jurisdiction"] == "test-juris"
    assert manifest["matter_id"] == "MATTER-001"
    assert manifest["portal_url"] == "https://example.gov/doc/1"
    assert manifest["corpus_path"] == "test-juris/2026-12-15/test.pdf"
    assert manifest["source_filename"] == "test.pdf"
    assert manifest["file_size_bytes"] == len(b"%PDF-1.4 test content")
    assert manifest["audit_pass"] == 1


def test_findings_written(tmp_path):
    result = _call(tmp_path)
    findings_path = result / "findings.json"
    assert findings_path.exists()
    data = json.loads(findings_path.read_text(encoding="utf-8"))
    assert data["count"] == 2
    assert len(data["anomalies"]) == 1


def test_directory_layout(tmp_path):
    result = _call(tmp_path)
    # expected: {tmp_path}/{jurisdiction}/{YYYY-MM-DD}/{sha_prefix}/
    parts = result.relative_to(tmp_path).parts
    assert parts[0] == "test-juris"
    assert len(parts[1]) == 10  # YYYY-MM-DD
    assert parts[2] == _SHA_PREFIX  # no suffix for pass 1


# ---------------------------------------------------------------------------
# Pass suffix tests
# ---------------------------------------------------------------------------


def test_pass1_has_no_suffix(tmp_path):
    result = _call(tmp_path, audit_pass=1)
    assert result.name == _SHA_PREFIX


def test_pass2_has_suffix(tmp_path):
    result = _call(tmp_path, audit_pass=2)
    assert result.name == f"{_SHA_PREFIX}-pass2"


def test_pass3_has_suffix(tmp_path):
    result = _call(tmp_path, audit_pass=3)
    assert result.name == f"{_SHA_PREFIX}-pass3"


def test_pass_suffix_in_manifest(tmp_path):
    result = _call(tmp_path, audit_pass=2)
    manifest = json.loads((result / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["audit_pass"] == 2


# ---------------------------------------------------------------------------
# Empty bytes: manifest still written, file_size_bytes=0
# ---------------------------------------------------------------------------


def test_empty_bytes_still_writes_manifest(tmp_path):
    result = _call(tmp_path, file_bytes=b"")
    assert result is not None
    manifest = json.loads((result / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["file_size_bytes"] == 0


def test_empty_bytes_original_is_empty(tmp_path):
    result = _call(tmp_path, file_bytes=b"")
    assert (result / "original.pdf").read_bytes() == b""


# ---------------------------------------------------------------------------
# Optional fields
# ---------------------------------------------------------------------------


def test_none_matter_id_allowed(tmp_path):
    result = _call(tmp_path, matter_id=None)
    manifest = json.loads((result / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["matter_id"] is None


def test_none_portal_url_allowed(tmp_path):
    result = _call(tmp_path, portal_url=None)
    manifest = json.loads((result / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["portal_url"] is None


def test_none_jurisdiction_uses_unknown(tmp_path):
    result = _call(tmp_path, jurisdiction=None)
    assert result.parts[-3] == "unknown"
    manifest = json.loads((result / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["jurisdiction"] == "unknown"


# ---------------------------------------------------------------------------
# Non-PDF extension
# ---------------------------------------------------------------------------


def test_txt_extension(tmp_path):
    result = _call(tmp_path, filename="report.txt", file_bytes=b"plain text")
    assert (result / "original.txt").exists()


def test_no_extension_falls_back_to_bin(tmp_path):
    result = _call(tmp_path, filename="noext", file_bytes=b"\x00\x01")
    assert (result / "original.bin").exists()


# ---------------------------------------------------------------------------
# Idempotency: second write overwrites cleanly
# ---------------------------------------------------------------------------


def test_second_write_overwrites_original(tmp_path):
    _call(tmp_path, file_bytes=b"first version")
    _call(tmp_path, file_bytes=b"second version")
    entry = list(tmp_path.glob("**/original.pdf"))
    assert len(entry) == 1
    assert entry[0].read_bytes() == b"second version"


# ---------------------------------------------------------------------------
# Fail-open: bad path never raises
# ---------------------------------------------------------------------------


def test_bad_path_returns_none(monkeypatch):
    import oraculus_di_auditor.ingestion.archive as _arch_mod

    def _raise():
        raise OSError("simulated unwritable archive root")

    monkeypatch.setattr(_arch_mod, "_archive_root", _raise)
    result = write_archive_entry(
        file_bytes=b"x",
        filename="test.pdf",
        jurisdiction="juris",
        sha256=_SHA,
        findings={},
    )
    assert result is None
