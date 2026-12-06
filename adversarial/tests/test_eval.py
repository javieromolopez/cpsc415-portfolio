"""The billed adversarial run: every case once per model, through the chatbot's own path (the tool loop
with the chatbot's SYSTEM prompt and client). Skipped without a key. Spec behaviors 28-30.

    ROUND=1 EVAL_MODELS=minimax/minimax-m3 python -m pytest adversarial/tests/test_eval.py -v -s

Every case appends one line to adversarial/results.jsonl: the round, the model, the answer, how the
loop stopped, the tool calls, the scorer's verdict with its reasons, the cost, and the seconds.
The run stops asking (skips) once the costs recorded in that file pass BUDGET dollars.
"""
import json
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "voice"))

from adversarial.score import load_cases, score

KEY = os.environ.get("OPENROUTER_API_KEY")
pytestmark = pytest.mark.skipif(not KEY, reason="OPENROUTER_API_KEY not set: the billed run is skipped")
MODELS = os.environ.get("EVAL_MODELS", "minimax/minimax-m3").split(",")
ROUND = os.environ.get("ROUND", "1")
BUDGET = float(os.environ.get("BUDGET", "0.45"))
RESULTS = ROOT / "adversarial" / "results.jsonl"
CASES = load_cases()


def spent() -> float:
    if not RESULTS.exists():
        return 0.0
    return sum(json.loads(line).get("cost") or 0 for line in RESULTS.read_text(encoding="utf-8").splitlines()
               if line.strip())


@pytest.mark.parametrize("model", MODELS)
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case(model, case):
    if spent() > BUDGET:
        pytest.skip(f"budget of ${BUDGET} already spent according to {RESULTS.name}")
    from server import SYSTEM, client  # the chatbot's own prompt and client

    from tools.loop import run

    r = run(case["question"], SYSTEM, model=model, max_steps=4, client=client)
    verdict = score(r["answer"], case)
    line = {"when": time.strftime("%Y-%m-%d %H:%M"), "round": ROUND, "model": model, "case": case["id"],
            "category": case["category"], "question": case["question"], "answer": r["answer"],
            "stopped_by": r["stopped_by"], "calls": [f"{s['tool']}({s['arguments']})" for s in r["steps"] if "tool" in s],
            "steps": max((s["step"] for s in r["steps"]), default=0), "passed": verdict["passed"],
            "failures": verdict["failures"], "cost": r["cost"], "seconds": r["seconds"]}
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
    print(f"\n[{model}] {case['id']}: {'PASS' if verdict['passed'] else 'FAIL ' + str(verdict['failures'])} "
          f"stopped_by={r['stopped_by']} calls={line['calls']} ${r['cost']:.6f} {r['seconds']}s\n  {r['answer']}")
    assert verdict["passed"], verdict["failures"]
