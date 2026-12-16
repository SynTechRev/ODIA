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
- [ ] Live upgrade run: `python scripts/saber_upgrade_key_87.py`
- [ ] Post-upgrade verification: `python scripts/saber_verify.py`
- [ ] Re-sign Phase 1 corpus manifests with hybrid 87 key

### Dependencies

- [x] pyproject.toml `saber-pq` extra: comment updated to ML-DSA-87 Level 5
- [x] pyproject.toml `saber-pq` extra: liboqs-python version floor raised to `>=0.16.0`
- [x] Phase 1 checklist item `ML-DSA-65 verified working` deferred to Phase 2 M1

### Test Coverage

- [x] `test_signing.py::test_ml_dsa_upgrade_roundtrip` updated to ML-DSA-87
- [x] `test_manifest.py::test_signed_manifest_json_roundtrip` updated to accept ML-DSA-87 algorithm string
- [x] All 49 existing tests passing with ML-DSA-87 as primary PQ primitive

---

## M2 -- Corpus Re-Sign (Pending)

After live key upgrade (above), all Phase 1 manifests carry ML-DSA-65 signatures.
Re-sign to produce hybrid 87 signatures across all four corpora.

- [ ] Run: `python scripts/saber_migrate_phase1.py --re-sign`
- [ ] Verify: `python scripts/saber_verify.py --all-manifests`
- [ ] Write checkpoint: `python scripts/saber_verify.py --publish-checkpoint`
- [ ] Push new checkpoint to SynTechRev/saber-audit-log

---

## M3 -- Archive Signing Integration (Planned)

Wire `SigningKey.sign()` into the counter-archive writer so every
`manifest.json` written by `ingestion/archive.py` carries a detached
Ed25519+ML-DSA-87 signature alongside it.

- [ ] Add `sign_manifest(key: SigningKey, manifest_path: Path)` to signing.py
- [ ] Wire into `write_archive_entry()` when `SABER_SIGNING_KEY_PATH` is set
- [ ] Add `manifest.json.sig` file to archive layout
- [ ] Tests: archive entry with signature + tamper detection

---

## Notes

- Phase 1 root hash: `00b16be764a7b9d94e9216fafb46be90d624912338d41b8f2ae7b7fdd7ffbe4c`
- Signing key location: `~/.odia/saber/signing.key` (SABER_SIGNING_KEY_PATH)
- S.A.B.E.R. store: `data/saber/store/`
- Audit log: `data/saber/audit/saber.log`
- Public checkpoint repo: https://github.com/SynTechRev/saber-audit-log
