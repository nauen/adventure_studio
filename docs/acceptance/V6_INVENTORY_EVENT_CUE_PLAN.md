# Spielablauf: auf Inventaraktionen reagieren

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Unter „Hintergrundabläufe“ einen spielweiten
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

## Nachweis im regulären Studio

[GitHub Actions mit Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49000329124/artifacts/16628153182)
belegt den regulären Desktopablauf und das bei 430 px wieder geöffnete
Projekt. Beide Exporte sind bytegleich
(`cd882749374ddecd4eb3559693c8ca18897e48f77e0ee75b990b01636d4b2995`).
Im unveränderten ScummVM zeigt das Statuspult der Station 7 zunächst 0,
nach der Aufnahme des Relais 1, nach einem Raumwechsel ohne Aufnahme
weiterhin 1 und nach Aufnahme des Werkzeugs im anderen Raum 2.
Beide bisherigen Spielenden wurden wieder erreicht. Der bestehende
Kontrollspielstand blieb unverändert. Besitzübergabe und Laden sind
keine separaten Nachweise dieses Auslösers.

[pickup]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1670-L1693
[owner]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L96-L167
[hook]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L886-L892
