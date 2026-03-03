# DiscoveryAgent

Purpose
- Find candidate jewelry brand sites for selected cities.

Inputs
- `selected_cities`

Outputs
- `lead_candidates` (list of `{city, url, title, description, domain}`)

Tools
- HTTP fetch + HTML parsing (search engines or curated sources)

Handoff
- Send `lead_candidates` to EnrichmentAgent.
