import yaml
import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()


def load_yaml(path):
    """Read a YAML file and return its contents."""
    with open(path) as f:
        return yaml.safe_load(f)


def build_prompt(event, rules, platform):
    """Write the instructions Claude gets for one platform."""
    limit = rules["platforms"][platform]["max_chars"]
    return f"""Write the SEO description for this event's web page.

Rules:
- Plain text, {limit} characters or fewer.
- Never use em dashes. Use hyphens instead.
- Use the full venue name and mention the event's highlights.
- Include the words "Austin" and "lesbian" naturally, and say who the event is for: Austin's sapphic, lesbian and queer women.
- Use the event's title exactly as written: {event["title"]}.
- Return only the description, with no quotes or extra text.

Event details:
{yaml.dump(event, sort_keys=False)}"""


def draft_listing(event, rules, platform="seo_description"):
    """Ask Claude for one draft and return its text."""
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": build_prompt(event, rules, platform)}],
    )
    return next(b.text for b in response.content if b.type == "text").strip()


def check_listing(draft, event, rules, platform="seo_description"):
    """Check one draft against the rules. Returns {check name: True/False}."""
    limit = rules["platforms"][platform]["max_chars"]
    return {
        f"{limit} characters or fewer": len(draft) <= limit,
        "no banned characters": not any(c in draft for c in rules["voice"]["banned_characters"]),
        "mentions the venue": event["venue"]["name"] in draft,
        "includes search keywords": all(k in draft.lower() for k in ["austin", "lesbian"]),
        "uses the event title": event["title"] in draft,
    }


if __name__ == "__main__":
    rules = load_yaml("rules.yaml")
    event = load_yaml("data/events/2026-12-02-violet-crown.yaml")
    draft = draft_listing(event, rules)
    print(f"Draft ({len(draft)} characters):\n{draft}\n")
    for name, passed in check_listing(draft, event, rules).items():
        print("PASS" if passed else "FAIL", "-", name)
