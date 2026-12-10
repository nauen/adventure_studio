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

    def __post_init__(self):
        if any(not isinstance(value, str) or not value.strip() for value in self.temporary_names):
            raise ValueError("Jeder temporäre Ablaufwert benötigt einen Namen.")
        if len(set(self.temporary_names)) != len(self.temporary_names):
            raise ValueError("Temporäre Werte eines Ablaufs müssen unterschiedliche Namen haben.")
        total = len(self.inputs) + len(self.temporary_names) + int(self.repeats)
        if total > LOCAL_COUNT:
            raise ValueError(
                f"Der ScummC-v6-Ablauf benötigt {total} lokale Plätze, verfügbar sind {LOCAL_COUNT} "
                "(Eingaben, temporäre Werte und gegebenenfalls ein Wiederholungszähler).")

    def argument_symbols(self) -> dict[str, str]:
        return {name: f"ASCueInput{i}" for i, name in enumerate(self.inputs)}

    def temporary_symbols(self) -> dict[str, str]:
        return {name: f"ASCueLocal{i}" for i, name in enumerate(self.temporary_names)}

    def declarations(self, indent: str) -> str:
        # Keep names out of compiler syntax. ScummVM clears unused argument
        # positions at native script start; no simulated global initialization.
        return "".join(f"{indent}int {label};\n" for label in self.temporary_symbols().values())

    def repeat_address(self) -> int | None:
        return LOCAL_BASE + len(self.inputs) + len(self.temporary_names) if self.repeats else None
