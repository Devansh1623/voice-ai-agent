import pytest

from app import rules
from app.graph import read_menu_input
from app.llm import Reply


@pytest.mark.parametrize("text", ["There is a burning smell", "Sparks are coming out", "it gave me an electric shock",
                                  "मशीन से जलने की बदबू आ रही है", "jalne ki smell aa rahi hai"])
def test_danger_is_always_urgent(text):
    assert rules.certain_intent(text) == "urgent"


@pytest.mark.parametrize("text", ["जल्दी आना", "पानी (जल) नहीं आ रहा", "It is not cooling", "call me before you come"])
def test_normal_replies_trigger_no_rule(text):
    assert rules.certain_intent(text) is None


def test_stop_calling_and_not_home():
    assert rules.certain_intent("Do not call me again") == "stop_calling"
    assert rules.certain_intent("मुझे फोन मत करना") == "stop_calling"
    assert rules.certain_intent("Actually, I will not be home") == "not_home"


def test_unsure_words_remove_certainty():
    reply = Reply(intent="answer", slots=["S3"], slot_certain=True, agrees=True)
    careful = rules.make_careful("after lunch, maybe", reply)
    assert not careful.slot_certain and careful.agrees is None


def test_menu_input():
    assert [read_menu_input(x) for x in ("1", "2", "3", "7", None, "Do not call me again")] == \
        ["confirm", "cancel", "reschedule", "wrong_key", "no_answer", "stop_calling"]


def test_facts_beat_a_wrong_label():
    reply = Reply(intent="not_home", landmark="Shiv Mandir")
    assert rules.settle_intent("landmark", "Shiv Mandir ke paas", reply).intent == "answer"


def test_model_alone_cannot_cancel():
    assert rules.settle_intent("problem", "hmm", Reply(intent="cancel")).intent == "unclear"
    assert rules.settle_intent("problem", "please cancel it", Reply(intent="cancel")).intent == "cancel"


def test_exact_times():
    assert rules.exact_slots("Then 2 to 4 PM") == ["S3"]
    assert rules.exact_slots("11 baje se 1 baje") == ["S2"]
    assert rules.exact_slots("come at 12") == []
    assert rules.exact_slots("2 to 4 won't work") == []
    assert rules.exact_slots("2 se 4 nahi") == []


def test_invented_other_day_is_dropped():
    made_up = Reply(intent="answer", other_day="2-4 PM")
    fixed = rules.settle_intent("slot", "Then 2 to 4 PM", made_up)
    assert fixed.other_day is None and fixed.slots == ["S3"]
    real = Reply(intent="answer", other_day="Monday")
    assert rules.settle_intent("slot", "come on Monday", real).other_day == "Monday"


def test_place_words_make_a_landmark():
    reply = rules.settle_intent("landmark", "शिव मंदिर के पास", Reply(intent="not_home"))
    assert (reply.intent, reply.landmark) == ("answer", "शिव मंदिर के पास")


def test_wrong_language_keeps_the_customers_words():
    reply = Reply(intent="answer", problem="तापमान नहीं", appliance="फ्रिज")
    fixed = rules.fix_language("It is not cooling", reply)
    assert (fixed.problem, fixed.appliance) == ("It is not cooling", None)
