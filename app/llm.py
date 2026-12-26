"""Model calls through LangChain: read a customer reply, and answer from the FAQ."""
import json
from functools import lru_cache
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from app import config


class Reply(BaseModel):
    """What one customer reply means. This is the JSON saved in MongoDB."""
    language: Literal["en", "hi"] = "en"
    appliance: str | None = Field(None, description="Appliance named by the customer, in English")
    problem: str | None = Field(None, description="Appliance fault, short, in English")
    landmark: str | None = Field(None, description="Place near the home")
    slots: list[Literal["S1", "S2", "S3", "S4"]] = Field(default_factory=list, description="Every slot that fits")
    slot_certain: bool = Field(False, description="True only if the customer clearly chose one time")
    agrees: bool | None = Field(None, description="True for yes, False for no, null if neither")
    other_day: str | None = Field(None, description="Set if they want a day other than tomorrow")
    question: str | None = Field(None, description="The customer's question, in English")
    # Last on purpose: a small model classifies better after it has written down the facts.
    intent: Literal["answer", "question", "not_home", "cancel", "stop_calling", "urgent", "unclear"]


class FaqPick(BaseModel):
    asks_for: str = Field(description="What the customer wants to know, in a few English words")
    entry: int = Field(description="Number of the FAQ entry that answers it, or 0 if none does")


READ_RULES = """You read one reply from a phone call about a home appliance repair visit tomorrow.
The reply may be in English, Hindi or Hinglish. Fill the JSON. Do not guess: use null when something is not said.

Slots: S1 = 9-11 AM, S2 = 11 AM-1 PM, S3 = 2-4 PM, S4 = 4-6 PM.
"After lunch" or "dopahar ke baad" fits S3 and S4. "Morning" or "subah" fits S1 and S2. "Shaam" fits S4.

intent:
- answer: replies to what the agent asked. This is the usual case
- question: asks the agent something (price, warranty, payment)
- not_home: says they will be away from home
- cancel: does not want the visit
- stop_calling: does not want calls
- urgent: danger such as a burning smell, smoke, sparks or electric shock
- unclear: cannot be understood"""


@lru_cache
def read_prompt() -> ChatPromptTemplate:
    """Rules, then the fine-tuning samples as worked examples, then the new reply."""
    lines = (config.ROOT / "finetune/samples.jsonl").read_text(encoding="utf-8").splitlines()
    examples = []
    for line in lines:
        _, user, assistant = json.loads(line)["messages"]
        examples += [HumanMessage(user["content"]), AIMessage(assistant["content"])]
    return ChatPromptTemplate.from_messages(
        [SystemMessage(READ_RULES), *examples, ("human", "Agent: {asked}\nCustomer: {reply}")])


FAQ_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Pick the FAQ entry that answers the customer's question. If no entry answers exactly that, pick 0.
The visit charge is not the repair cost. The price of one service is not the price of another service or part."""),
    ("human", "1. What is the visit charge? The charge is Rs 299.\n"
              "2. What does washing machine drum cleaning cost? It costs Rs 449.\n\n"
              "Customer: What will it cost to fix my fridge?"),
    ("ai", '{{"asks_for": "cost of fixing the fridge", "entry": 0}}'),
    ("human", "1. When do technicians visit? Between 9 AM and 6 PM.\n2. What is the visit charge? The charge is Rs 299.\n\n"
              "Customer: Technician ke aane ka kitna lagega?"),
    ("ai", '{{"asks_for": "charge for the technician to come", "entry": 2}}'),
    ("human", "1. When do technicians visit? Between 9 AM and 6 PM.\n2. What is the visit charge? The charge is Rs 299.\n\n"
              "Customer: Can someone come at 10 in the morning?"),
    ("ai", '{{"asks_for": "whether 10 AM is possible", "entry": 1}}'),
    ("human", "{entries}\n\nCustomer: {question}"),
])


@lru_cache
def chat_model():
    if config.LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=config.GEMINI_MODEL, google_api_key=config.GEMINI_API_KEY, temperature=0)
    from langchain_ollama import ChatOllama
    return ChatOllama(model=config.OLLAMA_MODEL, temperature=0, num_ctx=4096, keep_alive="15m")


@lru_cache
def embedding_model():
    if config.LLM_PROVIDER == "gemini":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        return GoogleGenerativeAIEmbeddings(model=config.GEMINI_EMBED_MODEL, google_api_key=config.GEMINI_API_KEY)
    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(model=config.OLLAMA_EMBED_MODEL)


def read_reply(asked: str, reply: str) -> Reply:
    chain = read_prompt() | chat_model().with_structured_output(Reply)
    return chain.invoke({"asked": asked, "reply": reply}, {"run_name": "read_reply"})


def pick_entry(faq: list[str], question: str) -> int:
    """Index of the FAQ entry that answers the question, or -1."""
    chain = FAQ_PROMPT | chat_model().with_structured_output(FaqPick)
    entries = "\n".join(f"{n}. {text}" for n, text in enumerate(faq, 1))
    entry = chain.invoke({"entries": entries, "question": question}, {"run_name": "pick_faq_entry"}).entry
    return entry - 1 if 1 <= entry <= len(faq) else -1
