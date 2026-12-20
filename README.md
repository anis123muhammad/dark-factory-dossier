# Dark Factory Dossier

**An AI-Agent-Built Company Research & Intelligence Service**

Built for the **Starfield Labs Dark Factory Hackathon 2026**, powered by BAND multi-agent collaboration.

---

## Overview

Dark Factory Dossier is an AI-powered company research service designed to collect, extract, and organize structured information about companies using their official websites and reliable web sources.

The system accepts a company's website domain and researches important business information, returning structured company profiles supported by source evidence and relevant excerpts.

Developed as part of the Starfield Labs Dark Factory Hackathon, this project demonstrates how multiple autonomous AI coding agents can collaborate through BAND to plan, build, test, and review a real-world software product.

Our goal is not only to build a useful company research service but also to demonstrate a coordinated AI-agent software development factory.

## Problem Statement

Researching a company often requires visiting multiple websites, checking different sources, extracting relevant information, and manually organizing the findings.

This process can be time-consuming and inconsistent.

Dark Factory Dossier aims to simplify this process by automating company research and presenting important business information in a structured, evidence-backed format.

## Core Functionality — Stage 1

The Stage 1 API accepts a company website domain and retrieves six key attributes:

| Field | Description |
|---|---|
| `legal_name` | Official registered or legal company name |
| `hq_city` | City where the company is headquartered |
| `ceo` | Name of the company's Chief Executive Officer |
| `founded_year` | Year the company was founded |
| `headcount_range` | Estimated employee count range |
| `funding_total` | Total reported funding raised by the company |

### Evidence-Based Results

Each extracted field includes supporting evidence:

- Source URL
- Relevant verbatim text excerpt
- Extracted value
- Evidence associated with the corresponding field

The objective is to make results traceable and easier to verify rather than returning unsupported AI-generated claims.

## How It Works

The Stage 1 workflow:

1. **Input:** User provides a company website domain.
2. **Research:** The system uses Nimble through `webrouter==0.19.0` (`max_retries=0`) to retrieve relevant web information within an 80-unit budget cap.
3. **Extraction:** The research pipeline identifies the six required company attributes.
4. **Evidence Collection:** Relevant source URLs and verbatim text excerpts are associated with extracted fields.
5. **Structured Output:** The service returns a structured company profile with evidence via HTTP API.

## Technology & Architecture

| Component | Purpose |
|---|---|
| BAND Desktop | Multi-agent coordination and AI coding-agent collaboration |
| Python 3.12 / Starlette / Uvicorn | Stage 1 ASGI backend API service (single asyncio process, in-memory state) |
| Nimble | Web research and information retrieval |
| WebRouter (`0.19.0`) | Research-provider routing (`max_retries=0`, one URL per extract call) |
| Docker | Reproducible clean-container build and verification (`$PORT` honoured, default `8080`) |

---

## Team Members

Dark Factory Dossier is developed by a collaborative team of human engineers and autonomous AI coding agents.

### Human Team

| Team Member | Role | Responsibilities |
|---|---|---|
| Muhammad Anis | Team Lead & Factory Coordinator | Overall project coordination, BAND agent configuration, team workflow, GitHub management, and hackathon submission. |
| DengYan He | Product, UI & Presentation | Product requirements analysis (PR #5), evidence presentation, PDF presentation, and project demonstration. |
| Larry D. Ross | QA, Verification & Reliability | Independent quality assurance, Docker verification plan (PR #6), testing strategy, and reliability checks. |
| Raghvendra Dubey | Backend & API Integration | Backend architecture review, Nimble/WebRouter integration support, and technical edge-case review. |

### Team Leadership

**Muhammad Anis — Team Lead**

Responsible for coordinating the human team and AI-agent factory, maintaining development progress, managing collaboration, and ensuring that project work follows the official Dossier challenge requirements.

---

## BAND AI Agent Team

The project uses BAND to coordinate three distinct AI coding-agent seats, each with a dedicated generic mandate.

| AI Agent | Harness / Model | Role | Primary Responsibilities |
|---|---|---|---|
| Dossier Builder | Claude Code | Implementation Agent | Software implementation (M1–M5), modular development, testing, and Docker delivery. |
| Factory Coordinator | Claude Code | Agent Coordination | Task delegation, progress tracking, communication, handoffs, and evidence collection. |
| Independent Reviewer | Codex (`v0.179.0`) / `GPT-5.6-Luna` | Quality Review Agent | Independent code inspection, defect discovery, reliability checks, and re-verification. |

### Multi-Agent Development Workflow

1. **Factory Coordinator** distributes tasks to the appropriate agents.
2. **Dossier Builder** implements assigned development work and runs tests.
3. **Independent Reviewer** examines implementation and reports evidence-based defects.
4. **Dossier Builder** addresses review findings through coordinated handoffs and adds regression tests.
5. **Independent Reviewer** independently re-verifies the fixes.
6. Human team members manage verification tools, PR reviews, and final submission.

---

## Development Roadmap

The project follows the staged Dossier challenge.

### Stage 1 — Basic Company Research (Complete)

- Accept a company website domain and return six required attributes with verbatim evidence.
- Core API endpoints (`POST /dossiers`, `GET /dossiers/{domain}`, `GET /dossiers`, `POST /dossiers/{domain}/refresh`), idempotency, authentication, control endpoints, and export/import/reset.
- `webrouter[search,extract,research]==0.19.0` with `max_retries=0` and 80-unit budget cap.
- Containerized with `Dockerfile` and `RUN.md`.

### Stage 2 — Competing Sources & Browser Evidence (Planned)

- Handle conflicting information from multiple sources.
- Support browser-based evidence and dashboard UI.

### Stage 3 — Historical Data (Planned)

- Extend research capabilities to include historical company information.

### Stage 4 — Reliability & Independent Research (Planned)

- Support independent research origins, batch processing, and enhanced provider-failure handling.

---

## Repository Structure

```text
dark-factory-dossier/
│
├── README.md
├── FACTORY.md
├── Dockerfile
├── .dockerignore
├── RUN.md
├── requirements.txt
├── requirements-dev.txt
│
├── app/
│   └── (Starlette API, WebRouter integration, budget & evidence logic)
│
├── tests/
│   └── (Unit, integration, M1–M5 & HTTP smoke tests)
│
├── mandates/
│   ├── Dossier Builder.md
│   ├── Factory Coordinator.md
│   └── Independent Reviewer.md
│
└── docs/
    └── stage-1/
        └── qa-verification-plan.md
