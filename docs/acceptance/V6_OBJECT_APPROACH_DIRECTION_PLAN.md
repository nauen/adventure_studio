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
