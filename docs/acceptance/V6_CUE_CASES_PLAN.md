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

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48726807121/artifacts/16494020497):
In Station 7 sind drei Werte und der Sonst-Weg im vorhandenen
Hintergrundablauf bearbeitet. Der wieder geöffnete Stand exportiert
bei 1440 und 430 Pixeln bytegleich (SHA-256
`32b8a727ddab6d014824b50a5906444f9cf426e1011d11d290e328cb31b636d2`).

Im unveränderten ScummVM laufen beide belegten Fälle, der leere Treffer
lässt den Prüfwert unberührt, und der Sonst-Weg greift nur ohne Treffer.
Der erste Fall ändert den Auswahlwert, ohne in den zweiten Fall zu
wechseln. Alle vier Fälle erreichen die gemeinsame Fortsetzung.
Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.
