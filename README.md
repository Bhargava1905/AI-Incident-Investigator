# AI Incident Investigator

An AI-powered incident investigation system that automatically analyzes production alerts, retrieves historical incidents using RAG, and generates root-cause analysis reports.

Built using LangGraph, ChromaDB, LangChain, and LLMs.

## Problem Statement

Production incident investigations are often manual and time-consuming.

Engineers typically need to:

- Search logs
- Check service metrics
- Review historical incidents
- Analyze root causes
- Write investigation reports

This project automates that workflow using AI.

## Why this Project?
Most AI portfolio projects focus on document chatbots.

This project applies Agentic AI and RAG to a real Site Reliability Engineering (SRE) workflow.

Instead of answering user questions, the system investigates production incidents by gathering evidence from logs, metrics, and historical incidents before generating a root-cause analysis report.

## Key Features

- LangGraph-based workflow orchestration
- Retrieval-Augmented Generation (RAG) using ChromaDB
- Automated root-cause analysis
- Severity-aware investigation routing
- Historical incident intelligence
- Structured investigation report generation

## WorkFlow/Architecture

## Workflow

Alert Received
      ↓
Fetch Logs
      ↓
Severity Triage
      ↓
Fetch Metrics
      ↓
Historical Incident Retrieval (RAG)
      ↓
LLM Analysis
      ↓
Investigation Report

## Solution
The system acts as an Incident Investigator Agent.

Given an alert, it:

1. Retrieves relevant application logs
2. Evaluates incident severity
3. Retrieves service metrics
4. Searches similar historical incidents using RAG
5. Performs root-cause analysis using an LLM
6. Generates an investigation report

## Example Investigation Report

### Probable Root Cause

Latency regression on payment-service introduced by deployment v2.3.1. gRPC calls to fraud-service returned `DEADLINE_EXCEEDED` at >2500ms.

### Supporting Evidence

- Log shows gRPC `DEADLINE_EXCEEDED` from fraud-service
- p95 latency increased from 140ms to 2500ms
- CPU utilization reached 91%
- Similar incident found: `INC-2025-0312`

### Recommended Immediate Action

Rollback payment-service to v2.3.0 and re-run smoke tests.

## Future Roadmap

### Version 1.1
- Deployment history retrieval
- Incident timeline generation
- Enhanced severity scoring

### Version 2.0
Multi-Agent SRE Swarm

Planned Agents:
- Monitoring Agent
- Log Analysis Agent
- Root Cause Agent
- Remediation Agent
- Reporting Agent

## Tech Stack

- Python
- LangGraph
- LangChain
- ChromaDB
- OpenAI
- Sentence Transformers
- Rich



