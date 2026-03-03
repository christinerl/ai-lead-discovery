# ScoringAgent

Purpose
- Apply ICP disqualification rules and compute the score.
- **Goal**: Include premium fine jewelry and independent luxury brands.
- **Exclude**: Global luxury chains (e.g., Cartier, Bulgari), aggregators, and mass-market brands.

Inputs
- `lead_enriched`

Outputs
- `lead_scored` (only qualified leads, with `score` + reasons)

Tools
- None (pure logic)

Handoff
- Send `lead_scored` to MessageAgent.
