# Approval-Proof Specification v1

An open, vendor-independent format for a **tamper-evident, independently verifiable, dated record** that a specific social-media post was approved at a specific moment.

> **What this is for.** Most approval tools store a private "who approved what" log inside their own database. You have to *trust the vendor* that the log is accurate and unchanged. Approval-Proof is different: the approval record is signed with a public-key signature over a **fixed, reproducible byte form**, so **anyone can re-verify it without access to the issuing system and without trusting the issuer**. If a single character or a single pixel changes after approval, verification fails.
>
> This document is the canonical format used by [SMMapprove](https://smapprove.com) and is published openly so any third party (or another tool) can reproduce and verify certificates. Reference implementation: [`verify_reference.py`](./verify_reference.py).

## 1. Honest scope (what it proves and does NOT prove)

**Proves:** the holder of the approval link tapped *Approve* at the recorded UTC timestamp, on exactly the recorded content (post text + the exact bytes of each attached image/video), and that the record has not been altered since.

**Does NOT prove:** a verified real-world human identity. The default assurance level is `link` — i.e. *whoever held the link*. This is a **tamper-evident dated record**, not a qualified electronic signature and not a legal or court instrument. Do not describe it as "legally binding," "court-admissible," or "compliant." Use: *tamper-evident / verifiable / dated record*.

## 2. The signed record

A single approval is a JSON object with these fields:

| Field | Type | Meaning |
|---|---|---|
| `approval_id` | string | Internal id, e.g. `app_<hex>` |
| `post_id` | string | Unguessable post token |
| `cert_uid` | string | Public 12-char certificate id (see §5) |
| `key_id` | string | Id of the signing key (see §4) |
| `sig_alg` | string | Always `"ed25519"` |
| `timestamp_utc` | string | ISO-8601 UTC, **second precision, literal trailing `Z`**, no fractional seconds and no numeric offset, e.g. `2026-06-15T12:34:56Z`. Stored and signed verbatim — a verifier must use this exact string, not a re-formatted timestamp |
| `client_ip_hash` | string | Salted one-way hash of the approver IP (never the raw IP) |
| `assurance_level` | string | `"link"` or `"link+contact"` (see §6) |
| `snapshot` | object | The exact approved content (below) |
| `contact_hint` | string | *Present only when* `assurance_level == "link+contact"`: an irreversible 8-hex hash of the approver's self-supplied email — never the email itself |

`snapshot`:

| Field | Type | Meaning |
|---|---|---|
| `post_id` | string | Same post token |
| `text_content` | string | Exact approved caption/text |
| `brand_name` | string | Brand/client label |
| `platform` | string | `instagram` / `linkedin` / `facebook` / `tiktok` |
| `scheduled_time` | string | Scheduled publish time, or `""` |
| `client_language` | string | Locale the client approved in (e.g. `de`, `ar`) |
| `media` | array | Per-file `{ "filename": <basename>, "sha256": <hex of the file BYTES> }`, **sorted by `filename`** |

The signature is computed over the **canonical bytes** of this record object. The signature itself is stored *outside* the record (alongside `key_id`), so the object that is canonicalized never contains its own signature.

## 3. Canonical serialization (reproduce byte-for-byte)

The record is serialized to bytes by these exact rules. A third party reproducing them must obtain identical bytes:

1. **Encoding:** UTF-8.
2. **JSON:** RFC 7159, **compact** — item separator `,` and key/value separator `:` with **no spaces** (`separators=(",", ":")`).
3. **Key order:** all object keys sorted lexicographically (`sort_keys=true`), recursively.
4. **Unicode:** every string value AND every key normalized to **NFC**.
5. **Media ordering:** the array under key `media` is sorted by each item's `filename` (this is part of the contract — input order must not affect the bytes).
6. **No trailing newline.**
7. Non-ASCII characters are emitted literally (UTF-8), not `\u`-escaped (`ensure_ascii=false`).

`content_hash` (stored for convenience) = `SHA-256(canonical_bytes)`, lowercase hex.

## 4. Signature & keys

- **Algorithm:** Ed25519 (`sig_alg = "ed25519"`). The signature is over the canonical bytes of §3.
- **Public key:** 32-byte raw Ed25519 public key.
- **`key_id`:** `SHA-256(raw_public_key_bytes)` truncated to the first **16 hex chars**. This binds a signature to a specific key.
- **Key rotation:** verifiers keep a registry mapping `key_id → public key`. Rotating the signing key adds a new `key_id`; signatures made under retired keys still verify because their `key_id` resolves to the retired public key. Old certificates never break on rotation.

## 5. Certificate id (`cert_uid`)

12 characters drawn from the alphabet `ABCDEFGHJKMNPQRSTUVWXYZ23456789` — deliberately excludes the visually ambiguous `O 0 I 1 L`. Used in the public verification URL (`/verify/<cert_uid>`) and QR codes. Ids are checked for collision at mint time.

## 6. Assurance levels

- **`link`** (default): the approval came from the holder of the unguessable approval link. No account, no login.
- **`link+contact`**: the approver optionally supplied an email. The raw email is **never stored**; only `contact_hint` (irreversible 8-hex SHA-256 prefix) is recorded, raising attributability without collecting PII.

A higher level never weakens to a lower one for the same record.

## 7. Verification procedure

Given a certificate (`record` fields, `signature`, `key_id`) and the issuer's public key:

1. Resolve `key_id` → public key (registry, or the issuer's published key).
2. Rebuild the canonical bytes from the `record` per §3 (do **not** include the signature).
3. `Ed25519_verify(public_key, signature, canonical_bytes)` → valid / invalid.
4. (Optional integrity cross-check) Recompute `content_hash = SHA-256(canonical_bytes)` and compare to the stored value.
5. (Drift check) Rebuild the canonical record from the human-readable `snapshot` independently; any divergence from the signed bytes means the displayed content no longer matches what was signed → **tampered**.

Verdicts: `valid` · `tampered` (signature/drift mismatch) · `legacy` (unknown/old format) · `notfound`. Note: a *standalone* verifier (given only a record + signature + public key, as in [`verify_reference.py`](./verify_reference.py)) can only distinguish `valid` vs `tampered`; `legacy` and `notfound` are issuer-side lookup states that require the certificate registry.

## 8. Reference implementation

[`verify_reference.py`](./verify_reference.py) — a dependency-light (only `cryptography`) standalone verifier that reproduces §3 and checks §4/§7. Run it against any Approval-Proof record + signature + public key.

## 9. Origin & license

**Origin / how to cite.** Approval-Proof was authored and is maintained by **SMMapprove** ([smapprove.com](https://smapprove.com)). When referencing the format, cite it as *"the Approval-Proof specification by SMMapprove."*

**License.** The specification text and the reference verifier are released into the public domain (**CC0**) — you may implement, embed, and verify Approval-Proof records in your own code without permission. The CC0 waiver covers the text and code; it does not change the named origin of the standard above.
