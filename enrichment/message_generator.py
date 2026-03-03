"""
Personalized Message Generator
Creates custom outreach messages for each lead based on their profile.
"""

from typing import Dict, Optional


class MessageGenerator:
    """
    Generates personalized outreach messages for jewelry brand leads.
    Uses templates with dynamic content based on lead profile.
    """
    
    def __init__(self):
        self.templates = self._load_templates()
    
    def generate_message(self, lead: Dict) -> str:
        """
        Generate a personalized outreach message for a lead.
        
        Args:
            lead: Lead dictionary with business_name, platform, sku_count, etc.
            
        Returns:
            Personalized message string
        """
        name = lead.get('business_name', 'there')
        platform = lead.get('platform', '')
        sku_count = lead.get('estimated_sku_count', 0)
        has_instagram = bool(lead.get('social_instagram'))
        score = lead.get('score', 0)
        
        # Select template based on lead characteristics
        if score >= 90:
            template = self._get_high_score_template(platform, sku_count)
        elif score >= 70:
            template = self._get_mid_score_template(platform, sku_count)
        else:
            template = self._get_low_score_template()
        
        # Personalize the message
        message = template.format(
            name=self._clean_name(name),
            platform=platform or "your current platform",
            sku_hint=self._get_sku_hint(sku_count),
            instagram_hook=self._get_instagram_hook(has_instagram),
        )
        
        return message
    
    def _clean_name(self, name: str) -> str:
        """Extract clean brand name from full title."""
        # Remove common suffixes
        for suffix in [' | ', ' - ', ' – ', ' :: ', ' // ']:
            if suffix in name:
                name = name.split(suffix)[0]
        
        # Truncate if too long
        if len(name) > 40:
            name = name[:40].rsplit(' ', 1)[0] + '...'
        
        return name.strip()
    
    def _get_sku_hint(self, sku_count: int) -> str:
        """Get personalized hint based on SKU count."""
        if sku_count >= 100:
            return "your extensive collection"
        elif sku_count >= 50:
            return "your beautiful collection"
        elif sku_count >= 20:
            return "your curated pieces"
        else:
            return "your jewelry pieces"
    
    def _get_instagram_hook(self, has_instagram: bool) -> str:
        """Get Instagram-specific hook."""
        if has_instagram:
            return "and noticed your stunning Instagram presence"
        return ""
    
    def _get_high_score_template(self, platform: str, sku_count: int) -> str:
        """Template for high-scoring (90+) leads."""
        if platform and 'shopify' in platform.lower():
            return """Hi {name},

I came across your Shopify store {instagram_hook} and was impressed by {sku_hint}.

At AdBlume, we specialize in AI-assisted jewelry photography that helps brands like yours create stunning visuals in 3-10 days instead of weeks.

Would you be open to a quick 15-min call to explore if this could work for {name}?

Best,
[Your Name]
AdBlume"""
        else:
            return """Hi {name},

Your jewelry collection caught my attention {instagram_hook}. The craftsmanship in {sku_hint} is beautiful.

We help premium jewelry brands like yours create catalog-ready photography and video content faster and more affordably than traditional shoots.

Would a quick 15-min chat make sense to see if there's a fit?

Best,
[Your Name]
AdBlume"""
    
    def _get_mid_score_template(self, platform: str, sku_count: int) -> str:
        """Template for mid-scoring (70-89) leads."""
        return """Hi {name},

I discovered your brand while researching independent jewelry designers {instagram_hook}.

AdBlume helps emerging fine jewelry brands create professional photography and video content at a fraction of traditional costs.

If you're looking to elevate your visual content, I'd love to share how we've helped similar brands.

Would you be open to a brief conversation?

Best,
[Your Name]
AdBlume"""
    
    def _get_low_score_template(self) -> str:
        """Template for lower-scoring leads."""
        return """Hi {name},

I came across your jewelry brand and thought you might find value in what we do at AdBlume.

We help jewelry brands create stunning photography and video content using AI-assisted production.

If this sounds interesting, I'd be happy to share more.

Best,
[Your Name]
AdBlume"""
    
    def _load_templates(self) -> dict:
        """Load message templates."""
        return {}  # Templates are defined in methods above


def add_personalized_messages(leads: list) -> list:
    """
    Add personalized messages to a list of leads.
    
    Args:
        leads: List of lead dictionaries
        
    Returns:
        Same list with 'personalized_message' field added
    """
    generator = MessageGenerator()
    
    for lead in leads:
        lead['personalized_message'] = generator.generate_message(lead)
    
    return leads
