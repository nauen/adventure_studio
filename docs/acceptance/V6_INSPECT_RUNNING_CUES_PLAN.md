# Im Testspiel nachsehen, ob ein benannter Hintergrundablauf läuft

Wenn ein Warnsignal unerwartet fehlt, soll der Autor im vorhandenen
**Testspiel** erkennen können, ob der betreffende Hintergrundablauf an einer
gewöhnlichen Interaktion startet oder endet. Bisher sind dort gespeicherte
Spielwerte, Objektzustände und Inventaranzahlen auswählbar. Eine temporäre
Hilfsvariable im Rätsel ist dafür keine Lösung.

- Unter den vorhandenen Messwerten „Ablauf läuft: …“ mit dem Autorennamen
  anbieten. Nur lokale Abläufe des Testraums sowie spielweite Abläufe sind
  auswählbar. Den fachlichen Bezeichner speichern bzw. weiterreichen, keine
  Scriptnummer; doppelte sichtbare Namen mit Raum oder Umfang unterscheiden.
- Dieselbe native Zuordnung wie bei bestehenden Bedingungen für laufende
  Hintergrundabläufe verwenden. Der ScummC-Name `isScriptRunning` prüft
  einen laufenden Skriptslot, nicht die Nummer einer Objektinteraktion.
  Lokale und spielweite Namen erst in der vorhandenen Raumkompilation
  auflösen. Unbekannte oder nicht erreichbare Auswahl ablehnen.
- Die Messung vor und nach derselben Interaktion bleibt in der vorhandenen
  Testausgabe. Kein neuer Debugger, keine persistenten Hilfswerte im
  Spielprojekt, keine Instrumentierung des normalen Spielpakets.

**Kleine Abnahme:** In einem normalen Station-7-Testpunkt starten und stoppen
zwei getrennte Aktionen denselben benannten, ausreichend lange wartenden
Ablauf. Im unveränderten ScummVM zeigt der jeweilige separate Testexport
`vorher 0, nachher 1` bzw. `vorher 1, nachher 0`. Bei der Stoppmessung startet
der Ablauf vorher über seine normale andere Interaktion. Eine nicht
gewählte Interaktion hält nicht an; ein anderer aktiver Ablauf reicht nicht
für den Messwert. Desktop und Handy zeigen dieselbe Auswahl; der Standard-
Export bleibt bytegleich und erreicht die bisherigen Enden. Mehrere
gleichzeitige Instanzen werden hier nicht gezählt: Die native Frage lautet
nur, ob mindestens eine passende Instanz läuft.

Dies ist ein Prüfplan und kein bereits ausgelieferter Autorenweg.
