# InputLoaderAgent

## Purpose
Parse user-provided city CSV from Google scraper, normalize column names, and deduplicate against previously seen domains.

## Inputs
- `city_csv`: Raw CSV file from user (e.g., `google_milan.csv`)
- `seen_domains`: CSV of previously processed domains to avoid duplicates

## Outputs
- `raw_leads`: List of normalized lead objects ready for ICP filtering

## Column Mapping
The Google scraper CSV has non-standard column names:
| Raw Column | Normalized |
|------------|------------|
| `zReHs href` | `url` |
| `LC20lb` | `title` |
| `VuuXrf` | `source` |
| `VwiC3b` | `snippet` |
| `tjvcx` | `final_url` |

## Deduplication Logic
- Extract domain from `url` or `final_url`
- Skip if domain exists in `seen_domains`
- After processing, append new domains to `seen_domains`

## Tools
- File I/O (CSV read/write)

## Handoff
- Send `raw_leads` to ICPFilterAgent
