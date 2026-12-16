# Musik vollständig stoppen, laufende Effekte behalten

Beim Wechsel eines Abschnitts soll die Autorin sämtliche laufenden
Musikstücke anhalten können, ohne einen laufenden Ton oder eine
Sprachaufnahme abzuschneiden. Das ist eine eigene Mischfunktion,
nicht ein bestimmter Schlag, ein Stopp pro Spur oder ein neuer
Expertenmodus.

ScummCs [`imStopAllSounds`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L664-L665)
stoppt den iMUSE-Bus. Im [klassischen Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse.cpp)
räumt dieser Befehl seine Warteschlange auf und beendet aktive Spieler.
Der ältere Compilerbefehl `stopMusic` ist trotz des Namens in
[ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp)
ein breiter Stopp, der über
[`Sound::stopAllSounds`](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp)
auch klassische SFX stoppt. Bereits gespeicherte Abläufe behalten ihr
ursprüngliches Verhalten. Die neue normale Aktion soll direkt
„Alle Musikstücke stoppen“ heißen und ihren begrenzten Audioumfang
verständlich machen.

## Zeuge für die Abnahme

Station 7 spielt zwei unabhängige lang genug laufende MIDI-Spuren
sowie einen eindeutig unterscheidbaren kurzen VOC-Kontrollton ab.
Im normalen Studio den einen neuen Schritt anlegen, auf 430 px
erneut öffnen und die verlinkte Datei bytegleich abspielen.
Vor dem Stopp alle drei Signaturen getrennt messen. Nach dem neuen
Schritt müssen beide Musiksignaturen ausfallen, während der
VOC-Ton nachweisbar weiterläuft. Bei einem zweiten gewöhnlichen
Durchlauf den bereits bestehenden breiten Befehl als Kontrast
verwenden, der auch den Kontrollton beendet. Beide bisherigen
Station-Enden und Kontrollspielstand bleiben erhalten.

## Nachweis im regulären Studio

Station 7 bestätigt im [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48487730310/artifacts/16374680021) getrennte Audio-Signaturen:
Beide Musikstücke verstummen unter der neuen Aktion, der dritte Ton
läuft hörbar weiter. Beim alten breiten Befehl verstummen alle drei.
Der Desktop- und Handy-Export ist bytegleich. Unverändertes ScummVM
erreicht beide bisherigen Enden am selben Kontrollspielstand.
