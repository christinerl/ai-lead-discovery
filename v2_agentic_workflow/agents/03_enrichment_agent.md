# EnrichmentAgent

## Purpose
Enrich qualified leads with contact information (email OR contact form) and social handles.

## Inputs
- `qualified_leads`: Leads that passed ICP filter

## Outputs
- `enriched_leads`: Leads with contact info populated (or marked as not found)

## Enrichment Tasks

### 1. Contact Email Discovery
- Search homepage for `mailto:` links
- Check `/contact`, `/about`, `/impressum` pages
- Parse footer for email patterns
- Look for `info@`, `hello@`, `contact@` patterns

### 2. Contact Form Detection
- Visit `/contact`, `/kontakt`, `/contatti` pages
- Detect `<form>` elements with email/message fields
- Store `contact_page_url` if form found

### 3. Social Handles
- Extract Instagram handle from page or meta tags
- Extract Facebook page URL
- Extract LinkedIn company page if present

### 4. E-commerce Platform Detection
- Shopify: Look for `cdn.shopify.com`
- WooCommerce: Look for `wc-` classes
- Magento: Look for `mage/` paths
- Custom: Mark as `custom`

## Tools
- HTTP fetch (for static HTML)
- Browser automation (for JS-rendered pages)
- HTML parsing (BeautifulSoup/lxml)

## Fallback Behavior
If no email found after all methods:
- Set `contact_method` = "form" if form detected
- Set `contact_method` = "social" if only Instagram found
- Set `contact_method` = "none" if nothing found (skip in message phase)

## Handoff
- Send `enriched_leads` to WebsiteResearchAgent
