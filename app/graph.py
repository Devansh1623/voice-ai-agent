"""The LangGraph graph: calling agent -> detail agent -> decision agent, with a human handoff."""
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from app import llm, mongo, pg, rag, rules
from app.messages import say_in
from app.state import State

MAX_TRIES = 2       # calls to an unanswered phone, wrong keys, unclear times
MAX_QUESTIONS = 3   # customer questions per call
KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}


# ---------- helpers ----------

class Call:
    """One phone call: speaks, listens and keeps the transcript."""

    def __init__(self, state: State, config: RunnableConfig):
        self.line = config["configurable"]["lines"](state["visit"]["id"])
        self.language = state["visit"]["language"]
        self.transcript = list(state.get("transcript", []))

    def say(self, key: str, **values) -> str:
        text = say_in(self.language, key, **values)
        self.line.say(text)
        self.transcript.append({"who": "agent", "text": text})
        return text

    def hear(self) -> str | None:
        text = self.line.hear()
        self.transcript.append({"who": "customer", "text": text})
        return text


def record(visit: dict, action: str, reason: str, human=False, urgent=False) -> dict:
    """Log a decision in MongoDB and return the line for the final report."""
    entry = {"visit_id": visit["id"], "customer": visit["name"], "action": action, "reason": reason,
             "sent_to_human": human, "urgent": urgent}
    mongo.save("decisions", entry)
    return entry


def handoff(reason: str, urgent=False, kind="end") -> dict:
    return {"reason": reason, "urgent": urgent, "kind": kind}


# ---------- nodes ----------

def next_call(state: State) -> dict:
    """Take the next visit and clear everything left from the last call."""
    fresh = {"outcome": "", "to_ask": [], "details": {}, "offered": None, "asked_slot": 0, "not_home": False,
             "question": None, "questions": 0, "handoff": None, "transcript": []}
    if not state["queue"]:
        return {"visit": {}, **fresh}
    visit_id, *rest = state["queue"]
    return {"visit": pg.get_visit(visit_id), "queue": rest, **fresh}


def calling_agent(state: State, config: RunnableConfig) -> dict:
    """Agent 1: ring, read the menu, save every response."""
    visit = state["visit"]
    if visit["do_not_call"]:
        return {"outcome": "stop_calling", "handoff": handoff("Customer is on the do-not-call list, so we did not ring")}
    call = Call(state, config)
    outcome = "no_answer"
    for attempt in range(1, MAX_TRIES + 1):
        call.say("menu", name=visit["name"], appliance=visit["appliance"], slot=pg.slot_labels()[visit["slot_id"]])
        heard = call.hear()
        outcome = read_menu_input(heard)
        pg.save_response(visit["id"], attempt, outcome, heard)
        if outcome == "wrong_key" and attempt < MAX_TRIES:
            call.say("wrong_key")
        if outcome not in ("no_answer", "wrong_key"):
            break

    update = {"outcome": outcome, "transcript": call.transcript}
    if outcome == "cancel":
        call.say("cancelled")
    elif outcome == "confirm":
        call.say("confirmed")
        update |= {"to_ask": ["problem", "landmark", "slot"], "offered": visit["slot_id"]}
    elif outcome == "reschedule":
        call.say("reschedule")
        update |= {"to_ask": ["problem", "landmark", "slot"]}
    elif outcome == "no_answer":
        update["handoff"] = handoff(f"No answer after {MAX_TRIES} calls, so the visit is not confirmed")
    elif outcome == "wrong_key":
        update["handoff"] = handoff(f"Wrong key {MAX_TRIES} times, so we do not know what the customer wants")
    elif outcome == "urgent":
        update["handoff"] = handoff("Customer reported a possible danger from the appliance", urgent=True)
    elif outcome == "stop_calling":
        update["handoff"] = handoff("Customer asked not to be called again")
    return update | {"transcript": call.transcript}


def read_menu_input(heard: str | None) -> str:
    if heard is None:
        return "no_answer"
    if heard.strip() in KEYS:
        return KEYS[heard.strip()]
    spoken = rules.certain_intent(heard)
    return spoken if spoken in ("urgent", "stop_calling") else "wrong_key"


def understand(topic: str, asked: str, heard: str, language: str) -> llm.Reply:
    """Fixed rules first, then the model, then checks on what the model said."""
    intent = rules.certain_intent(heard)
    if intent:   # safety and consent do not depend on the model
        return llm.Reply(intent=intent, language=language)
    reply = rules.settle_intent(topic, heard, llm.read_reply(asked, heard))
    return rules.make_careful(heard, rules.fix_language(heard, reply))


