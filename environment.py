"""
AI Incident Commander — OpenEnv Environment
"""
import random
from typing import Optional

from openenv.core import Environment

from models import IncidentAction, IncidentObservation, IncidentState
from tasks import TASKS, SCENARIOS
from graders import GRADERS

# Minimum reward we ever emit so a total can never print as 0.0 or 0.00
_MIN_STEP_REWARD = 0.005   # rounds to "0.005" under :.3f — safely > 0
_MAX_EPISODE_SUM = 0.980   # episode total is always strictly < 1.0


def _safe_reward(raw: float, total_so_far: float, step: int) -> float:
    """
    Iron Dome: guarantee every episode produces a fractional score.

    Rule A — first step can never be ≤ 0.  Ensures the episode sum
              can never stay at absolute 0.0 even if the AI never sends
              a second action.

    Rule B — cumulative sum can never reach or exceed 1.0.
    """
    raw = float(raw or 0.0)

    # Rule A
    if step == 1 and raw <= 0.0:
        raw = _MIN_STEP_REWARD

    # Rule B
    if total_so_far + raw >= _MAX_EPISODE_SUM:
        raw = max(_MIN_STEP_REWARD, _MAX_EPISODE_SUM - total_so_far)

    # Always keep at least _MIN_STEP_REWARD on step 1 after clamping
    if step == 1 and raw < _MIN_STEP_REWARD:
        raw = _MIN_STEP_REWARD

    return round(raw, 3)


