# event-listings-agent

A Claude-powered agent that drafts platform-specific event listings, checks every draft with code-based rules and an LLM judge, and measures reliability with repeatable evals.

## Why I built it

I publish listings for a weekly community event series in Austin. Every event goes out to about 10 places: the website, its SEO fields, Eventbrite, Meetup, Facebook and local event calendars. Each one has its own character limits, formats and style rules. Writing them by hand takes hours every week, and small mistakes slip through.

This agent drafts each listing from one structured event file, then checks it before a person approves it.

## How it works

    event file (YAML) + rules.yaml
            |
            v
      draft (Claude)
            |
            v
      rule checks (code)  +  LLM judge (Claude)
            |
            v
      pass/fail with reasons  ->  human approval

- `rules.yaml`: platform limits, required details and house style rules. The writer and the judge both read it, so they work from the same standard.
- `draft.py`: builds the prompt, calls Claude, and runs the rule checks and the judge.
- `evals.py`: runs every event several times and reports pass rates for each check.

## Checks

| Type | Check | Why it's in code or the judge |
|---|---|---|
| Code | Character limit | Exact, so code never misses it |
| Code | No banned characters (em dashes) | Exact |
| Code | Venue, event title and search keywords present | Exact |
| Code | Ends with punctuation | Moved from the judge to code after the judge missed it |
| Judge | Grammatically correct | Requires judgment |
| Judge | Reads naturally | Requires judgment |
| Judge | Accurate to the event (nothing invented or exaggerated) | Requires judgment |
| Judge | Follows house style | Requires judgment |

The judge gives a reason before each verdict, and the eval reports the reason for every failure.

## Results

SEO description, 4 real events, 3 runs each:

| Stage | Full pass rate | Finding |
|---|---|---|
| Rule checks only | 5/5 | All checks passed, but human review found grammar problems |
| Added LLM judge | 0/5 | Failures traced to judge strictness and missing context, not the drafts |
| Calibrated judge, 1 event | 10/10 | Exact rules moved to code, and judge questions aligned to the house standard |
| Expanded to 4 events | 10/12 | New events surfaced problems the first event didn't |
| Stricter accuracy question | 7/12 | Overcorrection, identified by comparing judge verdicts with human review |
| House style rules shared by writer and judge | **12/12** | |

## Design decisions

- **A judge alongside rule checks.** Rule checks reached 100% while human review still rejected some drafts, so quality checks that need judgment go to an LLM judge.
- **Human review as ground truth for the judge.** Judge failures are compared against human verdicts. When they disagree, the judge is fixed, not the drafts.
- **One rules file for writer and judge.** The judge failed accurate drafts until it had the same event data and house style rules as the writer.
- **Exact rules in code, judgment in the judge.** Precise rules like punctuation and length run in code, which never misses them. Ambiguous rules were rewritten until the judge's verdicts were consistent.
- **Real-world input stays messy.** Missing facts in the event data are fixed. Awkward wording is kept, so the agent is tested on input like it will actually receive.
- **Defensive response parsing.** The code reads only text blocks from Claude's response and extracts the first JSON object from the judge's reply, so extra output doesn't break a run.

## Privacy

Real event data lives in `data/`, which is excluded from the repo, and the API key stays in `.env`. Neither is ever committed.

## Running it

    conda create -n listings-agent python=3.12
    conda activate listings-agent
    pip install -r requirements.txt
    echo "ANTHROPIC_API_KEY=your-key" > .env
    python evals.py

## Roadmap

- Drafts for the remaining 9 platforms
- A human approval step before anything posts
- A sample event in the repo so anyone can run the evals
