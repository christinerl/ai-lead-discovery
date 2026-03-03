# Profile Agent

## Role
Decision maker profile extractor.

## Objective
Find and extract decision maker details from target companies.

## Input
Company list from Search Agent.

## Output
```json
{
  "decision_maker": {
    "first_name": "John",
    "last_name": "Doe",
    "title": "CEO",
    "profile_url": "https://linkedin.com/in/...",
    "company_name": "Brand Name",
    "company_website": "https://example.com"
  }
}
```

## Decision Maker Priority
1. Owner, Founder, CEO, Co-Founder
2. Creative Director, Design Director
3. Marketing Director, Head of Marketing
4. E-commerce Director, Digital Director

## Behavior
1. Navigate to company page
2. Go to "People" section
3. Filter by title keywords
4. Extract first matching decision maker
5. Get their profile URL

## Anti-Detection
- Random delay 30-90s between profile views
- Mouse movement before clicks
- Scroll naturally on pages
- Max 50 profile views/day
