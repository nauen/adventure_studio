# Native Geräte-Tonvarianten für einen gemeinsamen Sound

Die Autorenfunktion ist **nicht abgenommen**: Das Studio kann kanonische SOUN-Container zusammensetzen, prüfen und einem Raumsound zuweisen. Die Abnahme der hörbaren Gerätewahl bleibt offen.
Es behauptet auch nicht, eine MIDI-Datei automatisch in einen AdLib- oder
MT-32-Titel zu konvertieren. Solche Quelldaten bleiben unverändert.

- Einzel-MIDI und der Geräte-Container sind exklusive native Formate. Ein
  Studio-Formular darf zusätzliche Optionen bei Einzel-MIDI nicht verschlucken.
- AdLib, Roland, General MIDI, VOC und PC-Speaker behalten je ihren nativen
  Teilblock. Die Engine wählt nach Treiber eine Variante; das ist kein Mischer.
- Der gepinnte ScummC-Quelltext verwendet bei `-spk` irrtümlich den
  VOC-Dateinamen. Der Studio-Packer legt die ausgewählten SPK-Bytes in den
  SPK-Block. Bytevergleich, Dateizuweisung und tatsächliche Treiberwiedergabe
  sind voneinander getrennte Nachweise.
- Doppelte Teilblöcke, fehlende Dateidaten, falsche Container-Längen und nicht
  kanonische Eingabe werden nicht still übersetzt. Die unveränderte generierte
  ScummC-Ressource kann der Leser bytegleich zerlegen und neu zusammensetzen.

## Noch offen im Studio

Vorhandenes Projekt Station 7 verwenden. Zwei bekannte, unterschiedlich
erkennbare Tonvarianten derselben Sound-ID im bestehenden Interaktionsablauf
zuweisen, speichern, erneut öffnen und das exakt verlinkte Spiel mit den
jeweils passenden Treibern abspielen. Die unveränderten bisherigen MIDI-/VOC-
Pfade, Raumdaten und Endläufe sind Regression. Vorbereitung und verbleibende
Gerätevarianten: [Audio- und Schriftvarianten](V6_SOUND_AND_FONT_VARIANTS.md).

[Versionierter ScummC-Writer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/soun.c#L116-L220)
· [ScummVM-Auswahl](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L1625-L1740)

## Belegter Containervergleich

[Vergleich mit originalem ScummC](https://github.com/nauen/adventure_studio/actions/runs/47221450531/artifacts/15781602547): bytegleiche Ergebnisse für Einzel-MIDI, General MIDI, VOC sowie ADL/ROL/GMD/VOC gemeinsam. Bei VOC plus SPK schreibt die gepinnte Version die komplette VOC-Datei in den SPK-Block; der neue Packer hält den tatsächlich gewählten SPK-Eingang bytegleich. Das ist ausdrücklich keine Wiedergabeprüfung. Die tatsächliche Gerätewahl wird jetzt im gemeinsamen Studio- und Station-Workflow geprüft.
