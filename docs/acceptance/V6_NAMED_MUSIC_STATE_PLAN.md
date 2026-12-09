# Station 7: Auf Musikzustand reagieren, ohne andere Tonsignale zu verwechseln

**Im Studio und unveränderten ScummVM für 0/1 nachgewiesen.** Im normalen Tonablauf das ausgewählte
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

## Nachweis im regulären Studio

[Browser-Projekt, identischer ZIP und ScummVM-Berichte](https://github.com/nauen/adventure_studio/actions/runs/48216561847/artifacts/16243419282).
Bei 430 px frisch geöffnet. Der Ausgangswert −1 ist von einer Messung
unterscheidbar. Derselbe Export zeigt zuerst 0, dann beim Spiel des
gewählten Stücks 1, und nach gezieltem Stopp wieder 0 (die beiden
letzten Messungen nach Escape). Die Tonaufzeichnung bestätigt, dass
das Grundthema weiterläuft. Beide bisherigen Spielenden und der
Kontrollspielstand bleiben erhalten. Wert 2 und die Sonderabfrage nach
der ID eines aktiven Stücks sind nicht Teil dieses Nachweises.
