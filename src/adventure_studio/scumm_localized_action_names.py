"""Emit localized text on a selected native slot without recreating it."""
import re

from .localization import charset_plan, encode_scumm_literal


def localized_action_names(verbs, catalog):
    """Emit only names, using the final, verified export catalog's glyph plan."""
    bound = [verb for verb in verbs if verb.catalog_key is not None]
    if not bound:
        return {}
    if catalog is None:
        raise ValueError(f"Für die Spielaktion „{bound[0].label}“ fehlt der Sprachkatalog.")
    plan = charset_plan(catalog)
    lines = {line.id: dict(line.translations) for line in catalog.lines}
    result = {}
    for verb in bound:
        translations = lines.get(verb.catalog_key, {})
        if translations.get(catalog.source_language) != verb.label:
            raise ValueError(f"Der Sprachkatalog passt nicht zur Spielaktion „{verb.label}“.")
        cases = []
        for lang, value in translations.items():
            if lang == catalog.source_language:
                continue
            code = int.from_bytes(lang.encode("ascii"), "big")
            prefix = "if" if not cases else "else if"
            cases.append(f"{prefix}(GameLanguage == {code}) setVerbName({encode_scumm_literal(value, plan)});")
        fallback = encode_scumm_literal(verb.label, plan)
        cases.append(("else " if cases else "") + f"setVerbName({fallback});")
        result[verb.id] = tuple(cases)
    return result


REFRESH = "ASRefreshActionLabels"


class LocalizedActionSlots:
    """Track only whether a populated native slot still owns its catalog caption."""

    def __init__(self, names, sequences=()):
        from .scumm_verb_presentation import VerbSnapshotStep

        self.names = names
        self.banks = sorted({(verb, step.bank) for sequence in sequences
                             for step in sequence.steps if isinstance(step, VerbSnapshotStep)
                             for verb in step.verbs if verb in names})

    @staticmethod
    def state(verb):
        # 0 = absent; 1 = catalogue caption; 2 = author-assigned name or image.
        return f"ASActionName_{verb}"

    @staticmethod
    def bank(verb, number):
        return f"ASActionNameBank_{verb}_{number}"

    def base(self, verb, fallback):
        if verb not in self.names:
            return (fallback,)
        return (*self.names[verb], f"{self.state(verb)} = 1;")

    def override(self, verb):
        if verb not in self.names:
            return ()
        state = self.state(verb)
        return (f"if({state}) {state} = 2;",)

    def removal(self, eligible):
        return tuple(f"if(action == {verb}) {self.state(verb)} = 0;"
                     for verb in self.names if verb in eligible)

    def snapshot(self, operation, verb, number):
        if (verb, number) not in self.banks:
            return ()
        state, bank = self.state(verb), self.bank(verb, number)
        if operation == "save":
            return (f"if({state}) {{ if(!{bank}) {bank} = {state}; {state} = 0; }}",)
        if operation == "restore":
            return (f"if({bank}) {{ {state} = {bank}; {bank} = 0; "
                    f"if({state} == 1) ResRoom::{REFRESH}({verb}); }}",)
        return (f"{bank} = 0;",)

    def install(self, source, header):
        if not self.names:
            return source, header
        room = "room ResRoom {"
        hook = "    // turn on all the verb for the interface"
        if source.count(hook) != 1 or header.count(room) != 1 or REFRESH in source or REFRESH in header:
            raise ValueError("Unerwarteter Aufbau der mehrsprachigen Aktionsleiste.")
        symbols = (*(self.state(verb) for verb in self.names),
                   *(self.bank(verb, number) for verb, number in self.banks))
        header = header.replace(room, "".join(f"int {s};\n" for s in symbols)
                                + f"{room}\n    script {REFRESH}(int action);", 1)
        lines = [f"    script {REFRESH}(int action) {{"]
        for verb, commands in self.names.items():
            lines.extend((f"        if((!action || action == {verb}) && {self.state(verb)} == 1) {{",
                          f"            setCurrentVerb({verb});",
                          *(f"            {line}" for line in commands),
                          "            redrawVerb();", "        }"))
        lines.append("    }\n")
        source = source.replace(hook, "\n".join(lines) + "\n" + hook, 1)
        return refresh_action_labels_after_language_change(source), header


def refresh_action_labels_after_language_change(source, *, qualified=False):
    """Add the same callback at the explicit pickers, not at toolbar redraws."""
    target = f"ResRoom::{REFRESH}" if qualified else REFRESH
    result, count = re.subn(r"(?m)^( +)GameLanguage = \d+;$",
                            lambda line: f"{line[0]}\n{line[1]}{target}(0);", source)
    if not count:
        raise ValueError("Keine native Sprachwahl für die Aktionsbeschriftung gefunden.")
    return result
