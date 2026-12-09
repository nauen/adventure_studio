# Station 7: Szenenaktion am Takt einer einzelnen Musikspur auslösen

**Vorgesehene Folgearbeit, keine Umsetzung oder Abnahme.**
Beim normalen Start einer zusätzlichen Musikschicht bleibt das
Hauptthema unverändert. „Auf Musikschlag warten“, „Musik zu Schlag springen“
und „Musik bei Schlag fortsetzen“ sollen im selben normalen Editor
wahlweise die Raummusik oder ein vorhandenes Musikstück verwenden.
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
auslösen. Eine gestoppte Spur blockiert die Szene nicht. Escape erreicht
das korrekte Ende ohne nachträgliche Neuauslösung. Beide Spielenden
und der Kontrollspielstand bleiben erhalten. Echte MIDI-Marker mit
Warteschlange sind eine getrennte Fähigkeit; diese Abnahme belegt sie
nicht.
