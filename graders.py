"""
Graders for AI Incident Commander.

Grader functions:
  - easy_diagnosis:   score 0.0–0.85 — identify crashed service
  - medium_diagnosis: score 0.0–0.85 — root cause service + reason
  - hard_diagnosis:   score 0.0–0.45 — root cause + affected services
  - hard_response:    score 0.0–0.40 — mitigation steps + status update

Investigation rewards (0.0–0.15) are handled in environment.py.
Total max per episode: 0.15 + grader max = 1.0
"""

from typing import List, Tuple


# ──────────────────────────────────────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _find_all_positions(text: str, sub: str) -> List[int]:
    """Find all start positions of `sub` in `text`."""
    positions = []
    start = 0
    while True:
        idx = text.find(sub, start)
        if idx == -1:
            break
        positions.append(idx)
        start = idx + 1
    return positions


def _mentions_as_cause(service_name: str, response: str) -> bool:
    """
    Check if a service is mentioned as a root cause (not negated).
    Returns True if the service name appears and is NOT near negation words.
    """
    r = response.lower()
    svc = service_name.lower()

    if svc not in r:
        return False

    negations = [
        "not the cause", "wasn't the cause", "was not the cause",
        "is fine", "is healthy", "operating normally", "was fine",
        "no issue with", "ruled out", "not the root", "not the problem",
        "is not the", "isn't the", "was not the problem",
    ]

    for pos in _find_all_positions(r, svc):
        # Window around the mention
        window_start = max(0, pos - 50)
        window_end = min(len(r), pos + len(svc) + 50)
        window = r[window_start:window_end]

        # If no negation found near this mention, it's a positive mention
        if not any(neg in window for neg in negations):
            return True

    return False


# ──────────────────────────────────────────────────────────────────────────────
#  Easy — identify crashed service (max 0.85)
# ──────────────────────────────────────────────────────────────────────────────

def grade_easy_diagnosis(response: str, scenario: dict) -> Tuple[float, str]:
    """
    Full credit  (0.85) → exact service name mentioned as cause
    Partial      (0.40) → correct domain keyword but not exact name
    No credit    (0.00) → wrong or missing
    """
    correct = scenario["root_cause_service"]
    r = response.lower()

    if _mentions_as_cause(correct, response):
        return 0.84, f"✅ Correct! Identified '{correct}' as the crashed service."

    # Partial: right domain (e.g. "user" for "user-service")
    domain = correct.split("-")[0]
    if domain in r and ("service" in r or "svc" in r):
        return 0.40, (
            f"⚠️ Partially correct — identified domain '{domain}' "
            f"but didn't use exact name '{correct}'."
        )

    return 0.01, f"❌ Incorrect. The crashed service was '{correct}'."


# ──────────────────────────────────────────────────────────────────────────────
#  Medium — root cause service + reason (max 0.85)
# ──────────────────────────────────────────────────────────────────────────────

def grade_medium_diagnosis(response: str, scenario: dict) -> Tuple[float, str]:
    """
    0.45 → root cause service identified correctly
    0.40 → root cause reason (keyword match)
    Max: 0.85
    """
    score = 0.01
    parts = []
    r = response.lower()

    root_svc = scenario["root_cause_service"]
    keywords = scenario["root_cause_keywords"]

    # Root cause service
    if _mentions_as_cause(root_svc, response):
        score += 0.44
        parts.append(f"✅ Root cause service: '{root_svc}'")
    else:
        parts.append(f"❌ Root cause service missing (expected '{root_svc}')")

    # Root cause reason
    matched_kw = [kw for kw in keywords if kw in r]
    if matched_kw:
        score += 0.39
        parts.append(f"✅ Reason identified: '{matched_kw[0]}'")
    else:
        parts.append(f"❌ Reason missing (expected one of: {keywords})")

    return round(score, 2), " | ".join(parts)


# ──────────────────────────────────────────────────────────────────────────────
#  Hard diagnosis — root cause + affected services (max 0.45)
# ──────────────────────────────────────────────────────────────────────────────

def grade_hard_diagnosis(response: str, scenario: dict) -> Tuple[float, str]:
    """
    0.25 → root cause service identified
    0.20 → affected services (proportional: found/total × 0.20)
    Max: 0.45
    """
    score = 0.01
    parts = []
    r = response.lower()

    # Root cause
    root_svc = scenario["root_cause_service"]
    if _mentions_as_cause(root_svc, response):
        score += 0.24
        parts.append(f"✅ Root cause: '{root_svc}'")
    else:
        parts.append(f"❌ Root cause missing: '{root_svc}'")

    # Affected services
    affected = scenario["affected_services"]
    found = [svc for svc in affected if svc.lower() in r]
    
    svc_score = 0.0
    if len(affected) > 0:
        svc_score = round((len(found) / len(affected)) * 0.19, 3)
        
    score += svc_score
    parts.append(
        f"{'✅' if len(found) == len(affected) and len(affected) > 0 else '⚠️'} "
        f"Affected: {len(found)}/{len(affected)} "
        f"({', '.join(found) if found else 'none'})"
    )

    return round(min(score, 0.44), 2), " | ".join(parts)


# ──────────────────────────────────────────────────────────────────────────────
#  Hard response — mitigation + status update (max 0.40)
# ──────────────────────────────────────────────────────────────────────────────

def grade_hard_response(response: str, scenario: dict) -> Tuple[float, str]:
    """
    0.20 → mitigation steps (≥3 action keywords)
    0.20 → customer status update (≥4 status keywords)
    Max: 0.40
    """
    score = 0.01
    parts = []
    r = response.lower()

    # Mitigation
    mit_kws = scenario["mitigation_keywords"]
    found_mit = [kw for kw in mit_kws if kw in r]
    if len(found_mit) >= 3:
        score += 0.19
        parts.append(f"✅ Mitigation steps present ({len(found_mit)} keywords)")
    elif len(found_mit) >= 1:
        partial = round((len(found_mit) / 3) * 0.19, 3)
        score += partial
        parts.append(f"⚠️ Partial mitigation ({len(found_mit)}/3 keywords)")
    else:
        parts.append("❌ No mitigation steps found")

    # Customer status update
    status_kws = scenario["status_keywords"]
    found_status = [kw for kw in status_kws if kw in r]
    if len(found_status) >= 4:
        score += 0.19
        parts.append(f"✅ Status update included ({len(found_status)} signals)")
    elif len(found_status) >= 2:
        partial = round((len(found_status) / 4) * 0.19, 3)
        score += partial
        parts.append(f"⚠️ Partial status update ({len(found_status)}/4 signals)")
    else:
        parts.append("❌ Status update missing or too vague")

    return round(min(score, 0.39), 2), " | ".join(parts)


# ──────────────────────────────────────────────────────────────────────────────
#  Grader registry
# ──────────────────────────────────────────────────────────────────────────────

GRADERS = {
    "easy_diagnosis": grade_easy_diagnosis,
    "medium_diagnosis": grade_medium_diagnosis,
    "hard_diagnosis": grade_hard_diagnosis,
    "hard_response": grade_hard_response,
}