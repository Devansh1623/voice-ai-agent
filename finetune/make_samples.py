"""Writes samples.jsonl: 10 replies with the exact JSON the detail agent should produce.
Every label is checked against the Reply model, so the samples cannot drift from the code."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.llm import Reply  # noqa: E402

SYSTEM = "Turn the customer's reply about tomorrow's repair visit into JSON."
SAMPLES = [
    ("What is the problem with your refrigerator?", "मेरा फ्रिज ठंडा नहीं कर रहा है",
     dict(language="hi", intent="answer", appliance="refrigerator", problem="not cooling")),
    ("What is the problem with your washing machine?", "Machine se paani leak ho raha hai",
     dict(language="hi", intent="answer", appliance="washing machine", problem="water leaking")),
    ("What is the problem with your air conditioner?", "It makes a loud noise when it starts",
     dict(language="en", intent="answer", problem="loud noise when starting")),
    ("Which landmark is near your home?", "शिव मंदिर के ठीक सामने",
     dict(language="hi", intent="answer", landmark="opposite Shiv Mandir")),
    ("Which time suits you tomorrow?", "4 to 6 in the evening is best",
     dict(language="en", intent="answer", slots=["S4"], slot_certain=True)),
    ("Which time suits you tomorrow?", "दोपहर के बाद कभी भी आ जाना, शायद",
     dict(language="hi", intent="answer", slots=["S3", "S4"], slot_certain=False)),
    ("Is 9 AM - 11 AM tomorrow fine for you?", "Haan, theek hai",
     dict(language="hi", intent="answer", agrees=True)),
    ("Is 9 AM - 11 AM tomorrow fine for you?", "No, come on Monday instead",
     dict(language="en", intent="answer", agrees=False, other_day="Monday")),
    ("What is the problem with your microwave?", "चलाते ही उसमें से चिंगारी निकलती है",
     dict(language="hi", intent="urgent", problem="sparks when switched on")),
    ("Is 2 PM - 4 PM tomorrow fine for you?", "How much will the repair cost?",
     dict(language="en", intent="question", question="How much will the repair cost?")),
]

with open(ROOT / "finetune/samples.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for asked, reply, label in SAMPLES:
        answer = Reply(**label).model_dump_json()
        f.write(json.dumps({"messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Agent: {asked}\nCustomer: {reply}"},
            {"role": "assistant", "content": answer},
        ]}, ensure_ascii=False) + "\n")
print("wrote", len(SAMPLES))
