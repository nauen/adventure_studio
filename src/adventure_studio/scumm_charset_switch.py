"""Switch the native defaults for subsequent foreground text."""
from dataclasses import dataclass

TEXT_CHARSET_LABELS = {
    "alternate": "Alternative Spielschrift verwenden",
    "standard": "Standard-Spielschrift verwenden",
}
_SYMBOLS = {"standard": "chtest", "alternate": "ASAlternateCharset"}


@dataclass(frozen=True)
class TextCharsetStep:
    choice: str

    def __post_init__(self):
        if self.choice not in _SYMBOLS:
            raise ValueError("Eine bekannte Spielschrift wählen.")

    def scummc(self):
        return f"initCharset(ResRoom::{_SYMBOLS[self.choice]});"


def install_charset_switch(source, header, *, alternate_filename=None):
    """Declare only requested resources; do not touch the native dialog font."""
    marker = "room ResRoom {"
    if source.count(marker) != 1 or header.count(marker) != 1 or "ASAlternateCharset" in source + header:
        raise ValueError("Die native Spielvorlage bietet keinen eindeutigen Zeichensatz-Anschlusspunkt.")
    header = header.replace(marker, marker + "\n    chset chtest;", 1)
    if alternate_filename:
        header = header.replace(marker, marker + "\n    chset ASAlternateCharset;", 1)
        source = source.replace(marker, marker + f'\n    chset ASAlternateCharset = "{alternate_filename}";', 1)
    return source, header
