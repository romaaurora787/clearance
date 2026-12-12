"""Organisation policy: one file that says which agents may hold which clearance.

    {
      "organisation": "Northbridge Logistics",
      "max_clearance": "SECRET",                 # no agent may be granted more
      "forbid_findings": ["LETHAL_TRIFECTA", "SECRET_IN_CONFIG"],  # block deployment
      "always_ask": ["MONEY", "SELF_MODIFY"],    # these powers always need a human
      "spend_limit": 500,                        # pounds
      "valid_for": "8h",                         # default day pass
      "agents": {"research-bot": {"granted": "OFFICIAL", "valid_for": "1h"}}
    }

check_dossier() tells you whether a vetted agent may be deployed under the policy;
checkpoint_options() turns the policy into Checkpoint settings for one agent, capped
at max_clearance whatever is asked for.
"""
import json

from .rules import LEVELS

KNOWN = {"max_calls", "organisation", "max_clearance", "forbid_findings", "always_ask", "spend_limit", "valid_for", "agents"}


def load_policy(path):
    with open(path) as fh:
        policy = json.load(fh)
    unknown = set(policy) - KNOWN
    if unknown:
        raise ValueError("unknown policy keys: %s" % ", ".join(sorted(unknown)))
    if policy.get("max_clearance", "TOP SECRET") not in LEVELS:
        raise ValueError("max_clearance must be one of %s" % LEVELS)
    return policy


def check_dossier(policy, dossier):
    """Reasons this agent may NOT be deployed under the policy (empty list = cleared)."""
    problems = []
    cap = policy.get("max_clearance", "TOP SECRET")
    if LEVELS.index(dossier["clearance"]) > LEVELS.index(cap):
        problems.append("needs %s clearance; policy allows at most %s" % (dossier["clearance"], cap))
    banned = set(policy.get("forbid_findings", []))
    for f in dossier.get("findings", []):
        if f["rule"] in banned:
            problems.append("policy forbids %s: %s" % (f["rule"], f["why"]))
    return problems


def checkpoint_options(policy, agent=None, granted=None):
    """Checkpoint keyword arguments for one agent under the policy."""
    from .__main__ import parse_duration

    own = (policy.get("agents") or {}).get(agent or "", {})
    cap = policy.get("max_clearance", "TOP SECRET")
    want = own.get("granted") or granted or "OFFICIAL"
    if LEVELS.index(want) > LEVELS.index(cap):
        want = cap
    return {"granted": want,
            "spend_limit": own.get("spend_limit", policy.get("spend_limit")),
            "valid_for": parse_duration(own.get("valid_for") or policy.get("valid_for")),
            "always_ask": own.get("always_ask", policy.get("always_ask", [])),
            "max_crossings": own.get("max_calls", policy.get("max_calls"))}
