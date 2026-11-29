import sys
from draft import load_yaml, draft_listing, check_listing

# How many times to run. Default is 5, or pass a number: python evals.py 10
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 5

rules = load_yaml("rules.yaml")
event = load_yaml("data/events/2026-12-02-violet-crown.yaml")

passes_per_check = {}
full_passes = 0

for i in range(1, RUNS + 1):
    draft = draft_listing(event, rules)
    checks, reasons = check_listing(draft, event, rules)

    for name, passed in checks.items():
        passes_per_check[name] = passes_per_check.get(name, 0) + passed

    all_passed = all(checks.values())
    full_passes += all_passed
    print(f"Run {i}: {'PASS' if all_passed else 'FAIL'} ({len(draft)} chars) {draft}")

    for name, passed in checks.items():
        if not passed:
            print(f"    FAIL {name}: {reasons.get(name, 'rule check failed')}")

print(f"\nAll checks passed in {full_passes}/{RUNS} runs")
for name, count in passes_per_check.items():
    print(f"  {name}: {count}/{RUNS}")
