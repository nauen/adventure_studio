# Mehrere Ausgänge für einen Spielwert

Der vorhandene Wenn/Sonst-Schritt bearbeitet einen Vergleich. Für ein
Rätsel mit mehreren Betriebszuständen soll der Autor denselben Spielwert
einmal wählen und mehrere benannte Ausgänge mit den normalen Aktionen
belegen können. Beispiel: In Station 7 wählt ein gespeicherter Wert aus
mehreren tatsächlichen Betriebszuständen des Statuspults, mit einem
gewöhnlichen „Sonst“-Weg für alle anderen Werte. Es werden keine
separaten Hintergrundabläufe gestartet.

[ScummC-Quellgrammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1283-L1335)
und [Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L1080-L1198)
belegen die Auswahl eines Werts mit mehreren Fällen. Studio bietet
zunächst genau einen Weg je konkretem Zahlenwert, optional „Sonst“.
Ein absichtlich leerer Treffer überspringt „Sonst“. Fälle dürfen nicht
ungefragt in weitere Fälle übergehen. Keine Aussage über native
Fallverkettung, wechselnde Ausdrücke oder alle Skriptkontexte.

## Abnahme vor der Integration

- Am normalen Hintergrundablauf eine Auswahl mit zwei belegten und
  einem leeren Zweig sowie „Sonst“ anlegen; vorhandene Aktionsliste
  verwenden, keine neue Detailansicht für Quellcode. Doppelte Werte im
  Formular abweisen, ohne den gespeicherten Ablauf zu verändern.
- Die Entscheidung erfolgt erst beim Erreichen des Schritts. Der erste
  Zweig ändert den ausgewählten Spielwert während des Ablaufs. Trotzdem
  wird nicht in den zweiten Zweig gewechselt. Alle gewählten Fälle und
  der „Sonst“-Fall führen danach zum gemeinsamen Folgeschritt.
- Nach dem Wiederöffnen bei 1440 und 430 Pixeln bytegleich exportieren.
  In unverändertem ScummVM beide belegten Fälle, den leeren Treffer, den
  Ersatzweg und die anschließende gemeinsame Aktion beobachten.
  Beide Station-Enden und Kontrollspielstand bleiben erhalten.

Vorbereitung: Eine kleine Auswahlprojektion für den nativen Export und
Tests für Eindeutigkeit, genau einen gelesenen Wert und expliziten
Abschluss jedes Treffers. Modell, Editorintegration, Kompilierung und
nativer Spielnachweis sind noch offen.

Der native Projektvertrag speichert die Falllisten, öffnet sie wieder
und prüft verschachtelte Ressourcen mit demselben Durchlauf wie
Wenn/Sonst. Der Export baut die Fallarme aus den normalen Aktionen
und setzt die gemeinsame Fortsetzung hinter die Auswahl. Modelltests
belegen den erzeugten Quelltext. Das ist noch kein Compiler- oder
Spielnachweis; der sichtbare Editor ist der nächste Schritt.
