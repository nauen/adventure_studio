# ScummC v6: Rätsel mit einer Werteliste

Eine Werteliste verwaltet in der normalen Rätselbearbeitung mehrere
zusammengehörige Zustände. Autoren brauchen dafür weder einen eigenen
Einzelzähler pro Platz noch ein Skript.

## Quell- und Laufzeitvertrag

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L795-L853)
  stellt dieselbe Funktionsfamilie für ein- und zweidimensionale Felder
  bereit: `dimInt`, `dimBit`, `dimNibble`, `dimByte`, `dimChar`,
  ihre Varianten mit zwei Dimensionen sowie `undim`. Schreiben und
  Lesen sind [Ausdruckssyntax](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1398-L1427),
  keine elf separaten Schaltflächen.
- Studio erzeugt `dimInt` bereits intern. Das [abgenommene Inventarraster](V6_INVENTORY_LAYOUT_PLAN.md)
  lässt Autoren das Raster ändern und verlinkt den dazu angepassten
  Inventarpuffer. Das belegt keine frei authorierbaren Spielzustandsfelder.
  Wertelisten ergänzen die benannten einzelnen Spielvariablen im
  regulären Bedingungs- und Aktionseditor mit
  eigenständig les- und beschreibbaren Plätzen.
- [Stock ScummVM v2.8.0](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L282-L339)
  reserviert im klassischen Profil jeweils Obergrenze plus eins;
  klassische nicht-textuelle Feldtypen werden dort intern als Integer
  behandelt. Deshalb nicht aus mehreren Compiler-Namen mehrere
  getrennt belegte Speicherformate machen. Zeichenketten bleiben
  getrennt. Eine neue Dimensionierung ersetzt den alten Speicher;
  nicht bei jedem Raumwechsel wieder initialisieren. Ungültige
  Zugriffe können [den nativen Ablauf abbrechen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L393-L427);
  Grenzwerte im Studio und zur Laufzeit korrekt behandeln.

## Konkreter Autoren- und Spielnachweis

Im bestehenden Professor-Projekt drei Anzeigeplätze eines Codes im
Archiv als **eine** benannte Wertefolge anlegen, statt drei
unabhängiger Variablen. Einen Platz im regulären Rätselablauf setzen,
die beiden Nachbarplätze unverändert lassen und eine zusätzliche
Hinweisvariante an genau den geänderten Platz binden. Die normalen
Foto- und Archivwege bleiben gleich.

1. Den ersten und letzten gültigen Platz benutzen, einen ungültigen
   Platz ausdrücklich zurückweisen. Das Formular zeigt Platz 1 als
   ersten Platz, nicht einen nativen Bytecode-Index.
2. Speichern, Studio schließen, neu öffnen. Name, Anfangswerte,
   gewählter Platz und Vergleich bleiben erhalten. Den geprüften
   Download unverändert in ScummVM verwenden.
3. Im Spiel zunächst den alten Hinweis sehen, nur einen Platz setzen,
   den neuen Hinweis prüfen, Raum verlassen und zurückkehren. Einen
   nativen Spielstand mit dem geänderten Platz laden, ohne die
   Nachbarplätze oder den Hinweis zu verlieren. Die bisherigen Wege
   und Enden erneut prüfen.

Das erste vollständige Paket wäre eine Wertefolge aus vorzeichenbehafteten
Zahlen mit normalem Setzen und Vergleichen. Variable Indizes,
zweidimensionale Felder, Zeichenketten, Neudimensionieren/Freigeben
und die eigenständige Reihenfolge-Operation `shuffle` bleiben im
Abgleich separat und werden nicht aus diesem Nachweis abgeleitet.

## Belegter Autorenablauf (07.12.2026)

Im [normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/47769706477/artifacts/16037912768) wurde „Archivcodes“ mit drei
Plätzen angelegt, im regulären Projekt gespeichert, in einer frischen
390-Pixel-Browsersitzung geöffnet und exportiert. Ziehen am Foto schreibt
nur Platz 2; Ansehen setzt für den neuen Hinweis zusätzlich voraus, dass
die Nachbarplätze unverändert sind.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47770161932/artifacts/16037393442) verwendete denselben
Download: vor dem Ziehen kein neuer Hinweis (0 veränderte Pixel im
Hinweisbereich), danach 1084 und nach Neustart mit dem gespeicherten
Spielstand erneut 1084. Beide ursprünglichen Enden bestanden.
Ein separater Raumwechsel mit diesem Listenwert ist nicht belegt.

Der [Compiler-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47770820064/artifacts/16037029457) bestätigt, dass nach Löschen
einer Liste ihre freie Kennung wiederverwendet werden kann, auch wenn
eine andere Liste mit längerer ähnlicher Kennung existiert. Das geprüfte
ursprüngliche Export-ZIP blieb bytegleich.

Auch **Spielvariable ändern** für einen Listenplatz ist mit aktiviertem
Escape exportierbar. Der [bisherige Compilerfehler](https://github.com/nauen/adventure_studio/actions/runs/47778853956/job/146492626555)
ist mit derselben Projektvariante [behoben](https://github.com/nauen/adventure_studio/actions/runs/47779101708/artifacts/16041098617).
[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47779505621/artifacts/16041838345)
bestätigt: Normal bleibt die Eingabe während der Wartezeit gesperrt;
Escape gibt sie sofort frei. Der Hinweis erscheint in beiden Fällen
mit genau der einmaligen Änderung, nicht mit einem doppelt erhöhten Wert.
