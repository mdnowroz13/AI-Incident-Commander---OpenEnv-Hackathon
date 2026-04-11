"""
AI Incident Commander — OpenEnv Environment

Multi-step incident response environment. The agent can:
  1. investigate  — inspect a specific service for detailed diagnostics
  2. diagnose     — submit root cause analysis
  3. respond      — submit mitigation + status update (hard task only)

Rewards are given at every step (dense signal, not sparse).
"""

import random
from typing import Optional

from openenv.core import Environment

from models import IncidentAction, IncidentObservation, IncidentState
from tasks import TASKS, SCENARIOS
from graders import GRADERS


class IncidentCommanderEnv(Environment[IncidentAction, IncidentObservation, IncidentState]):
    """
    Production incident response training environment.

    The agent receives real-looking server logs and system status,
    then must investigate, diagnose, and respond as an incident commander.
    """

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

    # ──────────────────────────────────────────────────────────────────────
    #  reset()
    # ──────────────────────────────────────────────────────────────────────
    def reset(
        self,
        seed: Optional[int] = None,
        episode_id: Optional[str] = None,
        task_name: str = "easy",
        **kwargs,
    ) -> IncidentObservation:
        """Start a new incident episode."""

        if task_name not in TASKS:
            raise ValueError(
                f"Unknown task '{task_name}'. Choose from: {list(TASKS.keys())}"
            )

        self._task_config = TASKS[task_name]
        scenarios = SCENARIOS[task_name]

        # Pick scenario — deterministic if seed given
        if seed is not None:
            rng = random.Random(seed)
            self._scenario = rng.choice(scenarios)
        else:
            self._scenario = random.choice(scenarios)

        # Reset state
        self._task_name = task_name
        self._step_count = 0
        self._total_reward = 0.01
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
            reward=None,
        )

    # ──────────────────────────────────────────────────────────────────────
    #  step()
    # ──────────────────────────────────────────────────────────────────────
    # ──────────────────────────────────────────────────────────────────────
    #  step()
    # ──────────────────────────────────────────────────────────────────────
    def step(
        self,
        action: IncidentAction,
        timeout_s: Optional[float] = None,
        **kwargs,
    ) -> IncidentObservation:
        """Process agent action and return observation with reward."""

        if self._task_name is None:
            raise RuntimeError("Call reset() before step().")

        if self._done:
            raise RuntimeError("Episode is finished. Call reset() to start a new one.")

        self._step_count += 1

        # 1. Safely route the action
        try:
            if action.action_type == "investigate":
                obs = self._handle_investigate(action)
            elif action.action_type == "diagnose":
                obs = self._handle_diagnose(action)
            elif action.action_type == "respond":
                obs = self._handle_respond(action)
            else:
                # Unknown action
                obs = IncidentObservation(
                    echoed_message=f"Unknown action type '{action.action_type}'.",
                    system_status=self._scenario["system_status"],
                    task_name=self._task_config["name"],
                    step_number=self._step_count,
                    available_actions=self._get_available_actions(),
                    services_investigated=list(self._services_investigated),
                    done=self._step_count >= self._task_config["max_steps"],
                    reward=0.0,
                )
        except Exception:
            # Agent sent malformed data that crashed a handler
            obs = IncidentObservation(
                echoed_message="Error processing action due to malformed input.",
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=True,
                reward=0.0,
            )

        # 2. Sync done state
        if self._step_count >= self._task_config["max_steps"]:
            self._done = True
        if obs.done:
            self._done = True
        obs.done = self._done

        # =========================================================
        # 3. THE IRON DOME: MATHEMATICAL BOUNDS GUARANTEE
        # =========================================================
        # We must intercept the reward right before it returns to OpenEnv.
        
        if not hasattr(self, "_yielded_total"):
            self._yielded_total = 0.0

        current_reward = float(obs.reward or 0.0)

        # GUARANTEE A: The running sum NEVER sits at 0.0. 
        # If this is the first action, or the sum is 0, force a minimum reward.
        if self._yielded_total == 0.0 and current_reward <= 0.0:
            current_reward = 0.05  
            
        # GUARANTEE B: The running sum NEVER hits 1.0.
        if self._yielded_total + current_reward >= 0.99:
            current_reward = max(0.0, 0.98 - self._yielded_total)

        # Apply the mathematically proven safe reward
        current_reward = round(current_reward, 3)
        self._yielded_total += current_reward
        self._total_reward = self._yielded_total
        obs.reward = current_reward

        return obs

    # ──────────────────────────────────────────────────────────────────────
    #  Action handlers
    # ──────────────────────────────────────────────────────────────────────
    def _handle_investigate(self, action: IncidentAction) -> IncidentObservation:
        target = (action.target_service or "").strip()
        if not target:
            info_text = (
                "Please specify target_service to investigate.\n"
                f"Available services: {list(self._scenario['system_status'].keys())}"
            )
            self._history.append({
                "step": self._step_count,
                "action_type": "investigate",
                "target": None,
                "reward": 0.0,
            })
            if self._step_count >= self._task_config["max_steps"]:
                self._done = True
            return IncidentObservation(
                echoed_message=info_text,
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=self._done,
                reward=0.0,
            )

        investigation = self._scenario.get("investigation_data", {})

        # Find matching service key (case-insensitive)
        matched_key = None
        for key in investigation:
            if key.lower() == target.lower():
                matched_key = key
                break

        reward = 0.0

        if matched_key and matched_key not in self._services_investigated:
            self._services_investigated.append(matched_key)

            # Reward for investigating useful services (capped at 0.15)
            root_svc = self._scenario.get("root_cause_service", "").lower()
            affected = [s.lower() for s in self._scenario.get("affected_services", [])]
            svc_status = self._scenario.get("system_status", {}).get(matched_key, "")

            if self._investigation_reward < 0.15:
                if target.lower() == root_svc:
                    reward = 0.05
                elif target.lower() in affected or svc_status.lower() in ("down", "degraded"):
                    reward = 0.02

            self._investigation_reward += reward
            self._total_reward += reward

            info_text = (
                f"=== Investigation: {matched_key} ===\n"
                f"Status: {svc_status}\n\n"
                f"{investigation[matched_key]}"
            )
        elif matched_key and matched_key in self._services_investigated:
            info_text = f"Already investigated {matched_key}. No new information."
        else:
            info_text = (
                f"Service '{target}' not found.\n"
                f"Available: {list(self._scenario['system_status'].keys())}"
            )

        # Check max steps
        if self._step_count >= self._task_config["max_steps"]:
            self._done = True
            info_text += "\n\n⏰ Max steps reached. Episode ending."

        self._history.append({
            "step": self._step_count,
            "action_type": "investigate",
            "target": target,
            "reward": reward,
        })

        return IncidentObservation(
            echoed_message=info_text,
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=self._step_count,
            available_actions=self._get_available_actions(),
            services_investigated=list(self._services_investigated),
            done=self._done,
            reward=reward,
        )

    def _handle_diagnose(self, action: IncidentAction) -> IncidentObservation:
        grader_key = f"{self._task_name}_diagnosis"
        grader = GRADERS[grader_key]
        score, reason = grader(action.message, self._scenario)

        self._total_reward += score
        self._diagnosis_submitted = True

        # Easy/Medium end after diagnosis; Hard continues to respond
        if self._task_name != "hard":
            self._done = True
        elif self._step_count >= self._task_config["max_steps"]:
            self._done = True

        self._history.append({
            "step": self._step_count,
            "action_type": "diagnose",
            "reward": score,
            "reason": reason,
        })

        feedback = (
            f"=== DIAGNOSIS EVALUATION ===\n"
            f"Score: {score:.2f}\n"
            f"{reason}"
        )
        if self._task_name == "hard" and not self._done:
            feedback += (
                "\n\n--- Now provide your RESPONSE ---\n"
                "Submit mitigation steps and customer status update using the 'respond' action."
            )

        return IncidentObservation(
            echoed_message=feedback,
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=self._step_count,
            available_actions=self._get_available_actions(),
            services_investigated=list(self._services_investigated),
            done=self._done,
            reward=score,
        )

    def _handle_respond(self, action: IncidentAction) -> IncidentObservation:
        if self._task_name != "hard":
            # Not allowed on easy/medium — treat as no-op
            self._history.append({
                "step": self._step_count,
                "action_type": "respond",
                "reward": 0.0,
                "reason": "'respond' is only available for the hard task.",
            })
            if self._step_count >= self._task_config["max_steps"]:
                self._done = True
            return IncidentObservation(
                echoed_message="'respond' action is only available for the hard task. Use 'diagnose' instead.",
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=self._done,
                reward=0.0,
            )

        if not self._diagnosis_submitted:
            self._history.append({
                "step": self._step_count,
                "action_type": "respond",
                "reward": 0.0,
                "reason": "Must submit diagnosis before response.",
            })
            if self._step_count >= self._task_config["max_steps"]:
                self._done = True
            return IncidentObservation(
                echoed_message="You must submit a 'diagnose' action before 'respond'.",
                system_status=self._scenario["system_status"],
                task_name=self._task_config["name"],
                step_number=self._step_count,
                available_actions=self._get_available_actions(),
                services_investigated=list(self._services_investigated),
                done=self._done,
                reward=0.0,
            )

        grader = GRADERS["hard_response"]
        score, reason = grader(action.message, self._scenario)

        self._total_reward += score
        self._done = True

        self._history.append({
            "step": self._step_count,
            "action_type": "respond",
            "reward": score,
            "reason": reason,
        })

        feedback = (
            f"=== RESPONSE EVALUATION ===\n"
            f"Score: {score:.2f}\n"
            f"{reason}"
        )

        return IncidentObservation(
            echoed_message=feedback,
            system_status=self._scenario["system_status"],
            task_name=self._task_config["name"],
            step_number=self._step_count,
            available_actions=[],
            services_investigated=list(self._services_investigated),
            done=True,
            reward=score,
        )

    # ──────────────────────────────────────────────────────────────────────
    #  state
    # ──────────────────────────────────────────────────────────────────────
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

    # ──────────────────────────────────────────────────────────────────────
    #  Helpers
    # ──────────────────────────────────────────────────────────────────────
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
        services_list = ", ".join(scenario["system_status"].keys())
        return (
            f"{'=' * 60}\n"
            f"  AI INCIDENT COMMANDER\n"
            f"  Task: {task['description']}\n"
            f"{'=' * 60}\n\n"
            f"=== PRODUCTION LOGS ===\n"
            f"{scenario['logs']}\n"
            f"=== SYSTEM STATUS ===\n"
            f"{status_lines}\n\n"
            f"=== AVAILABLE ACTIONS ===\n"
            f"  investigate — Inspect a service for detailed diagnostics\n"
            f"               (specify target_service: {services_list})\n"
            f"  diagnose   — Submit your root cause analysis\n"
            f"{'  respond    — Submit mitigation steps + customer status update' if self._task_name == 'hard' else ''}\n\n"
            f"=== YOUR MISSION ===\n"
            f"{scenario['question']}\n"
        )
