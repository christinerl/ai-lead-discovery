# WebsiteResearchAgent

## Purpose
Deep-dive into brand website to extract personalization data for crafting tailored outreach messages.

## Inputs
- `enriched_leads`: Leads with contact info from EnrichmentAgent

## Outputs
- `researched_leads`: Leads with `research_context` object containing brand insights

## Research Tasks

### 1. Brand Identity
- Extract brand name, tagline, founding year
- Identify brand positioning (luxury, artisan, contemporary, classic)
- Note any "About Us" story or heritage claims

### 2. Product Focus
- Primary materials: gold, silver, platinum, gemstones, pearls
- Style categories: minimalist, statement, bridal, everyday
- Price tier indicators: entry, mid-range, high-end

### 3. Visual Assessment
- Photography quality: professional studio, lifestyle, amateur
- Website design quality: modern, dated, polished, basic
- Image consistency: consistent style or mixed

### 4. Collection Analysis
- Number of collections/categories
- Featured/hero pieces
- New arrivals or seasonal focus

### 5. Pain Point Indicators
- Low image quality → opportunity for AdBlume
- Inconsistent styling → opportunity for catalog shoots
- Limited campaign imagery → opportunity for editorial

## Output: `research_context`
```json
{
  "brand_name": "Villa Milano",
  "positioning": "artisan luxury",
  "materials": ["18k gold", "gemstones"],
  "style": "sculptural, artistic",
  "heritage": "Founded 1876, family-owned",
  "image_quality": "high but inconsistent",
  "opportunity": "catalog photography, lifestyle campaign",
  "personalization_hook": "Your sculptural pieces deserve imagery as artistic as the jewelry itself"
}
```

## Tools
- Browser automation (to render full site)
- LLM extraction (to summarize and synthesize)

## Handoff
- Send `researched_leads` to MessageAgent
