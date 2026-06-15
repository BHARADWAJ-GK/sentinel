<div align="center">

# 🛡️ SENTINEL
### Enterprise AI Governance & Observability Platform

*The autonomous platform that watches your AI so you don't have to.*

[![CI](https://github.com/yourusername/sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/yourusername/sentinel/actions)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green.svg)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## What Is SENTINEL?

SENTINEL is a **production-grade, multi-agent AI governance and observability platform** built 100% on free and open-source tools.

Every company deploying AI in 2026 faces the same crisis: their LLM systems are black boxes. No visibility into PII leaks, prompt injections, policy violations, or quality degradation. SENTINEL solves all of it.

---

## Architecture

```
┌─────────────────────────────────────────┐
│         NEXT.JS DASHBOARD (Port 3000)   │
└──────────────────┬──────────────────────┘
                   │
┌──────────────────▼──────────────────────┐
│    FASTAPI BACKEND (Port 8000) + JWT    │
└──────────────────┬──────────────────────┘
                   │
┌──────────────────▼──────────────────────┐
│   LANGGRAPH MULTI-AGENT PIPELINE        │
│  Security → Governance → RAG → LLM → Output│
└──────────────────┬──────────────────────┘
                   │
┌──────────────────▼──────────────────────┐
│  CORE SERVICES                          │
│  Presidio PII │ OPA Policies │ ChromaDB │
│  Ollama LLMs  │ Redis Cache  │ RabbitMQ │
└──────────────────┬──────────────────────┘
                   │
┌──────────────────▼──────────────────────┐
│  OBSERVABILITY STACK                    │
│  OpenTelemetry → Jaeger → Prometheus → Grafana │
└─────────────────────────────────────────┘
```

---

## Tech Stack (100% Free & Open Source)

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, SQLAlchemy, asyncpg |
| Agents | LangGraph, LangChain |
| LLM | Ollama (Llama 3.1, Phi-3) — runs locally, FREE |
| Vector DB | ChromaDB |
| Governance | Open Policy Agent (OPA) — Rego policies |
| PII Detection | Microsoft Presidio |
| Observability | OpenTelemetry, Jaeger, Prometheus, Grafana |
| Database | PostgreSQL |
| Cache | Redis |
| Queue | RabbitMQ |
| Frontend | Next.js 14, TypeScript, Tailwind CSS |
| DevOps | Docker Compose, GitHub Actions |

---

## Quick Start

```bash
# Windows
scripts\setup.bat
scripts\start.bat

# Mac/Linux
bash scripts/setup.sh
bash scripts/start.sh
```

Then in separate terminals:
```bash
# Terminal 1 — Backend
cd backend
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux
uvicorn app.main:app --reload

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Open **http://localhost:3000** → Login: `admin@sentinel.ai` / `sentinel123`

---

## Service URLs

| Service | URL | Login |
|---------|-----|-------|
| Dashboard | http://localhost:3000 | admin@sentinel.ai / sentinel123 |
| API Docs | http://localhost:8000/docs | Bearer token |
| Grafana | http://localhost:3001 | admin / sentinel_grafana |
| Jaeger | http://localhost:16686 | No auth |
| Prometheus | http://localhost:9090 | No auth |
| RabbitMQ | http://localhost:15672 | sentinel / sentinel_rabbit |

---

## Key Features

- **5-Stage Agent Pipeline** — Security → Governance → RAG → LLM → Output Validation
- **Prompt Injection Detection** — Semantic similarity scoring vs 20+ known attack patterns
- **PII Detection & Redaction** — Microsoft Presidio, 30+ entity types, GDPR compliant
- **Policy-as-Code** — OPA Rego policies for EU AI Act, NIST AI RMF, SOC 2
- **Enterprise RAG** — ChromaDB with relevance + faithfulness quality scoring
- **Full Observability** — OpenTelemetry traces, Prometheus metrics, Grafana dashboards
- **Compliance Reports** — Automated EU AI Act, NIST AI RMF, SOC 2 reporting
- **Immutable Audit Trail** — PostgreSQL, compliance-grade append-only records

---

## Target Roles

AI Platform Engineer | MLOps Engineer | AI Security Engineer | LLMOps Engineer | AI Infrastructure Engineer

---

## License

MIT License — free for personal and commercial use.
