# Eigene Spielaktionen mehrsprachig beschriften

Im Projekt mit aktivem Sprachkatalog unter **Projektübersicht → Eigene
Spielaktionen** eine Textaktion wählen oder anlegen, **Beschriftung je
Spielsprache** aktivieren und die Beschriftungen in derselben Maske
eintragen. Die normale Beschriftung bleibt die der Quellsprache.
Projekt und Sprachkatalog werden zusammen gespeichert. Ohne aktivierte
Übersetzung bleibt die bisherige Darstellung unverändert.

## Nachweis im regulären Studio

[Station 7 am Desktop](https://github.com/nauen/adventure_studio/actions/runs/48926990401/artifacts/16596705696)
speichert „Scan“ und „Scannen“ im gemeinsamen Projekt. Der erste Export
deckte einen Fehler in der Reihenfolge der Compiler-Einbindung auf.
[Nach der Korrektur](https://github.com/nauen/adventure_studio/actions/runs/48929594532/artifacts/16597860135)
wurde genau diese gespeicherte Datei am Desktop (1440 px) und am Handy
(430 px) geöffnet und lieferte bytegleiche Spielpakete.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48930118239/artifacts/16598025294)
zeigt je nach Sprache „Scan“ oder „Scannen“. Die sichtbare Sprachauswahl und
deren Nummerntasten funktionieren in beide Richtungen. In beiden Sprachen
wählen ein Klick auf die Aktion und Z denselben nativen Aktionsplatz; die
ungebundene Aktion „Check“ bleibt gleich. [Regression](https://github.com/nauen/adventure_studio/actions/runs/48929923481/artifacts/16597773232):
beide Station-7-Enden und der Kontrollspielstand bleiben mit denselben
verlinkten Dateien erhalten.

Die normalen Textaktionen sind damit belegt. Eigene Laufzeitbeschriftungen
und Bildaktionen werden beim Sprachwechsel nicht bewusst überschrieben;
das Zusammenspiel mit gespeicherten Menüsätzen, eigenen Laufzeittexten,
Bildern und einem nach dem Wechsel geladenen Spielstand ist nicht Teil dieses
Spielnachweises. Keine vollständige v6- oder Lokalisierungsabnahme.
