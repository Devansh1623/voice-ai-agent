"""The phone line. The agents only use say() and hear(), so a real telephony
service (Twilio, Exotel) can replace the simulation without changing them."""


class ScriptedLine:
    """Plays fixed customer inputs. None means the customer stays silent or does not pick up."""

    def __init__(self, inputs: list[str | None], show: bool = True):
        self.inputs = list(inputs)
        self.show = show

    def say(self, text: str):
        if self.show:
            print(f"  Agent:    {text}")

    def hear(self) -> str | None:
        text = self.inputs.pop(0) if self.inputs else None
        if self.show:
            print(f"  Customer: {text if text is not None else '(no answer)'}")
        return text


class TypedLine:
    """You play the customer in the terminal. An empty line means no answer."""

    def say(self, text: str):
        print(f"  Agent:    {text}")

    def hear(self) -> str | None:
        return input("  You:      ").strip() or None
