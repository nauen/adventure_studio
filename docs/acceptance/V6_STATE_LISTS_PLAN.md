# Vorbereiteter ScummC-Abgleich: Rätsel mit einer Wertefolge

Noch keine Umsetzung oder Abnahme. Eine Wertefolge soll in der normalen
Rätselbearbeitung mehrere zusammengehörige Zustände verwalten, ohne
dass ein Autor für jeden Platz einen anders benannten Einzelzähler,
eine versteckte Liste von Opcodes oder ein Skript anlegen muss.

## Was bereits benutzt wird und was wirklich fehlt

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L795-L853)
  stellt dieselbe Funktionsfamilie für ein- und zweidimensionale Felder
  bereit: `dimInt`, `dimBit`, `dimNibble`, `dimByte`, `dimChar`,
  ihre Varianten mit zwei Dimensionen sowie `undim`. Schreiben und
  Lesen sind [Ausdruckssyntax](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1398-L1427),
  keine elf separaten Schaltflächen.
- Studio erzeugt `dimInt` bereits intern. Das [abgenommene Inventarraster](V6_INVENTORY_LAYOUT_PLAN.md)
  lässt Autoren das Raster ändern und verlinkt den dazu angepassten
  Inventarpuffer. Das belegt keine frei authorierbaren Spielzustandsfelder.
  Der reguläre Bedingungs- und Aktionseditor hat bisher benannte
  einzelne Spielvariablen, keine Liste mit eigenständig les- und
  beschreibbaren Plätzen.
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

Der vorbereitete Editor benutzt das normale Aktions- und Bedingungsformular.
Wertelisten haben sichtbare Startwerte und benannte Listenplätze. Frühe
Tests trennen die Daten der drei Plätze, prüfen den Start nur beim
Booten und weisen fehlende Referenzen sowie das Entfernen benutzter
Plätze ab. Die echte Browser-, Export- und Spielstandabnahme steht aus.
