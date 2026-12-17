#!/usr/bin/env python3
"""Build a filterable Studio crosswalk from pinned ScummC sources and evidence."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "docs" / "scumm-v6-reference"
COLUMNS = ("ID", "Art", "Bereich", "ScummC-Name", "Tabellenvarianten",
           "Stand", "Studio-Zugang", "Speichern/Export", "Noch offen", "Quelle", "Nachweise", "2-V6-Prüffeld", "Implementiert", "Grundfunktion getestet")
OUTSIDE_V6 = "Nicht im v6-Ziel"
REVIEWED = ("Abgenommen", "Teilbelegt", "Prüfbedarf", OUTSIDE_V6)
AUTHOR_TASKS = (
    "V6-01 Spieloberfläche und Spielmenü",
    "V6-02 Figuren, Kamera und Szenen",
    "V6-03 Dialog, Text und Hinweise",
    "V6-04 Räume, Grafik und Laufwege",
    "V6-05 Objekte, Inventar und Rätsellogik",
    "V6-06 Ton und Musik",
    "V6-07 Import, Werkzeuge, Export und Diagnose",
)
AREA_FIELDS = {
    "Spieloberfläche und Spielmenü": 1,
    "Spieloberfläche": 1,
    "Figuren und Animation": 2,
    "Figuren und Inszenierung": 2,
    "Figuren": 2,
    "Kamera und Szenen": 2,
    "Dialog und Sprache": 3,
    "Text und Schrift": 3,
    "Text und Dialog": 3,
    "Dialog und Ton": 3,
    "Text und Ton": 3,
    "Räume und Grafik": 4,
    "Räume, Grafik und Laufwege": 4,
    "Räume und Laufwege": 4,
    "Grafik und Palette": 4,
    "Figuren, Objekte und Animation": 5,
    "Objekte und Inventar": 5,
    "Objekte und Rätsel": 5,
    "Spielablauf": 5,
    "Ton und Musik": 6,
    "Ton, Sprache und Musik": 6,
    "Musik und Stimme": 6,
    "Kompilieren und Export": 7,
    "Werkzeugkette": 7,
}
FIELD_OVERRIDES = {
    "builtin:cursorOff": 1,
    "builtin:cursorOn": 1,
    "builtin:dbgPrint": 7,
    "builtin:dbgPrintAt": 7,
    "builtin:dbgPrintBegin": 7,
    "builtin:dbgPrintCenter": 7,
    "builtin:dbgPrintClipped": 7,
    "builtin:dbgPrintColor": 7,
    "builtin:dbgPrintEnd": 7,
    "builtin:dbgPrintLeft": 7,
    "builtin:dbgPrintMumble": 7,
    "builtin:dbgPrintOverhead": 7,
    "builtin:fadeIn": 4,
    "builtin:fadeOut": 4,
    "builtin:getKeyState": 1,
    "builtin:getVerbAt": 1,
    "builtin:getVerbX": 1,
    "builtin:getVerbY": 1,
    "builtin:grabCursor": 1,
    "builtin:initVerb": 1,
    "builtin:killVerb": 1,
    "builtin:redrawVerb": 1,
    "builtin:roomPalManipulate": 4,
    "builtin:saveSound": 6,
    "builtin:screenEffect": 4,
    "builtin:setCurrentVerb": 1,
    "builtin:setRoomScroll": 4,
    "builtin:setScreen": 4,
    "builtin:setShakeOff": 4,
    "builtin:setShakeOn": 4,
    "builtin:setVerbBackColor": 1,
    "builtin:setVerbColor": 1,
    "builtin:setVerbDimColor": 1,
    "builtin:setVerbHiColor": 1,
    "builtin:setVerbImage": 1,
    "builtin:setVerbKey": 1,
    "builtin:setVerbName": 1,
    "builtin:setVerbNameString": 1,
    "builtin:setVerbObject": 1,
    "builtin:setVerbOff": 1,
    "builtin:setVerbOn": 1,
    "builtin:setVerbXY": 1,
    "builtin:shutdown": 1,
    "builtin:softCursorOff": 1,
    "builtin:softCursorOn": 1,
    "builtin:softUserPutOff": 1,
    "builtin:softUserPutOn": 1,
    "builtin:startMusic": 6,
    "builtin:startSound": 6,
    "builtin:stopMusic": 6,
    "builtin:trace": 7,
    "builtin:userPutOff": 1,
    "builtin:userPutOn": 1,
    "builtin:verbCenter": 1,
    "builtin:verbDim": 1,
    "resource:gamewide-action-feedback": 1,
}


def acceptance_field(identifier, kind, area):
    if kind == "Grammatik-Index":
        return "Quellenindex"
    if kind == "Werkzeug":
        return AUTHOR_TASKS[6]
    number = FIELD_OVERRIDES.get(identifier, AREA_FIELDS.get(area))
    if number is None:
        raise ValueError(f"V6-Prüffeld fehlt: {identifier} ({area})")
    return AUTHOR_TASKS[number - 1]


def area(name):
    name = name.lower()
    for words, label in (
        (("camera", "cutscene", "override"), "Kamera und Szenen"),
        (("sound", "music", "imuse", "talk", "say", "print", "charset", "subtitle", "voice"), "Text und Ton"),
        (("actor", "costume", "anim"), "Figuren und Animation"),
        (("box", "room", "shake", "fade", "palette", "color"), "Räume und Grafik"),
        (("object", "verb", "inventory", "pickup"), "Objekte und Inventar"),
        (("script", "array", "var", "wait", "timer"), "Spielablauf"),
    ):
        if any(word in name for word in words):
            return label
    return "Noch einzuordnen"


def baseline_status(kind, state, entry):
    """Report the documented basic path, not completeness of variants."""
    if kind == "Grammatik-Index":
        return "—", "—"
    if state == OUTSIDE_V6:
        return "Nicht im Ziel", "Nicht im Ziel"
    implemented, tested = ("Ja", "Ja") if state in ("Abgenommen", "Teilbelegt") else ("Unklar", "Nicht belegt")
    return entry.get("implementiert", implemented), entry.get("grundfunktion_getestet", tested)


def rows(inventory, evidence):
    if (inventory["schema_version"] != 1 or evidence["schema_version"] != 1
            or evidence["upstream_commit"] != inventory["upstream_commit"]):
        raise ValueError("ScummC-Inventur und Nachweise verwenden nicht dieselbe Quellrevision")
    root = f'{inventory["upstream_repository"]}/blob/{inventory["upstream_commit"]}'
    variants = {}
    for table in ("scc_func_v6_v7", "scc_func_v6_only"):
        for record in inventory["builtin_tables"][table]:
            name = record["name"]
            variants.setdefault(name, []).append(
                f'{table}: {record["opcode"]}, Args-Feld {record["declared_args"]}')
    seeds = []
    for name in sorted(variants, key=str.casefold):
        seeds.append(("builtin", name, area(name), " / ".join(variants[name]), root + "/scc_func.h"))
    for name in sorted({n for group in inventory["tool_groups"].values() for n in group}):
        seeds.append(("tool", name, "Werkzeugkette", "", root + "/Makefile.defs"))
    grammar = set(inventory["compiler_grammar_rule_index"])
    for name in sorted(grammar):
        seeds.append(("grammar", name, "Sprache und Ressourcen", "", root + "/scc_parse.y"))

    audited = dict(evidence["eintraege"])
    for key, entry in sorted(evidence.get("ressourcen", {}).items()):
        if not entry.get("anzeige") or not entry.get("regeln") or set(entry["regeln"]) - grammar:
            raise ValueError(f"Ressource {key} braucht eine belegte Grammatikregel und eine Bezeichnung")
        identifier = "resource:" + key
        if identifier in audited:
            raise ValueError(f"Doppelte Ressourcenkennzeichnung: {identifier}")
        audited[identifier] = entry
        seeds.append(("resource", key, "Sprache und Ressourcen", ", ".join(entry["regeln"]), root + "/scc_parse.y"))
    unknown = audited.keys() - {f"{kind}:{name}" for kind, name, *_ in seeds if kind != "grammar"}
    if unknown:
        raise ValueError("Unbekannte oder nicht direkt prüfbare Studio-Zeilen: " + ", ".join(sorted(unknown)))
    kinds = {"builtin": "Compiler-Builtin", "tool": "Werkzeug", "grammar": "Grammatik-Index",
             "resource": "Ressource"}
    result = []
    for kind, name, default_area, signatures, default_source in seeds:
        key = f"{kind}:{name}"
        entry = audited.get(key, {})
        reviewed = key in audited
        default_state = "Quellenindex" if kind == "grammar" else "Nicht geprüft"
        state = entry.get("status", default_state)
        studio, export, gap = (entry.get(field, "") for field in ("studio", "export", "offen"))
        links = entry.get("belege", [])
        if reviewed:
            if state not in REVIEWED or not entry.get("quelle"):
                raise ValueError(f"Status oder Quelle fehlt: {key}")
            if state in ("Abgenommen", "Teilbelegt") and not (studio and export and links):
                raise ValueError(f"Studio-Pfad, Ergebnis und Nachweis erforderlich: {key}")
            if state == "Abgenommen" and gap:
                raise ValueError(f"Abgenommene Zeile enthält noch eine Restlücke: {key}")
            if state == OUTSIDE_V6:
                if not export or not links:
                    raise ValueError(f"Belegte Zielgrenze erforderlich: {key}")
                if studio or gap:
                    raise ValueError(f"Eine Zielgrenze kann keinen Studio-Nachweis oder eine Restlücke behaupten: {key}")
            if state in ("Teilbelegt", "Prüfbedarf") and not gap:
                raise ValueError(f"Restlücke oder Prüfauftrag fehlt: {key}")
        result.append(dict(zip(COLUMNS, (
            key, kinds[kind], entry.get("bereich", default_area), entry.get("anzeige", name), signatures, state,
            studio, export, gap, entry.get("quelle", default_source), " ".join(links),
            acceptance_field(key, kinds[kind], entry.get("bereich", default_area)),
            *baseline_status(kinds[kind], state, entry),
        ))))
    return result


def csv_text(all_rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(all_rows)
    return out.getvalue()


def markdown_text(all_rows):
    types = ("Compiler-Builtin", "Werkzeug", "Ressource", "Grammatik-Index")
    states = ("Abgenommen", "Teilbelegt", "Prüfbedarf", OUTSIDE_V6, "Nicht geprüft", "Quellenindex")
    lines = [
        "# ScummC v6 im Studio: Abgleich",
        "",
        "**[Vollständige Liste öffnen (CSV)](scummc-studio-abgleich.csv).** Nach Art, Bereich oder Stand filtern.",
        "Für die Werkzeuge zeigt der [Vergleich nach Autorenaufgabe](SCUMMC_WERKZEUGE.md) direkt, "
        "was ScummC liefert, im Studio funktioniert oder noch nicht belegt ist. "
        "Hier stehen der Überblick und die bereits zugeordneten Fähigkeiten.",
        "",
        "| Art | Erfasst | Abgenommen | Teilbelegt | Prüfbedarf | Nicht im v6-Ziel | Nicht geprüft | Nur Quellenindex |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for kind in types:
        counts = Counter(row["Stand"] for row in all_rows if row["Art"] == kind)
        lines.append("| " + " | ".join([kind, str(sum(counts.values())),
                                        *(str(counts[state]) for state in states)]) + " |")
    lines.extend([
        "", "Das sind **Zuordnungen**, keine Produktprozente. Eine Zeile kann Varianten haben; "
        "ein Werkzeug steht für mehrere Optionen. Parserregeln sind ein Quellenindex, keine "
        "einzeln abnehmbaren Funktionen. Die konkreten Ressourcenzeilen ergänzen ihn schrittweise; sie sind noch kein vollständiges Ressourceninventar. SCUMM v7 ist nicht Teil dieses Abgleichs.",
        "", "**Abgenommen:** Studio-Zugang, gespeichertes/exportiertes Ergebnis und "
        "Nachweis für den gesamten ausgewiesenen v6-Umfang. **Teilbelegt:** ein konkreter "
        "Teil funktioniert. **Prüfbedarf:** bekannte unbelegte Stelle. **Nicht im v6-Ziel:** "
        "die behauptete Funktion ist im klassischen v6-Zielinterpreter nicht verfügbar; "
        "der Eintrag bleibt mit Beleg sichtbar und zählt nicht als Studio-Lücke. **Nicht geprüft:** "
        "noch keine Aussage, ob sie fehlt.",
        "", "**Implementiert** und **Grundfunktion getestet** beziehen sich auf den dokumentierten Grundpfad, nicht auf alle Varianten. Ein vorhandener Studio-Beleg mit Funktionsnachweis zählt auch bei einem alten Detailstand „Teilbelegt“. „Unklar“ oder „Nicht belegt“ ist kein bestätigter Defekt. Ergänzungen sind keine weiteren Abnahmebedingungen.",
        "", "## Funktionen nach Autorenaufgabe",
        "", "Eine Zeile kann mehrere ScummC-Namen bündeln, wenn Studio-Weg, Nachweis und Rest identisch sind. "
        "In der CSV steht jede Funktion einzeln mit filterbarem 2-V6-Prüffeld. Grammatikregeln bleiben dort als Quellenindex getrennt.",
    ])
    groups = {title: [] for title in AUTHOR_TASKS}
    for row in all_rows:
        if row["Art"] != "Grammatik-Index":
            groups[row["2-V6-Prüffeld"]].append(row)
    for title, group in groups.items():
        if not group:
            continue
        lines.extend([
            "", f"### {title}",
            "", "| ScummC | Implementiert | Grundfunktion getestet | Studio-Zugang | Speichern/Export und Nachweis | Ergänzungen / Detailgrenzen |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        summaries = {}
        for row in group:
            key = tuple(row[field] for field in ("Implementiert", "Grundfunktion getestet", "Studio-Zugang", "Speichern/Export", "Noch offen", "Nachweise"))
            summaries.setdefault(key, []).append(f'[{row["ScummC-Name"]}]({row["Quelle"]})')
        for (implemented, tested, studio, export, gap, evidence), names in summaries.items():
            links = " ".join(f"[{i}]({link})" for i, link in enumerate(evidence.split(), 1))
            outcome = " ".join(x for x in (export, links) if x)
            lines.append("| " + " | ".join([", ".join(names), implemented, tested, studio or "—",
                                            outcome or "—", gap or "—"]) + " |")
    lines.extend([
        "", "## Wie wir damit fertig werden",
        "", "Die [Roadmap](../roadmap.md) liefert zuerst durchgehende Autorenabläufe. "
        "Die [Referenzspiele](../REFERENCE_ADVENTURES.md) prüfen das Zusammenspiel; "
        "kleine gezielte Tests decken Funktionen außerhalb dieser Spiele ab. Ein Werkzeug im "
        "regulären visuellen Studio kann mehrere Einträge abdecken. "
        "Jeder Eintrag behält trotzdem seine eigene Zuordnung und seinen Nachweis.",
        "", "Der [Abnahmevertrag](SCUMMC_COVERAGE.md) definiert den v6-Umfang. "
        "Die [Studio-Funktionsmatrix](../SCUMM_V6_CAPABILITIES.md) bleibt der technische "
        "Detailkatalog. Den [Produktfortschritt](../PROJECT_STATUS.md#produktphasen--abnahmestand) "
        "messen wir getrennt.",
        "", "Generiert mit python scripts/render_scummc_studio_crosswalk.py. "
        "Belege in scummc-studio-evidence.json pflegen, nicht in dieser Ansicht.",
    ])
    return "\n".join(lines) + "\n"


def render(reference=REFERENCE):
    inventory = json.loads((reference / "scummc-surface.json").read_text(encoding="utf-8"))
    evidence = json.loads((reference / "scummc-studio-evidence.json").read_text(encoding="utf-8"))
    data = rows(inventory, evidence)
    return {"scummc-studio-abgleich.csv": csv_text(data),
            "SCUMMC_ABGLEICH.md": markdown_text(data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated views are stale")
    args = parser.parse_args()
    for name, content in render().items():
        path = REFERENCE / name
        if args.check:
            if not path.exists() or path.read_bytes() != content.encode("utf-8"):
                parser.exit(1, f"Veralteter ScummC-Abgleich: {name}\n")
        else:
            path.write_bytes(content.encode("utf-8"))


if __name__ == "__main__":
    main()
