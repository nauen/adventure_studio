# Laufende Rätselmusik fein verstimmen

Im normalen Interaktionseditor **Tonhöhe eines Musikstücks fein
verstimmen** wählen, ein laufendes MIDI-Stück und einen Feinwert
zwischen −127 und +127 angeben. 0 setzt die Feinstimmung zurück.
Das ist getrennt von der bestehenden Transposition in Halbtönen.

## Nachweis im normalen Studio

[Vorher](https://github.com/nauen/adventure_studio/actions/runs/50176582218):
Der Autorenschritt fehlt nach regulärem Import des MIDI-Stücks.

[14 gezielte Kernprüfungen, Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50178291500/job/154744170330):
Desktop und Handy (430 px) speichern, öffnen und exportieren bytegleich.
[Der exakte Export](https://github.com/nauen/adventure_studio/actions/runs/50178291500/artifacts/17175206225) spielt zwei unabhängige MIDI-Stücke.
Das Zielstück geht von 440 Hz auf 459,08 Hz (gemessen +73,49 Cent) und
bei der Rückstellung wieder auf 440 Hz. Das Vergleichsstück bleibt bei
261,63 Hz. Der einmalige Schlussakzent liegt nach 9,55 Sekunden und
bestätigt die ursprüngliche Abspielposition ohne Neustart.
Beide Station-7-Endläufe und der Kontrollspielstand bleiben erhalten.

Abgenommen für das klassische DOTT-Ziel mit Fluidsynth. Der UI-Wert ist
ein nativer Feinwert, keine exakte Cent-Angabe für andere Treiber.
Speichern im verstimmten Zustand und andere Interpreterprofile
sind nicht Teil dieses Nachweises.
