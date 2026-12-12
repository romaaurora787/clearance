"""Signed dossiers: a vetting result nobody can quietly upgrade.

The organisation's vetting office signs each dossier with a secret key
(HMAC-SHA256, standard library). Whoever deploys the agent checks the signature
before granting anything: change one finding, one power or the clearance stamp,
and the signature no longer matches.

    clearance vet demo/agent_fixed --json vetted.json --sign-key office.key
    clearance verify vetted.json --key office.key

Make a key with:  python3 -c "import secrets; print(secrets.token_hex(32))" > office.key
(HMAC means the same key signs and verifies; keep it with the vetting office.)
"""
import hashlib
import hmac
import json


def _canonical(dossier):
    body = {k: v for k, v in dossier.items() if k != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()


def _key(key):
    key = key.strip() if isinstance(key, str) else key
    return key.encode() if isinstance(key, str) else key


def sign(dossier, key, signer="vetting office"):
    out = dict(dossier)
    out.pop("signature", None)
    out["signature"] = {"alg": "HMAC-SHA256", "signer": signer,
                        "value": hmac.new(_key(key), _canonical(out), hashlib.sha256).hexdigest()}
    return out


def verify(dossier, key):
    """True only if the dossier carries a valid signature for this key."""
    sig = (dossier.get("signature") or {}).get("value", "")
    good = hmac.new(_key(key), _canonical(dossier), hashlib.sha256).hexdigest()
    return bool(sig) and hmac.compare_digest(sig, good)
