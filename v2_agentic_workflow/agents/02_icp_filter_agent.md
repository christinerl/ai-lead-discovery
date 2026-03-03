# ICPFilterAgent

## Purpose
Apply AdBlume ICP (Ideal Customer Profile) exclusion rules and matching signals to filter raw leads into qualified vs disqualified.

## Inputs
- `raw_leads`: Normalized lead objects from InputLoaderAgent

## Outputs
- `qualified_leads`: Leads that pass ICP filter (ready for enrichment)
- `disqualified_leads`: Leads excluded with reason (for audit trail)

## Exclusion Rules (Disqualify if match)

### Aggregators/Directories/Social
```
yelp.com, tripadvisor.com, facebook.com, instagram.com,
wikipedia.org, pinterest.com, reddit.com, twitter.com,
youtube.com, linkedin.com, etsy.com, d7leadfinder.com
```

### Top-Tier Luxury (Out of ICP)
```
cartier, tiffany, bulgari, bvlgari, van cleef, vancleefarpels,
harry winston, graff, buccellati, chopard, piaget, chaumet
```

### Mass Market Brands
```
pandora, swarovski, amazon, ebay, alibaba, apm monaco
```

## ICP Match Signals (Positive indicators)
```
fine jewelry, fine jewellery, handcrafted, handmade,
atelier, made in italy, goldsmith, artisan, bespoke,
18k, 14k, 750 gold, diamond, gemstone, precious,
craftsmanship, heritage, design studio
```

## Output Status Values
- `ICP Match`: Has positive signals → high priority
- `Potential Fit`: No exclusions, but no strong signals → medium priority
- `Aggregator/Directory/Social`: Excluded
- `Top-Tier Luxury (out of ICP)`: Excluded
- `Mass Market Brand (out of ICP)`: Excluded
- `Not jewelry-related`: Excluded

## Tools
- None (pure logic)

## Handoff
- Send `qualified_leads` to EnrichmentAgent
- Store `disqualified_leads` for audit
