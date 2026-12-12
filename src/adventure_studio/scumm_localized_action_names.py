"""Emit localized text on a selected native slot without recreating it."""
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
