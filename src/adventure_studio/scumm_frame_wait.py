"""Native scheduler and message control steps in classic SCUMM v6."""
from dataclasses import dataclass


FRAME_WAIT_KIND = "Spielbilder warten"


@dataclass(frozen=True)
class WaitScriptUpdates:
    frames: int

    def __post_init__(self):
        # The opcode assigns the operand to the VM slot's uint16 counter.
        # Zero is immediate; even a signed pushWord retains all 16 bits.
        if type(self.frames) is not int or not 0 <= self.frames <= 65535:
            raise ValueError("Spielbilder brauchen eine ganze Zahl von 0 bis 65535.")

    def scummc(self):
        return f"breakXTimes({self.frames});"


DIALOGUE_WAIT_KIND = "Auf laufenden Dialog oder Meldung warten"


@dataclass(frozen=True)
class WaitForActiveMessage:
    def scummc(self):
        return "waitForMessage();"


DIALOGUE_STOP_KIND = "Laufenden Dialog oder Meldung beenden"


@dataclass(frozen=True)
class StopActiveMessage:
    def scummc(self):
        return "stopTalking();"
