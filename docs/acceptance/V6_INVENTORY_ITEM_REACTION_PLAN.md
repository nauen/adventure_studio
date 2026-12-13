# Hintergrundablauf bei Inventaraktion eines bestimmten Gegenstands

Vorbereitung für 2-V6, noch nicht umgesetzt. Die bisherige Reaktion auf
jede Inventaraktion bleibt der Standard. Im vorhandenen Auslöser wird
optional ein Gegenstand nach Namen und Herkunftsraum gewählt.
Station 7: Ein normaler Ablauf reagiert erst auf das Werkzeug aus
dem Kontrollraum, nicht auf das vorher aufgenommene Ersatzrelais.
Das ist vom dauerhaften Zustand „Werkzeug ist im Inventar“ verschieden.

## Kleinster vollständiger Vertrag

- Vorhandene Auswahl „Bei einer Inventaraktion“ um „Jeder Gegenstand“
  oder einen vorhandenen aufnehmbaren Gegenstand ergänzen. Gleiche
  Bezeichnungen durch den Raum unterscheiden; keine numerischen IDs.
  Nach Wechsel zu einem anderen Ereignis bleibt kein unsichtbarer
  Filter aktiv. Entfernte oder ungeeignete Gegenstände nicht still
  zu „Jeder Gegenstand“ umdeuten.
- Der native [Inventar-Callback](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L886-L892)
  erhält die Objekt-ID bei [Aufnahme](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1670-L1693)
  und [Besitzerzuweisung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L96-L167).
  Vor dem bestehenden Neuzeichnen die passende Reaktion vormerken.
  Erst nach der Inventaränderung ausführen. Mehrere Meldungen desselben
  Gegenstands wie bisher zusammenfassen; ein zweiter Gegenstand im selben
  Update darf einen bereits passenden Auslöser nicht überschreiben.
  Kein vorgetäuschtes „nur aufnehmen“, wenn der native Aufruf auch
  Besitzänderungen meldet. Kein Auslösen durch reine Anzeige oder Raumwechsel.
- RED: Filter speichern, erneut öffnen und zu „Jeder Gegenstand“ wechseln;
  fehlenden und nicht aufnehmbaren Gegenstand abweisen. Danach getrennt
  im realen Editor erstellen und bei 430 px wieder öffnen. Im
  unveränderten ScummVM werden ein ungefilterter und ein gefilterter
  Ablauf am selben Export geprüft: Relais 0/1, reiner Raumwechsel 0/1,
  Werkzeug 1/2 (gefiltert/gesamt). Bytegleiche Exporte,
  beide Station-7-Enden und vorhandenen Kontrollspielstand bewahren.
