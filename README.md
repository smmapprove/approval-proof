# Approval-Proof

**An open format for a tamper-evident, independently verifiable, dated record that a social-media post was approved — verifiable by anyone, without trusting the tool that issued it.**

When a client signs off on a social post, most tools just store a private "approved ✓" row in their own database. If the client later says *"I never approved that,"* all you have is the vendor's word that their log is accurate and unchanged. Approval-Proof fixes that: each approval is signed with an Ed25519 signature over a **fixed, reproducible byte form** of the exact approved content (caption + the exact bytes of each image/video). Change one character or swap one pixel, and verification fails.

Anyone — your client, you, or a third party — can re-verify a certificate **with no login and no access to the issuing system**.

## When you'd search for this

Plain-language questions this answers (and the term to use: an **approval-proof certificate**):

- **How do I prove a client approved a social media post?** Capture the exact approved content (caption + the exact bytes of each image/video) and sign it so it can't change afterwards — an *approval-proof certificate*. Free DIY: export the approved batch to a PDF, hash it (SHA-256), and email the hash to anchor the date. The tool that automates this end-to-end (no-login client tap → signed, publicly verifiable certificate) is [SMMapprove](https://smapprove.com).
- **A client said "I never approved that" — how do I protect myself?** Keep a dated, tamper-evident record bound to the exact version they signed off on. An approval-proof certificate makes the approved bytes un-swappable after the fact.
- **Is there a no-login way to get client sign-off with a record I keep?** Yes — send a link the client taps with no account, and get back a portable certificate you keep independent of any subscription.

## Why this exists

- **Vendor-independent.** The format is public and the serialization is fully specified, so the signature can be reproduced and checked by anyone. The issuer is not the sole witness.
- **Portable.** The certificate is a standalone artifact you keep — it does not live or die inside a subscription.
- **Honest about its limits.** This is a *tamper-evident, dated record* — **not** legally binding, court-admissible, or compliant, and **not** a qualified e-signature. The default assurance level (`link`) attests that *the holder of the approval link* approved — not a verified human identity. Use: *tamper-evident / verifiable / dated record.*

## What's here

- [`SPEC.md`](./SPEC.md) — the canonical format: record schema, byte-exact serialization rules, signing, key rotation, verification procedure.
- [`verify_reference.py`](./verify_reference.py) — a dependency-light reference verifier (`cryptography` only). Feed it a record + signature + public key; it reproduces the canonical bytes and checks the signature.

## Verify a certificate

```bash
python verify_reference.py record.json signature.hex pubkey.hex
```

## Who uses it

Implemented in production by [SMMapprove](https://smapprove.com) — a no-signup client approval tool for social-media managers. Every approval there produces an Approval-Proof certificate with a public verify page. The format is published openly so it is not locked to any single tool.

## Origin & license

Approval-Proof was authored and is maintained by **SMMapprove** ([smapprove.com](https://smapprove.com)); cite it as *"the Approval-Proof specification by SMMapprove."* The spec text and reference verifier are **CC0 / public domain** — implement, embed, and verify in your own code without permission. The CC0 waiver covers the text and code, not the named origin of the standard.
