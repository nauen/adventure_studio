"""One ordered set of numeric watches at the same native authoring test point."""
from dataclasses import dataclass
from hashlib import sha256
import re

from .scumm_native_inspection import NativeInspectionPoint, inspection_value_pairs


@dataclass(frozen=True)
class NativeInspectionWatches:
    points: tuple[NativeInspectionPoint, ...]

    def __post_init__(self):
        if not isinstance(self.points, tuple) or not self.points or any(
                not isinstance(point, NativeInspectionPoint) for point in self.points):
            raise ValueError("Mindestens einen Messwert für den Test wählen.")
        if len({point.interaction for point in self.points}) != 1:
            raise ValueError("Die Messwerte müssen zur selben Interaktion gehören.")
        if len({point.variable for point in self.points}) != len(self.points):
            raise ValueError("Jeden Messwert nur einmal auswählen.")
        if len({point.marker for point in self.points}) != len(self.points):
            raise ValueError("Die Messwerte brauchen unterschiedliche Testkennungen.")
        if len({point.pause for point in self.points}) != 1:
            raise ValueError("Die Messwerte brauchen denselben Zeitpunkt zum Anhalten.")

    @classmethod
    def from_selection(cls, interaction, variables, nonce, captions=None, *, pause="after"):
        if not isinstance(nonce, str) or not re.fullmatch(r"[a-z0-9]{12}", nonce):
            raise ValueError("Der Testlauf braucht eine gültige Kennung.")
        return cls(tuple(NativeInspectionPoint(
            interaction, variable, sha256(f"{nonce}:{index}".encode()).hexdigest()[:12],
            captions.get(variable) if captions else None, pause=pause)
            for index, variable in enumerate(variables)))

    @property
    def interaction(self):
        return self.points[0].interaction

    def marker_commands(self, phase, indent, *, cue_symbols=None):
        return "".join(point.marker_commands(phase, indent, cue_symbols=cue_symbols) for point in self.points)

    def phase_commands(self, phase, label, palette, indent, byte_for=None, *, cue_symbols=None):
        # Show Continue at most once, after all reads at the chosen phase.
        return ("".join(point.marker_commands(phase, indent, cue_symbols=cue_symbols)
                        for point in self.points[:-1])
                + self.points[-1].phase_commands(
                    phase, label, palette, indent, byte_for, cue_symbols=cue_symbols))

    def after_commands(self, label, palette, indent, byte_for=None, *, cue_symbols=None):
        return self.phase_commands("after", label, palette, indent, byte_for, cue_symbols=cue_symbols)


def inspection_watch_groups(lines, watches):
    """Match complete snapshots, never combine half of two measurements."""
    points = watches.points
    by_marker = {point.marker: i for i, point in enumerate(points)}
    block = [([], []) for _ in points]
    position = 0
    results = []
    size = len(points)
    for line in lines:
        match = re.search(r"DEBUG: AS-DIAG ([a-z0-9]{12}) (\S+)", line)
        if not match or match[1] not in by_marker:
            continue
        phase, index = divmod(position, size)
        if match[2] != ("before", "after")[phase] or by_marker[match[1]] != index:
            raise ValueError("Die Messpunkte im Testprotokoll stehen nicht in der erwarteten Reihenfolge.")
        block[index][phase].append(line)
        position += 1
        if position == size * 2:
            results.append(tuple((point.variable, *inspection_value_pairs(before + after, point)[0])
                                 for point, (before, after) in zip(points, block, strict=True)))
            block = [([], []) for _ in points]
            position = 0
    if position or not results:
        raise ValueError("Im Protokoll wurde keine vollständige Messung dieses Testspiels gefunden.")
    return tuple(results)
