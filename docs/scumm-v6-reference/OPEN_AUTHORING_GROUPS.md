# Noch ungeprüfte ScummC-v6-Einträge: vier Autorenaufgaben

Arbeitsstand nach #917. Die 16 unten aufgeführten Compiler-Einträge sind
im [Abgleich](SCUMMC_ABGLEICH.md) noch „Nicht geprüft“. Das sind nicht 16
fehlende Studio-Funktionen. Diese Liste trennt beobachtbaren Nutzen von
Aliasnamen, Geräte-/Zielgrenzen und noch unbewiesenen Varianten. Sie ersetzt
nicht die Inventur von Ressourcen und Werkzeugen.

| Autorenaufgabe | Einzelne ScummC-Namen | Was heute schon geht | Was vor einer Änderung zu klären ist |
| --- | --- | --- | --- |
| Sprechzeile, Gedanken und Meldung inszenieren | actorPrintColor, egoPrintColor, egoPrintClipped, egoPrintLeft, printOverhead, printMumble | Sprechfarbe an der Figur wählen; aktuelle Spielfigur oder benannte Figur positionieren, links ausrichten, rechts begrenzen oder ohne Mundbewegung sprechen lassen. | X/Y, links und Rand der gesteuerten Figur zusammen aus dem vorhandenen Export nachweisen. Der klassische Sprecher nimmt seine Figurenfarbe, nicht automatisch die Farbe des Textparsers. Bei sprecherlosen Meldungen erst belegen, ob Overhead und Mumble überhaupt einen eigenen sichtbaren Unterschied ergeben. |
| Textvorgabe wiederverwenden oder Text gezielt entfernen | actorPrintEnd, egoPrintEnd, cursorPrintEnd, cursorPrintOverhead, clearCharsetMask | Gemeinsame Spieltextvorgabe ist bereits für Raummeldung und Spielfigur nutzbar; separater Bildtext kann beim Neuzeichnen verschwinden. | Actor und Ego verwenden den gemeinsamen Vorgabekanal; separater Bildtext nicht. Prüfen, ob Bildtext überhaupt einen eigenen dauerhaft wiederverwendbaren Standard braucht. Die Schriftmaske ist kein sichtbarer Text: beim Weiterzeichnen prüfen, ob das Löschen alter Maskenbits einen eigenständigen Autorennutzen hat. |
| Spielschrift im Projekt einsetzen und bei Bedarf wechseln | initCharset, loadCharset, nukeCharset, setCharsetColors | Eigene native CHAR-Datei in der normalen Oberfläche prüfen, zuweisen und speichern. | Projektweite Zuweisung ist nicht der Nachweis für eine temporär zweite Schrift im laufenden Spiel. Laden, Freigabe und Farbtabelle erst als gemeinsames Autorenproblem prüfen, nicht vier neue Regler. |
| Musik beim Laden eines spielgesteuerten Zwischenstands behandeln | saveSound | Spielgesteuerte Zwischenstände sind im normalen Ablauf vorhanden. | Kein Sound-Download. Bei DOTT überschreibt der Raum-Speichervorgang die Tonentscheidung anhand seines Slots. Bevor eine Auswahl angeboten wird, muss ein definierter Wiederherstellungs-/Fortsetzungsfall im Zielprofil wirklich funktionieren. Musik-Sondervarianten bleiben nachrangig. |

## Für den nächsten Durchgang

1. **Vorhandenes belegen:** ein vorhandener Sprechablauf mit der aktuellen
   Spielfigur und derselben Zeile im sauberen Kontrolllauf. Die Wege
   [aktuelle Spielfigur](../acceptance/V6_CURRENT_PLAYER_SPEECH.md),
   [rechte Textgrenze](../acceptance/V6_TEXT_CHANNEL_COVERAGE_PLAN.md) und
   [gemeinsame Vorgabe](../acceptance/V6_SHARED_TEXT_LAYOUT.md) wiederverwenden;
   erst kombinieren oder erweitern, wenn der konkrete Nachweis fehlt.
2. **Echte Lücke aussondern:** Falls ein normaler Textablauf beim Neuzeichnen durch alte Maskenbits
   sichtbar falsch bleibt, erst eine kleine native Gegenprobe in Station 7
   machen. Maskenbits löschen ist weder Sprechen stoppen noch Bildtext
   zurücksetzen. Keine UI für wirkungslose Parser-Flags.
3. **Rest getrennt halten:** Schriftwechsel und Musik-Speicherverhalten
   nicht unbesehen vor große Autorenabläufe ziehen. Ein Nachweis kann
   mehrere Einträge abdecken, ändert aber keine Produktabnahme von selbst.

## Maßgebliche Quellstellen

- [ScummC-Print-Familien und Argumente](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L26-L114);
  [Kanalwahl](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832)
  und [gemeinsamer Parser](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725).
  End speichert Vorgaben; es löscht keinen sichtbaren Text.
- [Farbwahl beim tatsächlichen Actor-Sprechen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3480-L3510)
  und [eigenes Zeichnen für Bildtext](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1212-L1284).
- [Kernel-Aufruf zum Räumen der Schriftmaske](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3226-L3228),
  [Pufferwirkung ohne sichtbares Löschen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L1271-L1329),
  [Laden/Freigeben der Schriftressource](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2061-L2068)
  [Farbtabelle der Standard-Bildtextschrift](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1342-L1350)
  und [Initialisierung der beiden Standardschriftkanäle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1815-L1827).
- [Tonspeicherflag](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3280-L3282)
  und [DOTT-Slot-Vertrag](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2134-L2140).
