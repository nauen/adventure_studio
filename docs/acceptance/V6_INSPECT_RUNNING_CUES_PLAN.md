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

## Nachweis im regulären Studio

Im bestehenden **Testspiel** einen Interaktionsablauf und unter den
Messwerten „Ablauf läuft: …“ auswählen. Die Ausgabe sagt „ja“ oder
„nein“ statt einer Skriptnummer. Ein Raumablauf ist nur in seinem Raum
verfügbar; spielweite Abläufe sind auch in anderen Räumen auswählbar.

[Desktop-Start und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48790727975/artifacts/16524249518):
Der dort erhaltene unvorbereitete Einzeltest spielt das vorher
in [Chrome gebaute Testspiel](https://github.com/nauen/adventure_studio/actions/runs/48785686122/artifacts/16524120493).
Er misst den lokalen Start von nein zu ja, einen zweiten inaktiven
Ablauf unverändert nein und das Fortsetzen per Enter. Der weitere
Versuch im selben Lauf hat keinen aktiven Vergleichsablauf belegt.

[Desktop-/Handy-Export und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48795667899/artifacts/16528506574):
Im Technikgang sind zum Testpunkt ein Raum- und ein spielweiter Ablauf
aktiv. Beim Schließen stoppt nur der Raumablauf (ja → nein); der
spielweite Ablauf bleibt aktiv (ja → ja). Chrome zeigt beide
Ergebnisse aus dem echten Protokoll nach dem Import. Das normale
Spielpaket ist für Desktop und Handy bytegleich (SHA-256
`12475b66ad91bb0505d1d7513dc8359d4353d5df72fdd4ad05171ecbbb8e52a8`),
enthält keine Testmarken und besteht beide bisherigen Spielenden sowie
den Kontrollspielstand. Die reguläre Autorendatei wurde für die
Messung nicht um ein Hilfsfeld erweitert.
