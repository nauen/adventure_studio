# Temporäre Werte in parallelen Hintergrundabläufen

**Im normalen Studio und unveränderten ScummVM nachgewiesen; keine vollständige Phase.**
Der Editor kann beim Start einen vorhandenen Spielwert kopieren und
später unverändert lesen. Zwei gleichzeitig laufende Wartungsprüfungen
sollen zusätzlich unabhängig rechnen können, ohne sich dabei denselben
globalen Zwischenstand zu überschreiben. Globale Spielwerte bleiben
für ausdrücklich übernommene Ergebnisse erhalten.

## Kleinster vollständiger Autorenweg

- Im vorhandenen Bereich für Hintergrundabläufe einen benannten
  „Temporären Wert“ anlegen. Er gehört nur zu diesem Ablauf, beginnt
  für jeden Start bei null und bleibt über Wartepunkte und interne
  Wiederholungen bestehen. In den vorhandenen Wertaktionen „setzen“
  und „ändern“ ist der lokale Wert auswählbar. Kein Expertenmodus
  und keine gemeinsame versteckte globale Variable als Ersatz.
- Einen temporären Wert ausdrücklich in einen vorhandenen Spielwert
  ausgeben, damit die anschließende Bedingung oder Meldung außerhalb
  des Ablaufs ihn nutzen kann. Kein neuer global sichtbarer Zustand,
  wenn kein Ergebnis ausgegeben wird. Effekt eines Abbruchs ist
  dasselbe wie bei anderen Ablaufaktionen: nicht ausgeführte
  Ergebnisübernahmen finden nicht statt.
- Wiederholte Starts dürfen unterschiedliche eigene Zwischenergebnisse
  halten. Ein zweiter Start desselben Ablaufs bekommt keinen alten
  Wert, wenn bereits eine Instanz wartet. Geltungsbereich der Routine
  und Lebensdauer des lokalen Werts sind getrennte Entscheidungen.

## Vertrag für Modell und Compiler

- Der [v6-Start](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L93-L107)
  initialisiert einen eigenen Script-Slot. [Argumentauflistung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L470-L486)
  füllt übrige Plätze mit null; [Schreiben](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L819-L831)
  adressiert die aktuell laufende Instanz, nicht den sichtbaren Raum.
- Gemeinsamer Platzbedarf aus Startparametern, Autorenwerten und
  internem Wiederholungszähler: höchstens 16 beim
  [gepinnten v6-Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_target.c#L40-L52).
  Kein kleineres Editorlimit; rechtzeitig erklären, wie viele Plätze
  die gewählte Routine verwendet. Keine neuen Compiler-Symbole aus
  ungeprüften Namen erzeugen. Das vorbereitete Layout hat exakte
  Verschiebungen und eine Prüfung bis zur letzten Adresse.
- Parameterring unverändert lassen. Geplante Reihenfolge: übergebene
  Werte, lokale Deklarationen, danach der optionale Schleifenzähler.
  Schleifen-Byteprüfung muss die neue Zähleradresse kennen; ohne
  temporäre Werte bleiben bestehende Deklaration, Signatur und Bytes
  unverändert. Editor, Speicherung, Compiler und Abnahme müssen
  dieselbe Zählung verwenden.

## Nachweis vor Produktintegration

In Station 7 dieselbe Wartungsroutine zweimal über zwei Schaltflächen
mit den Eingaben 7 und 41 starten, bevor der erste Aufruf fertig ist.
Die laufenden Instanzen berechnen unabhängig 8 und 42. Nach jeweils
gleicher Wartezeit schreibt jede ihr Ergebnis ausdrücklich in denselben
Spielwert; die beiden Änderungen werden nacheinander beobachtet. Ein
neuer Aufruf startet bei null, Abbruch schreibt kein Ergebnis.
Original-Spielwerte unverändert bis zur Übernahme. Projekt
am Desktop speichern, bei 430 px öffnen, normale Exporte bytegleich,
genau dieses Paket in unverändertem ScummVM prüfen. Die bestehende
Grenzprobe für 16 Slots mit oder ohne Schleife erhalten.

[Die separate Quellsonde](https://github.com/nauen/adventure_studio/actions/runs/48598713774/artifacts/16430941108) setzt den echten Slot im ScummC-Skript ein. Zwei überlappende Aufrufe starten beide bei null und liefern 8 bzw. 42; ein späterer dritter startet erneut bei null. Diese Quelle ist ausdrücklich kein Nachweis des Studio-Formulars und ersetzt keine Produktabnahme.

## Nachweis im regulären Studio

[Chrome Desktop und 430 px, exakter Export und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48601660145/artifacts/16432912563).
Zwei gleichzeitig laufende Wartungsprüfungen verwenden denselben
temporären Wertnamen. Die erste berechnet 8, die zweite 42, obwohl
sie sich zeitlich überlappen. Erst der ausdrückliche Ausgabeschritt
schreibt den Spielwert. Zwei später gleichzeitig gestoppte Aufrufe
lassen das letzte Ergebnis 42 unverändert. Die beiden bisherigen
Station-7-Enden und der Kontrollspielstand bleiben erhalten.
Der übergreifende Vergleich und Quellbeleg haben bewusst getrennte
[Nativevidenz](https://github.com/nauen/adventure_studio/actions/runs/48598713774/artifacts/16430941108).

ZIP-SHA-256: `700b0c622e4fe57c5be54273f011fdf30deecc9f0ba0bbffb4adb9e1d0d05fd3`. Nicht durch diesen Nachweis
abgedeckt sind Speichern/Laden einer noch laufenden Instanz oder
allgemeine Ausdrücke mit temporären Operanden.
