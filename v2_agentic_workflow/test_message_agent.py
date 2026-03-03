import json
from dotenv import load_dotenv
load_dotenv()
from runners.message_agent import run
from pathlib import Path

# Load test data
input_path = Path("state/researched_leads_test.json")
with open(input_path, "r") as f:
    leads = json.load(f)

# Run agent
results = run(leads)

# Print result
print("\n--- GENERATED EMAIL ---\n")
print(f"Subject: {results[0]['subject']}\n")
print(results[0]['message'])
print("\n-----------------------")
