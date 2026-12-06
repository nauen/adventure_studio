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
