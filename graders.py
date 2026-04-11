"""
Graders for AI Incident Commander.
Total max per episode: 0.15 + grader max = 1.0
"""

from typing import List, Tuple

# ──────────────────────────────────────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _find_all_positions(text: str, sub: str) -> List[int]:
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
    if not response or not isinstance(response, str):
        return False
        
    r = response.lower()
    svc = str(service_name).lower()

    if svc not in r:
        return False

    negations = [
        "not the cause", "wasn't the cause", "was not the cause",
        "is fine", "is healthy", "operating normally", "was fine",
        "no issue with", "ruled out", "not the root", "not the problem",
        "is not the", "isn't the", "was not the problem",
    ]

    for pos in _find_all_positions(r, svc):
        window_start = max(0, pos - 50)
        window_end = min(len(r), pos + len(svc) + 50)
        window = r[window_start:window_end]

        if not any(neg in window for neg in negations):
            return True

    return False

def clamp_score(score: float) -> float:
    """Mathematically guarantees the score is strictly within (0, 1)"""
    return round(max(0.01, min(0.99, float(score))), 3)

# ──────────────────────────────────────────────────────────────────────────────
#  Easy
# ──────────────────────────────────────────────────────────────────────────────

def grade_easy_diagnosis(response: str, scenario: dict) -> Tuple[float, str]:
    try:
        if not response or not isinstance(response, str):
            response = ""
            
        correct = str(scenario.get("root_cause_service", ""))
        r = response.lower()

        if _mentions_as_cause(correct, response):
            return clamp_score(0.84), f"✅ Correct! Identified '{correct}'."

        domain = correct.split("-")[0] if "-" in correct else correct
        if domain and domain in r and ("service" in r or "svc" in r):
            return clamp_score(0.40), "⚠️ Partially correct."

        return clamp_score(0.01), "❌ Incorrect."
    except Exception as e:
        return clamp_score(0.01), f"Grader fallback triggered."

# ──────────────────────────────────────────────────────────────────────────────
#  Medium
# ──────────────────────────────────────────────────────────────────────────────

def grade_medium_diagnosis(response: str, scenario: dict) -> Tuple[float, str]:
    try:
        if not response or not isinstance(response, str):
            response = ""
            
        score = 0.01
        parts = []
        r = response.lower()

        root_svc = str(scenario.get("root_cause_service", ""))
        keywords = scenario.get("root_cause_keywords", [])

        if _mentions_as_cause(root_svc, response):
            score += 0.44
            parts.append(f"✅ Root cause service: '{root_svc}'")
        else:
            parts.append("❌ Root cause service missing")

        matched_kw = [kw for kw in keywords if str(kw).lower() in r]
        if matched_kw:
            score += 0.39
            parts.append(f"✅ Reason identified: '{matched_kw[0]}'")
        else:
            parts.append("❌ Reason missing")

        return clamp_score(score), " | ".join(parts)
    except Exception as e:
        return clamp_score(0.01), "Grader fallback triggered."

# ──────────────────────────────────────────────────────────────────────────────
#  Hard Diagnosis
# ──────────────────────────────────────────────────────────────────────────────

def grade_hard_diagnosis(response: str, scenario: dict) -> Tuple[float, str]:
    try:
        if not response or not isinstance(response, str):
            response = ""
            
        score = 0.01
        parts = []
        r = response.lower()

        root_svc = str(scenario.get("root_cause_service", ""))
        if _mentions_as_cause(root_svc, response):
            score += 0.24
            parts.append(f"✅ Root cause: '{root_svc}'")
        else:
            parts.append("❌ Root cause missing")

        affected = scenario.get("affected_services", [])
        found = [svc for svc in affected if str(svc).lower() in r]
        
        svc_score = 0.0
        if len(affected) > 0:
            svc_score = (len(found) / len(affected)) * 0.19
            
        score += svc_score
        parts.append(f"Affected: {len(found)}/{len(affected)}")

        return clamp_score(min(score, 0.44)), " | ".join(parts)
    except Exception as e:
        return clamp_score(0.01), "Grader fallback triggered."

# ──────────────────────────────────────────────────────────────────────────────
#  Hard Response
# ──────────────────────────────────────────────────────────────────────────────

def grade_hard_response(response: str, scenario: dict) -> Tuple[float, str]:
    try:
        if not response or not isinstance(response, str):
            response = ""
            
        score = 0.01
        parts = []
        r = response.lower()

        mit_kws = scenario.get("mitigation_keywords", [])
        found_mit = [kw for kw in mit_kws if str(kw).lower() in r]
        if len(found_mit) >= 3:
            score += 0.19
        elif len(found_mit) >= 1:
            score += (len(found_mit) / 3) * 0.19

        status_kws = scenario.get("status_keywords", [])
        found_status = [kw for kw in status_kws if str(kw).lower() in r]
        if len(found_status) >= 4:
            score += 0.19
        elif len(found_status) >= 2:
            score += (len(found_status) / 4) * 0.19

        return clamp_score(min(score, 0.39)), " | ".join(parts)
    except Exception as e:
        return clamp_score(0.01), "Grader fallback triggered."

# ──────────────────────────────────────────────────────────────────────────────
#  Grader registry
# ──────────────────────────────────────────────────────────────────────────────

GRADERS = {
    "easy_diagnosis": grade_easy_diagnosis,
    "medium_diagnosis": grade_medium_diagnosis,
    "hard_diagnosis": grade_hard_diagnosis,
    "hard_response": grade_hard_response,
}