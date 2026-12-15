# Mehr Sprachen im normalen Spielmenü

Der normale Studio-Export verwendet derzeit bei sechs bis neun gültigen
Sprachen statt der sichtbaren Auswahl nur Zifferntasten. Zehn oder mehr
Sprachen scheitern schon im Bootstrap, obwohl das vorhandene Katalogmodell
bis zu 16 zulässt. Das sind Grenzen der Studio-Integration, keine belegten
Grenzen von SCUMM v6. Ziel dieses Pakets ist der vollständige Autorenweg
für die bereits gültigen Kataloge. Andere Locale-Formate und die separate
Kataloggrenze von 16 werden hier nicht als native Grenzen ausgegeben.

- Bis fünf Sprachen bleibt die heutige Mausbedienung ohne zusätzliche
  Menüstufe erhalten. Bei mehr Sprachen bleibt dieselbe sichtbare
  Bildschirmzeile erreichbar und wechselt über eine sichtbare Aktion
  zwischen Seiten. Kein Zugriff nur per Tastatur, kein externes Skript und
  kein neuer Expertenbereich.
- Die Auswahl wird weiterhin als SCUMM-Spielzustand gespeichert. Ein
  Sprachwechsel ändert Dialog, Objektname und Stimme konsistent. Die
  aktuell gewählte Sprache bleibt nach Raumwechsel, Kameraschwenk und
  Laden sichtbar bzw. über ihre Seite erreichbar; die Seite darf keine
  Sprachumschaltung auslösen.
- Gezielter Nachweis für 5, 6, 10 und 16 gültige Sprachen. In einem
  bestehenden Station-7- oder Leuchtturm-Projekt einen zehner-Katalog im
  Studio importieren, speichern, erneut öffnen und das native ZIP direkt
  aus dem Editor laden. In unverändertem ScummVM mindestens erste,
  letzte und eine Sprache hinter der ersten Seitengrenze auswählen,
  zurückblättern und den gleichen Stand nach Speichern/Laden prüfen.
- Der Test muss positive sichtbare Auswahl und einen tatsächlichen
  Text-/Stimmwechsel prüfen. Auch ein leerer Platz der letzten Seite
  darf weder Sprache noch Verben, Inventar oder Rauminteraktionen ändern.
  Die bisherigen Kurzwege und das kleine unveränderte Menü bleiben
  Regression. Nur die ersten neun sichtbaren Tastenkürzel sind optional.

## Abnahme auf dem normalen Studio-/Spielpfad

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47617131644/artifacts/15974246422)
hat einen Katalog mit zehn Sprachen im regulären Interaktionseditor
angehängt und im Leuchtturm-Projekt gespeichert. Das wieder geöffnete
Projekt speicherte denselben Inhalt bytegleich. Ein alter Fünfer-Deckel
im gemeinsamen Untertitel-/Sprach-Export blockierte zunächst den Bau.
Nach der Korrektur öffnete ein [frischer Chrome-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47619464510/artifacts/15974787131)
genau diese Datei, ohne Zugriff auf den ursprünglichen Übersetzungsimport,
und exportierte das Spiel über das sichtbare Studio-Element.
Projekt-SHA-256: `64d29b474a9a888ded7239c41e7ec7fd8be2ce6ced3f0e51f7af5b8c8686223d`.
ZIP-SHA-256: `1a5b3f413a79694e4a47ef3fe9f2b3673b9dd83832d34160c1d469c934c04851`.

[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47619464510/artifacts/15975001718)
spielte exakt dieses Browser-ZIP. Englisch (Start), Finnisch (Seite zwei)
und Niederländisch (Seite drei) zeigten andere Objektnamen, Untertitel
und hörbar unterschiedliche Aufnahmen. Ein Klick auf einen leeren Platz
änderte die Auswahl nicht. Ein nativer Spielstand stellte nach Neustart
die niederländische Ausgabe und dieselbe sichtbare Auswahl wieder her
(0 abweichende Pixel im Sprachstreifen). Die beiden Spieldateien stimmen
bytegenau mit dem Browser-Export überein.

[Gezielte Builds](https://github.com/nauen/adventure_studio/actions/runs/47614665123/job/145971954164)
haben 5, 6, 10 und 16 Einträge kompiliert. [Der separate Sichttest](https://github.com/nauen/adventure_studio/actions/runs/47617080204/artifacts/15974200569)
zeigt im Testspiel 4, 4 und 2 Einträge und das Zurückblättern zum Anfang.
Der kompakte Fünfer-Pfad bleibt davon getrennt. Damit sind größere
gültige Kataloge im regulären Editor nutzbar; nicht alle Dialogkontexte,
Schriften oder Übersetzungswege sind vollständig abgenommen.

## Die bisherige Kataloggrenze bei 16 Sprachen entfällt

Im [Leuchtturm-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49618549887/artifacts/16916598438)
wurde ein Katalog mit 17 Sprachen im normalen Studio angehängt, gespeichert
und am Desktop und bei 430 px wieder geöffnet. Beide Exporte waren bytegleich
(SHA-256 `8a3eed5972152542f93e78be368b81d45a6226c6e791c25a4dfecb7dcba01ab2`).

Im unveränderten ScummVM war Türkisch auf der fünften Menüseite auswählbar.
Objektname, Untertitel und Sprachausgabe wechselten; ein leerer Platz änderte
die Auswahl nicht. Laden stellte die Sprache und ihren sichtbaren
Menüzustand wieder her. Beide bisherigen Leuchtturm-Enden wurden erreicht.
Sprachcode-, Text- und Schriftprüfung bleiben bestehen. Der Nachweis zeigt,
dass 16 keine native Grenze ist; er ist keine Aussage über beliebig große
Kataloge und keine vollständige Abnahme des Lokalisierungsumfangs.
