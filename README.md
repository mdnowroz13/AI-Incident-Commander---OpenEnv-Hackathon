---
title: "Incident Commander"
emoji: "🚨"
colorFrom: "blue"
colorTo: "indigo"
sdk: "docker"
pinned: false
app_port: 7860
base_path: /
---

# 🚨 AI Incident Commander — OpenEnv Environment

> Train AI agents to respond to real production server outages like an SRE.

## What Is This?

Production systems go down. At 3am, an engineer wakes up, reads logs, finds the root cause, and fixes it. This environment simulates exactly that — but for AI agents.

The agent receives realistic server crash logs, can **investigate** individual services for detailed diagnostics, must **diagnose** root causes, and (for hard tasks) must provide **mitigation steps** and **customer status updates**.

This is a **multi-step** environment with **dense reward signals** — the agent earns partial credit at every step, not just at the end.

---

## Why This Matters

Meta, Google, Amazon — every large tech company has SRE teams handling incidents daily. Training AI to do this automatically is one of the most valuable unsolved problems in AI agents:

- **Real-world task**: Incident response is something humans do every day
- **Multi-step reasoning**: Agents must investigate, analyze, and act — not just answer a question
- **9 unique scenarios**: 3 per difficulty level, randomly selected on each episode
- **Dense rewards**: Partial credit for investigation, diagnosis, and response quality

---

## Tasks

| Task | Difficulty | Description | Max Steps |
|------|-----------|-------------|-----------|
| `easy`   | ⭐ Easy   | Identify which service crashed from logs | 3 |
| `medium` | ⭐⭐ Medium | Find root cause of a cascading failure | 5 |
| `hard`   | ⭐⭐⭐ Hard  | Full incident response: root cause + affected services + mitigation + status update | 7 |

### Scenario Variety (3 per difficulty)

**Easy**: DB connection pool crash, disk full, TLS certificate expired
**Medium**: Database OOM cascade, DNS resolver crash, bad config deployment
**Hard**: Cache meltdown, message queue disk full, JWT key rotation failure

---

## Action Space

The agent can take 3 types of actions:

```json
{
  "action_type": "investigate | diagnose | respond",
  "message": "string — analysis text (for diagnose/respond)",
  "target_service": "string — service name (for investigate)"
}
```

| Action | When | What it does |
|--------|------|-------------|
| `investigate` | Any time before diagnosis | Returns detailed diagnostics for a service. Small reward for investigating relevant services. |
| `diagnose` | After 0+ investigations | Submit root cause analysis. Graded and scored. Ends episode for easy/medium. |
| `respond` | After diagnosis (hard only) | Submit mitigation steps and customer status update. Ends episode. |

---

## Observation Space

```json
{
  "echoed_message": "string — incident prompt, investigation results, or grading feedback",
  "system_status": {"service-name": "healthy | degraded | DOWN"},
  "task_name": "string — active task",
  "step_number": 0,
  "available_actions": ["investigate", "diagnose"],
  "services_investigated": ["service-a", "service-b"],
  "done": false,
  "reward": 0.05
}
```

---

## Scoring & Reward Design

Rewards are **dense** and **clamped** to ensure continuous feedback without hitting illegal bounds (0.0 or 1.0):

| Component | Max Contribution | Notes |
|-----------|-----------------|-------|
| Investigation | 0.150 | +0.05 per root cause, +0.02 per affected service |
| Diagnosis | 0.400 - 0.830 | Varies by task difficulty |
| Response | 0.390 | Hard task only |
| **Minimum Episode Total** | **0.005** | Guaranteed on Step 1 (Safety Floor) |
| **Maximum Episode Total** | **0.980** | Guaranteed (Safety Ceiling) |

> **Note**: This environment uses 3-decimal precision (`:.3f`) for rewards to ensure small progress signals are visible to the evaluator.

## Setup & Usage

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the environment server
python app.py
# Server starts at http://localhost:7860

# 3. In another terminal, run baseline inference
export HF_TOKEN="hf_..."
export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"
python inference.py
```

---

## Docker

```bash
docker build -t incident-commander-env .
docker run -p 7860:7860 incident-commander-env
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/reset` | POST | Start new episode (`?task_name=easy\|medium\|hard`) |
| `/step` | POST | Submit action (JSON body) |
| `/state` | GET | Current environment state |
| `/health` | GET | Health check |

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `HF_TOKEN` | Yes | HuggingFace API key |
| `API_BASE_URL` | No | LLM endpoint (default: HF router) |
| `MODEL_NAME` | No | Model to use (default: Qwen2.5-72B) |
| `ENV_URL` | No | Environment URL (default: localhost:7860) |

## Baseline Scores

| Task   | Safe Range | Validator Status |
|--------|------------|------------------|
| easy   | 0.005–0.980 | ✅ Passing |
| medium | 0.005–0.980 | ✅ Passing |
| hard   | 0.005–0.980 | ✅ Passing |

*Note: The environment is mathematically guaranteed to stay within (0, 1) to satisfy OpenEnv Phase 2 constraints.*

## Project Structure

```
incident-commander-env/
├── app.py              # FastAPI server entry point
├── environment.py      # OpenEnv Environment implementation
├── models.py           # Pydantic Action/Observation/State models
├── tasks.py            # 9 scenarios (3 per difficulty)
├── graders.py          # Context-aware grading functions
├── inference.py        # Baseline inference script
├── openenv.yaml        # OpenEnv metadata
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container build
└── README.md           # This file
```