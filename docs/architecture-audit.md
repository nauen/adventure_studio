# Architektur-Audit: generischer Adventure-Kern vs. Demo-Adapter

Stand: 2026-11-07. **Read-only-Quellcodeprüfung**, keine Migration und kein
Refactoring durchgeführt. Ziel: Rückbauten wegen temporärer
Demo-Grenzen verhindern, ohne eine große hypothetische Engine zu bauen.

## Untersuchte Primärquellen

| Datei | Blob-SHA | Beobachteter Verantwortungsbereich |
| --- | --- | --- |
| [`story.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/story.py) | `40c986ee055aa0074e1bada9dcd61f0ef3142ca3` | fachliche Story-Entitäten, Validierung und Solver |
| [`story_document.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/story_document.py) | `70eb1721e050b0779e02c606765e315899bd0682` | Story-JSON v1–v4, Parse/Kanonisierung |
| [`scumm_assets.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/scumm_assets.py) | `4a99e588a11d357290ce6206bd4fb5026c5cba0` | RoomAsset, Hotspots, ScummC-Quelltext und BMP-Export |
| [`scumm_project.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/scumm_project.py) | `a4d74a2b342a23df0f2ac7d70c5f8b95c29d37c6` | GameDocument-JSON v1 und Room-Export |
| [`story_to_scumm.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/story_to_scumm.py) | `8db321f3d9515460cd1c6e273d9e015e37804d78` | begrenzter Story-zu-RoomAsset-Adapter |
| [`studio_service.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/studio_service.py) | `e8c9bab4e328948914738583a691d8027a1a8bd0` | Editierfassade, Vorschlag und Exportwarnung |
| [`targets.py`](https://github.com/nauen/adventure_studio/blob/main/src/adventure_studio/targets.py) | `263b4620bd256f3ed629cef95451d89cb25a82dd` | Raumgeometrie und Target-Konfiguration |

## 1. Was architektonisch bereits gut gelöst ist

- `Story` verwendet immutable Dataclasses und stabile IDs. Beziehungen
  werden vor Änderungen validiert.
- `story_changes.py` kapselt atomare Änderungsoperationen und Berichte;
  der Editor manipuliert nicht frei generierten SCUMM-Quelltext.
- `story_document.py` akzeptiert explizit Story-Formatversionen 1–4.
  Bestehende Dokumente sind daher nicht einfach unversionierter JSON-Text.
- `RoomAsset` und `GameDocument` trennen indizierte Ressourcenwerte
  von ScummC-Quelltext und Binärdateien.
- Feste Demo-Grenzen schlagen sichtbar mit `ValueError` fehl; bislang
  werden nicht unterstützte Narrative nicht stillschweigend exportiert.
- In `targets.py` heißt es ausdrücklich, dass nicht nachgewiesene
  SCUMM-Limits nicht als vermeintlich allgemeine Engine-Limits
  eingeführt werden sollen.

**Konsequenz:** Kein Totalumbau. Diese Grenzen und Tests sind ein gutes
Fundament, wenn wir die Verantwortlichkeiten sauberer ziehen.

## 2. Gefundene künstliche Grenzen und Risiken

| ID | Stelle | Tatsächliche Begrenzung | Bewertung / Ziel |
| --- | --- | --- | --- |
| F01 | `story_to_scumm.py:243–258` | Exakt ein Kapitel, ein oder zwei lineare Tür-Rätsel, eine unverzweigte Route und 1–3 lokale Pickups je Tür | **Demo-/Adapter-Limit**, nicht die Definition eines SCUMM-Adventures. Allgemeiner Zustands-/Aktionsgraph nötig. |
| F02 | `story_to_scumm.py:19–28, 280–309` | Fixe Palette, höchstens vier Dekoobjekte, fester Layoutabstand und insgesamt begrenzte Pickup-Farben | **Fixture-/Layout-Limit**. Künftig authorbare Platzierung und Palette, keine künstliche Story-Grenze. |
| F03 | `story_to_scumm.py:100–150` | Nur ein linearer Dialog je Actor; begrenzte Zahl an Antworten und Zeilen | **Aktueller Compiler-Limit**. `Story` kennt bereits Dialoggraphen; Export muss folgen, ohne sie auf Hotspots dauerhaft zu reduzieren. |
| F04 | `story.py:165–167` | Item-Placement auf X=0–624/Y=0–184 beschränkt | **Fachmodell leakt Demo-Geometrie**. Positionsgültigkeit gehört zur referenzierten Scene/Room-Geometrie. |
| F05 | `scumm_assets.py:159–168` | 1–3 Antworten je TalkRule, höchstens 16 Öffnungs-/Antwortzeilen | **Compiler-/UI-Limit**, nicht als universelle Gesprächslogik behandeln. Native Zielgrenzen getrennt nachweisen. |
| F06 | `scumm_project.py:94, 122, 137–164, 203` | Bis 64 Räume, 16 Kombi-/Dialog-/Palettenregeln und 16 Anforderungen | **Ungeklärte Herkunft**: SCUMM-Grenze oder Schutzlimit? Mit ScummC/ScummVM belegen, sonst Adapter-Quota. |
| F07 | `scumm_project.py:107` | Genau ein Raum mit `goal_text` | **Demo-Abnahmekonvention**. Normale Spiele brauchen nicht genau einen textmarkierten Endraum. |
| F08 | `studio_service.py:19–27, 62–67` | Editierpfad ruft `compile_story_to_scumm` für Exportwarnung auf; bestimmte unexportierbare Inhalte werden nur warnend behandelt, andere werfen Fehler | **Grenzverletzungsrisiko**: Authoring-Validierung und Exportfähigkeit nicht gleichsetzen. Fachlich gültige Stories müssen speicherbar bleiben. |
| F09 | `scumm_assets.py:19–84, 266+` | RoomHotspot, UseRule, CombineRule, TalkRule bilden einige Gameplay-Fälle direkt im Compilerquelltext ab | **Struktur wachstumsgefährdet**: verifizierte native Effekt-/Bedingungs-IR sinnvoll, bevor weitere Spezialregeln wachsen. |
| F10 | `story.py:58–64, 179–192` | Rezept hat **genau zwei unterschiedliche Zutaten** | **Nicht automatisch ein Fehler**: die native Aktion „A mit B benutzen“ ist binär. Mehrstufige Rezepte können aus mehreren binären Aktionen bestehen. N-äre Sammelbedingungen sind ein anderes Konzept. |

Weitere technische Beschränkungen (8-Pixel-Bildbreite,
Costume-/Z-Plane-Formate, SCUMM-Slotgrenzen) sind **keine**
willkürlichen Limits, sofern durch den Originalcode belegt. Sie bleiben
als Target-Validierung erhalten.

## 3. Architekturrisiken nach Auswirkung

### Hoch: Exportprobe wird zum fachlichen Datenschema

Das Storymodell kann mehrere Kapitel/Szenen und Dialoggraphen ausdrücken,
der Story-zu-SCUMM-Adapter aber nur eine schmale lineare Route. Wenn die
Autorensicht dauerhaft die Probe-Grenzen übernimmt, wächst der Compiler
nicht zu einem vollständigen Adventure-Generator.

**Entscheidung:** Fachlich valide Projekte dürfen gespeichert werden,
auch wenn ihr Export vorläufig nicht unterstützt wird. Der Export liefert
eine **strukturierte Liste unsupported Features** mit Stable IDs,
statt den Story-Inhalt zu beschneiden. Eine spätere Compiler-IR übersetzt
allgemeine Aktionen und Zustandsbedingungen in native SCUMM-Befehle.

### Hoch: Quoten ohne Herkunft

Die Zahlen 3/4/16/64 sind teils bewusst begrenzte Proben. Neue
Versionen sollten solche Quoten mit Namen, Scope und Evidenz führen:
`NATIVE_LIMIT`, `EXPORTER_LIMIT`, `FIXTURE_LIMIT`, `UI_LIMIT`.
Erst ein Quellcode-/Binary-Nachweis macht daraus ein natives Limit.

### Mittel: Zwei verschiedene Projektmodelle

`Story` ist eine semantische Story-Bibel; `GameDocument/RoomAsset` ist
ein exportnaher Zwischenstand. Das ist legitim, aber ein klarer,
typisierter Übergang fehlt für zukünftige Actors, Animationen,
Z-Planes, Trigger und Cutscenes. Die Grenze sollte explizit sein:

`Story / Authoring -> validierte Adventure-IR -> native SCUMM-v6-IR / Assets`.

Diese IR-Stufen sind **vorgeschlagene Verträge**, kein bereits vorhandener
Code und keine Aufforderung, beide sofort zu implementieren.

## 4. Priorisierter Refactoring-Plan – ohne Big Bang

| Reihenfolge | Maßnahme | Sicherer Abnahmevertrag |
| --- | --- | --- |
| A0 | Bestehende Grenzen klassifizieren und in Tests festhalten | Alle F01–F10 haben Typ/Begründung; kein Altprojekt verändert |
| A1 | Exportfähigkeitsbericht von fachlicher Story-Validierung trennen | Fachlich valide Story mit 3 Kapiteln bleibt speicherbar; Export gibt genaue Blocker zurück |
| A2 | Positionsvalidierung an Scene-/Room-Geometrie binden | 320-/640-/größere Room-Tests ohne Demo-Pixelkonstanten im Fachmodell |
| A3 | Native SCUMM-Bedingungs-/Aktions-IR in kleinem vertikalen Paket definieren | Mindestens 1, 3 und 10 Bedingungen; Compile-Ausgabe native v6, keine runtime-erfundene Operation |
| A4 | Story-Adapter von linearen Türen auf expliziten Spielgraphen erweitern | Zwei alternative Routen und mehrere Räume, unveränderte Alt-Fixtures |
| A5 | Native Actor-/Animation-/Cutscene-Authoring-Modelle gemäß Capabilities | Erst nach nativen Compiler-/Ressourcenverträgen |

**Reihenfolge zum nächsten Coding-Paket:** A0 und die Tests der vorhandenen
Grenzen direkt mit P0.1 (Ressourcenparser) verbinden. A1/A2 bei der
nächsten tatsächlichen Änderung des Story-Adapters angehen; kein
großflächiges Umbauen ohne Nutzwert. Das priorisierte P0.1 bleibt das
nächste freigegebene Implementierungspaket.

## 5. Regressionstrategie gegen wiederkehrende Rückbauten

Vor einer Erweiterung erst **Characterization Tests** für die bisherige
Schnittstelle. Dann neue Fälle ergänzen, statt vorhandene zu ersetzen:

- 0/1/2/5/20 Objekte und mehrere Räume (jeweils unter belegten Engine-Limits).
- 1/2/3/10 Bedingungen; zwei binäre Kombinationen hintereinander;
  ein einzelner binärer Use-Verb bleibt weiterhin unterstützt.
- Lineare Route, Verzweigung, Rückweg, unerreichbare Szene.
- Dialog mit 0/1/3/mehr Antworten: vorläufiger Compiler darf präzise
  „nicht unterstützt“ liefern, aber Autorendokument darf nicht verloren gehen.
- JSON v1–v4: Parse/Kanonisierung, identischer semantischer Inhalt,
  bekannte Eingabedokumente bleiben lesbar.
- Gleiche Quellen + Toolchain = gleiche exportierte Datei-Hashes.
- Native Ressourcen- und Script-Gates: Binärparser, ScummC, stock ScummVM.

**Property-/parametrisierte Tests** prüfen Invarianten über viele
Kombinationen. Zahlen müssen beim Target-Export an echten SCUMM-Limits
gemessen werden; Testdaten jenseits der Grenze müssen klar scheitern.

## 6. Nicht entscheiden, bevor weitere Quellen geprüft sind

- Welcher echte SCUMM-v6-Maximalwert für Objekt-/Room-/Skriptressourcen
  gilt, statt der aktuellen 16/64-Probe-Grenzen.
- Welche ursprünglichen Dialog-/Costume-/Kamera-Funktionen durch ScummC
  bereits komplett emitierbar sind.
- Welche bestehende Story-JSON-Version bei Erweiterung migriert werden
  muss: eine Schemaänderung darf nicht stillschweigend `v4` überschreiben.

Siehe [ADR-0001](adr/0001-domain-and-export-boundaries.md) und
[ADR-0002](adr/0002-limits-evidence-and-compatibility.md).

## Nachtrag 2026-11-07: A0-Stabilisierung

Die ursprünglichen Auditbefunde bleiben als historische Bestandsaufnahme erhalten.
Folgende konkreten Grenzen wurden nach ADR-0002 eingeordnet und behandelt:

| Vorherige Regel | Klasse | Aktueller Vertrag |
| --- | --- | --- |
| Story-/JSON-`Placement` auf `x<=624`, `y<=184` bzw. `<=640` | `FIXTURE_LIMIT` im Domain-/JSON-Layer (Fehlplatzierung) | Dort nur nichtnegative Integer; `story_to_scumm._item_xy` prüft weiter die echte Raumgröße des aktuellen Exports. |
| Vier automatisch platzierte Dekorationen pro Raum | `EXPORTER_LIMIT`/`FIXTURE_LIMIT` | Story-Änderung bleibt speicherbar mit Warnung; expliziter SCUMM-Export bleibt fail-closed. |
| Zwei unterschiedliche Rezeptzutaten (`Use A with B`) | `DOMAIN_RULE` des binären Use-Operators | Unverändert; `Puzzle.requires` kann N Bedingungen enthalten. |
| 1–2 lineare Tür-Rätsel im `story_to_scumm`-Adapter | `EXPORTER_LIMIT` | Unverändert; kein Beweis einer nativen SCUMM-Obergrenze. |
| `scumm_project`-Obergrenzen (z. B. 64 Räume, 16 Regeln) | Noch nicht nativ belegt | Bleiben bis zur Quellcodeprüfung am Export-Rand; dürfen nicht in das fachliche Storymodell wandern. |

Automatisierte Regression: 203 Unit-Tests grün. Keine neue native
SCUMM-Funktion implementiert oder in ScummVM verifiziert. Noch offen sind
maschinenlesbare, vollständige Export-Blocker und die Entkopplung der
Raumvorschau vom gebundenen Exportadapter.

## A0-Abschluss: überprüfte Limit-Zuordnung (2026-11-07)

Dieser Abschnitt ersetzt keine native Formatprüfung. Grenzen ohne Beleg
in ScummC/ScummVM sind ausdrücklich **nicht** als `NATIVE_LIMIT` markiert.

| Quelle / Grenze | Klasse (Stand heute) | Konsequenz |
| --- | --- | --- |
| `story.py`: genau zwei verschiedene Rezeptzutaten | `DOMAIN_RULE` für binären Use-Operator | Beibehalten; `Puzzle.requires` bleibt N-är. |
| `story.py`: nichtnegative Koordinaten und stabile Referenzen | `DOMAIN_RULE` | Beibehalten; keine fixe Raumgeometrie. |
| `story_document.py`: 128 Entitäten pro Liste, 32 Anforderungen | `UI_LIMIT`/Parserartefakt, entfernt | Fachlich gültige N-Elemente sind jetzt im JSON übertragbar. |
| `story_document.py`: 1 MB Dokument, 4096 Zeichen pro Storytext | `UI_LIMIT`/Eingaberessourcenschutz | Bleibt mit eigener Fehlerdiagnose; **kein** SCUMM-Limit. |
| `story_to_scumm.py`: 1 Kapitel, 1–2 Tür-Rätsel, lineare Route, Rezept-Fixture | `EXPORTER_LIMIT` | Im Fachmodell gültig, kein nativer Export bis zum allgemeinen Backend. |
| `story_to_scumm.py`: drei Pickup-Farben, vier Dekoobjekte, fixe Positionen, 320×200/640×200 | `FIXTURE_LIMIT` | Fachliche Authoring-Grenzen entfernt; Compiler muss bei Überschreitung abbrechen. |
| `story_to_scumm.py`: eine lineare Konversation, maximal drei Antworten, 16 Zeilen | `EXPORTER_LIMIT` plus `FIXTURE_LIMIT` im Layout | Nicht als native SCUMM-Semantik behaupten. |
| `scumm_project.py`: 64 Räume, 3 Kombinationen, 16 Talk-/Palette-Zyklen/Anforderungen | vorläufig `EXPORTER_LIMIT` | Im Export-/Projektformat belassen, native Obergrenzen bei P0.x prüfen. |
| `scumm_project.py`/`scumm_assets.py`: genau ein Raum mit `goal_text` | `DOMAIN_RULE` des **Demo-Spielziels**, keine SCUMM-Regel | Bei allgemeiner Game-IR abzulösen. |
| `scumm_assets.py`: 40×16 Inventarslot und Sprite-Pixelzahl = Breite×Höhe | `FIXTURE_LIMIT`/konkreter GUI-Vertrag bzw. Datenintegrität | Vor Änderung ursprüngliche GUI-Skript-/Costume-Semantik nachweisen. |
| `scumm_assets.py`: 1–256 Paletteneinträge, RGB 0–255 | `EXPORTER_LIMIT` des indizierten 8-Bit-Ressourcenpfads | Kein Anspruch, alle SCUMM-Grafikformate seien identisch begrenzt. |
| `targets.py`: 320×200 Viewport und valide Dimensionen | `EXPORTER_LIMIT` des gewählten v6-Baseline-Targets und `DOMAIN_RULE` für positive Maße | Zielprofilabhängig, nicht als globale Adventure-Regel. |

### Implementierter Vertrag und verbleibende Risiken

- `export_compatibility.assess_export` gibt maschinenlesbare Blocker für
  erkannte Adaptergrenzen einschließlich Entity-ID und Target zurück.
  Ein unbekannter Compilerfehler wird als `ADAPTER_REJECTED` gemeldet,
  **nicht** über die Fehlermeldung heuristisch einer nativen Grenze zugewiesen.
  Die Liste bekannter Codes wächst mit den kommenden nativen Features.
- `studio_preview.authoring_scene_preview` zeigt jedes physische Objekt
  und markiert Koordinaten außerhalb des Exportfensters sichtbar am Rand.
  Das Ergebnis ist ein Layoutentwurf, keine simulierte SCUMM-Laufzeit.
- Die gemeinsame deterministische Fixture-Bildquelle liegt unabhängig
  vom Compiler in `story_fixture_image.py`; bestehende exportierte
  Pixelwerte wurden nicht verändert.
- 208 Unit-Tests lokal erfolgreich; die nativen ScummVM-Gates bleiben
  für zukünftige Spielfunktionen separat offen.


## Aktualisierte Grenzprüfung 02.12.2026 – verbindlicher Nutzerauftrag

Der Nutzer verlangt die Entfernung sämtlicher künstlicher Grenzen.
ADR-0002 bleibt der Maßstab: Kein pauschales Entfernen von nativen
Formatgrenzen, fachlichen Invarianten oder Ressourcenschutz. Eine
unbelegte Grenze ist **nicht** als SCUMM-Limit zu deklarieren. Dieses
Audit klassifiziert die bei der Prüfung gefundenen Grenzen; noch
nicht geprüfte Codepfade bleiben ausdrücklich offen.

| ID | Quelle | Einordnung / Maßnahme |
| --- | --- | --- |
| L01 | `studio_service.add/change_inventory_recipe`, `story_to_scumm`, `scumm_assets` | Gleichraumzwang für Zutaten/Ergebnis **entfernt** in O07 #537; echter Native-Nachweis 46975400835, beide Reihenfolgen im vierten Raum. |
| L02 | `story_to_scumm`, `export_compatibility` | Ein Kapitel: künstliches Exporter-Limit; entfernt, Kapitel bleiben Metadaten und der bestehende Routenvertrag bleibt. |
| L03 | `story_to_scumm`, `export_compatibility` | Neun Inventarfarben / neun Items: Fixture-Limit; Anzahl der Items entkoppelt, vorhandene Farben wiederverwendbar. Unveränderte ersten neun Farben, eigene Sprites bleiben erhalten. |
| L04 | `story_to_scumm`, `studio_preview`, `export_compatibility` | Vier Dekorationen / erster Layoutstreifen für Objekte, Actors und lokale Türen: feste Mengenbeschränkungen entfernt; automatisch weitere Zeilen, explizite Platzierung bleibt maßgeblich. Verbleibend: konfliktfreies allgemeines Auto-Layout, frei authorierbare Raumgeometrie und sichtbare Überlaufdiagnostik, keine feste Objektanzahl. |
| L05 | `story_to_scumm`, `scumm_project` | Drei Inventaranforderungen im Story-Compiler / 16 Zusatzbedingungen im JSON: entfernt; vorhandener nativer Owner-Guard verarbeitet N Bedingungen. Nullbedingungen bei lokalen Use-Locks benötigen andere Interaktionssemantik (kein leeres Use-Operand). |
| L06 | `story_to_scumm`, `scumm_assets`, `scumm_project` | Drei Antworten, 16 Dialogzeilen, 16 Rezepte und TalkRules: Mengenquoten entfernt; bestehende Antwortobjekte bei weiteren Optionen in Zeilen. Sichtbarer Bereich endlich, keine Behauptung unbeschränkter Menüs: Pagination / generisches natives Dialogmenü noch zu implementieren. |
| L07 | `story_to_scumm` (Routenaufbau), `export_compatibility`, `studio_preview`, `studio_service` | **Teil implementiert, Core und native Hub-Abnahme GREEN:** verwurzelte Raumverzweigung/Hub, eindeutige Elternbeziehungen, freie/gesteuerte Ausgänge und Rückwege, gemeinsame konfliktvermeidende Passagepositionierung, stabile Legacy-IDs bei unverändertem Hauptpfad, freie Passagen editierbar, ehemalige Schlüssel/Platzierungen erhalten ([#539](https://github.com/nauen/adventure_studio/pull/539), 0d9bb74; [Core](https://github.com/nauen/adventure_studio/actions/runs/47000204736/job/143890436244), [Hub beide Reihenfolgen](https://github.com/nauen/adventure_studio/actions/runs/47001684932/artifacts/15669597848), Messfix #540/7a465e0). L07.2 [#541](https://github.com/nauen/adventure_studio/pull/541) integriert (d75196a), mehrere Eingänge/Zyklen mit nativen Traversierungs-Guards und [beiden Save/Load-Replays](https://github.com/nauen/adventure_studio/actions/runs/47007118887/artifacts/15672537727) GREEN. [#543](https://github.com/nauen/adventure_studio/pull/543) integriert (5d7ef1d): Ein-Raum-Story und lokale finale Rätsel, [Native 0/1/2 Bedingungen](https://github.com/nauen/adventure_studio/actions/runs/47009598067) GREEN, [Core 766 Tests](https://github.com/nauen/adventure_studio/actions/runs/47009365871) und [Rückweg-Regression](https://github.com/nauen/adventure_studio/actions/runs/47010045346) GREEN; separater nativer Mehrraum-Replay [#546](https://github.com/nauen/adventure_studio/pull/546) [GREEN](https://github.com/nauen/adventure_studio/actions/runs/47014884811). [#544](https://github.com/nauen/adventure_studio/pull/544) integriert (cc78afe): explizite finale Passage bei mehrdeutigem Ziel/Start-Rückkehr, authorierte WalkTo-Guards erhalten, Vorschau/Compiler konsistent; [Native Passagen GREEN](https://github.com/nauen/adventure_studio/actions/runs/47015205242/artifacts/15674524947), 24/13 Checks und Exit-Code 0; [Core 770 Tests, 2 skips GREEN](https://github.com/nauen/adventure_studio/actions/runs/47014574498). Offen: Topologiewechsel-Migration authorierter Legacy-Referenzen nicht allgemein nachgewiesen. Allgemeine native Übergänge und explizite EndGame-Schritte existieren bereits. |
| L08 | `targets`, `scumm_project._validate_document/parse_document`, `story_to_scumm`, `export_compatibility`, `scumm_assets.write_game_sources` | **Implementiert und integriert:** [#545](https://github.com/nauen/adventure_studio/pull/545), 3be6fea; 126 Autorenräume statt 64, [Quellenbeleg](scumm-v6-reference/NATIVE_PRIMITIVES.md) direkte IDs 1..127 minus geladenem Bootstrap ResRoom. Gemeinsame Zielgrenze; [Native LOFF-/ScummVM-Abnahme GREEN](https://github.com/nauen/adventure_studio/actions/runs/47015205242/artifacts/15674524947), 126 Autorenräume, alle 127 direkten IDs und tatsächliche Zielraumankunft; [Core-Grenztests 65/126/127 GREEN](https://github.com/nauen/adventure_studio/actions/runs/47014574498). Kein allgemeines Engine-Limit behauptet. |
| L09 | `scumm_assets`, `story_to_scumm`, `story.py`, Studio | **Abgenommen #547:** eindeutige ungeordnete binäre Zutatenpaare, gemeinsame Zutaten und alternative Ergebniswege, Besitz-/Verbrauchsvertrag und Story-Softlockanalyse, spielbare Seed-Zyklen. [Core GREEN](https://github.com/nauen/adventure_studio/actions/runs/47018368485), [vier native Pfade GREEN](https://github.com/nauen/adventure_studio/actions/runs/47018076066), [Cross-Room GREEN](https://github.com/nauen/adventure_studio/actions/runs/47018809076), [Chrome GREEN](https://github.com/nauen/adventure_studio/actions/runs/47019719349). Allgemeine native Script-Erreichbarkeit nicht behauptet. |
| L10 | `scumm_assets._validate`, `scumm_project._validate_document`, `scumm_bootstrap`, `studio_sequences` | **Teilabgenommen L10.1 [#548](https://github.com/nauen/adventure_studio/pull/548):** mehrere unterschiedliche Quellen pro Use-Ziel, eindeutige Paare, unabhängiger Verbrauch und selektive Studio-Bearbeitung; [Core GREEN](https://github.com/nauen/adventure_studio/actions/runs/47021082871), [Native GREEN](https://github.com/nauen/adventure_studio/actions/runs/47021299045), [Chrome GREEN](https://github.com/nauen/adventure_studio/actions/runs/47021308356). **Offen L10.2, EXPORTER_LIMIT:** eindeutige Erfolgssequenzbindung an Quellen, mehrere WalkTo-Erfolgsfolgen, gemeinsame Walkbox-Gates und disjunkte kombinierte alternative Guards statt Einzelfallgrenzen. |
| L11 | `scumm_project`, `scumm_bootstrap` | **Globals teilabgenommen:** 128er-Studioquote entfernt, [129. Autorenvariable und Wirkung nach Laden](acceptance/V6_GLOBAL_VARIABLE_CAPACITY.md) im regulären Spiel bestätigt; Linkergrenze und Symbolprüfung bleiben. Offen: acht relative lokale Snapshots pro Verbblock und die tatsächlich reservierten lokalen Slots. |
| L12 | `story_to_scumm`, `scumm_assets._scumm_string`, `localization`, `scumm_project` | **Offen:** 160 Zeichen, ASCII-/Normalisierungsverluste, 80 Zeichen bei Labels/Namen; native Textkodierung/Zeilenumbruch bzw. UI-Layout und generischer CHAR-Export statt Demo-Textlänge. Kontroll-/Escape- und Codeinjektionsschutz beibehalten. |
| L13 | `localization`, `scumm_language_buttons` | **Offen:** 16 Sprachen, 2048 Übersetzungszeilen, fünf grafische Sprachknöpfe; Textkatalog und Menü-Layout nicht als native Quota missverstehen, vorhandene native Schriftkapazität separat nachweisen. |
| L14 | `story_to_scumm._character_dialogue_objects` | **Teilabgenommen:** [weitere Dialogthemen im normalen Studio](acceptance/V6_PROFESSOR_MULTIPLE_TOPICS_PLAN.md) mit optionalem Inventar und unveränderten Einstiegsschlüsseln; vorhandene bewachte Auskunft bleibt in ScummVM erreichbar. Andere Bedingungen und Menü-Pagination getrennt nachhalten. |
| L13-DRAFT | `studio_language_expansion.decode_language_expansion` | Wiederverwendeter Katalogschutz: importierte Entwürfe mit mehr als 2048 Zeilen werden vor dem Aufbau der Zeilenobjekte zurückgewiesen. Keine zusätzliche Draft- oder SCUMM-Grenze; die Bewertung des bestehenden Kataloglimits bleibt bei L13. |
| L15 | `core.analyze`, `story.verify_story`, `studio_service.describe_story/_commit_many` | **Teilabgenommen, ANALYSE-/Ressourcenschutz:** [18 verpflichtende Gegenstände im normalen Rätsel-Editor und in unverändertem ScummVM](acceptance/V6_LARGE_STORY_GOAL_PLAN.md#nachweis-im-regulären-studio). Monotone Fälle mit sicheren Einmalbedingungen vollständig beweisen, ohne Reihenfolgezustände zu zählen. Offen: unvollständige Prüfung bei nichtmonotonen Fällen getrennt melden, ohne Solvability oder Softlock-Freiheit vorzutäuschen. |
| L16 | `story_protocol`, `story_document`, `localization`, `image_pipeline`, `scumm_project` | **Offen, Ressourcen-/Transport/UI-Limits:** 100 Operations-/50 Listenwerte, 200 kB Operations, 1 MB JSON/MIDI/VOC, 4096 Textzeichen/4000 Bildbeschreibung. Sicherheits- und Speicherbudgets von inhaltlichen Mengenbeschränkungen trennen; größere gültige Projekte kontrolliert/streamend verarbeiten. |
| L17 | `story_to_scumm`, `studio_preview`, `story_fixture_image`, `targets`, `scumm_assets` | **Offen:** 320/640-Fixture-Hintergründe, 200px-Targethöhe und 40x16 Inventaricon an den vorhandenen GUI-Vertrag gebunden; echte native Raumformat-/Strip-Grenzen prüfen, flexible authorierte Räume und separate Icon-Ressourcen statt Demo-Layouts. Keine willkürliche Anzahlgrenze aus Slotgröße ableiten. |
| L18 | `story_to_scumm` | **Offen:** `AssetRef`-Export noch nicht unterstützt, erweiterte Inventarfarben nur bei neunteiligem Basispalettenlayout; vorhandenen PNG-/VOC-/COST-Pfad verwenden, keine Referenzen still löschen. Optional-Pickup-Consolidation: explizite `keep_unreferenced`-Autorenabsicht bleibt unterstützt, keine enginebedingte Pflicht zu Rätselreferenzen. |
| L19 | `palette_animation`, `scumm_assets`, `scumm_project`, `scumm_costume`, `studio_actors`, `studio_sequences` | **Zu verifizieren:** 16 Farbzyklen, 2048 importierte Animationsschritte, 31 Farben im Actor-Import und weitere Writer-/Decoder-Kapazitäten. Native COST-/SCAL-/Palette-Slots und tatsächliche ScummC-Grenzen von temporären UI-/Importbeschränkungen unterscheiden. |
| L20 | `scumm_assets._validate_stock_v6_zplanes`, `targets` und Binär-/Costume-Validatoren | **Beibehalten:** nachgewiesene Stock-v6 ZP01–04, native Walkbox-Indexkapazität, SCAL-Slots, 8-Bit-Paletten-/Pixelintegrität, gültige Ressourcenreferenzen und vorhandene echte Formatverträge. Keine Aufweichung, keine eigene Runtime. |

**Evidenz:** L02–L06 integriert ([#538](https://github.com/nauen/adventure_studio/pull/538), [95a4029](https://github.com/nauen/adventure_studio/commit/95a4029d42cde4efc8e3a5ccfff5b0fa68fca03f)). Vollregression [46987790713](https://github.com/nauen/adventure_studio/actions/runs/46987790713) 19/20, korrigierter Chrome-Dialog [46990993876](https://github.com/nauen/adventure_studio/actions/runs/46990993876) GREEN; kumulativ 20/20 abgedeckt, keine neue Vollregression auf Merge-SHA. Layout und Pagination bleiben offen. L07.1 integriert ([#539](https://github.com/nauen/adventure_studio/pull/539), [0d9bb74](https://github.com/nauen/adventure_studio/commit/0d9bb7461badf7d49532afdc4d3bd76c32b27482)), Core und gezielter Native-Replay beider Hub-Besuchsreihenfolgen GREEN ([47000204736 Core](https://github.com/nauen/adventure_studio/actions/runs/47000204736/job/143890436244), [47001684932](https://github.com/nauen/adventure_studio/actions/runs/47001684932), Messfix #540); Vollregression noch offen. Test zuerst bfc5867, Implementierung f9dacc8,
Layout-Erweiterung 2ff0b48/4ad76c5, native Abnahme-Spezifikation 505c4e5.
L07–L19 bleiben konkrete Folgepakete; die Prüfung war eine gezielte
Quellcode- und Vertragsprüfung, keine formale Vollständigkeitsgarantie.
Keine pauschale Behauptung, alle künstlichen Grenzen seien schon beseitigt.
