# Eingabe oder Zeiger verbindlich in einen bekannten Zustand setzen

Vorbereitung für eine eigenständige Autorenaufgabe: Nach Abbruch oder
Rückkehr zur normalen Steuerung einen Kanal bewusst neu setzen, auch
wenn zuvor andere Abläufe Haltebedingungen gesammelt haben. Mauszeiger
und Spieleingabe bleiben getrennt. Das gewöhnliche vorübergehende
Sperren/Freigeben soll weiterhin nur die eigene Sperre ändern.

Der [klassische v6-Handler][v6] setzt den nativen Zeiger- bzw.
Eingabezustand bei den vier harten Befehlen direkt auf 0 oder 1.
Die vier weichen Befehle ändern dagegen den bisherigen Zähler. Die
normale Projektsteuerung hat eigene Sperren für Raumskript, Szene und
Autor. Eine neue absolute Aktion braucht eine ausdrückliche Reichweite:
„verbindlich freigeben/sperren; ältere Sperren dieses Kanals ersetzen“.
Nicht einfach die vorhandenen, zusammensetzbaren Aktionen umdeuten.

## Vertragsprüfung

1. **Stock-Sonde:** Beide Kanäle ausgehend von 1 zweimal weich sperren.
   Danach die beiden Zustände getrennt absolut auf 1 setzen, getrennt
   auf 0 setzen und wiederholt normal öffnen. Die gespeicherten
   SCUMM-Variablen 52 und 53 sind zwei getrennte Zustandszeugen;
   der erste Schalter darf den jeweils anderen nicht ändern.
2. **Autorenaktion:** Alte Sperren, die durch einen absoluten Befehl
   bereits aufgehoben wurden, dürfen bei Escape, Ende der Szene oder
   Raumaustritt keinen Zähler ein zweites Mal erhöhen. Stock ScummVM
   weist einen Zeigerwert über 1 ausdrücklich zurück. Separat
   nachweisen, dass neue Sperren nach dem absoluten Befehl weiterhin
   korrekt zu ihrem Autor oder Ablauf gehören. Keine willkürliche
   Zeit- oder Verschachtelungsgrenze einführen.
3. **Reguläre Abnahme:** Eine normale Szene und eine unabhängige
   Sperre kombinieren; den absoluten Schalter für genau einen Kanal
   auslösen. Erneut öffnen und im bytegleichen Spielpaket tatsächlich
   Klickwirkung sowie Zeigersichtbarkeit getrennt beobachten.
   Schließpfade normal/Escape sowie den Wechsel in einen anderen
   Raum prüfen. Alte Projekte und vorhandene weiche Aktionen bleiben
   unverändert. Kein verstecktes Expertenmenü.

[v6]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1283-L1358

## Nachgewiesene Stock-Semantik

[Die gezielte Stock-Sonde](https://github.com/nauen/adventure_studio/actions/runs/48521069538/artifacts/16393295163)
liest beide offiziellen Spielvariablen unmittelbar hinter jedem
nativen Befehl. In Reihenfolge (Zeiger, Eingabe) sind die sechs
Paarungen (-1,-1), (1,-1), (1,1), (0,1), (0,0), (1,1) bestätigt.
Absolutes Setzen betrifft nur den ausgewählten Kanal, auch nach zwei
verschachtelten Halteoperationen. Das ist noch kein normaler
Studio-Autorenweg und testet nicht das Aufräumen eines alten
Projekt-Halters nach dem absoluten Befehl.

## Vor der Umsetzung: tatsächliche Besitzer auseinanderhalten

Der aktuelle Export setzt weiche Sperren an drei verschiedenen Stellen:
Roads Show-/Hide-Cursor-Skripte, ein im Projekt geführter Autor-Halter
je Kanal und lokale Szenen-Sperren mit eigener Escape-/Ende-Abwicklung.
Die Road-Route verwendet bisher eine gemeinsame Sichtbarkeitsmarke
für beide Kanäle. Der neue absolute Befehl für genau einen Kanal darf
diese Marke nicht global verwerfen und den anderen Kanal verändern.

Eine kleine mögliche Lösung ist eine Besitzmarke je Kanal. Der
absolute Wechsel verwirft alte Marken nur für diesen Kanal. Normale
Szenen nehmen beim Sperren ihre aktuelle Marke mit und geben sie nur
dann zurück, wenn sie noch gültig ist. Road und dauerhafter Autor-Halter
müssen getrennt und über dieselbe Regel abgewickelt werden. Projektexporte
ohne die neue Aktion behalten ihren bereits geprüften Code vollständig.
Nicht vorab eine allgemeine neue Eingabe-Architektur oder separate
Expertenansicht entwickeln. Vor Integration insbesondere dieselbe Szene
zweimal ausführen, eine ältere auslaufen lassen und beobachten, dass
sie die neuere Sperre nicht vorzeitig freigibt. Dieselbe Prüffolge
mit bewusst absolut gesperrtem Grundzustand und anschließendem neuen
weichen Halter durchführen: neue Freigabe endet bei 0, nicht bei 1.


## Nachweis im regulären Studio

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/48528859329/artifacts/16398911713) speichert und öffnet alle vier getrennten
Varianten im normalen Interaktionseditor erneut. Desktop und 430 px
erzeugen bytegleiche ZIPs (SHA-256 7e57649366c39156225ceb3f27a38e5fa38a81a603577e9d7c7ddad3b537f2c5).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48528859329/artifacts/16398911713) spielt genau diesen Export. Eingabe
wird trotz zwei älterer Sperren wieder benutzbar, während der Zeiger
unsichtbar bleibt. Escape beendet nur die noch gültige Szenensperre;
eine neu gesetzte Eingabesperre blockiert weiterhin echte Klicks und
kann normal freigegeben werden. Separate Szenen schalten Zeiger und
Eingabe jeweils aus und ein, ohne den anderen Kanal zu ändern.
Beide bisherigen Station-7-Endläufe und der Kontrollspielstand bleiben.
