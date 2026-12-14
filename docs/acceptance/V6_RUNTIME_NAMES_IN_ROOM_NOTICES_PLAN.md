# Aktuelle Objekt-, Figuren- und Aktionsnamen in einer Meldung

**2-V6, Raummeldungen im regulären Studio nachgewiesen.** Namen aus dem laufenden Spiel in einer normalen
Meldung verwenden. Beispiel: Ein Rätsel wandelt „Konsole“ in „Relais“
um; der nächste Hinweis soll die tatsächlich angezeigte Bezeichnung
einsetzen. Der Autor soll die Namen nicht manuell in jeder Sprachversion
oder Meldung nachführen.

- Im vorhandenen Editor für zusammengesetzte Meldungen eine benannte
  Figur/ein benanntes Objekt oder eine sichtbare Textaktion als Baustein
  auswählen. Eingabe und Vorschau zeigen verständliche Namen; keine
  Platzhaltersyntax als Eingabe, keine numerischen IDs.
- [Gepinnter ScummC-Stringlexer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_lexer.c#L126-L165)
  und [Grammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1914-L1932):
  beide Ersetzungen lesen einen Variablenslot. Die Ziel-ID vor der Ausgabe
  symbolisch zuweisen. Keine aus der Vorschau kopierte Bezeichnung.
- Stock ScummVM [löst Objekt- und Figurnamen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1686-L1707)
  aus dem aktuellen Zustand auf. [Für Aktionsnamen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1605-L1624)
  gibt es einen Textnamen nur für passende aktive Textslots. Bildaktionen
  nicht heimlich als unverifizierte Textsubstitution behandeln. Eine
  verständliche Validierung oder ein ausdrücklich definierter Text-Ersatz
  gehört zum Autorenweg, falls das Modell einen fehlenden Namen zulässt.
- Die belegte Meldungsgrenze und den verwendeten Zeichensatz beibehalten;
  gültige Umlaute nicht durch willkürliche Zeichenlimits verhindern.

## Kleiner erster Nachweis

`tests/check_v6_notice_runtime_names.py` ist **nur ein Quellversuch**.
Zwei echte Aktionen ändern denselben Objektnamen und wählen unterschiedliche
Textaktionen. Unverändertes ScummVM muss am selben Ort „Open: Relay“ und
„Close: Console“ pixelgleich zu zwei getrennten Referenzmeldungen zeichnen.
Erst danach den normalen Browser-Autorenweg, Speichern, frisches Öffnen
mit Desktop/430 px und den bytegleichen echten Spiel-Export prüfen.

### Stock-ScummVM-Quellnachweis

[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/49200927509/artifacts/16712099595)
bestätigte im unveränderten ScummVM beide Vergleiche. „Open: Relay“ und
„Close: Console“ sind jeweils pixelgleich mit ihrer eigenen statischen
Referenz und voneinander unterscheidbar. Das ist noch kein UI-Nachweis:
Der Versuch hat die beiden nativen Platzhalter nach der normalen
Quellerzeugung ergänzt.

Für die Implementierung die für eine Meldung benötigten Operanden vor
der Ausgabe setzen; die Ausgabe liest sie sofort, erst danach wartet
der Ablauf. Einen compilerinternen Namensraum verwenden, keine sichtbaren
Spielwerte mit den Autoren teilen. Wiederholte Bausteine desselben Ziels
dürfen dasselbe Operandensymbol verwenden. Die zulässigen Expansionen aus
den tatsächlichen Projekt-/Sprachdaten ermitteln und gemeinsam im
511-Byte-Meldungspuffer prüfen, statt pro Baustein eine künstliche
Zeichengrenze festzulegen.

## Nachweis im regulären Studio

[Browserexport und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49229382174/artifacts/16724827115):
Beide Varianten im normalen Editor erstellt, gespeichert und frisch bei
1440 und 430 Pixeln geöffnet. Die Downloads sind bytegleich
(`ff8f73ec535ab91d67ebe1da9e55c978f6baeade80595fe9912f451cc8218f76`).
Im jeweiligen Spielzustand ist „Open: Relay / Beasty“ beziehungsweise
„Close: Console / Beasty“ pixelgleich mit der getrennten statischen
Meldung. Beide bisherigen Station-7-Enden und der Kontrollspielstand
bleiben erhalten.

„Spielfigur“ liest den aktuell gesteuerten Actor. Der Spieltest
verwendet die vorhandene Spielfigur; ein Wechsel der Spielfigur ist
nicht Teil dieses Laufzeitnachweises. Weitere Ausgabekanäle und die
vollständige Pflichtabnahme 2-V6 bleiben offen.
