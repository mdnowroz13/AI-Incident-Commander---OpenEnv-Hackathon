from typing import Dict, List, Optional, Any
from openenv.core import Action, Observation, State


class IncidentAction(Action):
    """What the AI agent sends back to the environment."""
    action_type: str  # "investigate" | "diagnose" | "respond"
    message: str = ""  # Agent's analysis text (for diagnose/respond)
    target_service: Optional[str] = None  # For investigate: which service to inspect


class IncidentObservation(Observation):
    """What the AI agent sees — the incident details."""
    echoed_message: str
    system_status: Dict[str, str]
    task_name: str
    step_number: int
    available_actions: List[str]
    services_investigated: List[str]
    done: bool
    reward: Optional[float] = None


class IncidentState(State):
    """Internal state of the environment."""
    current_task: Optional[str] = None
    scenario_id: Optional[str] = None
    step_count: int = 0
    total_reward: float = 0.0
    done: bool = False
    services_investigated: List[str] = []
    diagnosis_submitted: bool = False
    history: List[Dict[str, Any]] = []
