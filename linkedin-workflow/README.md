# LinkedIn Sales Navigator Workflow: Setup & Usage

## 🎯 Overview
We've built a multi-agentic LinkedIn automation system designed to find jewelry brand decision-makers and send personalized connections while staying under LinkedIn's radar.

---

## 🏗️ Workflow Architecture

1.  **Search**: Finds companies on Sales Navigator based on your ICP (1-40 employees, USA, Jewelry).
2.  **Scraping**: Finds the best decision-maker (Owner, Founder, etc.) at each company.
3.  **Research**: Visits the company website to find specific "hooks" for personalization.
4.  **Message Gen**: Writes a <300 char message using the research context.
5.  **Outreach**: Navigates to the profile and sends the connection request with random delays and human-like behavior.

---

## 🛡️ Anti-Detection & Safety
- **Persistent Session**: Uses a dedicated Chrome profile (`~/.linkedin-automation`) to keep you logged in and looking like a real user.
- **Throttling**: 
  - 30-90s delay between profile views.
  - 60-180s delay between connection requests.
  - 5-10 min break every 5 connections.
- **Limits**: Hard-capped at 20 connections/day to protect your account.

---

## 🚀 Getting Started

### 1. Manual Login (One-time)
Because LinkedIn uses 2FA/Security checks, you need to log in manually once:
1. Run the base test:
   ```bash
   cd /Users/tinroesch/Desktop/AD-BLUME-PROJECTS/lead-discovery/linkedin-workflow/runners
   source ../.venv/bin/activate
   python3 linkedin_base.py
   ```
2. A browser window will open. **Log in to LinkedIn** manually.
3. Once logged in, press **ENTER** in the terminal to close the browser.

### 2. Live Run
Now you can start the full automated loop:
```bash
# LIVE SEARCH MODE (Finds companies -> Scrapes -> Researches -> Sends)
python3 orchestrator.py --query "fine jewelry"
```

Or run from a pre-prepared file:
```bash
python3 orchestrator.py --file ../state/sample_leads.json
```

---

## 📊 Monitoring
- **Real-time Logging**: Follow the terminal to see progress.
- **Output**: Each run saves a CSV in `/output/linkedin_outreach_TIMESTAMP.csv`.
- **Duplicates**: `seen_profiles.csv` ensures you never contact the same person twice.

---

## 💡 Pro Tip
Check your `.env` file in the `linkedin-workflow` folder to adjust limits or toggle `DRY_RUN=True` for safe testing.
