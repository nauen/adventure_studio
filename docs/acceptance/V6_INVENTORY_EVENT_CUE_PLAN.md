# Spielablauf: auf Inventaraktionen reagieren

**Vorbereitung (2-V6).** Unter „Hintergrundabläufe“ einen spielweiten
Ablauf anlegen und bei „Starten“ die Auswahl „Bei einer Inventaraktion“
verwenden. Beispielsweise erkennt ein Statuspult, dass Material
aufgenommen wurde, obwohl der Gegenstand in einem anderen Raum lag.
Die bereits vorhandenen Bedingungen können den aktuellen Spielzustand
prüfen; ein neuer Klick auf das Statuspult ist zum Start nicht nötig.

Die native Benachrichtigung enthält bei einer Aufnahme oder
Besitzerzuweisung die Objekt-ID ([Aufnahme][pickup], [Besitzer][owner],
[Inventarskript][hook]). Das Studio bewahrt die Anzeige auf dem
gleichen nativen Pfad. Es startet erst im nächsten Skriptupdate die
Autoraktion, damit mehrere Meldungen einer zusammengesetzten
Inventaraktion auf den fertigen Zustand treffen. Gleichzeitige
Meldungen können zusammenfallen. Bloßes Neuzeichnen der Anzeige,
Raumwechsel ohne Besitzänderung und das vorbelegte Startinventar
lösen diese Auswahl nicht aus. Kein eigener Objektfilter und kein
Versprechen, gespeicherte Inventare beim Laden erneut auszulösen.

**Nachweis geplant:** Im normalen Editor die Auslösung an einem
bestehenden Ablauf am Desktop wählen, am Handy wieder öffnen und
bytegleich exportieren. Im unveränderten ScummVM zeigt Station 7 am
Pult 0, nach dem Relais 1, nach Raumwechsel ohne Aufnahme weiterhin 1
und nach Aufnahme des Werkzeugs im anderen Raum 2. Den unveränderten
Referenzweg mit beiden Enden und Kontrollspielstand danach wiederholen.

[pickup]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1670-L1693
[owner]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L96-L167
[hook]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L886-L892
