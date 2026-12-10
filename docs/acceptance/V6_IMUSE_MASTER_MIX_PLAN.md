# Musik-Gesamtpegel für eine Szene steuern

**Vorbereitung.** Der vorhandene Pegel eines Musikstücks ist nicht
das gleiche wie der projektweite MIDI-Pegel. Eine Szene soll mehrere
Musikstücke gemeinsam leiser stellen und danach auf ihren vorherigen
Pegel zurückkehren können. Sprachausgabe und VOC-Spieltöne dürfen dabei
nicht mit dem Musikpegel verwechselt werden; die Einstellungen des
Spielers bleiben außerhalb der Autorenaktion.

ScummC stellt im klassischen Profil den Setter und Getter
[imSetMasterVolume und imGetMasterVolume][scc] bereit. Stock ScummVM
nimmt bei diesem Skriptbefehl 0–127, konvertiert intern auf den
MIDI-Masterpegel und verbindet ihn getrennt mit der Einstellung des
Spielers. Der Getter legt das Resultat nicht auf den Compilerstack:
wie die vorhandenen Musikabfragen muss die Warteschlange abgearbeitet
und VAR_SOUNDRESULT im selben Skriptabschnitt ausgewertet werden.
Der Quellenhandler behandelt die gewöhnliche Musiklautstärke eines
einzelnen Players und die Gruppenfunktionen getrennt.

Die Quellsonde liest den ursprünglichen Wert, prüft 0, 31 und 127
über den echten Getter und stellt den ursprünglichen Wert wieder her.
Sie belegt weder eine normale Editoroberfläche noch den hörbaren
Unterschied. Vor Annahme der Autorenfunktion sind dieselbe Musik
bei zwei Pegeln, unberührte VOC-Spieltöne und eine gewöhnliche
Wiederherstellung in ScummVM zu prüfen. Die bestehende Werkzeugsuche
unter Musik wiederverwenden; erste Abnahme ohne neue Mixer-Infrastruktur.
Die separaten Volchan-Befehle erst nach deren eigenen Profil- und
Routingspezifika (DOTT vs. Sam & Max) zuordnen.

[scc]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L652-L677
