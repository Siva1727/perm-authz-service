from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, Tuple

ACTION_MAP = {
    "GET": "read",
    "POST": "write",
    "PUT": "write",
    "PATCH": "write",
    "DELETE": "delete",
}

def method_to_action(method: str) -> str:
    m = (method or "").upper()
    if m not in ACTION_MAP:
        raise ValueError(f"Unsupported method: {method}")
    return ACTION_MAP[m]

def normalize_resource(path: str) -> str:
    # e.g. "/wallets/wallet-789/transactions" -> "wallets/wallet-789/transactions"
    p = (path or "").strip()
    while p.startswith("/"):
        p = p[1:]
    p = "/".join(seg for seg in p.split("/") if seg != "")
    return p or ""

@dataclass(frozen=True)
class PermissionRow:
    action: str
    resource: str
    effect: str  # 'allow' | 'deny'

def _segments(s: str) -> list[str]:
    return [seg for seg in s.split("/") if seg != ""] if s else []

def _match_and_score(pattern: str, resource: str, action: str) -> Tuple[bool, int]:
    """Return (matches, specificity_score) with stricter rules for write/delete.

    Rules:
    - '*' matches everything.
    - Segment-wise match; pattern may be a prefix of resource (parent applies to child)
      ONLY for 'read'. For 'write' and 'delete', must be same depth unless using wildcard.
    - A segment value '*' matches any single segment.
    - Specificity score prefers more exact matches and equal-length matches.
    """
    if pattern == "*":
        return True, 0

    p = _segments(pattern)
    r = _segments(resource)

    # For write/delete → require same length pattern/resource
    if action in ("write", "delete") and len(p) != len(r):
        return False, 0

    # For read, still require pattern not longer than resource
    if len(p) > len(r):
        return False, 0

    exact = 0
    wild = 0
    for i, seg in enumerate(p):
        if seg == "*":
            wild += 1
            continue
        if seg != r[i]:
            return False, 0
        exact += 1

    score = 10 * exact - wild
    if len(p) == len(r):
        score += 3

    return True, score

def resolve_decision(
    requested_action: str,
    requested_resource: str,
    rows: Iterable[PermissionRow],
):
    """Return (decision, reason, matched_rows_for_decision)."""
    candidates: list[tuple[int, PermissionRow]] = []
    for row in rows:
        if row.action != requested_action and row.action != "*":
            continue
        ok, score = _match_and_score(row.resource, requested_resource, requested_action)
        if ok:
            candidates.append((score, row))

    if not candidates:
        return "DENY", "No matching permission; default deny", []

    best_score = max(score for score, _ in candidates)
    best_rows = [row for score, row in candidates if score == best_score]

    if any(r.effect.lower() == "deny" for r in best_rows):
        return "DENY", "Deny rule at highest specificity", best_rows
    if any(r.effect.lower() == "allow" for r in best_rows):
        return "ALLOW", "Allow rule at highest specificity", best_rows

    return "DENY", "No allow rule at highest specificity", best_rows
