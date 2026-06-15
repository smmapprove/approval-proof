#!/usr/bin/env python3
"""Approval-Proof reference verifier (CC0, public domain).

Reproduces the canonical serialization from SPEC.md §3 and verifies the
Ed25519 signature (§4/§7). Dependency: `cryptography` only.

A third party can confirm an Approval-Proof certificate WITHOUT access to the
issuing system: they need the record fields, the signature, the key_id, and the
issuer's published 32-byte raw Ed25519 public key.

Usage:
    python verify_reference.py record.json signature.hex pubkey.hex
where:
    record.json  = the signed record object (WITHOUT the signature field)
    signature.hex= the Ed25519 signature, hex-encoded
    pubkey.hex   = the issuer's 32-byte raw Ed25519 public key, hex-encoded
"""
import sys
import json
import hashlib
import unicodedata

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def _nfc(obj):
    if isinstance(obj, str):
        return unicodedata.normalize("NFC", obj)
    if isinstance(obj, dict):
        return {_nfc(k): _nfc(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_nfc(x) for x in obj]
    return obj


def canonical_record(record: dict) -> bytes:
    """SPEC.md §3 — deterministic signable bytes. Must match the issuer byte-for-byte."""
    def _prepare(obj):
        obj = _nfc(obj)
        if isinstance(obj, dict):
            obj = {k: _prepare(v) for k, v in obj.items()}
            if isinstance(obj.get("media"), list):
                obj["media"] = sorted(
                    obj["media"],
                    key=lambda m: m.get("filename", "") if isinstance(m, dict) else "",
                )
        elif isinstance(obj, list):
            obj = [_prepare(x) for x in obj]
        return obj
    return json.dumps(
        _prepare(record), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def derive_key_id(public_raw: bytes) -> str:
    """SPEC.md §4 — key_id = SHA-256(raw public key)[:16]."""
    return hashlib.sha256(public_raw).hexdigest()[:16]


def verify(record: dict, signature: bytes, public_raw: bytes) -> dict:
    canonical = canonical_record(record)
    content_hash = hashlib.sha256(canonical).hexdigest()
    key_id = derive_key_id(public_raw)
    ok = False
    try:
        Ed25519PublicKey.from_public_bytes(public_raw).verify(signature, canonical)
        ok = True
    except Exception:
        ok = False
    key_id_match = (record.get("key_id") == key_id) if record.get("key_id") else None
    return {
        "valid": ok,
        "content_hash": content_hash,
        "key_id_derived": key_id,
        "key_id_in_record": record.get("key_id"),
        "key_id_match": key_id_match,
        # Per SPEC.md §7: the standalone verifier can only distinguish valid vs tampered.
        # 'legacy' and 'notfound' are issuer-side lookup states (need the certificate registry).
        "verdict": "valid" if ok else "tampered",
    }


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    record = json.load(open(sys.argv[1], encoding="utf-8"))
    record.pop("signature", None)  # signature is never inside the signed object
    signature = bytes.fromhex(open(sys.argv[2]).read().strip())
    public_raw = bytes.fromhex(open(sys.argv[3]).read().strip())
    result = verify(record, signature, public_raw)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()
