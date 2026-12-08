# Station 7: Im Testprotokoll sehen, ob eine Verzweigung erreicht wurde

Phase 2, regulärer Autorenweg für ScummC `dbgPrint`; erst nach dem
Browser- und Laufzeitnachweis als Teilbeleg zählen. Keine neue
Produktabnahme und kein Ersatz für den interaktiven `scvm`-Debugger.

## Kleinste vollständige Variante

Eine Autorin möchte herausfinden, ob ein Klick am Statusfeld seinen
vorgesehenen Ablauf erreicht. Im normalen Interaktionsformular fügt sie
**Testmarke protokollieren** mit einem eindeutigen Text hinzu. Die Marke
gehört zum Ablauf und bleibt nach Speichern und Wiederöffnen erhalten.
Sie ist kein Untertitel, erzeugt kein Bild/Audio und wartet nicht.

ScummC stellt `dbgPrintBegin` und `dbgPrint` bereit. Im unveränderten
ScummVM führt der [v6-Opcode](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2614-L2616)
in den [Diagnosekanal](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L112-L128).
Der Text erscheint nur bei aktivierter Laufzeitdiagnose. Die native
500-Byte-Konvertierung verlangt einen abschließenden NUL; das Studio
prüft tatsächlich kodierten Text auf maximal 499 Bytes. Positionen
wurden nicht eingeschränkt: Ein Logeintrag hat keine Bildschirmposition.

## Abnahme

- Desktop: das vorhandene Station-Projekt öffnen, die Marke nur am
  Statusfeld bei **Ziehen** einsetzen und speichern. Desktop und
  Handy öffnen sie erneut (mit Prozent- und Anführungszeichen) und
  erzeugen identische Projekt- und Spieldateien.
- Im identischen ScummVM-Export dürfen weder der Einstieg noch die
  Nachbaraktion **Schließen** diese Marke ausgeben. **Ziehen** erzeugt
  bei eingeschalteter Diagnose genau die markierte Zeile, ohne einen
  Text im Spiel zu zeichnen. Ohne Diagnose muss die Ausgabe fehlen.
- Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
  Live-Kontrollpunkte, Variableninspektion und Steuerung des Interpreters
  werden getrennt geprüft; keine Entwicklerskript-Konsole im normalen UI.

## Nachweis im regulären Studio

[Speichern, Wiederöffnen und Export auf Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/47981586338/artifacts/16132917925)
erzeugen genau dieselbe Projektdatei und dasselbe ZIP wie der
[gespielte Export](https://github.com/nauen/adventure_studio/actions/runs/47979097561/artifacts/16132356180). ScummVM protokolliert die Marke bei aktiver
Diagnose einmal, sonst gar nicht. In beiden Fällen bleibt der
Testmarkentext unsichtbar; ein normaler Beschriftungs-Kontrollfall
ist weiterhin sichtbar. Beide bisherigen Endläufe und der
Kontrollspielstand bestehen.
