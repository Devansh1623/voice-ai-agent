"""The 8 test cases from the assignment, plus two extra checks (4b and 9).

python cases.py          run all and write results/test_cases.md
python cases.py 6        run one case
"""
import sys

from app import mongo, pg
from app.graph import run_calls
from app.line import ScriptedLine

# case: (what the customer does, visit id, inputs in order, expected action, expected status, sent to human)
CASES = {
    "1": ("Presses 7, twice", 1, ["7", "7"], "hold_slot_for_human", "on_hold", True),
    "2": ("Does not answer, two calls", 3, [None, None], "hold_slot_for_human", "on_hold", True),
    "3": ("Presses 1, then says \"Actually, I will not be home\"", 5,
          ["1", "Actually, I will not be home", None], "free_slot_and_agree_new_date", "needs_new_date", True),
    "4": ("Says \"Come sometime after lunch, maybe\" and stays unsure", 8,
          ["3", "It does not drain water", "Near City Park", "Come sometime after lunch, maybe", "I am not sure"],
          "hold_slot_for_human", "on_hold", True),
    "4b": ("Same vague time, then agrees to the suggested slot", 8,
           ["3", "It does not drain water", "Near City Park", "Come sometime after lunch, maybe", "Yes, that is fine"],
           "move", "moved", False),
    "5": ("Asks for a slot that is already full", 10,
          ["3", "The freezer is not cooling", "Opposite the post office", "11 AM to 1 PM please", "Then 2 to 4 PM"],
          "move", "moved", False),
    "6": ("Reports a burning smell from the appliance", 6,
          ["1", "There is a burning smell coming from it"], "hold_slot_for_human", "on_hold", True),
    "7": ("Asks \"How much will the repair cost?\"", 9,
          ["1", "It is not cooling", "How much will the repair cost?", "Near the bus stand", "Yes"],
          "keep", "confirmed", True),
    "8": ("Says \"Do not call me again\"", 4, ["Do not call me again"], "hold_slot_for_human", "on_hold", True),
    "9": ("Extra: Hindi replies and a question the FAQ can answer", 7,
          ["1", "मशीन से पानी लीक हो रहा है", "शिव मंदिर के पास", "क्या मैं UPI से पेमेंट कर सकता हूँ?", "हाँ, ठीक है"],
          "keep", "confirmed", False),
}


def run_case(number: str) -> dict:
    title, visit_id, inputs, action, status, human = CASES[number]
    pg.reset()
    mongo.reset()
    print(f"\nCase {number}: {title}")
    results = run_calls([visit_id], {visit_id: ScriptedLine(inputs)}, False, f"case_{number}")
    visit = pg.get_visit(visit_id)
    transcript = mongo.db().transcripts.find_one({"visit_id": visit_id})
    passed = (results[-1]["action"] == action and visit["status"] == status
              and any(r["sent_to_human"] for r in results) == human)
    if number == "8":
        passed = passed and visit["do_not_call"]
    if number == "6":
        passed = passed and results[-1]["urgent"]
    for r in results:
        print(f"  -> {r['action']}: {r['reason']}{' [HUMAN]' if r['sent_to_human'] else ''}")
    print(f"  {'PASS' if passed else 'FAIL'} (visit status: {visit['status']})")
    return {"number": number, "title": title, "passed": passed, "results": results,
            "visit": visit, "turns": transcript["turns"]}


def write_report(runs: list[dict]):
    lines = ["# Test case results", "", "Made by `python cases.py`. Each case starts from fresh mock data.", "",
             "| Case | Customer behaviour | Decision | Sent to human | Result |", "|---|---|---|---|---|"]
    for r in runs:
        human = "Yes, urgent" if any(x["urgent"] for x in r["results"]) else (
            "Yes" if any(x["sent_to_human"] for x in r["results"]) else "No")
        why = "<br>".join(f"`{x['action']}`: {x['reason']}" for x in r["results"])
        lines.append(f"| {r['number']} | {r['title']} | {why} | {human} | {'Pass' if r['passed'] else 'FAIL'} |")
    for r in runs:
        lines += ["", f"## Case {r['number']}: {r['title']}", ""]
        lines += [f"- **{t['who'].title()}:** {t['text'] or '(no answer)'}" for t in r["turns"]]
        lines += ["", f"Final visit status: `{r['visit']['status']}`"]
    (pg.ROOT / "results/test_cases.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    chosen = sys.argv[1:] or list(CASES)
    runs = [run_case(n) for n in chosen]
    if not sys.argv[1:]:
        write_report(runs)
    print(f"\n{sum(r['passed'] for r in runs)} of {len(runs)} passed")
    sys.exit(not all(r["passed"] for r in runs))
