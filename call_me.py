"""Play the customer yourself: python call_me.py [visit id, 1 to 10]"""
import sys

from app import mongo, pg
from app.graph import run_calls
from app.line import TypedLine

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")
    visit_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    pg.reset()
    mongo.reset()
    for r in run_calls([visit_id], {visit_id: TypedLine()}, False, "typed_call"):
        print(f"\nDecision: {r['action']}. {r['reason']}{' (sent to a human)' if r['sent_to_human'] else ''}")
