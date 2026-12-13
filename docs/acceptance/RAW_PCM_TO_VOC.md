# Raw-PCM als native VOC-Ressource importieren

[ScummC raw2voc](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/raw2voc.c#L44-L123) schreibt unveränderte unsigned 8-Bit-Mono-PCM-Samples in einen unkomprimierten VOC-Typ-1-Block. Studio soll diesen Weg im vorhandenen Audio-Import anbieten, ohne externe Konvertierung. Rohdaten enthalten keine Abtastrate; daher ausdrücklich wählen (Standard 22050 Hz), bei der Vorschau angeforderte und tatsächlich kodierte Rate zeigen und keine Daten still resamplen. Die ein Byte große Zeitcodierung und die 24-Bit-Blocklänge sind nachweisbare Formatgrenzen, keine zusätzliche Studio-Quote. WAV/MP3 oder Mehrkanal-PCM werden aus dieser Abnahme nicht abgeleitet.

Den vorhandenen VOC-Effekt-/Dialogpfad verwenden: Mono-PCM im Leuchtturm oder in Station 7 einer vorhandenen Interaktion zuweisen, speichern, wieder öffnen, die erzeugte VOC-Ressource bytegleich zu raw2voc prüfen und ihr tatsächliches natives PCM in ScummVM messen. Bestehende VOC-, MIDI- und Lautsprecherpfade getrennt erhalten. Modell- und Compilercheck gelten nicht allein als Audio-/Studio-Abnahme.

## Getrennter Codec-Nachweis

[Original-ScummC raw2voc](https://github.com/nauen/adventure_studio/actions/runs/47207178489/artifacts/15776455707) und Studio erzeugten für 8000, 11025, 22050 und 44100 Hz bytegleiche VOCs. Kodierte Raten können abweichen; 22050 Hz werden als 22222,22 Hz gespeichert. Der Modellpfad hält diese Unterscheidung im Vorschautext fest und übernimmt nur die geprüften Eingabebytes und das aktive Projekt. Der vorhandene VOC-Pfad schreibt die Ressource in das gemeinsame Projekt; Browser und Stock-ScummVM bleiben separate Pflichtnachweise.

## Abnahme

[Station 7 in Chrome und ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47208726033/artifacts/15775519488) verifiziert die selben .000/.001-Dateien. Das 731-Hz-Testsignal des tatsächlichen Browserimports ist knapp zwei Sekunden im nativen Audiomitschnitt enthalten; beide normalen Endpfade (ungeladen und geladen) melden Exit-Code 0. Die Bedienung benötigt keine externe Konvertierung. Der [separate VOC-Download ohne Projekt](V6_STANDALONE_RAW_VOC_PLAN.md#nachweis-im-regulären-studio) ist am Desktop und Handy mit Standard- und eigenem Dateinamen bytegleich zu gepinntem raw2voc belegt.

## Importierte Töne im Aktionseditor zuverlässig auswählen

Beim Wechsel zu „Sound starten“ kommen Beschriftung und verfügbare Töne
gemeinsam. Eine verspätete zweite Aktualisierung kann die gerade gewählte
Datei nicht mehr abwählen. Die Fachlogik und das Exportformat bleiben gleich.

[Desktop-Import und verlinktes Spiel](https://github.com/nauen/adventure_studio/actions/runs/48979242660/artifacts/16618777469):
In Station 7 den importierten Ton der Aktion zugewiesen, gespeichert und
erneut geöffnet. Die erste Handy-Prüfung las noch die vorherige Aktion;
[die getrennte Handy-Prüfung](https://github.com/nauen/adventure_studio/actions/runs/48982118789/artifacts/16619574761)
öffnet das unveränderte gespeicherte Projekt, zeigt denselben gewählten Ton
und liefert bei 430 px ein bytegleiches Archiv (SHA-256
`61d2965b6455d59f44d2eed32fe7a2dd55990d6c5d08c328a9b15e6c5e35f8a7`).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48982021624/artifacts/16620117827)
spielt genau dieses Archiv. Der Ton hebt sich deutlich vom Untergrund ab
(Pegelspitze 0,994 gegenüber 0,202 davor); beide Spielenden und der
Kontrollspielstand bleiben erhalten.
