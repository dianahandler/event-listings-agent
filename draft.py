import json
import yaml
import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"

JUDGE_QUESTIONS = {
    "grammatically correct": "Is the grammar and punctuation correct, with 'and' before the last item in any list? Short listing-style fragments are fine, like 'Live music and flash tattoos at Violet Crown.'",
    "reads naturally": "Does it read smoothly, the way a good event listing or search result would, with no awkward phrasing? Words repeated because they are part of the event title, venue name or audience are fine.",
    "accurate to the event": "Is every fact supported by the event details, with nothing invented or exaggerated? Shortening an item to its general type is fine, like 'martinis' for 'espresso martinis'.",
    "follows house style": "Does it follow every house style rule listed below?",
}


def load_yaml(path):
    """Read a YAML file and return its contents."""
    with open(path) as f:
        return yaml.safe_load(f)


def ask_claude(prompt):
    """Send one prompt to Claude and return the text of its reply."""
    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    return next(b.text for b in response.content if b.type == "text").strip()


def style_rules(rules):
    """Format the house style rules from rules.yaml as a bulleted list."""
    return "\n".join(f"- {r}" for r in rules["voice"]["style_rules"])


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
- Structure it as: <title> at <venue>: <highlights> for <audience>. Never attach the highlights to the audience with "with".
- Always use "and" before the last highlight, and end with a period.
- Turn each highlight into a short phrase of 2 to 4 words. Never copy long phrases from the event details.
- Aim for 120 to 135 characters, so there is room to spare.
- Return only the description, with no quotes or extra text.

House style:
{style_rules(rules)}

Event details:
{yaml.dump(event, sort_keys=False)}"""


def draft_listing(event, rules, platform="seo_description"):
    """Ask Claude for one draft and return its text."""
    return ask_claude(build_prompt(event, rules, platform))


def judge_listing(draft, event, rules):
    """Have Claude grade a draft's quality.
    Returns two dicts: {check name: True/False} and {check name: reason}."""
    questions = "\n".join(f'- "{name}": {q}' for name, q in JUDGE_QUESTIONS.items())
    prompt = f"""You are reviewing an event listing before it is published. Be strict.
Answer each question about the draft with true or false.

Questions:
{questions}

House style rules:
{style_rules(rules)}

Draft:
{draft}

Event details:
{yaml.dump(event, sort_keys=False)}

Reply with only a JSON object using the question names as keys. For each question, give a short reason first, then the verdict, for example {{"grammatically correct": {{"reason": "...", "pass": true}}}}."""
    reply = ask_claude(prompt)
    start = reply.find("{")
    if start == -1:
        raise ValueError(f"Judge did not return JSON:\n{reply}")
    answers, _ = json.JSONDecoder().raw_decode(reply[start:])
    results = {f"judge: {name}": bool(answers[name]["pass"]) for name in JUDGE_QUESTIONS}
    reasons = {f"judge: {name}": answers[name]["reason"] for name in JUDGE_QUESTIONS}
    return results, reasons


def check_listing(draft, event, rules, platform="seo_description"):
    """Check one draft with rule checks plus the judge.
    Returns two dicts: {check name: True/False} and {check name: reason}."""
    limit = rules["platforms"][platform]["max_chars"]
    results = {
        f"{limit} characters or fewer": len(draft) <= limit,
        "no banned characters": not any(c in draft for c in rules["voice"]["banned_characters"]),
        "mentions the venue": event["venue"]["name"] in draft,
        "includes search keywords": all(k in draft.lower() for k in ["austin", "lesbian"]),
        "uses the event title": event["title"] in draft,
        "ends with punctuation": draft.endswith((".", "!")),
    }
    judge_results, reasons = judge_listing(draft, event, rules)
    results.update(judge_results)
    return results, reasons


if __name__ == "__main__":
    rules = load_yaml("rules.yaml")
    event = load_yaml("data/events/2026-12-02-violet-crown.yaml")
    draft = draft_listing(event, rules)
    results, reasons = check_listing(draft, event, rules)
    print(f"Draft ({len(draft)} characters):\n{draft}\n")
    for name, passed in results.items():
        print("PASS" if passed else "FAIL", "-", name)
        if not passed and name in reasons:
            print("    why:", reasons[name])
