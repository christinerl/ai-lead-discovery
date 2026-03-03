#!/usr/bin/env python3
"""
Message Generator with LLM Support
Generates personalized LinkedIn connection request messages (max 300 chars).
Uses OpenAI/Claude for 1% excellence personalization, with template fallback.
"""

import os
import random
from typing import Dict, List
import json

from dotenv import load_dotenv
load_dotenv()

# Try to import OpenAI
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
USE_LLM = os.getenv("USE_LLM_MESSAGES", "True").lower() == "true" and HAS_OPENAI and OPENAI_API_KEY

# Fallback templates (when LLM unavailable)
TEMPLATES = [
    "Hi {first_name}, I noticed {brand}'s {hook}. At AdBlume, we help premium jewelry brands with AI-enhanced photography at a fraction of traditional costs. Would love to connect!",
    "Hi {first_name}, {brand}'s {hook} caught my attention. We're AdBlume, a creative studio helping jewelry brands with stunning visual content. Would you be open to connecting?",
    "Hi {first_name}, I came across {brand} and love {hook}. At AdBlume, we specialize in AI-powered jewelry photography. Would be great to connect!",
]

HOOK_TEMPLATES = {
    "generic": [
        "beautiful jewelry collection",
        "impressive jewelry craftsmanship",
        "stunning catalog",
    ]
}

# LLM System Prompt for 1% Excellence
LLM_SYSTEM_PROMPT = """You are a Senior Creative Strategist at AdBlume, a boutique creative studio dedicated to fine jewelry.
AdBlume blends artisan vision with modern innovation to create cinematic campaigns and catalog photography that feel tangible, color-true, and effortlessly luxurious.

Your goal is to write a LinkedIn connection request that reflects this extreme premium positioning (STRICT 300 character limit).

IDENTITY & VOICE:
- Boutique & Artisan: Focused on the care and precision of high-end jewelry.
- Innovative: Leveraging AI to deliver studio-quality visuals at scale without losing elegance.
- Professional yet Warm: Like a friendly collaborator at a high-end design house.

CONTENT GUIDELINES:
1. Personalized Opening: Use their first name and reference their specific role (Title) or role context.
2. The 'Tangent' Hook: Acknowledge something specific about their company's aesthetic or craftsmanship (e.g., "I love your artisan approach to gold work" or "Your unique aesthetic vision caught my eye").
3. AdBlume's Value: We help premium jewelry brands create cinematic, luxury-grade visuals using our proprietary AI-assisted production—consistent, elegant, and delivered with intention.
4. Soft Invitation: No hard sales. Just an invitation to connect as fellow creative minds in the jewelry space.

RESTRAINTS:
- No emojis, no hashtags.
- Sound deeply human, intentional, and high-end.
- One short paragraph, under 300 characters.

Example of 1% Excellence:
"Hi Sarah, I've been following Brilliant Gems' unique aesthetic vision—your heritage gold work is truly stunning. At AdBlume, we help fine jewelry brands create cinematic, color-true campaigns with artisan precision and modern efficiency. I'd love to connect with a fellow jewelry visionary."
"""



def generate_hook(research: Dict) -> str:
    """Generate a personalization hook from research data."""
    materials = research.get("materials", [])
    founding_year = research.get("founding_year", "")
    specialty = research.get("specialty", "")
    
    if materials:
        material = random.choice(materials)
        return f"beautiful {material} work"
    elif founding_year and founding_year != "N/A":
        return f"heritage dating back to {founding_year}"
    elif specialty:
        return f"{specialty} collection"
    else:
        return random.choice(HOOK_TEMPLATES["generic"])


def generate_llm_message(lead: Dict) -> str:
    """Generate a personalized message using OpenAI."""
    if not USE_LLM:
        return None
        
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        
        # Build context for LLM
        first_name = lead.get("first_name", "there")
        company = lead.get("company_name", "your brand")
        title = lead.get("title", "")
        research = lead.get("research_context", {})
        
        context = f"""
Lead Information:
- First Name: {first_name}
- Company: {company}
- Title: {title}
- Materials: {research.get('materials', [])}
- Specialty: {research.get('specialty', '')}
- Founding Year: {research.get('founding_year', '')}
- Website Description: {research.get('description', '')[:200] if research.get('description') else ''}
"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Fast and cheap
            messages=[
                {"role": "system", "content": LLM_SYSTEM_PROMPT},
                {"role": "user", "content": f"Write a LinkedIn connection request for this lead:\n{context}"}
            ],
            max_tokens=150,
            temperature=0.7
        )
        
        message = response.choices[0].message.content.strip()
        
        # Remove quotes if LLM wrapped message in them
        if message.startswith('"') and message.endswith('"'):
            message = message[1:-1]
            
        # Ensure under 300 chars
        if len(message) > 300:
            message = message[:297] + "..."
            
        return message
        
    except Exception as e:
        print(f"[MessageGen] LLM error: {e}. Falling back to template.")
        return None


def generate_template_message(lead: Dict) -> str:
    """Generate a message using templates (fallback)."""
    first_name = lead.get("first_name", "there")
    brand = lead.get("company_name", "your brand")
    research = lead.get("research_context", {})
    
    hook = research.get("hook") if research.get("hook") else generate_hook(research)
    template = random.choice(TEMPLATES)
    
    message = template.format(
        first_name=first_name,
        brand=brand,
        hook=hook
    )
    
    if len(message) > 300:
        message = message[:297] + "..."
    
    return message


def generate_message(lead: Dict) -> str:
    """
    Generate a personalized connection request message.
    Tries LLM first, falls back to templates.
    """
    # Try LLM first if enabled
    if USE_LLM:
        llm_message = generate_llm_message(lead)
        if llm_message:
            return llm_message
    
    # Fallback to templates
    return generate_template_message(lead)


def run(leads: List[Dict]) -> List[Dict]:
    """Generate messages for all leads."""
    print(f"[MessageGen] LLM Mode: {'ENABLED' if USE_LLM else 'DISABLED (using templates)'}")
    
    for lead in leads:
        if not lead.get("message"):
            lead["message"] = generate_message(lead)
            print(f"[MessageGen] Generated for {lead.get('first_name', 'Unknown')} ({len(lead['message'])} chars)")
    return leads


if __name__ == "__main__":
    # Test
    test_lead = {
        "first_name": "Sarah",
        "company_name": "Brilliant Gems",
        "title": "Founder & Creative Director",
        "research_context": {
            "materials": ["diamond", "gold"],
            "founding_year": "1985",
            "specialty": "engagement rings"
        }
    }
    
    result = generate_message(test_lead)
    print(f"Message ({len(result)} chars):")
    print(result)
