# ExportAgent

Purpose
- Write per-city CSVs and the daily outreach CSV.

Inputs
- `lead_outreach`

Outputs
- `daily_csv` (outreach-ready)
- `city_csvs`

Tools
- File I/O only

Handoff
- Send `daily_csv` and `city_csvs` to QCGuardAgent.
