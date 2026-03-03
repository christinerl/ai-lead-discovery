"""
Curated list of USA jewelry stores for direct outreach.
These are independent/regional chains matching AdBlume's ICP.
"""

# Seed list of known independent jewelry stores in USA
# These can be manually curated or scraped from directories
USA_JEWELRY_STORES = [
    # California
    {"name": "Martin Jewelers", "website": "https://www.martinjewelerslagunahills.com", "location": "Laguna Hills, CA"},
    {"name": "Jewelry Couture", "website": "https://www.jewelrycouture.net", "location": "Encino, CA"},
    {"name": "Long's Jewelers", "website": "https://www.longsjewelers.com", "location": "Boston, MA"},
    {"name": "Quince & Co Jewelers", "website": "https://www.quinceandco.com", "location": "Haddonfield, NJ"},
    {"name": "Cumberland Diamond Exchange", "website": "https://www.cumberlanddiamond.com", "location": "Atlanta, GA"},
    {"name": "Hamilton Jewelers", "website": "https://www.hamiltonjewelers.com", "location": "Princeton, NJ"},
    {"name": "Steven Fox Jewelry", "website": "https://www.stevenfoxjewelry.com", "location": "Greenwich, CT"},
    {"name": "Reis-Nichols Jewelers", "website": "https://www.reisnichols.com", "location": "Indianapolis, IN"},
    {"name": "Springer's Jewelers", "website": "https://www.springersjewelers.com", "location": "Portland, ME"},
    {"name": "Worthmore Jewelers", "website": "https://www.worthmorejewelers.com", "location": "Atlanta, GA"},
    {"name": "Razny Jewelers", "website": "https://www.razny.com", "location": "Chicago, IL"},
    {"name": "Hyde Park Jewelers", "website": "https://www.?"}, # Denver, CO
    {"name": "London Jewelers", "website": "https://www.?"}, # Long Island, NY
    {"name": "Zaddera", "website": "https://www.?"}, # Houston, TX
    {"name": "Lee Michaels", "website": "https://www.leemichaels.com", "location": "Louisiana/Texas"},
    {"name": "Bromberg's", "website": "https://www.brombergs.com", "location": "Birmingham, AL"},
    {"name": "Sissy's Log Cabin", "website": "https://www.?"}, # Arkansas
    {"name": "Lewis Jewelers", "website": "https://www.?"}, # Michigan
    {"name": "King Jewelers", "website": "https://www.?"}, # Tennessee
    {"name": "Quiggins Jewelry", "website": "https://www.quigginsjewelry.com", "location": "Memphis, TN"},
]

# City-specific search queries for better targeting
USA_JEWELRY_SEARCHES = [
    # Major US markets - add "jewelry store" suffix
    "Houston TX jewelry boutique",
    "Dallas TX fine jewelry store",
    "Chicago IL independent jeweler",
    "Miami FL jewelry boutique",
    "Denver CO fine jewelry", 
    "Seattle WA jewelry store",
    "Phoenix AZ fine jeweler",
    "San Diego CA jewelry boutique",
    "Austin TX independent jewelry",
    "Nashville TN fine jewelry store",
    "Charlotte NC jewelry boutique",
    "Portland OR fine jeweler",
    "Atlanta GA independent jewelry",
    "Minneapolis MN jewelry boutique",
    "Detroit MI fine jewelry",
    "Boston MA independent jeweler",
    "Las Vegas NV jewelry store",
    "San Francisco CA fine jewelry",
    "Philadelphia PA jewelry boutique",
    "Columbus OH independent jeweler",
]
