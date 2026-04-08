"""
Entry point — Custom FastAPI server with stateful session management.
"""

import sys
import os

# Ensure the root directory is in PYTHONPATH so we can import models, environment, etc.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional

from environment import IncidentCommanderEnv
from models import IncidentAction

# ── App setup ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Incident Commander",
    description="OpenEnv environment for training AI agents on production incident response",
    version="1.0.0",
)

# Single environment instance with state
env = IncidentCommanderEnv()

# ── Request/Response models ─────────────────────────────────────────────────

class ResetRequest(BaseModel):
    task_name: str = "easy"
    seed: Optional[int] = None

class ActionRequest(BaseModel):
    action_type: str
    message: str = ""
    target_service: Optional[str] = None

# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
@app.get("/web", response_class=HTMLResponse)
def root():
    """Beautiful homepage for human judges visiting the Space url."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Incident Commander</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #0d1117; color: #c9d1d9; text-align: center; padding-top: 100px; margin: 0; }
            h1 { color: #58a6ff; font-size: 2.5em; }
            .status { margin-top: 20px; font-size: 1.2em; padding: 15px; border-radius: 8px; background-color: #161b22; display: inline-block; border: 1px solid #30363d; }
            .btn { display: inline-block; margin-top: 30px; padding: 12px 24px; background-color: #238636; color: white; text-decoration: none; font-weight: bold; border-radius: 6px; font-size: 1.1em; }
            .btn:hover { background-color: #2ea043; }
        </style>
    </head>
    <body>
        <h1>🚨 AI Incident Commander</h1>
        <div class="status">
            Environment Status: <strong style="color: #3fb950;">🟢 ONLINE</strong>
        </div>
        <p style="margin-top: 20px; color: #8b949e; font-size: 1.1em;">Ready for automated RL agent testing over HTTP API.</p>
        <a href="/docs" class="btn">View API Documentation 📚</a>
    </body>
    </html>
    """

@app.post("/reset")
def reset_env(task_name: str = "easy", seed: Optional[int] = None):
    try:
        obs = env.reset(task_name=task_name, seed=seed)
        return {
            "observation": obs.model_dump(),
            "reward": None,
            "done": False,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/step")
def step_env(action: ActionRequest):
    try:
        incident_action = IncidentAction(
            action_type=action.action_type,
            message=action.message,
            target_service=action.target_service,
        )
        obs = env.step(incident_action)
        return {
            "observation": obs.model_dump(),
            "reward": obs.reward,
            "done": obs.done,
        }
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

@app.get("/state")
def get_state():
    return env.state.model_dump()

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/metadata")
def metadata():
    return {
        "name": "incident-commander-env",
        "version": "1.0.0",
        "description": "AI Incident Commander — multi-step production incident response environment",
        "tasks": ["easy", "medium", "hard"],
        "action_types": ["investigate", "diagnose", "respond"],
    }

def main():
    uvicorn.run(app, host="0.0.0.0", port=7860)

if __name__ == "__main__":
    main()
