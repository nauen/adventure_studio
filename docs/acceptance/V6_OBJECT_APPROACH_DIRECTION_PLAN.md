# Objektausrichtung: festlegen und im Spiel abfragen

Ein normaler Anlaufpunkt reicht nicht, wenn ein Rätsel unterscheiden soll,
welche Seite ein Schalter, Eingang oder eine Maschine dem Spieler zuwendet.
Die Einstellung gehört zur vorhandenen Objektposition. Autoren wählen eine
Himmelsrichtung, nicht die Nummer einer nativen Konstante. Für native
Bedingungen darf der Ablauf die Richtung eines vorhandenen Objekts abfragen.

- Der gepinnte [ScummC-Objektparser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L771-L786)
  unterstützt `dir`, Studio speichert derzeit keine solche Eigenschaft.
  Bestehende Objekte ohne explizite Einstellung müssen bytegleich bleiben.
- [`getObjectDir`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L279-L283)
  liefert die native Richtung. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L503-L506)
  liest beim normalen v6-Objekt die unteren zwei Bits; [die Zuordnung
  der klassischen Werte](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/util.cpp#L41-L57)
  ist West, Ost, Süd, Nord = 0, 1, 2, 3. 0 also nicht als „unbekannt“
  verwenden. Die [Abfrage](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L1657-L1669)
  unterscheidet Figuren und Raumobjekte. Figuren besitzen bereits passende
  Auswahl- und Prüfpfade; nicht als Ersatz für die Objektfunktion werten.
- Native Objektabfragen für nicht geladene Objekte nicht ungeprüft
  ausführen. Die vorhandenen Räume/Objektauswahl und Spielwerte verwenden.
  Keinen zweiten Richtungseditor neben bestehenden Objektpositionen bauen;
  zuerst prüfen, welche bestehende Auswahl am besten passt.

## Erste vollständige Abnahme

In Station 7 zwei eingebundene Objekte mit unterschiedlichen Richtungen
speichern, erneut bearbeiten und am Handy öffnen. Den tatsächlichen Wert
aus dem Spiel (keine Wiederholung der Modellkonstante) in zwei getrennten
Tests abfragen. West muss vom Nicht-Treffer unterscheidbar bleiben. Prüfen,
dass ein altes Projekt ohne Richtung im Export unverändert bleibt und
beide Spielenden samt gespeichertem Kontrollpunkt bestehen. Zusätzlich
beobachten, welche V6-Bewegungsabläufe die eingestellte Richtung direkt
auswerten, bevor Anlauf- oder Türeffekte versprochen werden.

## Nachweis im regulären Studio

Station 7: West und Nord wurden an zwei Raumobjekten im normalen Editor
gespeichert, bei 430 px wieder geöffnet und in einem Interaktionsablauf
als aktuelle Spielwerte abgefragt. Im unveränderten ScummVM stimmen die
tatsächlichen Werte 0 und 3 mit getrennten Vergleichsmeldungen überein.
Beide Enden und der Kontrollspielstand bleiben erhalten. Desktop und
Handy exportierten bytegleich (SHA-256 `97da4229205d3088817d181acd9a911ba709f30ee2c83d3f82ea55bd1f6db2d2`).
[Prüfartefakt](https://github.com/nauen/adventure_studio/actions/runs/48423773061/artifacts/16345300310).

Das Auslesen nicht geladener Objekte ist durch den Exportcode
abgesichert; der Rückgabewert −1 ist noch nicht separat in ScummVM
nachgewiesen. Das Verhalten beim Anlaufen oder Betreten eines Raumes ist
nicht Teil dieses Nachweises.
