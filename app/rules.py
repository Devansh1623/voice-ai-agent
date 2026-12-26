"""Fixed word checks that run on every reply, before the model.

A model can miss a danger word or sound too sure. These rules can only make the
system more careful: they never confirm a visit.
"""
import re

URGENT = re.compile(
    r"burning smell|smell(s|ing)? (of |like )?(something )?burn|burnt smell|smok(e|ing)|spark|electric shock|"
    r"shock lag|caught fire|on fire|gas (smell|leak)|smell of gas|jalne ki|jal rah|dhua|dhuan|chingari|current lag|"
    r"जलने की|जल रह|धुआ|चिंगारी|करंट|गैस की (बदबू|गंध)", re.I)
STOP_CALLING = re.compile(
    r"(do not|don'?t|stop|never) call|call mat|phone mat|(फोन|कॉल) मत|(फोन|कॉल) न(हीं)? कर", re.I)
UNSURE = re.compile(r"\b(maybe|perhaps|sometime|not sure|shayad|pata nahi)\b|शायद|पता नहीं", re.I)
NOT_HOME = re.compile(
    r"(not|won'?t) be (at )?home|not at home|ghar (pe|par) nahi|घर (पर|पे) नहीं", re.I)


def certain_intent(text: str) -> str | None:
    """The intent, when the words alone settle it. Danger is checked first."""
    if URGENT.search(text):
        return "urgent"
    if STOP_CALLING.search(text):
        return "stop_calling"
    if NOT_HOME.search(text):
        return "not_home"
    return None


CANCEL = re.compile(r"\bcancel|(do not|don'?t|no longer) (need|want)|nahi chahiye|रद्द|कैंसल|नहीं चाहिए", re.I)


OTHER_DAY = re.compile(
    r"(mon|tues|wednes|thurs|fri|satur|sun)day|(another|other|different|some other) day|day after|next week|"
    r"\b(som|mangal|budh|guru|shukr|shani|ravi)[vw]aa?r|parso|(kisi|koi) aur din|agle hafte|"
    r"सोमवार|मंगलवार|बुधवार|गुरुवार|शुक्रवार|शनिवार|रविवार|परसों|और दिन|अगले हफ्ते", re.I)
HINDI_SCRIPT = re.compile(r"[\u0900-\u097F]")
PLACE = re.compile(r"\b(near|opposite|behind|beside|next to|in front of|ke paas|ke saamne|ke samne|ke piche)\b|"
                   r"के (पास|सामने|पीछे|बगल)", re.I)


def exact_slots(text: str) -> list[str]:
    """Slots named by their hours, such as "2 to 4 PM" or "11 se 1"."""
    if re.search(r"\bnot\b|n't\b|cannot|nahi|नहीं", text, re.I):   # "2 to 4 won't work" is not a choice
        return []
    hour, to = r"\s*(?:am|pm|baje|बजे)?", r"\s*(?:to|-|se|से)\s*"
    pairs = {"S1": (9, 11), "S2": (11, 1), "S3": (2, 4), "S4": (4, 6)}
    return [slot for slot, (a, b) in pairs.items() if re.search(rf"(?<!\d){a}{hour}{to}{b}(?!\d)", text, re.I)]


def fix_language(text: str, reply):
    """The problem and appliance should be in English. If not, keep the customer's own words."""
    if HINDI_SCRIPT.search(text):
        reply.language = "hi"
    if reply.problem and HINDI_SCRIPT.search(reply.problem):
        reply.problem = text
    if reply.appliance and HINDI_SCRIPT.search(reply.appliance):
        reply.appliance = None      # the visit already says which appliance
    return reply


def settle_intent(topic: str, text: str, reply):
    """Facts beat labels. The model alone can never cancel a visit or free a slot.

    A small model often extracts the right fact but adds a wrong label such as "not_home".
    """
    if not OTHER_DAY.search(text):
        reply.other_day = None      # the model invented it
    if topic == "landmark" and not reply.landmark and PLACE.search(text):
        reply.landmark = text
    exact = exact_slots(text)
    if topic == "slot" and len(exact) == 1:   # stated hours beat the model
        reply.slots, reply.slot_certain = exact, True
    if reply.intent not in ("not_home", "cancel", "stop_calling", "unclear"):
        return reply
    if reply.intent == "cancel" and CANCEL.search(text):
        return reply
    has_time = bool(reply.slots or reply.other_day) or reply.agrees is not None
    found = {"problem": reply.problem, "landmark": reply.landmark, "slot": has_time}[topic]
    reply.intent = "answer" if found else "question" if "?" in text else "unclear"
    return reply


def make_careful(text: str, reply):
    """If the customer sounds unsure, do not let the model treat it as a firm yes."""
    if UNSURE.search(text):
        reply.slot_certain = False
        reply.agrees = None
    return reply
