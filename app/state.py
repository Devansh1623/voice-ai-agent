"""State shared by every node of the graph."""
from operator import add
from typing import Annotated, TypedDict


class State(TypedDict, total=False):
    queue: list[int]              # visit ids still to call
    fill_waiting: bool            # fill open slots after the calls
    results: Annotated[list[dict], add]   # one line per decision, for the final report

    # The current call. next_call clears these.
    visit: dict
    outcome: str                  # confirm, cancel, reschedule, wrong_key, no_answer, stop_calling, urgent
    to_ask: list[str]             # details still needed: problem, landmark, slot
    details: dict
    offered: str | None           # slot the customer can accept with "yes"
    asked_slot: int               # times we asked about the slot without a clear answer
    not_home: bool
    question: str | None
    questions: int
    handoff: dict | None          # {"reason": str, "urgent": bool, "kind": "end" | "question"}
    transcript: list[dict]
