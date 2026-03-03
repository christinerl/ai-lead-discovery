#!/usr/bin/env python3
"""
MessageAgent Runner
Generates personalized outreach drafts using research context + AdBlume proposal.
Refactored to use OpenAI for "Creative Director" level personalization.
"""

import json
import os
import sys
from pathlib import Path

# Try importing LLM SDKs
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

def load_proposal() -> str:
    """Load AdBlume proposal content."""
    proposal_path = Path(__file__).parent.parent / "contracts" / "adblume_proposal.md"
    if proposal_path.exists():
        return proposal_path.read_text(encoding="utf-8")
    return ""

# --- LLM CONFIGURATION ---

CREATIVE_DIRECTOR_PROMPT = """You are the Creative Director at AdBlume, a boutique creative studio dedicated exclusively to fine jewelry brands.
You are writing a personal, 1-to-1 outreach email to a jewelry brand owner or marketing director.

YOUR GOAL:
Start a conversation about upgrading their visual content (AI-enhanced catalog photography or cinematic campaigns).

THE BRAND YOU ARE WRITING TO:
{lead_context}

ADBLUME VALUE PROPOSITION:
{proposal_context}
**AdBlume Global Reach**: We work with jewelers in the USA, Germany, Italy, and Uruguay.

CRITICAL WRITING RULES:
1. **NO HYPHENS**: Do not use the "-" character in the email body.
2. **NO REPETITION**: Do not overuse unique nouns.
3. **MIRROR THE TONE**: Heritage = Classic; Modern = Sleek.
4. **READ OUT LOUD TEST**: Must sound 100% human.
5. **LENGTH**: Keep it under 150 words.
6. **SIGNATURE**: Sign off simply as "Christine".
7. **ANTI-HALLUCINATION (CRITICAL)**: You are ONLY allowed to reference materials, collections, or details that are explicitly listed in the "Brand Research" data above. Do NOT invent collection names. Do NOT claim a brand has a specific product line unless the data confirms it. If you are unsure, use general language like "your catalog", "your pieces", or "your designs" instead of naming specific gemstones or product categories. Getting caught making up a detail about their brand will immediately destroy trust and kill the deal.
8. **GREETING**: Always address the email to "Hi [Brand Name] team" (e.g., "Hi Sami Fine Jewelry team"). NEVER use "Hi there" or "Hello". This shows you know who you are writing to.
9. **SUBJECT LINE**: The subject line MUST include the brand name. It must be unique and specific to this brand. NEVER use generic subjects like "Elevate Your Visual Storytelling" or any subject containing the word "Elevate". Good examples: "visuals for [Brand]", "a question about [Brand]'s catalog", "quick idea for [Brand]".

STRUCTURE:
1. **Subject Line**: Short, intriguing, includes brand name.
2. **The Hook**: Reference ONLY verified details from the brand data (positioning, heritage year, general materials). Keep it honest and grounded. A genuine, simple observation beats a fabricated compliment.
3. **The Pivot**: "We help brands like yours..." OR "We work with jewelers in the USA, Germany, Italy, and Uruguay..."
4. **The Ask**: Use EXACTLY this CTA (do not change it): "{cta_instruction}"

OUTPUT FORMAT:
Return a JSON object with two keys:
{{
  "subject": "The email subject line",
  "message": "The email body text"
}}
"""

CTA_VARIANTS = {
    "A": "Would you be open to a 15-min chat?",
    "B": "Can I make you 2 free product samples using your existing catalog images?"
}

def get_cta_variant(domain: str) -> str:
    """Deterministic A/B assignment based on a stable domain hash (sum of chars)."""
    stable_hash = sum(ord(c) for c in domain)
    return "A" if stable_hash % 2 == 0 else "B"

def generate_llm_message(lead: dict, proposal_text: str, openai_key: str = None, google_key: str = None) -> dict:
    """Generate message using either Gemini 3.1 Flash-Lite (preferred) or OpenAI."""
    
    # improved context building
    research = lead.get("research_context", {})
    brand_name = research.get("brand_name") or lead.get("source") or lead.get("domain")
    domain = lead.get("domain", "")
    
    # Deterministic A/B variant
    variant = get_cta_variant(domain)
    cta_instruction = CTA_VARIANTS[variant]
    
    lead_context = f"""
    Brand Name: {brand_name}
    Website: {lead.get('website')}
    Positioning: {research.get('positioning')}
    Materials: {', '.join(research.get('materials', []))}
    Heritage: {research.get('heritage', 'Not specified')}
    Opportunity: {research.get('opportunity')}
    Image Quality: {research.get('image_quality')}
    """
    
    prompt = CREATIVE_DIRECTOR_PROMPT.format(
        lead_context=lead_context,
        proposal_context=proposal_text,
        cta_instruction=cta_instruction
    )

    # --- Choice 1: Gemini 3.1 Flash-Lite (New Launch Today) ---
    if HAS_GEMINI and google_key:
        try:
            genai.configure(api_key=google_key)
            model = genai.GenerativeModel('models/gemini-3.1-flash-lite-preview')
            
            full_prompt = f"{prompt}\n\nTASK: Write the outreach email for {brand_name}. Return ONLY JSON."
            response = model.generate_content(full_prompt)
            
            # Clean up JSON from markdown if necessary
            text = response.text.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
                
            result = json.loads(text)
            result["cta_variant"] = variant
            return result
        except Exception as e:
            print(f"[MessageAgent] Gemini Generation Failed: {e}")
            # Fall through to OpenAI if possible

    # --- Choice 2: OpenAI (Legacy/Fallback) ---
    if HAS_OPENAI and openai_key:
        try:
            client = OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": f"Write the outreach email for {brand_name}."}
                ],
                temperature=0.7,
                max_tokens=400
            )
            content = response.choices[0].message.content
            result = json.loads(content)
            result["cta_variant"] = variant
            return result
        except Exception as e:
            print(f"[MessageAgent] OpenAI Generation Failed: {e}")
    
    return None

