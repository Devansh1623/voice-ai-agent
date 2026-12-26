"""Call all 10 customers, then fill open slots from the waiting list.

python run_day.py               scripted customers
python run_day.py --break-model use a model that does not exist (for the failed LangSmith trace)
"""
import json
import sys

from app import config, mongo, pg
from app.graph import run_calls
from app.line import ScriptedLine

CUSTOMERS = {
    1: ["7", "1", "It is not cooling", "Near City Mall", "Yes"],
    2: ["1", "मशीन घूम नहीं रही है", "शिव मंदिर के पास", "हाँ"],
    3: [None, None],
    4: ["2"],
    5: ["1", "Actually, I will not be home", None],
    6: ["1", "There is a burning smell from it"],
    7: ["1", "Paani leak ho raha hai", "Bus stand ke paas", "Haan theek hai"],
    8: ["3", "It does not drain water", "Near City Park", "Come sometime after lunch, maybe", "Yes, that is fine"],
    9: ["1", "It makes a loud noise", "How much will the repair cost?", "Near the library", "Yes"],
    10: ["3", "The freezer is not cooling", "Opposite the post office", "11 AM to 1 PM please", "I am not sure"],
}


def print_table(rows: list[dict]):
    if not rows:
        print("  (none)")
        return
    rows = [{k: "" if v is None else str(v) for k, v in r.items()} for r in rows]
    widths = {k: max(len(k), *(len(r[k]) for r in rows)) for k in rows[0]}
    print("  " + " | ".join(k.ljust(w) for k, w in widths.items()))
    for r in rows:
        print("  " + " | ".join(r[k].ljust(w) for k, w in widths.items()))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    broken = "--break-model" in sys.argv
    if broken:
        config.OLLAMA_MODEL = config.GEMINI_MODEL = "model-that-does-not-exist"
    pg.reset()
    mongo.reset()
    lines = {visit_id: ScriptedLine(inputs) for visit_id, inputs in CUSTOMERS.items()}
    results = run_calls(pg.visits_to_call(), lines, True, "day_with_broken_model" if broken else "full_day")

    print("\nDECISIONS (one reason each)")
    print_table([{k: r[k] for k in ("visit_id", "customer", "action", "reason")} for r in results])
    print("\nTOMORROW'S SCHEDULE BY TECHNICIAN (PostgreSQL)")
    print_table(pg.schedule_rows())
    print("\nSENT TO A HUMAN, URGENT FIRST (MongoDB)")
    print_table([{k: r[k] for k in ("urgent", "visit_id", "customer", "reason")} for r in mongo.human_cases()])
    print("\nONE SAVED DOCUMENT (MongoDB, extractions)")
    print(json.dumps(mongo.db().extractions.find_one({}, {"_id": 0}), indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
