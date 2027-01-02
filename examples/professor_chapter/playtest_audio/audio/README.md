# Professor – neue Originalmusik nach Spieltest

Vier 40-sekündige, zusammenhängende Variationen eines neu komponierten 16-Takt-Themas:
ruhiges Büro (Tasteninstrument, Cello, Kontrabass), sparsames Archiv,
leicht synkopiertes Café (Klarinette, Walking-Bass, weiche Klavierakkorde),
Labor (dunklere A-moll-Variation desselben D-moll-Themas). Nur gebrochene
harmonische Spannung mit bewusst aufgelöstem Leitton, keine fremden
Musikaufnahmen oder Melodien. Ein längeres, gleichmäßiges Thema statt unabhängig
angeschlagener synthetischer Einzeltöne; kurze abklingende Töne und
Nachhall über der Loop-Grenze. Das erzeugte PCM enthält keinen übernommenen
Song, Loop oder erkennbaren Teil eines fremden Musikwerks.

Die Komposition und Anordnung sind in `../score.py` nachvollziehbar. Der
lokale Renderer ist FluidSynth 2.x; verwendete allgemeine GM-Instrumentklänge
stammen aus Debian `timgm6mb-soundfont` (TimGM6mb.sf2, GPL-2, Tim Brechbill
2004, David Bolton 2010). Keine Soundfont-Datei wird eingebettet. Lizenz und
Quelle: `/usr/share/doc/timgm6mb-soundfont/copyright` im verwendeten System;
https://github.com/musescore/musescore-old/commit/90c33ef9d87b3f5ff92efd3b07d89eb455fb1fef .

Die vier WAV-Originale sind 22.050 Hz 16-Bit-Mono-PCM. Im gewöhnlichen
Studio Raum und bestehende Sound-ID `*Originalmusik` wählen, den jeweiligen
WAV-Originalton prüfen, bewusst ersetzen und übernehmen. Die vorhandenen
Start-/Wiederholungs-/Stop-Bindungen und alle Sprachressourcen bleiben erhalten.
Die lokale native Aufbereitung ergibt 20.000 Hz 8-Bit-Mono-VOC, genau 40 s.
Native Vorschau und Spieltest sind separate Abnahmen; ein Quellhash oder
Signalvergleich ist kein Ersatz für die kreative Hörbewertung.
