# Adventure Studio: messbare Pflichtabnahmen

**Erste Messbasis.** Diese Liste konkretisiert die fünf [Produktphasen](roadmap.md).
Sie liefert einen Zwischenstand je Phase, noch keinen Gesamtprozentsatz.
Der vollständige [ScummC-v6-Umfang](scumm-v6-reference/SCUMMC_COVERAGE.md)
bleibt verpflichtend. Nicht zugeordnete Ressourcen, Werkzeugoptionen und
Funktionsvarianten bleiben offen; der [Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md)
liefert die getrennten Zahlen für technische Nachweise.

- **Offen:** der vollständige Ablauf ist nicht nachgewiesen. Vorhandene
  Teile gelten deshalb nicht als fehlend.
- **Umgesetzt:** der vollständige Ablauf ist im regulären Studio auf
  `main` nutzbar; PR oder Commit belegen die Umsetzung.
- **Abgenommen:** zusätzlich belegt GitHub Actions die angegebene Prüfung.
  Automatisches Zählen ersetzt nicht die Prüfung des tatsächlichen Ergebnisses.

## Pflichtabnahmen

| ID | Autorenaufgabe | Abnahme | Stand | Nachweis oder Rest |
| --- | --- | --- | --- | --- |
| 1-LH | Leuchtturm durchspielen | Regulärer Export, Rätsel, Rückweg und Speichern/Laden | Abgenommen | [Leuchtturm-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873) |
| 1-PF | Professor auf mehreren Wegen lösen | Regulärer Export, zwei Wege und beide Enden | Abgenommen | [Professor-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873) |
| 1-ST | Station 7 bis zum Ende spielen | Regulärer Export, Alarm, Zeitfenster und Ende | Abgenommen | [Station-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153) |
| 2-PF | Professor um Dialog und Laborweg erweitern | Im Studio speichern, erneut öffnen und alle drei Wege nativ prüfen | Abgenommen | [Neuer Weg](https://github.com/nauen/adventure_studio/actions/runs/47086010195), [bestehende Enden](https://github.com/nauen/adventure_studio/actions/runs/47087311962) |
| 2-LH | Raum und Rätselweg im Leuchtturm visuell ändern | Grafik, Hotspot, Laufbereich und Übergang speichern, erneut öffnen und nativ prüfen | Abgenommen | [Browser und Laufzeit](https://github.com/nauen/adventure_studio/actions/runs/47120175207) |
| 2-EDIT | Interaktionen zuverlässig bearbeiten | Richtige Variante und Aktion bleiben beim Bearbeiten, Speichern und Wiederöffnen erhalten | Abgenommen | [Chrome: zwei Varianten anlegen, bearbeiten, speichern und erneut öffnen](https://github.com/nauen/adventure_studio/actions/runs/47357244950/job/145124947404) |
| 2-V6 | Vollständigen ScummC-v6-Umfang im regulären Studio nutzen | Abgleich je Autorenaufgabe, Variante und Ressource einschließlich dokumentierter Zielgrenzen | Offen | [Checkliste für den Abschluss](#2v6-checkliste-für-den-abschluss), [V6-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md); Teilnachweise: [Raumumgebung](acceptance/V6_ROOM_ENVIRONMENT_PLAN.md), [bearbeitbare Kostümkopie](acceptance/V6_EDITABLE_COSTUME_RECOVERY_PLAN.md#direkt-aus-dem-spielpaket) und [Objektbildfolge](acceptance/V6_OBJECT_GRAPHICS_PACKAGE.md#vollständige-raum-bildfolge-direkt-übernehmen) aus dem Spielpaket; [Hintergrundabläufe kombinieren und lokale Werte übergeben](acceptance/V6_WAIT_ROOM_CUE.md#hintergrundabläufe-kombinieren-und-eingaben-übergeben); [Rätsel auf Inventarposition prüfen](acceptance/V6_INVENTORY_COUNT_PLAN.md#den-gegenstand-an-einer-bestimmten-inventarposition-prüfen); [Figurenbewegung und Position im laufenden Ablauf](acceptance/V6_LIVE_ACTOR_DECISIONS.md); [Ersatzreaktion bei nicht passender Zustandsvariante](acceptance/V6_ACTION_FALLBACK_BY_VERB_PLAN.md#ersatzreaktion-wenn-keine-zustandsvariante-passt); [sofortige und wartende Ablaufergebnisse](acceptance/V6_CUE_RESULTS_PLAN.md), auch [direkt aus einer Objektaktion mit Escape](acceptance/V6_CUE_RESULTS_PLAN.md#mit-escape-dasselbe-ergebnis-erreichen) und [nach Laden laufender Aufrufe](acceptance/V6_CUE_RESULTS_PLAN.md#zwei-wartende-aufrufe-nach-einem-spielstand-fortsetzen). |
| 3-ST | Evakuierung in Station 7 visuell inszenieren | Kamera, Figur, Ton und Wartepunkte in der Timeline ändern; Normalweg und Escape erreichen dasselbe notwendige Ende | Offen | [Editor und ScummVM auf dem Vorbereitungszweig belegt](https://github.com/nauen/adventure_studio/actions/runs/48959308591/artifacts/16611326079); nicht integriert oder formal abgenommen. 2-V6 bleibt Voraussetzung. |
| 4-KI | KI-Vorschlag prüfen und gezielt übernehmen | Validierte, nachvollziehbare Änderungen an Logik und Ressourcen bearbeiten, annehmen oder ablehnen | Offen | Durchgehende Abnahme dieses Ablaufs fehlt. |
| 4-PLAY | Aus KI-unterstützter Arbeit ein spielbares Projekt machen | Übernommene Änderungen speichern, erneut öffnen, ohne Nacharbeit exportieren und spielen | Offen | Nachweis am vollständigen Autorenablauf fehlt. |
| 5-SETUP | Studio in sauberer Umgebung starten | Dokumentierter Start ohne Entwickler-Workarounds; vorhandenes Projekt öffnen und exportieren | Offen | Nachweis für die vereinbarte Distribution fehlt. |
| 5-BUILD | Spiel reproduzierbar exportieren und verteilen | Dasselbe Projekt und Profil reproduzierbar exportieren; Paket unabhängig spielen und typische Fehler verständlich diagnostizieren | Offen | Durchgehende Release-Abnahme fehlt. |
| 5-RELEASE | Gesamtprodukt freigeben | Alle fünf Phasen, Rückwärtskompatibilität und Pflichtspiele bestanden; keine Produktblocker | Offen | Formale Release-Abnahme noch nicht erfolgt. |


## 2‑V6: Checkliste für den Abschluss

Die sieben Zeilen unten bilden die **feste Gliederung für die Abnahme von
2‑V6**. Sie sind keine sieben zusätzlichen Pflichtabnahmen und kein neuer
Funktionsumfang. Die ersten drei folgen der [Phase‑2-Priorität](roadmap.md).
„Offen“ bezeichnet eine noch nicht vollständig abgenommene Gruppe, nicht
das Fehlen aller Funktionen in dieser Gruppe.

Die [Funktionstabelle](scumm-v6-reference/SCUMMC_ABGLEICH.md#funktionen-nach-autorenaufgabe)
zeigt die ScummC-Einträge unter genau diesen sieben Prüffeldern. In der
[CSV](scumm-v6-reference/scummc-studio-abgleich.csv) steht jede Funktion
einzeln mit Prüffeld, Status, Studio-Zugang, Nachweis und offenem Rest.

| ID | Durchgängiger Autorenablauf | Woran die Abnahme erkennbar ist | Vorhandener Teilbeleg und Rest |
| --- | --- | --- | --- |
| V6‑01 | **Spieloberfläche und Spielmenü:** Eine Spielaktion anlegen und ins Bedienkonzept einbinden. | Eigene und bestehende Aktionen, Spielmenü, Eingabe- und Anzeigezustände bearbeiten und wieder öffnen. Im exportierten Spiel führen sichtbare Klickflächen und die vereinbarten Eingabewege zur richtigen Aktion; verdeckte oder gesperrte Aktionen lösen nicht aus. | [Eigene Spielaktionen](acceptance/V6_CUSTOM_GAME_VERBS.md), [Spielmenü](acceptance/V6_PLAY_MENU_BASELINE_PLAN.md), [Aktionsplätze](acceptance/V6_MOVE_VISIBLE_ACTION_PLAN.md). **Grundwege belegt:** eigene Aktion, Pause/Fortsetzen, Neustart, [Zwischenstand sichern und laden](acceptance/V6_SCRIPTED_CHECKPOINT_PLAN.md) sowie [Menüsatz ausblenden und wiederherstellen](acceptance/V6_VERB_SNAPSHOT_PLAN.md). **Rest:** im Abgleich getrennt ausgewiesene Varianten und Zielprofile, keine bestätigte Grundlücke. |
| V6‑02 | **Figuren, Kamera und Szenen:** Eine Figur im Raum führen und eine kurze Szene steuern. | Figur, Kostüm, Bewegung, Interaktionspunkt, Kamera und Szenenverlauf im passenden Editor speichern und erneut öffnen. Das Spiel zeigt die gewollte Reihenfolge; wo Überspringen unterstützt wird, bleibt der notwendige Endzustand gleich. | [Figurenbewegung und Position](acceptance/V6_LIVE_ACTOR_DECISIONS.md), [Raum- und Objektziel](acceptance/V6_PLACE_ACTOR_AT_OBJECT.md). **Offen:** restliche Figur-, Kamera- und Szenenvarianten zuordnen. Die zusammenhängende Evakuierung ist separat **3-ST**. |
| V6‑03 | **Dialog, Text und Hinweise:** Ein Rätsel mit einer Figur, einer Raummeldung und einer notwendigen Bestätigung erklären. | Dialog, Hinweis und Bestätigung im normalen Studio ändern und wieder öffnen. Im Spiel werden sie im richtigen Kanal und zur richtigen Zeit gezeigt bzw. gesprochen. Sprache, Schrift und vorhandene Stimmen bleiben korrekt zugeordnet. | [Professor-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47086010195), [Raummeldung](acceptance/V6_ROOM_NOTICE_PLAN.md), [Bestätigung](acceptance/V6_MODAL_MESSAGE_PLAN.md). **Offen:** übrige belegbare Textkanäle, Sprach-/Schriftvarianten und Ressourcen zuordnen. |
| V6‑04 | **Räume, Grafik und Laufwege:** Einen zusammenhängenden Raumweg mit veränderter Grafik und begehbaren Flächen bauen. | Grafiken, Masken, Objektzustände, Übergänge, Laufbereiche und Perspektive bleiben nach Wiederöffnen richtig verknüpft. Im Spiel funktionieren Weg, Rückweg und sichtbare Ebenen; importierbare Ressourcen sind wiederverwendbar. | [Leuchtturm-Raumworkflow](https://github.com/nauen/adventure_studio/actions/runs/47120175207), [Raumumgebung](acceptance/V6_ROOM_ENVIRONMENT_PLAN.md), [Objektbildfolge](acceptance/V6_OBJECT_GRAPHICS_PACKAGE.md). **Offen:** restliche Ressourcen- und Formatvarianten zuordnen. |
| V6‑05 | **Objekte, Inventar und Rätsellogik:** Ein mehrstufiges Rätsel mit Zustandsentscheidung und Rückweg authorieren. | Objektzustände, Inventaraktionen, Spielwerte und aufgerufene Abläufe werden gespeichert und wieder geöffnet. Richtiger und falscher Pfad sind im Spiel unterscheidbar; notwendige Zustände und Enden bleiben nach Laden erreichbar. | [Ersatzreaktion](acceptance/V6_ACTION_FALLBACK_BY_VERB_PLAN.md), [Inventarposition](acceptance/V6_INVENTORY_COUNT_PLAN.md), [Ablaufergebnisse](acceptance/V6_CUE_RESULTS_PLAN.md). **Offen:** verbleibende Deklarationen, Zustands- und Ablaufvarianten zuordnen. |
| V6‑06 | **Ton und Musik:** Raumton, Musik und hörbare Rätselreaktionen kombinieren. | Ton- und Musikressourcen bleiben nach Wiederöffnen erhalten. Das native Spiel startet, ändert und beendet die vorgesehenen Töne im richtigen Moment; nicht betroffene Spuren oder Effekte bleiben erhalten. | [Adaptive Musik](acceptance/V6_ADAPTIVE_MUSIC_WORKFLOW_PLAN.md), [Musikverzweigung](acceptance/V6_MUSIC_BRANCH_HOOK_PLAN.md). **Offen:** verbleibende Hörfälle und Zielprofilgrenzen zuordnen. Keine weitere Detailvariante vor V6‑01 bis V6‑03 vorziehen. |
| V6‑07 | **Import, Werkzeuge, Export und Diagnose:** native Quellen/Ressourcen im Studio verwenden, prüfen und als spielbare Ausgabe weitergeben. | Die im vereinbarten Zielprofil relevanten Formate, Konvertierungen, Inspektionsmöglichkeiten und ergebnisrelevanten Build-Optionen sind im normalen Studio nutzbar oder gleichwertig belegt. Verlinkte Spieldaten sind reproduzierbar und ohne Nacharbeit spielbar. | [Linker-Eingaben reproduzieren](acceptance/V6_LINK_BUNDLE_PLAN.md), [Werkzeugabgleich](scumm-v6-reference/SCUMMC_WERKZEUGE.md). **Offen:** restliche Optionen und Ressourcen aus dem festgelegten Quellstand zuordnen. Distribution und sauberer Installationsweg bleiben Phase 5. |

**Schlussregel.** Ausgangspunkt bleibt die [festgelegte ScummC-Quellrevision
und der vereinbarte v6-Zielumfang](scumm-v6-reference/SCUMMC_COVERAGE.md#bestandsaufnahme-noch-keine-studio-abnahme).
Jede relevante Fähigkeit, Variante, Ressource und Werkzeugoption wird einer
Zeile zugeordnet und erhält im [technischen Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md)
einen von drei Ausgängen: **im regulären Studio nachgewiesen**, **offen mit
konkretem Blocker**, oder **mit Beleg nicht im vereinbarten Zielprofil**.
Ein ungeprüfter Eintrag bleibt offen; ein bereits vorhandener gleichwertiger
Weg wird nicht erneut gebaut. Insbesondere zählen die noch nicht zugeordneten
Ressourcen und Werkzeugoptionen im festgelegten Quellstand zum Rest, nicht zu
späteren Ideen. Ein neuer Wunsch außerhalb des vereinbarten Umfangs kommt
nur als ausdrückliche Umfangsänderung hinzu.

Eine Zeile ist geschlossen, wenn kein offener Fall verbleibt, der
durchgängige Studio-Weg mit Speicher-/Wiederöffnungsnachweis belegt ist
und der Export oder die passende Werkzeugausgabe geprüft wurde.
Spielverhalten wird in unverändertem ScummVM nachgewiesen. **2‑V6 ist erst
abgenommen, wenn alle sieben Zeilen geschlossen und die drei Referenzspiele
im regulären Studio-Export erneut bestätigt sind.** Diese Liste selbst
ändert den aktuellen Stand nicht: **6 von 13 Pflichtabnahmen, 2‑V6 offen**.

IDs beibehalten, wenn sich der Stand ändert. Bei einem neuen Pflichtfall den
Umfang ausdrücklich im Diff zeigen. Fortschritt von Änderungen am Umfang
trennen. Bericht ohne neue Infrastruktur:

```sh
python .github/scripts/check_completion.py --progress
```
