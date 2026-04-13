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
> Hugging Face Space Url : https://huggingface.co/spaces/nowrozmd13/incident-commander-env

## The Problem This Solves

Incident response is one of the most critical, high-stakes challenges in the tech industry. When a production server goes down, companies lose money by the second. According to industry benchmarks, IT downtime costs businesses an average of $5,600 per minute (over $300,000 per hour). 

Currently, Site Reliability Engineering relies entirely on human intervention. When a database crashes at 3:00 AM, engineers must wake up and sift through gigabytes of logs to find a single failure point, leading to severe SRE burnout and alert fatigue. 

Mean Time To Resolution (MTTR) is bottlenecked by human reading speed. While AI models can process 10,000-line log files instantly, they haven't had realistic, multi-step training environments to learn how to safely troubleshoot without risking actual production servers. 

This environment bridges that gap. It gives an agent realistic server crash logs, lets it query individual services for deeper diagnostics, and scores it on whether it correctly identifies the root cause and responds appropriately. It's the same workflow a human SRE follows... built for an AI to learn from

## Why This Environment, Specifically

This is not a standard one-shot QA benchmark. It evaluates true agentic reasoning:
1. **Multi-Step Reasoning:** Agents cannot just guess the answer from the initial prompt; they must actively use the `investigate` tool to gather hidden diagnostic clues before concluding.
2. **Dense vs. Sparse Rewards:** Instead of a binary pass/fail at the end of the episode, agents earn fractional rewards for taking logical troubleshooting steps (e.g., investigating the correct service).
3. **Real-World Consequences:** The Hard tasks require more than just finding the bug; agents must draft the actual mitigation steps and customer-facing status updates required during a real P0 incident.

---

## Why This Matters

Meta, Google, Amazon... every large tech company has SRE teams handling incidents daily. Training AI to do this automatically is one of the most valuable unsolved problems in AI agents:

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

## Grader Design
 
Each task uses a context-aware grader, not a simple keyword match.
 
**Easy grader**: Checks whether the response identifies the correct service *as the cause*. A negation-aware window scan ensures that `"user-service is not the cause"` does not score positively.
 
**Medium grader**: Two independent signals — correct service identification (0.44 weight) and correct technical explanation (0.39 weight). A response that names the right service but misexplains the reason scores only partially.
 
**Hard graders**: Diagnosis grader checks root cause identification plus affected service coverage. Response grader independently scores mitigation steps (requires ≥ 3 relevant keywords) and customer communication quality (requires ≥ 4 relevant keywords). Both components must be strong to score well.
 
All graders use `clamp_score()` to guarantee output is always in `(0.01, 0.99)`.
 
---

## Baseline Agent Performance
 
Running `Qwen/Qwen2.5-72B-Instruct` as the baseline agent:
 
| Task | Typical Score Range | Observed Behaviour |
|------|--------------------|--------------------|
| easy   | 0.840 – 0.890 | Correctly identifies crashed service; occasionally investigates first |
| medium | 0.450 – 0.840 | Sometimes traces cascade correctly; weaker on DNS/config scenarios |
| hard   | 0.150 – 0.550 | Diagnosis partial; mitigation steps often lack specificity |
 
The score spread confirms the difficulty gradient is real — a stronger or better-tuned agent should score meaningfully higher on `hard`, giving a clear training signal.
 
---
 
## A Sample Episode (Medium Task)
 
```
[RESET]  → Agent receives logs: 4 services down in a cascade
 
[STEP 1] → investigate(database)
           reward=0.000   ← database is a victim, not the cause
 
[STEP 2] → investigate(dns-resolver)
           reward=0.050   ← correct root cause service
 
[STEP 3] → diagnose("dns-resolver crashed with SIGSEGV due to a buffer
            overflow in CoreDNS 1.8.3. No failover DNS was configured.
            All services using .internal hostnames lost name resolution.")
           reward=0.840
 
[END]    → Episode total: 0.890
```
 
---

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

## Design Decisions
 
**Why incident response?**
It is a task humans perform every day under real time pressure with real financial consequences. It requires multi-step reasoning, not a single lookup, and it has a clear correct answer that can be graded automatically. It is not a toy problem.
 
**Why dense rewards instead of terminal-only?**
A sparse reward (only at the end) gives an agent no signal about which investigation steps helped. Dense rewards let the agent learn that checking the root-cause service early is specifically valuable, not just that the overall episode went well.
 
**Why 3 decimal places for reward formatting?**
Using `:.2f` formatting, a reward of `0.005` prints as `0.00`. The evaluator reads text, not floats. Three decimal places ensure partial-progress signals are always visible and never silently lost to rounding.
 
**Why negation-aware grading?**
A naive keyword check rewards a response saying "the user-service was *not* the cause." The grader scans a context window around every mention of the service name and rejects it if a negation phrase appears nearby. This makes the grader robust to hedged or incorrect responses that happen to mention the right service.
