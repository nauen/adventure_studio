# Phase 2: Musikphrase über Spielereignisse wiederholen und freigeben

Nächster unabhängiger Autorenfall nach der Pegelabnahme: Station 7 hält
die Musik während einer Aktion in der mittleren Phrase, ohne den
Vorspann neu zu spielen. Normaler Ablauf beendet die Phrase nach der
eingestellten Wiederholungszahl; Escape hebt die Wiederholung auf, ohne
Musik oder Spielzustand neu zu starten. Vorbereitung, keine Abnahme.

Der [ScummC-Quellstand](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
unterscheidet `imPlayerSetLoop(Sound, Anzahl, Zielschlag, Zieltick, Endschlag, Endtick)`
(0x0109) und `imPlayerClearLoop(Sound)` (0x010A). In
[ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/imuse/imuse_player.cpp#L628-L659)
bleibt der MIDI-Player beim Setzen aktiv. Schläge sind praktisch
einsbasiert; der Zielschlag muss mehr als einen Schlag vor dem Ende liegen.
[Beim Abspielen](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/imuse/imuse_player.cpp#L894-L907)
zählt jede Rückkehr als eine weitere Wiederholung. Das Aufheben setzt
nur den Zähler zurück. Sprung, Scan samt MIDI-Zustand und
Geschwindigkeit sind getrennte Fähigkeiten und hier nicht abgedeckt.

- Der reguläre Inszenierungseditor zeigt Anfang, Ende, zusätzliche
  Wiederholungen und die Aktion zum Aufheben. Er nutzt die bereits
  zugewiesene Raummusik; keine Skriptfelder und kein globaler Lautstärkeregler.
  Kein vorgetäuschtes Ende bei fehlender oder bereits beendeter Musik.
- [Kleine MIDI-Probe](../../tests/test_station_imuse_loop_fixture.py):
  eindeutige Phrasen A/B/C/D, B auf den Schlägen 7–14, C ab Schlag 15.
  Unveränderte Kontrolle A·B·C·D; nach zwei Wiederholungen A·B·B·B·C·D.
  Beim Aufheben während B müssen C und D weiterhin folgen, ohne erneutes A.
  Tatsächliche Pegel- und Zeitfenster gegen eine ungeschnittene
  Kontrollaufnahme bestimmen, nicht einzelne MIDI-Obertöne zählen.
- In Chrome aus dem regulären Projekt öffnen, konfigurieren, speichern,
  wieder öffnen und den verlinkten Export nachweislich in unverändertem
  ScummVM spielen. Beide bisherigen Endläufe und die bestehende
  Musiklautstärke bleiben erhalten. Erst der verknüpfte Spielnachweis
  rechtfertigt eine Teilzuordnung im ScummC-Abgleich.
