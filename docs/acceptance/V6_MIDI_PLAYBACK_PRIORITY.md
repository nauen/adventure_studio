# Vorrang eines laufenden Musikstücks ändern

Im normalen Interaktionseditor „Vorrang eines Musikstücks ändern“ und
das laufende MIDI-Stück auswählen. Der höhere Wert gibt dem Stück
Vorrang, wenn Wiedergabeplätze knapp werden. Im normalen Fall startet
ein unverändertes Stück mit 128; die Aktion nutzt den nativen Wertebereich
0–255. Sie ändert nicht die Lautstärke und ersetzt keine Begrenzung für
eine benannte Musikgruppe.

[Station 7 am Desktop, bei 430 Pixeln und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49554849483/artifacts/16886828494):
Zwei der acht laufenden Musikstücke erhielten im normalen Editor 200
beziehungsweise 16. Beim Start eines neunten Stücks blieb das Stück mit
Vorrang 200 hörbar; das Stück mit Vorrang 16 wurde verdrängt, das
neunte Stück war hörbar. Desktop und Handy exportierten bytegleich.
Beide Station-7-Enden und der Kontrollspielstand blieben erhalten.
Andere Geräteprofile, Gleichstände und Speichern des Vorrangs im Spiel
sind nicht geprüft.
