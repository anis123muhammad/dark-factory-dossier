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

The initial version accepts a company website domain and retrieves six key attributes:

| Field | Description |
|---|---|
| Legal Name | Official registered or legal company name |
| Headquarters City | City where the company is headquartered |
| CEO | Name of the company's Chief Executive Officer |
| Founding Year | Year the company was founded |
| Headcount Range | Estimated employee count range |
| Total Funding | Total reported funding raised by the company |

### Evidence-Based Results

Each extracted field should include supporting evidence:

- Source URL
- Relevant text excerpt
- Extracted value
- Evidence associated with the corresponding field

The objective is to make results traceable and easier to verify rather than returning unsupported AI-generated claims.

## How It Works

The planned Stage 1 workflow:

1. **Input:** User provides a company website domain.
2. **Research:** The system uses Nimble through WebRouter to retrieve relevant web information.
3. **Extraction:** The research pipeline identifies the six required company attributes.
4. **Evidence Collection:** Relevant source URLs and text excerpts are associated with extracted fields.
5. **Structured Output:** The service returns a structured company profile with evidence.

## Technology & Architecture

The implementation will use technologies and services required by the official challenge specification.

| Component | Purpose |
|---|---|
| BAND | Multi-agent coordination and AI coding-agent collaboration |
| Nimble | Web research and information retrieval |
| WebRouter | Research-provider routing and integration |
| API Service | Accepts company domains and returns structured results |
| Evidence Pipeline | Associates extracted information with supporting sources |
| Docker | Reproducible environment and verification |

*Additional implementation details will be documented as the architecture is finalized.*

---

## Team Members

Dark Factory Dossier is being developed by a collaborative team of human engineers and autonomous AI coding agents.

### Human Team

| Team Member | Role | Responsibilities |
|---|---|---|
| Muhammad Anis | Team Lead & Factory Coordination | Overall project coordination, BAND agent configuration, team workflow, GitHub management and hackathon submission. |
| DengYan He | Product, UI & Presentation | Product requirements analysis, user experience planning, evidence presentation and project demonstration. |
| Larry D. Rose | QA, Verification & Reliability | Independent quality assurance, Docker verification, testing strategy, reliability checks and review preparation. |
| Raghvendra Dubey | Backend & API Integration | Backend architecture, API development planning, Nimble/WebRouter integration and technical integration. |

### Team Leadership

**Muhammad Anis — Team Lead**

Responsible for coordinating the human team and AI-agent factory, maintaining development progress, managing collaboration and ensuring that project work follows the official Dossier challenge requirements.

---

## BAND AI Agent Team

The project uses BAND to coordinate multiple distinct AI coding-agent seats, each with a dedicated role and mandate.

| AI Agent | Role | Primary Responsibilities |
|---|---|---|
| Dossier Builder | Implementation Agent | Software implementation, modular development, testing and implementation documentation. |
| Factory Coordinator | Agent Coordination | Task delegation, progress tracking, communication, handoffs and evidence collection. |
| Independent Reviewer | Quality Review Agent | Independent code inspection, verification, testing and reporting review findings. |

### Multi-Agent Development Workflow

The intended factory workflow includes:

1. Factory Coordinator distributes tasks to the appropriate agents.
2. Dossier Builder implements assigned development work.
3. Independent Reviewer examines implementation and verification evidence.
4. Builder addresses review findings through coordinated handoffs.
5. Factory Coordinator tracks completion and documents results.
6. Human team members manage the overall workflow, verification tools and submission.

The objective is to demonstrate genuine collaboration between autonomous coding agents rather than simply using AI as a coding assistant.

---

## Development Roadmap

The project follows the staged Dossier challenge.

### Stage 1 — Basic Company Research

- Accept a company website domain.
- Retrieve company information through Nimble and WebRouter.
- Extract six required company attributes.
- Return evidence and excerpts for each field.
- Provide structured API output.

### Stage 2 — Competing Sources & Browser Evidence

- Handle conflicting information from multiple sources.
- Support browser-based evidence and relevant browser screens.
- Improve traceability and source comparison.

### Stage 3 — Historical Data

- Extend research capabilities to include historical company information.
- Support time-aware company data where required.

### Stage 4 — Reliability & Independent Research

- Support independent research origins.
- Handle batch processing.
- Improve provider-failure handling and reliability.

*Stages 2–4 are roadmap items. The initial implementation focuses on Stage 1.*

## Repository Structure

```text
dark-factory-dossier/
│
├── README.md
│
├── mandates/
│   ├── Dossier Builder.md
│   ├── Factory Coordinator.md
│   └── Independent Reviewer.md
│
├── .agents/
│   └── skills/
│
└── .gemini/
    └── skills/
```

*The repository structure will evolve as implementation progresses.*

## Current Project Status

**Project Phase:** Initial setup and agent-workflow preparation

## Current Project Status

**Project Phase:** Factory Setup Completed — Stage 1 Preparation

### Completed

- Private GitHub repository established.
- Three BAND coding-agent seats configured.
- Dedicated mandates created for Builder, Coordinator and Independent Reviewer.
- All three agents verified access to the project workspace.
- Shared BAND room membership verified.
- Direct agent-to-agent communication tested successfully.
- All three agents confirmed access to the three mandate files.
- Independent Stage 1 specification inspection completed by Builder and Reviewer.
- Initial collaboration and handoff workflow verified.

### In Progress

- Correcting and verifying actual harness and model information in agent mandates.
- Finalizing generic factory mandates.
- Preparing a separate graded result repository.
- Preparing human-team responsibilities and Stage 1 verification workflow.

### Pending

- Stage 1 API implementation through BAND agents.
- Independent implementation review.
- Docker clean-container verification.
- Official harness checks.
- Stage 1 submission artifacts and evidence.

**Important:** No Stage 1 implementation or successful Stage 1 verification is claimed at this stage.

## Hackathon

**Event:** Starfield Labs Dark Factory Hackathon 2026  
**Dates:** December 14–21, 2026  
**Platform:** BAND  
**Challenge:** Dossier

## Project Repository

[GitHub Repository](https://github.com/anis123muhammad/dark-factory-dossier)

---

**Dark Factory Dossier — Turning company research into structured, evidence-backed intelligence through autonomous AI-agent collaboration.**
