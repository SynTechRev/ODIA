#!/usr/bin/env python3
"""S.A.B.E.R. Phase 2 M1 -- Upgrade signing key to ML-DSA-87 (NIST Level 5).

Handles two cases:
  (a) Ed25519-only key: adds ML-DSA-87 component directly (Phase 1 ML-DSA-65
      upgrade was deferred -- skip straight to 87).
  (b) Ed25519+ML-DSA-65 key: backs up the 65 component, generates fresh 87
      pair, updates key dir in place.

The upgrade is irreversible for case (b) in the sense that the new key dir
will no longer produce ML-DSA-65 signatures. All existing ML-DSA-65 corpus
signatures (manifests, checkpoints) become unverifiable with the new key.
Re-signing is required: run scripts/saber_migrate_phase1.py --re-sign after
this upgrade.

Usage:
    python scripts/saber_upgrade_key_87.py --dry-run
    python scripts/saber_upgrade_key_87.py
    python scripts/saber_upgrade_key_87.py --key-path /custom/key/path
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

_DEFAULT_KEY_PATH = Path("~/.odia/saber/signing.key").expanduser()
_DEFAULT_LOG = Path(__file__).parent.parent / "data" / "saber" / "audit" / "saber.log"
_ALGORITHM_HYBRID_87 = "ed25519+ml-dsa-87"
_ALGORITHM_HYBRID_65 = "ed25519+ml-dsa-65"
_ALGORITHM_ED25519 = "ed25519"
_ML_DSA_87 = "ML-DSA-87"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _backup_65_component(key_dir: Path) -> Path:
    """Move existing ML-DSA-65 material into a .backup-ml-dsa-65/ subdirectory."""
    backup_dir = key_dir / ".backup-ml-dsa-65"
    backup_dir.mkdir(exist_ok=True)
    ml_path = key_dir / "ml_dsa.bin"
    pub_path = key_dir / "public.json"
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    if ml_path.exists():
        shutil.copy2(ml_path, backup_dir / f"ml_dsa-65-{stamp}.bin")
    shutil.copy2(pub_path, backup_dir / f"public-65-{stamp}.json")
    return backup_dir


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Upgrade SABER signing key to ML-DSA-87 (NIST Level 5)"
    )
    parser.add_argument(
        "--key-path",
        type=Path,
        default=_DEFAULT_KEY_PATH,
        help=f"Key directory (default: {_DEFAULT_KEY_PATH})",
    )
    parser.add_argument(
        "--log-path",
        type=Path,
        default=_DEFAULT_LOG,
        help="Audit log path",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without writing any files",
    )
    args = parser.parse_args()

    try:
        import oqs  # type: ignore[import]

        if _ML_DSA_87 not in oqs.get_enabled_sig_mechanisms():
            print(f"ERROR: {_ML_DSA_87} not available in this liboqs build.")
            sys.exit(1)
    except ImportError:
        print("ERROR: liboqs-python not installed.\n" "  pip install liboqs-python")
        sys.exit(1)

    key_dir = Path(args.key_path)
    if not key_dir.exists():
        print(f"ERROR: Key directory not found: {key_dir}")
        print("Generate a key first: python scripts/saber_keygen.py")
        sys.exit(1)

    pub_path = key_dir / "public.json"
    ml_path = key_dir / "ml_dsa.bin"
    if not pub_path.exists():
        print(f"ERROR: {pub_path} not found -- not a valid SABER key directory")
        sys.exit(1)

    pub = json.loads(pub_path.read_text(encoding="utf-8"))
    current_alg = pub.get("algorithm", _ALGORITHM_ED25519)

    if current_alg == _ALGORITHM_HYBRID_87:
        print("Key already carries ML-DSA-87 component.")
        print(f"  Key dir:   {key_dir}")
        print(f"  Algorithm: {current_alg}")
        print(f"  ML-DSA pub: {pub.get('ml_dsa_pub', '')[:48]}...")
        sys.exit(0)

    is_65 = current_alg == _ALGORITHM_HYBRID_65 and ml_path.exists()

    print(f"Key directory:     {key_dir}")
    print(f"Current algorithm: {current_alg}")
    print(f"Upgrade target:    {_ALGORITHM_HYBRID_87}")
    if is_65:
        print("ML-DSA-65 component detected -- will back up before replacing.")
    else:
        print("Ed25519-only key -- adding ML-DSA-87 directly.")
    print(f"Dry run:           {args.dry_run}")

    ml = oqs.Signature(_ML_DSA_87)
    ml_pub: bytes = ml.generate_keypair()
    ml_sk: bytes = ml.secret_key
    ml_pub_fp = _sha256(ml_pub)

    print(f"\nGenerated {_ML_DSA_87} keypair:")
    print(f"  Public key:  {ml_pub.hex()[:48]}... ({len(ml_pub)} bytes)")
    print(f"  Secret key:  {len(ml_sk)} bytes")
    print(f"  Fingerprint: {ml_pub_fp[:16]}...")

    if args.dry_run:
        print("\n[DRY RUN] Would write:")
        if is_65:
            print(f"  {key_dir}/.backup-ml-dsa-65/  (ML-DSA-65 backup)")
        print(f"  {ml_path}  ({len(ml_sk)} bytes ML-DSA-87 secret key)")
        print(f"  {pub_path}  (algorithm: {_ALGORITHM_HYBRID_87})")
        print("  audit log key-upgrade-87 entry")
        return

    # Back up existing ML-DSA-65 material if present
    if is_65:
        backup_dir = _backup_65_component(key_dir)
        print(f"\nML-DSA-65 backup written to: {backup_dir}")

    # Write new ML-DSA-87 secret key
    ml_path.write_bytes(ml_sk)
    print(f"Written ML-DSA-87 secret key: {ml_path}")

    # Update public.json
    pub["algorithm"] = _ALGORITHM_HYBRID_87
    pub["ml_dsa_pub"] = ml_pub.hex()
    pub_path.write_text(json.dumps(pub, indent=2), encoding="utf-8")
    print(f"Updated public.json: algorithm={_ALGORITHM_HYBRID_87}")

    # Append audit log entry
    try:
        from oraculus_di_auditor.legal.saber.audit_log import AuditLog  # noqa: PLC0415

        log = AuditLog(args.log_path)
        entry = log.append(
            op="key-upgrade-87",
            corpus_id="saber",
            citation=_ML_DSA_87,
            sha256=ml_pub_fp,
            result="ok",
        )
        print(f"Audit log: seq={entry['seq']} key-upgrade-87 entry appended")
    except Exception as exc:
        print(f"WARN: audit log write failed (non-fatal): {exc}")

    print("\nUpgrade complete.")
    print(f"  Algorithm:    {_ALGORITHM_HYBRID_87}")
    print(f"  ML-DSA pub:   {ml_pub.hex()[:48]}...")
    print("\nNext steps:")
    print("  1. Verify the upgraded key signs correctly:")
    print("     python scripts/saber_verify.py")
    print("  2. Re-sign the Phase 1 checkpoint with the hybrid 87 key:")
    print("     python scripts/saber_verify.py --publish-checkpoint")


if __name__ == "__main__":
    main()
