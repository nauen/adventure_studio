# Rohes PCM als separate VOC-Datei ausgeben

**Im regulären Studio nutzbar.** Der vorhandene PCM-Weg importiert den konvertierten Ton
als Raumressource. ScummCs eigenständiges `raw2voc` macht zusätzlich eine
Datei zur freien weiteren Verwendung. Dafür das normale vorhandene
PCM-Formular um „VOC-Datei erstellen“ mit optionalem Dateinamen erweitern.
Kein Raum, Projekt und keine Sound-ID sind für den Download erforderlich.
Der daneben vorhandene Import bleibt getrennt und verwendet weiterhin
die Projektvorschau.

- **Echte Tool-Ein- und Ausgaben:** Laut
  [ScummC-Handbuch](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/raw2voc.xml)
  verarbeitet der Konverter unsigned 8-Bit-Mono-PCM, ohne von
  Dateiendung oder einer eingebetteten Rate auszugehen. Die Rate kommt aus
  der Form, der optionale Dateiname entspricht `-o`; leer bedeutet
  `output.voc`. Der Download nimmt nur einen Dateinamen, nicht einen Pfad.
- **Formatgrenze statt willkürlicher Eingrenzung:** Der gepinnte
  [Quellcode](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/raw2voc.c)
  schreibt einen unkomprimierten VOC-Block mit dreibyte-großer Länge und
  einbyte-großem Zeitwert. Die Samples bleiben bytegenau erhalten. Eine
  nicht darstellbare Rate oder Blocklänge wird verständlich abgelehnt,
  statt versehentlich einen abgeschnittenen beziehungsweise umgebrochenen
  Dateiheader zu liefern.

Der normale Chrome-/Handy-Nachweis lädt eine PCM-Datei mit anderer
Dateiendung hoch, konvertiert einmal mit Standardrate/-name, einmal
mit 8.000 Hz und eigenem Namen. Beide heruntergeladenen Dateien werden
bytegenau gegen den festgelegten `raw2voc`-Build verglichen. Dieser
Werkzeugnachweis benötigt kein eigentliches Adventure und keine
ScummVM-Regressionsrunde; er ersetzt den separaten vorhandenen
Einbau- und Hörnachweis für Raum-VOC nicht.

## Nachweis im regulären Studio

[Browser und gepinntes raw2voc](https://github.com/nauen/adventure_studio/actions/runs/48547043557/artifacts/16405859189) erzeugen aus derselben
hochgeladenen Binärdatei exakt dieselben Bytes. Ohne geladenes
Projekt liefert der Desktop `output.voc` bei 22.050 Hz und der
Handy-Editor `Ansage.voc` bei 8.000 Hz. Die Ausgangssamples bleiben
unverändert. Der bereits belegte hörbare Raumimport bleibt ein
separater Produktpfad.
