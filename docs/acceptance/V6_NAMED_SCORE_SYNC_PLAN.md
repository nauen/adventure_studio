# Station 7: Szenenaktion am Takt einer einzelnen Musikspur auslösen

**Im normalen Studio und unveränderten ScummVM nachgewiesen.**
Beim normalen Start einer zusätzlichen Musikschicht bleibt das
Hauptthema unverändert. „Auf Musikschlag warten“, „Musik zu Schlag springen“
und „Musik bei Schlag fortsetzen“ verwenden im selben normalen Editor
wahlweise die Raummusik oder ein vorhandenes Musikstück.
Speichern und Wiederöffnen müssen sowohl Stück als auch Schlag erhalten.

Der RED-Vertrag verwendet zwei Stücke mit unterschiedlicher Auflösung
für die Zeitangaben. Schlag 4 des gewählten Stücks entspricht nativ
Schlag 7. Der Export muss aus der tatsächlich gewählten MIDI-Datei
rechnen; die vorhandene Raummusik darf nicht als stiller Ersatz dienen.
Ein unbekanntes Stück wird zurückgewiesen. Beim Überspringen wird nicht
auf einen Schlag gewartet und kein Stück neu gestartet. Bereits
ausgeführte Sprünge werden nach Escape nicht ein zweites Mal angewandt;
mehrere voneinander unabhängige Stücke behalten ihren eigenen Zustand.

Nachweis: Station 7 in der normalen Oberfläche abspeichern, bei 430 px
erneut öffnen und denselben Export spielen. Die Station zeigt beim
Schlag im Zusatzmotiv eine klar sichtbare Szenenreaktion. Das
Hauptthema erreicht seinen eigenen Schlag vorher und darf sie nicht
auslösen. Eine bereits gestoppte Spur blockiert die Szene nicht. Escape erreicht
das korrekte Ende ohne nachträgliche Neuauslösung. Beide Spielenden
und der Kontrollspielstand bleiben erhalten. Echte MIDI-Marker mit
Warteschlange sind eine getrennte Fähigkeit; diese Abnahme belegt sie
nicht.

## Nachweis im regulären Studio

[Chrome-Projekt, identischer Export und ScummVM-Berichte](https://github.com/nauen/adventure_studio/actions/runs/48212827934/artifacts/16242508137).
Bei 430 px frisch geöffnet. Der Bytevergleich bestätigt dieselben
`tentacle.000`- und `tentacle.001`-Dateien im Browser-ZIP und im Spiel.
Die Szene reagierte 2,938 s nach Auslösung auf Schlag 7 des gewählten
Zusatzstücks. Ein Sprung spielte die spätere Note; Fortsetzen stellte die
gehaltene Note wieder her. Beim getrennten Stopp bleibt das Grundthema
hörbar; auf die bereits gestoppte Spur wartet die Szene nicht (0,561 s
einschließlich Bedienung/Anzeige). Escape erreichte denselben Szenenstand
nach 0,048 s. Beide bisherigen Spielenden und der Kontrollspielstand
blieben erhalten. Ein externer Stopp mitten im Warten ist damit nicht
nachgewiesen.
