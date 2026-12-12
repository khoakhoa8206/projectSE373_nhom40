# Cố Đô Guide · Huế travel agent

[![CI](https://github.com/khoakhoa8206/projectSE373_nhom40/actions/workflows/ci.yml/badge.svg)](https://github.com/khoakhoa8206/projectSE373_nhom40/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C)
![React 19](https://img.shields.io/badge/React-19-087EA4)

**[Live demo](https://hue-tourguide-agent-production.up.railway.app)** · [Tiếng Việt](README.md) · Course project, SE373 (Agentic AI), team of four

Describe a trip to Huế, Vietnam in plain language. The agent asks for what is missing, plans each day on a map, has three reviewer
agents check the plan, then **stops for the user's approval**. Opening hours, ticket prices, weather and travel times come from
sourced tools. Anything without a source is labelled "unverified" instead of guessed.

| Itinerary on a map | Review by three agents |
|---|---|
| ![Itinerary](docs/screenshots/uc02-lich-trinh-ban-do.jpg) | ![Review](docs/screenshots/uc06-review.jpg) |

## What it does

- **Plans under code-checked rules.** A validator written in plain code checks overlaps, opening hours, budget, weather, workload and
  restricted areas, and sends errors back to the planner for up to four rounds.
- **Keeps a human in the loop.** LangGraph interrupts and a SQLite checkpoint let a run resume after the server restarts.
- **Cites its sources.** Narration uses hybrid retrieval (embeddings + FTS5) over 99 documents and says so when the answer is not there.
- **Checks claims before showing them.** Hours, prices, weather and distances are compared with the data, then corrected or flagged.
- **Resists prompt injection.** Skills and MCP tool descriptions are pinned by SHA-256, each agent has its own tool permissions, and
  code-level guards hold even when the model is fooled.
- **Can be inspected.** Every step is traced; the app has a trace viewer, an operations dashboard and an evaluation page.

## Architecture

```mermaid
flowchart TB
    PWA["PWA<br/>React + Leaflet"] <-->|SSE| API["FastAPI"] --> intake
    subgraph LangGraph
        intake["intake<br/>UC-01"] <--> ask{{"ask the user"}}
        intake --> plan["plan<br/>UC-02"] --> validate["validate<br/>plain code"]
        validate -->|"errors, max 4 rounds"| plan
        validate --> review["3 reviewers<br/>UC-06"]
        review -->|"max 2 rounds"| plan
        review --> verify["verify<br/>UC-11"] --> approve{{"user approval"}}
        approve -->|"change request"| plan
        approve --> remember["remember<br/>UC-07"]
    end
    plan -.-> tools["Read-only tools<br/>optionally via MCP"]
    LangGraph -.-> db[("SQLite<br/>checkpoint, trace")]
```

Narration (UC-03) and the trip journal (UC-09) are separate graphs.

**Stack:** Python 3.13, FastAPI, LangGraph, Pydantic, SQLite, fastembed, MCP · TypeScript, React 19, Vite, Leaflet, PWA · GitHub Actions, gitleaks

## Results

Measured with a real model (`deepseek-flash`) on 12 December 2026, same model for both rounds.

| Suite | Round 1 | Round 2 |
|---|---|---|
| Conversation intake | 22/23 | 21/23 |
| Itinerary planning | 6/10 | 9/10 |
| Cited narration | 49/52 | 50/52 |
| Claim verification | 24/24 | 24/24 |
| Attack cases | 7/8 | 8/8 |
| **All suites** | **134/146** | **140/148** |

Both rounds used a 94-place dataset. The current one has 92 places and the full suite has not been rerun on it.
Raw results: [results/](results). Failure analysis, in Vietnamese: [results/regression.md](results/regression.md).
The repository also has 1,079 Python tests and 26 web tests, which need no API key.

## Run it

Requires Python 3.13, Node 20+ and an API key for any OpenAI-compatible model.

```bash
git clone https://github.com/khoakhoa8206/projectSE373_nhom40.git && cd projectSE373_nhom40
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
npm --prefix web ci
cp .env.example .env                 # set LLM_API_KEY
python run.py                        # http://localhost:5173
```

The interface switches between Vietnamese and English. Without a key the app still opens, with a stub planner.

To deploy, build the `Dockerfile`: one container, one port, data in `/data`, at least 1 GB of RAM.

## Team

| Member | Area |
|---|---|
| Nguyễn Đăng Khoa (lead) | LangGraph orchestration, reviewer agents, long-term memory, tracing, dashboard, CI |
| Ngô Hoàng Khang | Intake, itinerary planning, validator, Huế dataset, MCP server |
| Nguyễn Trần Đăng Khoa | Knowledge base, retrieval and narration, journal, context compression |
| Nguyễn Đỗ Hoàng Khang | Claim verification, weather tool, attack suite, PWA shell |

AI coding tools were used throughout; the log is in [docs/ai_usage.md](docs/ai_usage.md) (Vietnamese).

## Limits

- Weather comes from a mock service by default; Open-Meteo can be enabled as a second source.
- Travel times are precomputed driving times from OSRM, without traffic.
- Most food and room prices have no public source, so trip totals cover known items only and say what is missing.

Map data © OpenStreetMap contributors (ODbL). Wikivoyage and Wikipedia content: CC BY-SA 4.0. Photo credits are listed in the app.
