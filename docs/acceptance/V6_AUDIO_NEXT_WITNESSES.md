# Gezielte Abnahmen für weitere ScummC-v6-Tonfunktionen

Dieser Abgleich unterscheidet Editor-Zugang von Engine-Semantik.
Die vorhandene Wiedergabe von VOC-Effekten und eine laufende MIDI-Spur
sind nicht automatisch ein Nachweis für diese sechs Quellfunktionen.

| Quellfunktion | Bedeutung im Zielprofil | Kleiner eigener Nachweis |
| --- | --- | --- |
| `imStartSound`, `imStopSound` | Start/Stopp eines MIDI-Players über iMUSE. Nicht mit digitalem VOC gleichsetzen. | Station 7: Zwei unterscheidbare MIDI-Quellen laufen gleichzeitig. Einen benannten Track separat starten und stoppen; der andere bleibt hörbar. Beides im normalen Musikwerkzeug speichern und erneut öffnen. |
| `imStopAllSounds` | Stoppt die iMUSE-Player und leert die iMUSE-Warteschlange; keine pauschale Aussage über VOC, Sprache oder andere Geräte. | Dieselben zwei laufenden Spuren verstummen. Eine geplante iMUSE-Wiederholung darf nicht neu starten. Ein unabhängiger langer VOC-Effekt dient als Gegenprobe. |
| `imGetSoundStatus` | 0 = nicht aktiv, 1 = aktiv, 2 = zum Start eingereiht. Ausblendende Player werden beim hier verwendeten Aufruf ignoriert; `-1` ist die separate Abfrage nach einer aktiven ID. | Am Statusfeld auf einen benannten Track reagieren: vor Start, laufend, wartend und nach Stopp; jede Probe mit tatsächlichem Ereignis oder Zeitbezug belegen. Ausblenden und aktive ID bleiben eigene Varianten. |
| `saveSound` | Setzt das native Flag für iMUSE-Zustand bei temporären Spielsicherungen. Kein Export eines Soundfiles und nicht dasselbe wie normales Menü-Speichern. | Einen kurzen MIDI-Lauf vor einer temporären, geskripteten Rückkehr einsetzen. Mit Flag wird die gesicherte Position wiederhergestellt, ohne Flag läuft iMUSE über den temporären Rücksprung weiter. Normales Speichern separat als unveränderte Kontrolle. |
| `setActorSounds` | Belegt die nativen Audio-Slots einer Figur; ein passendes Costume-Animationskommando benutzt den Slot. Nicht dasselbe wie eine separate Tonkarte auf der Timeline. | Zwei hörbar verschiedene zugewiesene Schrittgeräusche in der normalen Figuren-/Kostümansicht. Dieselbe Animation soll nach gezielter Neuzuweisung den anderen Ton auslösen, ohne eine zusätzliche Wiedergabeaktion. Andere Figur unverändert lassen. |

Die Optionen als Musik, temporären Szenenübergang oder Kostümton anbieten,
nicht als Liste nativer Befehle. Je Paket normale Speicherung, mobiles
Wiederöffnen und denselben unveränderten ScummVM-Export prüfen.
Nichts hiervon ist mit diesem Quellenvergleich umgesetzt oder abgenommen.

Quellen: [ScummC-Tabellen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h),
[iMUSE-Steuerung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse.cpp#L707-L788),
[aufgeschobener Start](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse.cpp#L1042-L1064),
[Audiozustand bei Ladevorgängen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/saveload.cpp#L700-L723),
[Serialisierung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/saveload.cpp#L2042-L2047),
[Actor-Slots](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2047-L2051),
[Kostümereignis](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/costume.cpp#L1162-L1165).
