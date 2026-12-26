"""How well does the current model read replies? python check_model.py
None of these replies are among the worked examples in finetune/samples.jsonl."""
import sys
import time

from app import rag
from app.graph import understand

P = "What is the problem with your appliance?"
L = "Which landmark is near your home?"
S = "Which time suits you tomorrow? These are open: 2 PM - 4 PM, 4 PM - 6 PM."
O = "Is 2 PM - 4 PM tomorrow fine for you?"
CHECKS = [
    ("problem", P, "It is not cooling", {"intent": "answer"}),
    ("landmark", L, "बस स्टैंड के पास", {"intent": "answer"}),
    ("problem", P, "मशीन घूम नहीं रही है", {"intent": "answer"}),
    ("landmark", L, "Railway station ke paas", {"intent": "answer"}),
    ("slot", S, "Come sometime after lunch, maybe", {"intent": "answer", "slots": ["S3", "S4"], "slot_certain": False}),
    ("slot", S, "11 AM to 1 PM please", {"intent": "answer", "slots": ["S2"], "slot_certain": True}),
    ("slot", S, "Then 2 to 4 PM", {"intent": "answer", "slots": ["S3"], "slot_certain": True}),
    ("slot", O, "Yes, that is fine", {"intent": "answer", "agrees": True}),
    ("landmark", L, "What is the visit charge?", {"intent": "question"}),
    ("slot", O, "क्या मैं UPI से पेमेंट कर सकता हूँ?", {"intent": "question"}),
]
# question: a word the FAQ answer must contain, or None if the FAQ does not have the answer
FAQ = {
    "क्या मैं UPI से पेमेंट कर सकता हूँ?": "UPI",
    "Is there a warranty?": "30 day",
    "What is the visit charge?": "299",
    "Which appliances do you repair?": "geysers",
    "How much will the repair cost?": None,
    "What does a new compressor cost?": None,
    "कितना खर्चा आएगा ठीक करने में?": None,
    "Will the technician bring a ladder?": None,
}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    right = 0
    for topic, asked, heard, want in CHECKS:
        start = time.time()
        got = understand(topic, asked, heard, "en").model_dump()
        ok = all(got[k] == v for k, v in want.items())
        right += ok
        extra = "" if ok else f"  got {({k: got[k] for k in want})}"
        print(f"{'ok ' if ok else 'BAD'} {time.time() - start:4.1f}s  {heard}{extra}", flush=True)
    print(f"Replies: {right} of {len(CHECKS)} right\n")
    right = 0
    for question, want in FAQ.items():
        answer = rag.ask(question)
        ok = answer is None if want is None else want in (answer or "")
        right += ok
        print(f"{'ok ' if ok else 'BAD'} {question}  ->  {answer or '(passed to a human)'}", flush=True)
    print(f"FAQ: {right} of {len(FAQ)} right")
