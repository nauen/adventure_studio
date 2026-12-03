# ScummC v6 im Studio: Abgleich

**[Vollständige Liste öffnen (CSV)](scummc-studio-abgleich.csv).** Nach Art, Bereich oder Stand filtern.
Hier stehen nur der Überblick und die Zeilen mit einer ersten Prüfung.

| Art | Erfasst | Abgenommen | Teilbelegt | Prüfbedarf | Nicht geprüft | Nur Quellenindex |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compiler-Builtin | 325 | 2 | 5 | 1 | 317 | 0 |
| Werkzeug | 15 | 0 | 4 | 0 | 11 | 0 |
| Grammatik-Index | 74 | 0 | 0 | 0 | 0 | 74 |

Das sind **Zuordnungen**, keine Produktprozente. Eine Zeile kann Varianten haben; ein Werkzeug steht für mehrere Optionen. Parserregeln sind ein Quellenindex, keine einzeln abnehmbaren Funktionen. SCUMM v7 ist nicht Teil dieses Abgleichs.

**Abgenommen:** Studio-Zugang, gespeichertes/exportiertes Ergebnis und Nachweis für den gesamten ausgewiesenen v6-Umfang. **Teilbelegt:** ein konkreter Teil funktioniert. **Prüfbedarf:** bekannte unbelegte Stelle. **Nicht geprüft:** noch keine Aussage, ob sie fehlt.

## Bereits zugeordnet