def detail_agent(state: State, config: RunnableConfig) -> dict:
    """Agent 2: ask one question, turn the reply into JSON, decide what is still missing."""
    call = Call(state, config)
    topic = state["to_ask"][0]
    details = dict(state["details"])
    labels = pg.slot_labels()

    asked = ask_about(topic, state, call, labels)
    heard = call.hear()
    if heard is None:
        reason = "Customer will not be home and gave no new time" if state["not_home"] else "Customer stopped replying"
        return {"handoff": handoff(reason), "transcript": call.transcript}
    try:
        reply = understand(topic, asked, heard, state["visit"]["language"])
    except Exception as error:   # the model is down or returned bad JSON: never guess
        return {"handoff": handoff(f"The model could not read the reply ({type(error).__name__})"),
                "transcript": call.transcript}
    mongo.save("extractions", {"visit_id": state["visit"]["id"], "asked": topic, "reply": heard, "json": reply.model_dump()})

    update: dict = {"transcript": call.transcript, "question": None}
    if reply.intent == "urgent":
        return update | {"handoff": handoff(f"Possible danger reported: \"{heard}\"", urgent=True)}
    if reply.intent == "stop_calling":
        return update | {"outcome": "stop_calling", "handoff": handoff("Customer asked not to be called again")}
    if reply.intent == "cancel":
        call.say("cancelled")
        return update | {"outcome": "cancel", "transcript": call.transcript}
    if reply.intent == "question":
        if state["questions"] >= MAX_QUESTIONS:
            return update | {"handoff": handoff("Customer has many questions, so a person should call")}
        return update | {"question": reply.question or heard, "questions": state["questions"] + 1}
    if reply.intent == "not_home":
        if state["not_home"]:
            return update | {"handoff": handoff("Customer will not be home and gave no new time")}
        return update | {"not_home": True, "offered": None, "to_ask": ["slot"]}

    if reply.intent == "unclear" and topic != "slot":
        return update | {"handoff": handoff(f"Could not understand the reply: \"{heard}\"")}
    if topic == "slot":
        return update | read_slot(reply, state, details)
    # Keep the customer's own words if the model called it an answer but extracted nothing.
    details["problem"] = details.get("problem") or reply.problem or (heard if topic == "problem" else None)
    details["landmark"] = details.get("landmark") or reply.landmark or (heard if topic == "landmark" else None)
    return update | {"details": details, "to_ask": [t for t in state["to_ask"][1:] if not details.get(t)]}


def ask_about(topic: str, state: State, call: Call, labels: dict) -> str:
    if topic != "slot":
        return call.say(f"ask_{topic}", appliance=state["visit"]["appliance"])
    if state["offered"]:
        return call.say("offer_slot", slot=labels[state["offered"]])
    free = pg.open_slots(state["visit"]["id"])
    if state["not_home"]:   # they ruled out their current time
        free = [s for s in free if s != state["visit"]["slot_id"]]
    full = state["details"].get("wanted_full_slot")
    key = "slot_full" if full else "not_home" if state["not_home"] else "ask_slot"
    return call.say(key, slots=", ".join(labels[s] for s in free) or "-", full=labels.get(full))


def read_slot(reply: llm.Reply, state: State, details: dict) -> dict:
    """Turn a reply about time into one slot, another question, or a handoff."""
    if reply.other_day:
        return {"details": details | {"other_day": reply.other_day}, "to_ask": []}

    free = pg.open_slots(state["visit"]["id"])
    chosen = None
    if len(reply.slots) == 1 and reply.slot_certain:
        chosen = reply.slots[0]
    elif reply.agrees and state["offered"]:
        chosen = state["offered"]
    if chosen in free:
        return {"details": details | {"slot": chosen}, "to_ask": []}

    tries = state["asked_slot"] + 1
    if tries >= MAX_TRIES:
        return {"handoff": handoff("The customer's preferred time is still unclear"), "asked_slot": tries}
    if chosen:   # clear, but full: ask again with the open slots
        return {"offered": None, "asked_slot": tries, "details": details | {"wanted_full_slot": chosen}}
    # Vague: suggest one real slot that fits what they said.
    fits = [s for s in reply.slots if s in free]
    return {"offered": fits[0] if fits else None, "asked_slot": tries}


def faq_agent(state: State, config: RunnableConfig) -> dict:
    """Answer from the FAQ, or say we do not know and pass the question on."""
    call = Call(state, config)
    try:
        answer = rag.ask(state["question"])
    except Exception:
        answer = None
    if answer:
        call.say("answer", answer=answer)
        return {"question": None, "transcript": call.transcript}
    call.say("dont_know")
    return {"handoff": handoff(f"Question not in the FAQ: \"{state['question']}\"", kind="question"),
            "transcript": call.transcript}


def human_handoff(state: State, config: RunnableConfig) -> dict:
    """Put the case in the human queue. A visit is never sent out on a guess."""
    visit, case = state["visit"], state["handoff"]
    if case["kind"] == "question":   # the call itself goes on
        return {"handoff": None, "question": None,
                "results": [record(visit, "answer_question", case["reason"], human=True)]}

    call = Call(state, config)
    if case["urgent"]:
        call.say("urgent")
    elif state["outcome"] == "stop_calling":
        pg.set_do_not_call(visit["customer_id"])
        if not visit["do_not_call"]:
            call.say("stop_calling")
    elif state["outcome"] != "no_answer":
        call.say("human_will_call")

    if state["not_home"]:
        pg.release(visit["id"], "needs_new_date")
        action = "free_slot_and_agree_new_date"
    else:
        pg.set_status(visit["id"], "on_hold", state["details"].get("problem"), state["details"].get("landmark"))
        action = "hold_slot_for_human"
    save_transcript(state, call)
    return {"results": [record(visit, action, case["reason"], human=True, urgent=case["urgent"])]}