class IncidentCommanderEnv(Environment[IncidentAction, IncidentObservation, IncidentState]):
    SUPPORTS_CONCURRENT_SESSIONS = False

    def __init__(self):
        super().__init__()
        self._task_name: Optional[str] = None
        self._task_config: Optional[dict] = None
        self._scenario: Optional[dict] = None
        self._step_count: int = 0
        self._total_reward: float = 0.0
        self._done: bool = False
        self._history: list = []
        self._services_investigated: list = []
        self._diagnosis_submitted: bool = False
        self._investigation_reward: float = 0.0

    def reset(self, seed: Optional[int] = None, episode_id: Optional[str] = None, task_name: str = "easy", **kwargs) -> IncidentObservation:
        if task_name not in TASKS:
            raise ValueError(f"Unknown task '{task_name}'. Choose from: {list(TASKS.keys())}")

        self._task_config = TASKS[task_name]
        scenarios = SCENARIOS[task_name]

        if seed is not None:
            rng = random.Random(seed)
            self._scenario = rng.choice(scenarios)
        else:
            self._scenario = random.choice(scenarios)

        # Explicitly reset ALL state variables for the new episode
        self._task_name = task_name
        self._step_count = 0
        self._total_reward = 0.0
        self._done = False
        self._history = []
        self._services_investigated = []
        self._diagnosis_submitted = False
        self._investigation_reward = 0.0

        prompt = self._build_prompt()
        available = ["investigate", "diagnose"]

        return IncidentObservation(
            echoed_message=prompt,
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=0,
            available_actions=available,
            services_investigated=[],
            done=False,
            reward=0.0,
        )

    def step(self, action: IncidentAction, timeout_s: Optional[float] = None, **kwargs) -> IncidentObservation:
        if self._task_name is None:
            raise RuntimeError("Call reset() before step().")
        if self._done:
            raise RuntimeError("Episode is finished.")

        self._step_count += 1

        # ── Dispatch action ────────────────────────────────────────────────
        try:
            if action.action_type == "investigate":
                obs = self._handle_investigate(action)
            elif action.action_type == "diagnose":
                obs = self._handle_diagnose(action)
            elif action.action_type == "respond":
                obs = self._handle_respond(action)
            else:
                obs = IncidentObservation(
                    echoed_message=f"Unknown action type '{action.action_type}'.",
                    system_status=self._scenario["system_status"],
                    task_name=self._task_config["name"],
                    step_number=self._step_count,
                    available_actions=self._get_available_actions(),
                    services_investigated=list(self._services_investigated),
                    done=False,
                    reward=0.0,
                )
        except Exception:
            # Malformed / hallucinated input from external agents
            obs = IncidentObservation(
                echoed_message="Action failed due to malformed input.",
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=True,          # end the episode …
                reward=0.0,         # … Iron Dome will fix this below
            )

        # ── Step limit ────────────────────────────────────────────────────
        if self._step_count >= self._task_config["max_steps"]:
            obs.done = True
        self._done = obs.done

        # ── IRON DOME ─────────────────────────────────────────────────────
        #   Runs AFTER every dispatch path, including the exception path.
        #   Guarantees: total is always a non-zero fractional < 1.0
        safe = _safe_reward(
            raw=float(obs.reward or 0.0),
            total_so_far=self._total_reward,
            step=self._step_count,
        )
        self._total_reward = round(self._total_reward + safe, 3)
        obs.reward = safe

        return obs

    # ── Action handlers ───────────────────────────────────────────────────

    def _handle_investigate(self, action: IncidentAction) -> IncidentObservation:
        target = (action.target_service or "").strip()
        if not target:
            return IncidentObservation(
                echoed_message="Specify target_service.",
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=False,
                reward=0.0,
            )

        investigation = self._scenario.get("investigation_data", {})
        matched_key = next((k for k in investigation if k.lower() == target.lower()), None)
        reward = 0.0

        if matched_key and matched_key not in self._services_investigated:
            self._services_investigated.append(matched_key)
            root_svc = self._scenario.get("root_cause_service", "").lower()
            affected = [s.lower() for s in self._scenario.get("affected_services", [])]
            svc_status = self._scenario.get("system_status", {}).get(matched_key, "")

            if self._investigation_reward < 0.15:
                if target.lower() == root_svc:
                    reward = 0.05
                elif target.lower() in affected or svc_status.lower() in ("down", "degraded"):
                    reward = 0.02

            self._investigation_reward += reward
            info_text = (
                f"Investigation: {matched_key}\n"
                f"Status: {svc_status}\n"
                f"{investigation[matched_key]}"
            )
        elif matched_key:
            info_text = f"Already investigated {matched_key}."
        else:
            info_text = f"Service '{target}' not found."

        self._history.append({"step": self._step_count, "action": "investigate", "reward": reward})

        return IncidentObservation(
            echoed_message=info_text,
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=self._step_count,
            available_actions=self._get_available_actions(),
            services_investigated=list(self._services_investigated),
            done=False,
            reward=reward,
        )

    def _handle_diagnose(self, action: IncidentAction) -> IncidentObservation:
        grader_key = f"{self._task_name}_diagnosis"
        score, reason = GRADERS[grader_key](action.message, self._scenario)

        self._diagnosis_submitted = True
        done = (self._task_name != "hard")
        self._history.append({"step": self._step_count, "action": "diagnose", "reward": score})

        feedback = f"DIAGNOSIS EVALUATION\nScore: {score:.3f}\n{reason}"
        if not done:
            feedback += "\nNow use 'respond'."

        return IncidentObservation(
            echoed_message=feedback,
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=self._step_count,
            available_actions=self._get_available_actions(),
            services_investigated=list(self._services_investigated),
            done=done,
            reward=score,
        )

    def _handle_respond(self, action: IncidentAction) -> IncidentObservation:
        if self._task_name != "hard" or not self._diagnosis_submitted:
            return IncidentObservation(
                echoed_message="Invalid respond action.",
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=False,
                reward=0.0,
            )

        score, reason = GRADERS["hard_response"](action.message, self._scenario)
        self._history.append({"step": self._step_count, "action": "respond", "reward": score})

        return IncidentObservation(
            echoed_message=f"RESPONSE EVALUATION\nScore: {score:.3f}\n{reason}",
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=self._step_count,
            available_actions=[],
            services_investigated=list(self._services_investigated),
            done=True,
            reward=score,
        )

    # ── Helpers ───────────────────────────────────────────────────────────

    @property
    def state(self) -> IncidentState:
        return IncidentState(
            current_task=self._task_name,
            scenario_id=self._scenario["id"] if self._scenario else None,
            step_count=self._step_count,
            total_reward=self._total_reward,
            done=self._done,
            services_investigated=list(self._services_investigated),
            diagnosis_submitted=self._diagnosis_submitted,
            history=self._history,
        )

    def _get_available_actions(self) -> list:
        if self._done:
            return []
        if self._task_name == "hard" and self._diagnosis_submitted:
            return ["respond"]
        return ["investigate", "diagnose"]

    def _build_prompt(self) -> str:
        task = self._task_config
        scenario = self._scenario
        status_lines = "\n".join(
            f"  {svc:<20}: {status}"
            for svc, status in scenario["system_status"].items()
        )
        return (
            f"=== PRODUCTION LOGS ===\n{scenario['logs']}\n"
            f"=== SYSTEM STATUS ===\n{status_lines}\n\n"
            f"=== AVAILABLE ACTIONS ===\n  investigate, diagnose"
            f"{', respond' if self._task_name == 'hard' else ''}\n\n"
            f"=== YOUR MISSION ===\n{scenario['question']}\n"
        )