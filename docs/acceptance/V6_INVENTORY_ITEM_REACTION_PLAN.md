# Hintergrundablauf bei Inventaraktion eines bestimmten Gegenstands

Teilnachweis für 2-V6. Die bisherige Reaktion auf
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
- Gezielte Tests: Filter speichern, erneut öffnen und zu „Jeder Gegenstand“ wechseln;
  fehlenden und nicht aufnehmbaren Gegenstand abweisen. Danach getrennt
  im realen Editor erstellen und bei 430 px wieder öffnen. Im
  unveränderten ScummVM werden ein ungefilterter und ein gefilterter
  Ablauf am selben Export geprüft: Relais 0/1, reiner Raumwechsel 0/1,
  Werkzeug 1/2 (gefiltert/gesamt). Bytegleiche Exporte,
  beide Station-7-Enden und vorhandenen Kontrollspielstand bewahren.

## Nachweis im regulären Studio

[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/49117244896/job/151090222337)
und [Prüfartefakt](https://github.com/nauen/adventure_studio/actions/runs/49117244896/artifacts/16678176173)
belegen die reguläre Bearbeitung zweier spielweiter Abläufe: „Jeder
Gegenstand“ und „Werkzeug (Control)“. Das Projekt wurde im normalen
Studio gespeichert, bei 430 px geöffnet und erneut gespeichert.
Beide Projektdateien und beide Desktop-/Mobil-Exporte waren bytegleich.

Im unveränderten ScummVM war die sichtbare Reihenfolge, jeweils
**gesamt / nur Werkzeug**: Start 0/0, Relais aufgenommen 1/0, reiner
Raumwechsel 1/0, Werkzeug aufgenommen 2/1. Beide vorhandenen Enden
von Station 7 und der Kontrollspielstand blieben erhalten.
Der native Auslöser reagiert auf Inventarmeldungen, nicht auf den
dauerhaften Besitz. Besitzübergabe und Laden wurden für diesen
Filter nicht als eigene Spielabläufe geprüft. 2-V6 bleibt offen.
