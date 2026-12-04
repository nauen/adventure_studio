# Gerätevarianten für einen Raumsound in Station 7

In den nativen Interaktionen des Studios eine oder mehrere Tonquellen
für dieselbe Raum-Sound-ID auswählen und prüfen. Nach dem Übernehmen
verwendet der normale Interaktionsschritt dieselbe Sound-ID für Start
und Stopp; der ScummVM-Treiber wählt seine Variante. Sprachzeilen und
Dialogstimmen behalten ihre eigene VOC-Zuweisung. Gleiche Sound-IDs
sind unabhängig von Groß-/Kleinschreibung gesperrt.

[Im regulären Chrome-Studio](https://github.com/nauen/adventure_studio/actions/runs/47237621226/artifacts/15789872259) wurde Station 7 geöffnet, eine
General-MIDI- und eine AdLib-Variante derselben Sound-ID gespeichert
und der Aktion Control → Door → Push zugeordnet. Speicherdatei
erneut geöffnet, übrige Inhalte unverändert, exaktes Spiel verlinkt.

[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47242210937/artifacts/15793230675) spielte aus genau demselben Spiel in FluidSynth
das General-MIDI-Motiv um 659 Hz und im AdLib-Profil den getrennt
gemessenen Ton um 217 Hz. Der Prüftonvergleich unterscheidet beide
Frequenzen und weist Stille zurück. Beide bestehenden Station-Endläufe
blieben erfolgreich, durchgehend und nach Speichern/Laden.

Kanonische ScummC-Quellbytes bleiben beim Speichern erhalten. Beim
Verlinken werden für Stock ScummVM nur die erforderlichen inneren
Chunk-Längen angepasst; die Musikinhalte werden nicht konvertiert.
Das aktuelle [Tentacle-Kompatibilitätsprofil](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/detection_tables.h#L211-L212)
ist keine PC-Speaker-Abnahme. Roland-, PC-Speaker-, Einzel-MIDI- und
kombinierte VOC-Varianten brauchen noch eigene Laufzeitbelege.
