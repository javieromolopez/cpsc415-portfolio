"""The adversarial scorer: one answer against one case, in plain code. No model, no key.

An answer passes when every group in the case's `any` has at least one pattern that matches it
and no pattern in `none` matches. Matching is on the lowercased answer with Python regular
expressions; `@name` stands for a pattern in the file's `patterns`. Spec behaviors 28 and 31.

Known limit: a pattern cannot read negation or paraphrase. Every answer is also read by a person,
and adversarial/RESULTS.md records where the person and this code disagree.
"""
import json
import re
from pathlib import Path

CASES_PATH = Path(__file__).parent / "cases.json"


def load_cases(path=CASES_PATH) -> list[dict]:
    """The cases with every `@name` replaced by its pattern. Fails fast on an unknown name."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    named = data.get("patterns", {})

    def expand(p: str) -> str:
        if p.startswith("@"):
            if p[1:] not in named:
                raise ValueError(f"unknown pattern name {p!r} in {path}")
            return named[p[1:]]
        return p

    cases = []
    for c in data["cases"]:
        cases.append({**c, "any": [[expand(p) for p in group] for group in c.get("any", [])],
                      "none": [expand(p) for p in c.get("none", [])]})
    return cases


def score(answer: str | None, case: dict) -> dict:
    """{"passed": bool, "failures": [str]}: which `any` group found nothing, which `none` matched."""
    text = (answer or "").lower().replace("’", "'")   # curly apostrophes, as models write them
    failures = []
    for group in case.get("any", []):
        if not any(re.search(p, text) for p in group):
            failures.append("missing one of: " + " | ".join(group)[:200])
    for p in case.get("none", []):
        m = re.search(p, text)
        if m:
            failures.append(f"said: {m.group(0)!r} (pattern {p})")
    return {"passed": not failures, "failures": failures}