| ScummC | Stand | Studio-Zugang | Speichern/Export und Nachweis | Noch offen |
| --- | --- | --- | --- | --- |
| [actorSay](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/actorSay.xml) | Teilbelegt | VOC-Aufnahmen an NPC-Dialogzeilen und Antworten binden. | Deutsche Eröffnungszeile und vertonte Antwort wurden im v6-Export gespielt. [1](https://github.com/nauen/adventure_studio/actions/runs/42533774527) | Sprachvarianten, nachfolgende Dialogzustände und Lippenanimation nicht pauschal als vollständig werten. |
| [cameraFollowActor](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/cameraFollowActor.xml) | Teilbelegt | Native Interaktionsabläufe → Kamera folgt Actor. | Verfolgung der laufenden Pilotin und Rückschwenk in Station 7. [1](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) | Allgemeinen Wechsel zwischen Zielen und Skip/Abbruch separat prüfen. |
| [fadeOut](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/fadeOut.xml) | Prüfbedarf | — | — | Native Überblendung im Studio einstellen, speichern und im Export sichtbar nachweisen (Matrix R14). |
| [panCameraTo](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/panCameraTo.xml) | Teilbelegt | Native Interaktionsabläufe → Kamera schwenken. | Horizontaler Kameraschwenk mit Wartepunkt in Station 7. [1](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) | Kamerafahrt als frei kombinierbare Timeline-Spur und Skip-Endzustände separat nachweisen. |
| [setBoxFlags](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setBoxFlags.xml) | Teilbelegt | Eine Use-Regel kann ein natives Walkbox-Gate öffnen und wieder schließen. | Zwei reversible Gates über eine Raumrückkehr wurden nativ geprüft. [1](https://github.com/nauen/adventure_studio/actions/runs/45064059570) | Weitere Flag-Kombinationen und ihre Studio-Bedienung abgleichen. |
| [setShakeOff](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setShakeOn.xml) | Abgenommen | Native Interaktionsabläufe → Bildschirmwackeln stoppen; im gemeinsamen Projekt speichern und erneut öffnen. | V6-Browserexport: Dieselbe Kulissenkante kehrt nach dem normalen Stopp und nach Escape zur Ausgangshöhe zurück. [1](https://github.com/nauen/adventure_studio/actions/runs/47136806487/artifacts/15743220728) | — |
| [setShakeOn](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setShakeOn.xml) | Abgenommen | Native Interaktionsabläufe → Bildschirmwackeln starten; im gemeinsamen Projekt speichern und erneut öffnen. | V6-Browserexport: Eine unbewegte Kulissenkante verlagert sich sichtbar in ScummVM. [1](https://github.com/nauen/adventure_studio/actions/runs/47136806487/artifacts/15743220728) | — |
| [waitForCamera](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/waitForCamera.xml) | Teilbelegt | Native Interaktionsabläufe → Auf Kamera warten. | Warteschritt im nativen Station-7-Ablauf mit Kameraschwenk. [1](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) | Synchronisation mit mehreren Spuren im regulären Cutscene-Editor nachweisen. |
| [boxedit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/boxedit.xml) | Teilbelegt | Bildgestützter Raumeditor: Walkbox-Ecken setzen oder verschieben und ausgewählte Box entfernen; getrennte Studio-Eingaben für Z-Ebene und Skalierung. | Im Leuchtturm wurde eine zusätzlich verbundene Seitenbox angelegt, dann entfernt. Chrome-Speichern, Wiederöffnen und derselbe Export in ScummVM belegen Laufgrenze, Ankunft und beide Endläufe. [1](https://github.com/nauen/adventure_studio/actions/runs/47116545226/artifacts/15727122256) [2](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635) [3](https://github.com/nauen/adventure_studio/actions/runs/47143342918/artifacts/15748037406) | BOXD/SCAL-Dateiaustausch und die Flags (unsichtbar, gesperrt, nur Spieler/Skalierung ignorieren, X/Y-Spiegelung) einzeln gegen das Studio prüfen. Skaliermodus und Undo nicht pauschal als abgenommen werten. |
| [cost](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/cost.xml) | Teilbelegt | PNGs importieren, Sprechpose zuweisen und COST-Folgen bearbeiten. | Native Sprechpose, Animationswechsel und Rückkehr zur Standpose wurden geprüft. [1](https://github.com/nauen/adventure_studio/blob/main/docs/SCUMM_V6_CAPABILITIES.md#2-actors-costumes-und-animationen) | Noch fehlende v6-Kostümoptionen einzeln gegen das Werkzeug abgleichen. AKOS/v7 gehört nicht zum Ziel. |
| [scc](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/scc.xml) | Teilbelegt | Spielbares SCUMM-ZIP direkt im Studio erzeugen. | Aus dem Browser in ScummC kompiliertes Leuchtturm-Projekt und natives Replay. [1](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360) | Compiler-Einstellungen, Fehlerdiagnosen und alle v6-Quellfunktionen abgleichen. |
| [sld](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/sld.xml) | Teilbelegt | Linken nativer Spieldateien im Studio-Export. | Das im Browser erzeugte Leuchtturm-ZIP wurde unverändert in ScummVM gespielt. [1](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360) | Benötigte Linker-Einstellungen, Optionen und Diagnosen einzeln prüfen. |

## Wie wir damit fertig werden

Die [Roadmap](../roadmap.md) liefert zuerst durchgehende Autorenabläufe. Die [Referenzspiele](../REFERENCE_ADVENTURES.md) prüfen das Zusammenspiel; kleine gezielte Tests decken Funktionen außerhalb dieser Spiele ab. Ein gemeinsames Werkzeug oder ein integrierter Expertenzugang kann mehrere Einträge abdecken. Jeder Eintrag behält trotzdem seine eigene Zuordnung und seinen Nachweis.

Der [Abnahmevertrag](SCUMMC_COVERAGE.md) definiert den v6-Umfang. Die [Studio-Funktionsmatrix](../SCUMM_V6_CAPABILITIES.md) bleibt der technische Detailkatalog. Den [Produktfortschritt](../PROJECT_STATUS.md#produktphasen--abnahmestand) messen wir getrennt.

Generiert mit python scripts/render_scummc_studio_crosswalk.py. Belege in scummc-studio-evidence.json pflegen, nicht in dieser Ansicht.
