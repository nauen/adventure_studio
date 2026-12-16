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
| 2-V6 | Vollständigen ScummC-v6-Umfang im regulären Studio nutzen | Abgleich je Autorenaufgabe, Variante und Ressource einschließlich dokumentierter Zielgrenzen | Offen | [V6-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md); Teilnachweise: [Raumumgebung](acceptance/V6_ROOM_ENVIRONMENT_PLAN.md), [bearbeitbare Kostümkopie](acceptance/V6_EDITABLE_COSTUME_RECOVERY_PLAN.md#direkt-aus-dem-spielpaket) und [Objektbildfolge](acceptance/V6_OBJECT_GRAPHICS_PACKAGE.md#vollständige-raum-bildfolge-direkt-übernehmen) aus dem Spielpaket; [Hintergrundabläufe kombinieren und lokale Werte übergeben](acceptance/V6_WAIT_ROOM_CUE.md#hintergrundabläufe-kombinieren-und-eingaben-übergeben); [Rätsel auf Inventarposition prüfen](acceptance/V6_INVENTORY_COUNT_PLAN.md#den-gegenstand-an-einer-bestimmten-inventarposition-prüfen); [Figurenbewegung und Position im laufenden Ablauf](acceptance/V6_LIVE_ACTOR_DECISIONS.md); [Ersatzreaktion bei nicht passender Zustandsvariante](acceptance/V6_ACTION_FALLBACK_BY_VERB_PLAN.md#ersatzreaktion-wenn-keine-zustandsvariante-passt); [sofortige und wartende Ablaufergebnisse](acceptance/V6_CUE_RESULTS_PLAN.md), auch [direkt aus einer Objektaktion mit Escape](acceptance/V6_CUE_RESULTS_PLAN.md#mit-escape-dasselbe-ergebnis-erreichen) und [nach Laden laufender Aufrufe](acceptance/V6_CUE_RESULTS_PLAN.md#zwei-wartende-aufrufe-nach-einem-spielstand-fortsetzen). |
| 3-ST | Evakuierung in Station 7 visuell inszenieren | Kamera, Figur, Ton und Wartepunkte in der Timeline ändern; Normalweg und Escape erreichen dasselbe notwendige Ende | Offen | [Editor und ScummVM auf dem Vorbereitungszweig belegt](https://github.com/nauen/adventure_studio/actions/runs/48959308591/artifacts/16611326079); nicht integriert oder formal abgenommen. 2-V6 bleibt Voraussetzung. |
| 4-KI | KI-Vorschlag prüfen und gezielt übernehmen | Validierte, nachvollziehbare Änderungen an Logik und Ressourcen bearbeiten, annehmen oder ablehnen | Offen | Durchgehende Abnahme dieses Ablaufs fehlt. |
| 4-PLAY | Aus KI-unterstützter Arbeit ein spielbares Projekt machen | Übernommene Änderungen speichern, erneut öffnen, ohne Nacharbeit exportieren und spielen | Offen | Nachweis am vollständigen Autorenablauf fehlt. |
| 5-SETUP | Studio in sauberer Umgebung starten | Dokumentierter Start ohne Entwickler-Workarounds; vorhandenes Projekt öffnen und exportieren | Offen | Nachweis für die vereinbarte Distribution fehlt. |
| 5-BUILD | Spiel reproduzierbar exportieren und verteilen | Dasselbe Projekt und Profil reproduzierbar exportieren; Paket unabhängig spielen und typische Fehler verständlich diagnostizieren | Offen | Durchgehende Release-Abnahme fehlt. |
| 5-RELEASE | Gesamtprodukt freigeben | Alle fünf Phasen, Rückwärtskompatibilität und Pflichtspiele bestanden; keine Produktblocker | Offen | Formale Release-Abnahme noch nicht erfolgt. |

IDs beibehalten, wenn sich der Stand ändert. Bei einem neuen Pflichtfall den
Umfang ausdrücklich im Diff zeigen. Fortschritt von Änderungen am Umfang
trennen. Bericht ohne neue Infrastruktur:

```sh
python .github/scripts/check_completion.py --progress
```
