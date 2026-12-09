# Station 7: Auf Musikzustand reagieren, ohne andere Tonsignale zu verwechseln

**Geplante Folgearbeit.** Im normalen Tonablauf das ausgewählte
MIDI-Stück und einen Spielwert wählen. Der Engine-Befehl für iMUSE
liefert 0 für nicht laufend, 1 für aktiv und 2 für einen wartenden
Start. Der Wert gehört zum gewählten Stück und nicht zum letzten
Geräusch. Das alte Skriptinterface verarbeitet Musikbefehle in
einer Warteschlange: den tatsächlichen Wert erst nach der
Verarbeitung übernehmen. Ein veraltetes Ergebnis oder eine
boolesche Ja/Nein-Abfrage würde die dritte Möglichkeit verlieren.

Das Prüfspiel verwendet das vorhandene Hauptthema und die neue
Zusatzspur. Eine normale Schaltfläche zeigt je Zustand eine andere
Reaktion. Vor Start gilt 0, während des Abspielens 1 und nach
gezieltem Stopp erneut 0, obwohl das Hauptthema weiterläuft.
Eine weitere Abnahme prüft den noch wartenden Zustand erst dann,
wenn ein Marker- oder Warteschlangenpfad regulär vorbereitet ist,
nicht mit einem behaupteten Laufzeitbeleg. Bei Escape muss ein
bereits erreichter oder ein noch ausstehender Messpunkt konsistent
sein. Editorprojekt und Stock-ScummVM-Export verknüpfen; beide
Station-7-Enden bleiben erhalten.
