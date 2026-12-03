# Raw-PCM als native VOC-Ressource importieren

[ScummC raw2voc](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/raw2voc.c#L44-L123) schreibt unveränderte unsigned 8-Bit-Mono-PCM-Samples in einen unkomprimierten VOC-Typ-1-Block. Studio soll diesen Weg im vorhandenen Audio-Import anbieten, ohne externe Konvertierung. Rohdaten enthalten keine Abtastrate; daher ausdrücklich wählen (Standard 22050 Hz), bei der Vorschau angeforderte und tatsächlich kodierte Rate zeigen und keine Daten still resamplen. Die ein Byte große Zeitcodierung und die 24-Bit-Blocklänge sind nachweisbare Formatgrenzen, keine zusätzliche Studio-Quote. WAV/MP3 oder Mehrkanal-PCM werden aus dieser Abnahme nicht abgeleitet.

Den vorhandenen VOC-Effekt-/Dialogpfad verwenden: Mono-PCM im Leuchtturm oder in Station 7 einer vorhandenen Interaktion zuweisen, speichern, wieder öffnen, die erzeugte VOC-Ressource bytegleich zu raw2voc prüfen und ihr tatsächliches natives PCM in ScummVM messen. Bestehende VOC-, MIDI- und Lautsprecherpfade getrennt erhalten. Modell- und Compilercheck gelten nicht allein als Audio-/Studio-Abnahme.

## Getrennter Codec-Nachweis

[Original-ScummC raw2voc](https://github.com/nauen/adventure_studio/actions/runs/47207178489/artifacts/15776455707) und Studio erzeugten für 8000, 11025, 22050 und 44100 Hz bytegleiche VOCs. Kodierte Raten können abweichen; 22050 Hz werden als 22222,22 Hz gespeichert. Der Modellpfad hält diese Unterscheidung im Vorschautext fest und übernimmt nur die geprüften Eingabebytes und das aktive Projekt. Der vorhandene VOC-Pfad schreibt die Ressource in das gemeinsame Projekt; Browser und Stock-ScummVM bleiben separate Pflichtnachweise.

## Abnahme

[Station 7 in Chrome und ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47208726033/artifacts/15775519488) verifiziert die selben .000/.001-Dateien. Das 731-Hz-Testsignal des tatsächlichen Browserimports ist knapp zwei Sekunden im nativen Audiomitschnitt enthalten; beide normalen Endpfade (ungeladen und geladen) melden Exit-Code 0. Die Bedienung benötigt keine externe Konvertierung. Ein separater VOC-Download außerhalb eines Studio-Projekts ist noch nicht geprüft.
