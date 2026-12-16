# S.A.B.E.R. Phase 2 Development Checklist
## Security Asymmetry Balance Equalization Record
### Version 2.0 | December 2026

---

## M1 -- ML-DSA-87 Primary Leg (Complete 2026-12-15)

**Rationale:** ML-DSA-87 is NIST FIPS 204 security level 5 (256-bit post-quantum
equivalent), the highest parameter set. For long-term evidence preservation of
government accountability records, Level 5 is appropriate -- the archive must
remain tamper-evident beyond the quantum-compute horizon.

### Primitive Upgrade

- [x] signing.py: `_ML_DSA_ALG` changed from `"ML-DSA-65"` to `"ML-DSA-87"`
- [x] signing.py: `_ALGORITHM_HYBRID` changed from `"ed25519+ml-dsa-65"` to `"ed25519+ml-dsa-87"`
- [x] signing.py: docstring updated to reference ML-DSA-87 and Phase 2 M1
- [x] liboqs-python 0.16.0 installed and ML-DSA-87 confirmed available
- [x] 49/49 S.A.B.E.R. tests passing under ML-DSA-87

### Key Infrastructure

- [x] `scripts/saber_upgrade_key_87.py` written -- handles both upgrade paths:
      (a) Ed25519-only key: adds ML-DSA-87 directly
      (b) Ed25519+ML-DSA-65 key: backs up 65 component, generates fresh 87 pair
- [x] Dry run verified against live key dir (ed25519+ml-dsa-65 detected correctly)
      Public key: 2592 bytes (FIPS 204 Level 5) | Secret key: 4896 bytes
- [x] Live upgrade run: `python scripts/saber_upgrade_key_87.py` -- 2026-12-15
- [x] Post-upgrade verification: `python scripts/saber_verify.py` -- 2026-12-15
- [x] Re-sign Phase 1 corpus manifests with hybrid 87 key -- see M2

### Dependencies

- [x] pyproject.toml `saber-pq` extra: comment updated to ML-DSA-87 Level 5
- [x] pyproject.toml `saber-pq` extra: liboqs-python version floor raised to `>=0.16.0`
- [x] Phase 1 checklist item `ML-DSA-65 verified working` deferred to Phase 2 M1

### Test Coverage

- [x] `test_signing.py::test_ml_dsa_upgrade_roundtrip` updated to ML-DSA-87
- [x] `test_manifest.py::test_signed_manifest_json_roundtrip` updated to accept ML-DSA-87 algorithm string
- [x] All 49 existing tests passing with ML-DSA-87 as primary PQ primitive

---

## M2 -- Corpus Re-Sign (Complete 2026-12-15)

After live key upgrade, all Phase 1 manifests are re-signed with ML-DSA-87.

- [x] Run: `python scripts/saber_migrate_phase1.py` -- 13/13 CPRA provisions re-migrated
- [x] Verify: `python scripts/saber_verify.py --publish-checkpoint`
      Audit chain: 74 entries intact | Blobs: 13/13 verified
      Root hash: b829dc23018a8ea6c262e8bd757d2107223c0617c84212078e1cca81f88bd526
      Checkpoint: data/saber/checkpoints/saber-audit-20261216T053555Z.json
      Signed with: ed25519+ml-dsa-87
- [ ] Push new checkpoint to SynTechRev/saber-audit-log

---

## M3 -- Archive Signing Integration (Complete 2026-12-15)

Every `manifest.json` written by `ingestion/archive.py` now carries a detached
Ed25519+ML-DSA-87 signature when `SABER_SIGNING_KEY_PATH` is configured.

- [x] `_sign_manifest()` helper added to `archive.py` -- best-effort, never raises
- [x] `write_archive_entry()` writes `manifest.json.sig` after manifest (key optional)
- [x] `verify_archive_entry()` added -- checks manifest exists, JSON valid, SHA-256,
      and signature when .sig file is present
- [x] `manifest.json` written with `write_bytes` to ensure consistent LF encoding
      across platforms (signature and read-back bytes must match)
- [x] Tests: 27/27 passing (8 new M3 tests: sig written, valid JSON, roundtrip verify,
      tamper detection, no-key graceful skip, verify_archive_entry coverage)

---

## Notes

- Phase 1 root hash: `00b16be764a7b9d94e9216fafb46be90d624912338d41b8f2ae7b7fdd7ffbe4c`
- Signing key location: `~/.odia/saber/signing.key` (SABER_SIGNING_KEY_PATH)
- S.A.B.E.R. store: `data/saber/store/`
- Audit log: `data/saber/audit/saber.log`
- Public checkpoint repo: https://github.com/SynTechRev/saber-audit-log
