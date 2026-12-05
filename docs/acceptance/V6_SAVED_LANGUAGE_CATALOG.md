# Leuchtturm: Sprachkatalog im Studio-Projekt behalten

Im normalen Studio unter „Native Interaktionsabläufe“ den vorhandenen
Story-Sprachkatalog anhängen und das gemeinsame Studio-Projekt speichern.
Beim Öffnen des Projekts steht der Katalog wieder im selben Feld. Für den
Spielexport ist weder die ursprüngliche Datei noch ein erneuter Upload nötig.

- Das kombinierte Format bleibt ohne Sprachkatalog unverändert (v1).
  Ist ein Katalog angehängt, enthält v2 dieselbe Story und dieselben
  nativen Ressourcen sowie den validierten Katalog. Ein getrennt geladenes
  v1-Projekt übernimmt keinen Katalog aus dem zuvor geöffneten Projekt.
- Der normale Export prüft weiterhin die Vollständigkeit des Katalogs
  gegen die aktuelle Story und die Sprachvarianten. Zwischenstände mit
  noch nicht fertig übersetzten neuen Texten lassen sich speichern.
- Der [Chrome-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47538306913)
  speichert den erweiterten Leuchtturm, entfernt die ursprüngliche
  Katalogdatei und öffnet das Projekt in einer frischen Browsersitzung.
  Die erneut gespeicherte Projektdatei und beide nativ gebauten ZIPs
  sind jeweils bytegleich; das alte Projekt im selben Tab bleibt v1.

Das Paket fügt keinen eigenständigen Übersetzungseditor hinzu. Andere
Dialogkontexte, bewusstes Umbenennen im Rätsel unabhängig von der Sprache
und zusätzliche Laufzeitgrenzen sind getrennte Abnahmen.

Im [unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47541555873)
zeigt und spricht genau dieser Leuchtturm-Export beide Fassungen. Nach
einem nativen Spielstand und Neustart spielt die Notiz ohne erneute Auswahl
wieder den deutschen Untertitel und die deutsche Stimme. Der native
Lauf vergleicht Objektname, Untertitel und Audiosignal.

**Offen, getrennt vom Speichern:** Der bereits vorhandene
Sprachwahlschalter ist im Leuchtturm am Rand der Spielfläche abgeschnitten
und nach dem Laden nicht wieder sichtbar, obwohl das Spiel Deutsch
benutzt. Die strenge Sichtprüfung bleibt als separater Test erhalten.
