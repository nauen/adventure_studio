# Ein laufendes Musikstück im Stereo-Klangbild verschieben

Im normalen Interaktionseditor „Musikstück nach links oder rechts
verschieben“ und das laufende MIDI-Stück auswählen. Negative Werte
verschieben es nach links, positive nach rechts. 0 nimmt die Verschiebung
zurück. Die Verteilung der einzelnen Kanäle aus der Musikdatei bleibt
Ausgangspunkt. Das Stück startet nicht neu; die Datei bleibt unverändert.

Der Studio-Export verwendet `imPlayerSetPan` im klassischen v6-Zielprofil.
Der native Gesamtversatz reicht von −64 bis +63. Ein anderer Spieltyp
kann denselben iMUSE-Unterbefehl anders auswerten.

## Nachweis

[Station 7 am Desktop, bei 430 Pixeln und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49548494766/artifacts/16885460555):
Im regulären Editor wurden links, rechts und Rückkehr zur ursprünglichen
Verteilung gespeichert und auf dem Handy wieder geöffnet. Beide Exporte
sind bytegleich. Im Spiel war der Zielton zunächst auf beiden Seiten
gleich stark, dann links mehr als achtmal und rechts mehr als dreizehnmal
so stark wie auf der Gegenseite. Bei 0 war er wieder auf beiden Seiten
gleich stark. Beide Station-7-Enden und der Kontrollspielstand blieben
erhalten. Weitere MIDI-Geräte, im Spiel gespeicherte Stereoänderungen
und Musik mit abweichenden Kanalpanoramen sind hier nicht nachgewiesen.
