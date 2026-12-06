# Phase 5, E09: Zwei veröffentlichbare Projekte ohne Spielstand-Konflikt

**Vorbereitung, keine Release- oder E09-Abnahme.** Das Spieler-ZIP und die
eigene spielbare Identität sind unterschiedliche Nachweise. Ein erkennbarer
Titel im Launcher, ein Name für den dortigen Eintrag und seine Spielstände und
eine vom SCUMM-Detektor eigens unterstützte Spiel-ID sind drei verschiedene
Verträge. Leuchtturm und Station 7 dürfen einander und echtes DOTT nicht
verdrängen. Keine geänderte ScummVM-Binärdatei, kein Umbenennen als Ersatz für
Erkennung und keine manuelle Projektdatei-Bearbeitung.

## Getrennter Test

1. Zwei unveränderte Studio-Exporte in leere, getrennte Verzeichnisse
   entpacken; der Detektor sieht nur die nativen Dateien, kein Studio-Projekt.
   Originalnamen erkennen, allein auf `station7.000/.001` umbenannte
   Bytekopien nicht. Version, exakte Export-Hashes und Konsolenausgabe sichern.
2. Beide Originale nacheinander in einer leeren ScummVM-Konfiguration mit
   dem normalen `--add` registrieren und dokumentieren, ob der zweite
   trotz eigener Projektdateien denselben vorgeschlagenen Namen bekommt
   oder deshalb übersprungen wird.
3. Separat im Diagnoseprofil zwei Launcher-Ziele auf das bestehende
   SCUMM-Profil setzen. Einen nachweislich echten Station-7-Spielstand
   prüfen. Nur Station 7 darf ihn listen, Leuchtturm nicht. Das zeigt,
   dass die Spielstand-Namensräume unabhängig sein können; es zählt
   noch nicht als fertige Installation oder eigene Spiel-ID.

## Versionsgebundener Ausgangsbefund

[ScummVM 2.8.1: Detektor](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/detection_internal.h#L470-L495)
sucht zuerst eine bekannte Dateinamensform.
[Die Tabelle](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/detection_tables.h#L449-L454)
ordnet `tentacle.%03d` dem bekannten DOTT-Profil zu.
[Das Speichermodul](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/saveload.cpp#L924-L928)
bildet den Slot-Dateinamen hingegen aus dem Launcher-Ziel. Ein abweichender
ZIP-Dateiname erzeugt weder eine eigene ID noch einen isolierten Spielstand.

Für die endgültige Abnahme braucht es zwei normal über das Studio ausgegebene
Pakete, die ein Anwender ohne Konfigurationsbearbeitung neben DOTT starten,
unterscheiden und jeweils aus einem eigenen Slot laden kann; danach die
technische Reichweite einer eigenen ID separat gegen Stock ScummVM belegen.

## Gemessen in unverändertem ScummVM 2.8.0

[Diagnose und exakter Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47703392566/artifacts/16009797151):
Beide Referenzexporte werden als `scumm:tentacle`, nicht als eigene Spiele
erkannt. Der zweite Aufruf von `--add` registriert kein Spiel, weil derselbe
vorgeschlagene Zielname schon vergeben ist. Das bloße Umbenennen der gleichen
Bytes führt zu keiner Erkennung. Mit zwei ausdrücklich eingerichteten
Test-Zielen listet Stock ScummVM „Station vor Zeitfenster“ nur unter
`as-station7`, nicht unter `as-lighthouse`. Der bestehende echte Save blieb
unverändert. Keine automatische Einrichtung, kein Release.
