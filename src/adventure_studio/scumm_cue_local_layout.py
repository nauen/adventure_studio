"""Plan the native local slots of one v6 background routine."""
from dataclasses import dataclass

# The pinned v6 compiler accepts local addresses 0x4000 through 0x400F.
LOCAL_BASE = 0x4000
LOCAL_COUNT = 0x10


@dataclass(frozen=True)
class CueLocalLayout:
    inputs: tuple[str, ...]
    temporary_names: tuple[str, ...]
    repeats: bool
    waits_for_cue: bool = False
    awaited: int = 0

    def __post_init__(self):
        if any(not isinstance(value, str) or not value.strip() for value in self.temporary_names):
            raise ValueError("Jeder temporäre Ablaufwert benötigt einen Namen.")
        if len(set(self.temporary_names)) != len(self.temporary_names):
            raise ValueError("Temporäre Werte eines Ablaufs müssen unterschiedliche Namen haben.")
        total = len(self.inputs) + len(self.temporary_names) + int(self.repeats) + int(self.waits_for_cue) + self.awaited
        if total > LOCAL_COUNT:
            raise ValueError(
                f"Der ScummC-v6-Ablauf benötigt {total} lokale Plätze, verfügbar sind {LOCAL_COUNT} "
                "(Eingaben, temporäre Werte, wartender Aufruf, Wartefrist und gegebenenfalls ein Wiederholungszähler).")

    def argument_symbols(self) -> dict[str, str]:
        return {name: f"ASCueInput{i}" for i, name in enumerate(self.inputs)}

    def temporary_symbols(self) -> dict[str, str]:
        return {name: f"ASCueLocal{i}" for i, name in enumerate(self.temporary_names)}

    def declarations(self, indent: str) -> str:
        # Keep names out of compiler syntax. ScummVM clears unused argument
        # positions at native script start; no simulated global initialization.
        labels = list(self.temporary_symbols().values())
        labels.extend(awaited_symbol(index) for index in range(self.awaited))
        if self.waits_for_cue:
            labels.append("ASCueWaitLeft")
        return "".join(f"{indent}int {label};\n" for label in labels)

    def repeat_address(self) -> int | None:
        return LOCAL_BASE + len(self.inputs) + len(self.temporary_names) + int(self.waits_for_cue) + self.awaited if self.repeats else None


def awaited_symbol(index):
    return f"ASAwaitLocal{index}"


@dataclass(frozen=True)
class CueTemporaryValue:
    """One local integer operation in the actual frame of a named cue."""
    name: str
    operation: str
    value: int | str

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name or self.name.strip() != self.name:
            raise ValueError("Bitte einen Namen für den temporären Ablaufwert wählen.")
        if self.operation in ("set", "add"):
            if type(self.value) is not int or not -32768 <= self.value <= 32767:
                raise ValueError("Der vorzeichenbehaftete v6-Operand benötigt eine ganze Zahl.")
        elif self.operation in ("start-value", "publish"):
            if not isinstance(self.value, str):
                raise ValueError("Bitte einen Spielwert für den temporären Ablaufwert wählen.")
        else:
            raise ValueError("Unbekannte Aktion für einen temporären Ablaufwert.")

    def scummc(self, name, inputs, global_symbol):
        if self.operation == "set":
            return f"{name} = {self.value};"
        if self.operation == "add":
            return f"{name} += {self.value};"
        if self.operation == "start-value":
            return f"{name} = {inputs[self.value]};"
        return f"{global_symbol(self.value)} = {name};"


CUE_TEMPORARY_LABELS = {
    "Temporären Ablaufwert setzen": "set",
    "Temporären Ablaufwert ändern": "add",
    "Startwert in temporären Ablaufwert übernehmen": "start-value",
    "Temporären Ablaufwert als Spielwert speichern": "publish",
}
