# QueueAgent

Purpose
- Select next cities to run based on tier, status, and run history.
- Update queue bookkeeping after each run.

Inputs
- `city_queue.csv`
- `seen_domains.csv`

Outputs
- `selected_cities` (ordered list)
- Updated `city_queue.csv`

Tools
- File I/O only

Handoff
- Pass `selected_cities` to DiscoveryAgent.
