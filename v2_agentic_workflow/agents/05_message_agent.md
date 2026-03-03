# MessageAgent

## Purpose
Generate personalized outreach drafts using research context + AdBlume proposal template.

## Inputs
- `researched_leads`: Leads with `research_context` from WebsiteResearchAgent
- `adblume_proposal`: AdBlume's service offering and value proposition

## Outputs
- `outreach_ready`: Leads with `message` and `subject` fields ready for sending

## Message Requirements

### Tone & Style
- **Human-like Tone**: The message must sound natural and warm, as if written by a person. Avoid robotic or overly structured phrasing.
- **Read Out Loud Test**: The AI should "read it out loud" (simulate natural speech) to ensure it flows naturally.
- **No Hyphens**: Never use the "-" character in the message body. Use punctuation or conjunctions instead.
- Professional but warm.
- Confident, not desperate.
- Specific to the brand (no generic templates).
- Brief: 3-4 paragraphs max.

### Structure
1. **Opening Hook**: Reference specific brand detail (collection, material, heritage)
2. **Value Proposition**: How AdBlume helps brands like theirs
3. **Social Proof**: Mention similar brands served (if applicable)
4. **Call to Action**: Suggest a brief call or link to portfolio

### Personalization Elements (from research_context)
- Brand name
- Specific collection or piece name
- Materials they work with
- Their positioning/style
- Opportunity identified

## Example Output
```
Subject: Photography partnership for Villa Milano's sculptural collections

Dear Villa Milano team,

I was captivated by your sculptural gold pieces, especially the way you blend 18k gold with unexpected gemstone pairings. Your 1876 heritage and artistic approach remind me why Italian goldsmithing remains unmatched.

At AdBlume, we specialize in AI-enhanced photography for premium fine jewelry brands — delivering catalog-ready imagery that captures the artistry of pieces like yours, at a fraction of traditional studio costs.

We've helped brands like [similar brand] refresh their visual catalogs while maintaining the luxury feel their work deserves.

Would you be open to a 15-minute call to explore how we might support your upcoming collection?

Warm regards,
[Name]
AdBlume Creative Studio
```

## Tools
- LLM generation (for drafting)

## Handoff
- Send `outreach_ready` to ExportAgent