# --- FALLBACK TEMPLATES ---

def generate_fallback_subject(lead: dict) -> str:
    """Generate email subject line (fallback)."""
    brand = lead.get("research_context", {}).get("brand_name", "")
    if not brand:
        brand = lead.get("source") or lead.get("domain", "").split(".")[0].title()
    
    templates = [
        f"Photography partnership for {brand}",
        f"Visual content collaboration for {brand}",
        f"Catalog imagery for {brand}'s collection",
        f"Creative studio proposition for {brand}",
    ]
    domain = lead.get("domain", "")
    idx = sum(ord(c) for c in domain) % len(templates)
    return templates[idx]

def generate_fallback_message(lead: dict) -> str:
    """Generate personalized outreach message (fallback)."""
    research = lead.get("research_context", {})
    brand = research.get("brand_name", "") or lead.get("source") or lead.get("domain", "").split(".")[0].title()
    
    hook = research.get("personalization_hook", "Your distinctive jewelry caught my eye")
    materials = research.get("materials", [])
    positioning = research.get("positioning", "premium")
    heritage = research.get("heritage", "")
    opportunity = research.get("opportunity", "visual content refresh")
    
    mat_mention = ""
    if materials:
        mat_mention = f" , particularly your work with {' and '.join(materials[:2])}"
    
    heritage_mention = ""
    if heritage:
        heritage_mention = f" With {heritage}, your brand carries a story that deserves equally compelling visuals."
    
    message = f"""Dear {brand} team,

{hook.capitalize()}{mat_mention}.{heritage_mention}

At AdBlume, we're a boutique creative studio dedicated exclusively to fine jewelry brands. We help {positioning} jewelers like yourself with AI enhanced catalog photography and cinematic campaign content, delivering premium visuals at a fraction of traditional studio costs.

Based on your current visual presence, I believe we could support you with {opportunity}.

Would you be open to a brief 15 minute call to explore how we might work together? I'd love to learn more about your upcoming collection plans.

Warm regards,
Christine
AdBlume Creative Studio
info@teamadblume.com"""

    return message.replace("-", " ") 

# --- RUNNER ---

def run(researched_leads: list[dict]) -> list[dict]:
    """
    Main runner function.
    """
    print(f"[Message] Processing {len(researched_leads)} leads")
    
    # Load config
    proposal_text = load_proposal()
    openai_key = os.getenv("OPENAI_API_KEY")
    google_key = os.getenv("GOOGLE_API_KEY")
    
    using_gemini = os.getenv("USE_LLM_MESSAGES", "False").lower() == "true" and HAS_GEMINI and google_key
    using_openai = os.getenv("USE_LLM_MESSAGES", "False").lower() == "true" and HAS_OPENAI and openai_key
    
    if using_gemini:
        print("[Message] 🚀 Using 'Gemini 3.1 Flash-Lite' (Today's Launch) for generation")
    elif using_openai:
        print("[Message] 🚀 Using 'GPT-4o-mini' for generation")
    else:
        print("[Message] ⚠️ using basic templates (LLM disabled or missing keys)")
    
    outreach_ready = []
    for i, lead in enumerate(researched_leads):
        # Skip leads with no valid contact method
        contact_method = lead.get("contact_method", "none")
        if contact_method in ("none", "error"):
            continue
            
        # Generate content
        subject = None
        message = None
        
        if using_gemini or using_openai:
            try:
                # Add small delay/logging if needed, or simple progress
                if i % 10 == 0:
                    print(f"  > Generating message {i+1}...")
                    
                result = generate_llm_message(lead, proposal_text, openai_key=openai_key, google_key=google_key)
                if result:
                    subject = result.get("subject")
                    message = result.get("message")
                    
                    # Ensure signature is present if LLM missed it (LLMs sometimes cut off)
                    if message and "Christine" not in message:
                         message += "\n\nWarm regards,\nChristine\nAdBlume Creative Studio\ninfo@teamadblume.com"
            except Exception as e:
                print(f"  ! LLM Error for {lead.get('domain')}: {e}")
        
        # Fallback if LLM failed or disabled
        if not subject or not message:
            subject = generate_fallback_subject(lead)
            message = generate_fallback_message(lead)
        
        lead["subject"] = subject
        lead["message"] = message
        lead["personalization_notes"] = json.dumps(lead.get("research_context", {}), ensure_ascii=False)
        
        outreach_ready.append(lead)
    
    print(f"[Message] Generated {len(outreach_ready)} outreach messages")
    return outreach_ready

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    state_dir = Path(__file__).parent.parent / "state"
    input_path = state_dir / "researched_leads.json"
    
    if not input_path.exists():
        print(f"[Message] ERROR: No input file found at {input_path}")
        exit(1)
    
    with open(input_path, "r", encoding="utf-8") as f:
        researched_leads = json.load(f)
    
    outreach_ready = run(researched_leads)
    
    # Save output
    output_path = state_dir / "outreach_ready.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(outreach_ready, f, indent=2, ensure_ascii=False)
    
    print(f"[Message] Output saved to {output_path}")