def decision_agent(state: State, config: RunnableConfig) -> dict:
    """Agent 3, after each call: cancel, keep or move the visit, with a reason."""
    visit, details, call = state["visit"], state["details"], Call(state, config)
    labels = pg.slot_labels()
    if state["outcome"] == "cancel":
        pg.release(visit["id"], "cancelled")
        result = record(visit, "cancel", "Customer cancelled, so the slot is free for the waiting list")
    elif details.get("other_day"):
        pg.release(visit["id"], "needs_new_date")
        call.say("human_will_call")
        result = record(visit, "free_slot_and_agree_new_date",
                        f"Customer wants another day ({details['other_day']}); only tomorrow is planned here", human=True)
    elif details["slot"] == visit["slot_id"]:
        pg.set_status(visit["id"], "confirmed", details.get("problem"), details.get("landmark"))
        call.say("done", slot=labels[details["slot"]])
        result = record(visit, "keep", f"Customer confirmed {labels[details['slot']]}")
    elif pg.book(visit["id"], details["slot"]):
        pg.set_status(visit["id"], "moved", details.get("problem"), details.get("landmark"))
        call.say("done", slot=labels[details["slot"]])
        full = details.get("wanted_full_slot")
        why = f"{labels[full]} was full and the customer chose" if full else "Customer asked for"
        result = record(visit, "move", f"{why} {labels[details['slot']]}, which had a free technician")
    else:   # someone took the slot after we offered it
        pg.set_status(visit["id"], "on_hold", details.get("problem"), details.get("landmark"))
        call.say("human_will_call")
        result = record(visit, "hold_slot_for_human", "The chosen slot was taken before we could book it", human=True)
    save_transcript(state, call)
    return {"results": [result]}


def save_transcript(state: State, call: Call):
    mongo.save("transcripts", {"visit_id": state["visit"]["id"], "outcome": state["outcome"], "turns": call.transcript})


def fill_schedule(state: State) -> dict:
    """Agent 3, after all calls: offer open slots to the waiting list.

    This waits until the end so customers who want to move get first choice of open slots.
    """
    if not state.get("fill_waiting"):
        return {}
    labels, results = pg.slot_labels(), []
    for slot in labels:
        while slot in pg.open_slots():
            entry = pg.next_waiting(slot)
            visit_id = pg.offer_to_waiting(entry, slot) if entry else None
            if visit_id is None:
                break
            wish = "asked for this time" if entry["preferred_slot"] else "can come at any time"
            why = "has priority" if entry["priority"] else "waited longest among those who fit"
            results.append(record({"id": visit_id, "name": entry["name"]}, "offer_open_slot",
                                  f"{labels[slot]} was open; customer {wish} and {why}. Needs a confirmation call"))
    return {"results": results}


# ---------- routing ----------

def after_next(state: State) -> str:
    return "calling_agent" if state["visit"] else "fill_schedule"


def after_calling(state: State) -> str:
    if state["handoff"]:
        return "human_handoff"
    return "decision_agent" if state["outcome"] == "cancel" else "detail_agent"


def after_detail(state: State) -> str:
    if state["handoff"]:
        return "human_handoff"
    if state["question"]:
        return "faq_agent"
    if state["outcome"] == "cancel" or not state["to_ask"]:
        return "decision_agent"
    return "detail_agent"


def after_faq(state: State) -> str:
    return "human_handoff" if state["handoff"] else "detail_agent"


def after_human(state: State) -> str:
    # human_handoff clears "handoff" only for a question, where the call continues.
    return "next_call" if state["handoff"] else "detail_agent"


def build_graph():
    g = StateGraph(State)
    for node in (next_call, calling_agent, detail_agent, faq_agent, human_handoff, decision_agent, fill_schedule):
        g.add_node(node.__name__, node)
    g.add_edge(START, "next_call")
    g.add_conditional_edges("next_call", after_next, ["calling_agent", "fill_schedule"])
    g.add_conditional_edges("calling_agent", after_calling, ["detail_agent", "decision_agent", "human_handoff"])
    g.add_conditional_edges("detail_agent", after_detail, ["detail_agent", "faq_agent", "decision_agent", "human_handoff"])
    g.add_conditional_edges("faq_agent", after_faq, ["detail_agent", "human_handoff"])
    g.add_conditional_edges("human_handoff", after_human, ["detail_agent", "next_call"])
    g.add_edge("decision_agent", "next_call")
    g.add_edge("fill_schedule", END)
    return g.compile()


def run_calls(visit_ids: list[int], lines: dict, fill_waiting: bool, name: str) -> list[dict]:
    """Call these visits. `lines` maps a visit id to its phone line."""
    config = {"configurable": {"lines": lines.__getitem__}, "recursion_limit": 500, "run_name": name}
    return build_graph().invoke({"queue": visit_ids, "fill_waiting": fill_waiting, "results": []}, config)["results"]
