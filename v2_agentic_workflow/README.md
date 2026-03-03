# V2 Agentic Workflow (Antigravity Orchestration)

This directory contains a modular, multi-agent workflow for AdBlume's daily lead processing pipeline. Each agent handles one stage with explicit inputs/outputs and clean handoffs.

## Workflow Flow (v0.2.0)
```
CSV Input → ICP Filter → Enrichment → Website Research → Message Drafting → Export → QC
```

## Why SequentialWorkflow
The pipeline is strictly linear - each stage depends on the previous. A `SequentialWorkflow` is the simplest and most reliable pattern for this logic.

## Agent Overview

| # | Agent | Purpose | Tools |
|---|-------|---------|-------|
| 1 | **InputLoaderAgent** | Parse city CSV, normalize columns, dedupe | File I/O |
| 2 | **ICPFilterAgent** | Apply exclusion rules + ICP matching | None |
| 3 | **EnrichmentAgent** | Find email/form, social handles | HTTP, Browser |
| 4 | **WebsiteResearchAgent** | Analyze brand for personalization | Browser, LLM |
| 5 | **MessageAgent** | Draft personalized outreach | LLM |
| 6 | **ExportAgent** | Write outreach CSV | File I/O |
| 7 | **QCGuardAgent** | Validate output quality | None |

## Data Contracts
All agents communicate via structured JSON objects in `contracts/`:
- `lead_filtered.schema.json` - ICP filter output
- `lead_enriched.schema.json` - Enrichment output
- `lead_researched.schema.json` - Research output
- `lead_outreach.schema.json` - Final outreach output

## Daily Usage
1. User provides `input.csv` (Google scraper output for City X)
2. Run workflow: agents execute in sequence
3. Output: `output/daily_outreach.csv` with ready-to-send messages

## State Files
- `state/seen_domains.csv` - Domains already processed (dedupe)
- `state/city_log.csv` - Cities processed with dates

## Notes
This workflow is designed for daily operation. Each day:
1. User drops new CSV in input folder
2. Workflow runs
3. New leads are processed, messages drafted
4. Previous domains are skipped
