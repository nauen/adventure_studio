"""Preserve an authored text action's key when rebuilding a native bitmap slot."""
from dataclasses import dataclass

from .scumm_action_room_image import RoomActionImageStep
from .scumm_verb_presentation import VerbSnapshotStep


@dataclass(frozen=True)
class TextLayoutSlots:
    verbs: tuple[str, ...] = ()
    banks: tuple[tuple[str, int], ...] = ()

    @classmethod
    def for_project(cls, verbs, sequences):
        """Unchanged projects and centered actions that never show an icon need no state."""
        centered = {verb.id for verb in verbs if verb.centered}
        images = {step.verb for seq in sequences for step in seq.steps
                  if isinstance(step, RoomActionImageStep) and step.object_id is not None}
        affected = centered & images
        banks = {(verb, step.bank) for seq in sequences for step in seq.steps
                 if isinstance(step, VerbSnapshotStep) for verb in step.verbs if verb in affected}
        return cls(tuple(sorted(affected)), tuple(sorted(banks)))

    @staticmethod
    def active(verb):
        # Zero is missing; a native key of zero (no shortcut) is encoded as one.
        return f"ASLayoutKey_{verb}"

    @staticmethod
    def saved(verb, bank):
        return f"ASLayoutBank_{verb}_{bank}"

    def declarations(self):
        names = [*(self.active(verb) for verb in self.verbs),
                 *(self.saved(verb, bank) for verb, bank in self.banks)]
        return "".join(f"\nint {name};" for name in names)

    def publish(self, verb, key):
        return (f"{self.active(verb)} = {(key or 0) + 1};",) if verb in self.verbs else ()

    def update_key(self, verb, key):
        if verb not in self.verbs:
            return ()
        return (f"if({self.active(verb)}) {self.active(verb)} = {key + 1};",)

    def removal(self, eligible):
        return tuple(f"if(action == {verb}) {self.active(verb)} = 0;"
                     for verb in self.verbs if verb in eligible)

    def snapshot(self, operation, verb, bank):
        """Mirror the key associated with the native active/saved slot."""
        if verb not in self.verbs or (verb, bank) not in self.banks:
            return ()
        active, saved = self.active(verb), self.saved(verb, bank)
        if operation == "save":
            return (f"if({active}) {{ if(!{saved}) {saved} = {active}; {active} = 0; }}",)
        if operation == "restore":
            return (f"if({saved}) {{ {active} = {saved}; {saved} = 0; }}",)
        return (f"{saved} = 0;",)

    def before_image(self, verb):
        """Native initVerb clears center, including when a prior text label centered the slot."""
        if verb not in self.verbs:
            return ()
        return ("initVerb();", "setVerbColor(VERB_COLOR);", "setVerbHiColor(VERB_HI_COLOR);",
                "setVerbDimColor(VERB_DIM_COLOR);", f"setVerbKey({self.active(verb)}-1);")
