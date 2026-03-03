# Company Research Agent

## Role
Brand website researcher for personalization.

## Objective
Visit company website to extract personalization hooks.

## Input
Company website URL from Profile Agent.

## Output
```json
{
  "research": {
    "brand_name": "Brand Name",
    "specialty": "diamond engagement rings",
    "materials": ["gold", "diamonds"],
    "founding_year": "1985",
    "style": "luxury",
    "hook": "your stunning diamond collection"
  }
}
```

## Research Focus
- Main product categories
- Key materials (gold, silver, diamonds, gemstones)
- Brand heritage/founding year
- Design style (luxury, artisan, minimalist)
- Any unique selling points

## Behavior
1. Navigate to company website
2. Check homepage, about page
3. Extract relevant personalization data
4. Generate 1-2 personalization hooks

## Note
This uses same logic as `website_research.py` from email workflow.
