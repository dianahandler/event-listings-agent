import yaml
import anthropic
from dotenv import load_dotenv

# 1. Setup: load the API key, rules and event
load_dotenv()
client = anthropic.Anthropic()

rules = yaml.safe_load(open("rules.yaml"))
event = yaml.safe_load(open("data/events/2026-12-02-violet-crown.yaml"))

platform = "seo_description"
limit = rules["platforms"][platform]["max_chars"]

# 2. The prompt: instructions plus the event data
prompt = f"""Write the SEO description for this event's web page.

Rules:
- Plain text, {limit} characters or fewer.
- Never use em dashes. Use hyphens instead.
- Use the full venue name and mention the event's highlights.
- Include the words "Austin" and "lesbian" naturally, and say who the event is for: Austin's sapphic, lesbian and queer women.
- Use the event's title exactly as written: {event["title"]}.
- Return only the description, with no quotes or extra text.

Event details:
{yaml.dump(event, sort_keys=False)}"""

# 3. Ask Claude for the draft
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=2000,
    messages=[{"role": "user", "content": prompt}],
)
draft = next(b.text for b in response.content if b.type == "text").strip()
# 4. Check the draft against the rules
checks = {
    f"{limit} characters or fewer": len(draft) <= limit,
    "no banned characters": not any(c in draft for c in rules["voice"]["banned_characters"]),
    "mentions the venue": event["venue"]["name"] in draft,
    "includes search keywords": all(k in draft.lower() for k in ["austin", "lesbian"]),
    "uses the event title": event["title"] in draft,
}

# 5. Show the results
print(f"Draft ({len(draft)} characters):\n{draft}\n")
for name, passed in checks.items():
    print("PASS" if passed else "FAIL", "-", name)
