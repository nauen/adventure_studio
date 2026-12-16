# Ein SCUMM-Spielpaket prüfen und Ressourcen entnehmen

Phase 2, Teilnachweis für **rd**, keine neue Produktabnahme. Ein Autor will im Bereich **Export** nachvollziehen, ob das
bereits gebaute Spiel die erwarteten Räume, Skripte und Kostüme enthält, und
eine Ressource für die Weiterarbeit entnehmen. Die Vorschau darf das Paket
nicht neu bauen oder verändern.

## Tatsächlicher Upstream-Umfang

Das ausführbare [rd](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/rd.c#L60-L85)
liest fest benannte `TENTACLE.000` und `TENTACLE.001` mit XOR-Schlüssel
0x69. Es gibt nicht nur eine Zusammenfassung aus: Es schreibt [nutzbare
Ressourcendateien](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/read.c#L1468-L1608)
mit den IDs aus dem Index oder der laufenden Ressourcennummer des Raums.
Der spätere Schreib-/Bildcode liegt hinter einem unbedingten `return` und
ist keine zweite vom Programm erreichbare Option. Separate Nachweise für
den Interpreter `scvm` nicht damit verwechseln.

Der vorhandene Studio-Parser `scumm_binary.parse_chunks` liefert bereits
die Chunk-Bäume. Die Probe im Branch nutzt diese zusammen mit LOFF und
den Index-Verzeichnissen: Derselbe [normale Professor-Desktop-/Handy-Export](https://github.com/nauen/adventure_studio/actions/runs/47971143819/artifacts/16127822624)
enthält fünf native Räume und **144** mit dem unveränderten rd bytegleiche
Dateien, darunter 24 Skripte, fünf Kostüme, drei Schriften und je 28
OBIM-/OBCD-Objektblöcke. Der [separate native Station-7-Export](https://github.com/nauen/adventure_studio/actions/runs/47970975243/artifacts/16127767696)
bestätigt **138** weitere direkte Bytevergleiche und enthält drei indizierte
Töne. rd schreibt deren Unterausgaben anders, u. a. `SBL .mid` für einen
SBL-Block. Dateiendung oder zusätzliche Bytes nicht ungeprüft als
MIDI-/VOC-Konvertierung übernehmen. Die getrennten Soundpfade bleiben offen.

## Kleinste vollständige Studio-Bedienung

- Im vorhandenen Exportbereich ein bereits erzeugtes oder ausgewähltes
  SCUMM-ZIP prüfen, ohne dasselbe Projekt nochmals zu kompilieren. Räume,
  Typ, native ID oder Raumposition und Byteanzahl als filterbare Liste
  anzeigen. Bezeichnungen nur verwenden, wenn das tatsächliche Paket sie
  enthält; keinen Dateinamen oder Story-Raumnamen raten.
- Eine ausgewählte Originalressource oder den ganzen gefilterten Satz
  entnehmen. Dieselben Daten in der Liste und im Download, keine
  stillschweigende Dekodierung eines Bildes oder Sounds in ein anderes
  Format. Export-ZIP und Projekt bleiben unverändert.
- Abnahme: Im normalen Desktop-Studio den Professor exportieren, dieses
  Paket ohne Neukompilieren prüfen und nach Skript/Kostüm filtern. Einen
  echten Download gegen dieselbe Ressource aus rd vergleichen und am
  Handy dasselbe exportierte Paket öffnen. Fehlende .000 oder nicht
  zusammenpassende Adressen liefern eine verständliche Meldung; eine
  ungültige Zeile darf nicht als richtige Ressource ausgegeben werden.
  Das unveränderte Export-ZIP bleibt in ScummVM spielbar.
- Kein zweiter Inspektor für Kostüm- oder Musikformate. Vorhandene
  Bild-/Audio-Vorschauen nur dort verknüpfen, wo das Format tatsächlich
  nachgewiesen ist. Reine Parser-/rd-Ergebnisse zählen nicht als UI-Nachweis.

## Kontrolllauf

```sh
PYTHONPATH=src python scripts/probe_scummc_rd_export.py export.zip /pfad/zu/rd
```

Der Kontrolllauf verwendet die acht unveränderten rd-Quelldateien aus dem
[Upstream-Build](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/Makefile.defs#L205-L213).
Der Spiel-Export wird nicht ausgeführt oder ersetzt.

[GitHub Actions wiederholte den Vergleich](https://github.com/nauen/adventure_studio/actions/runs/47974158793).
Der isolierte Studio-Lesekern meldet außerdem fehlende Paketteile und
unpassende Adressen. Station 7 liefert die drei vollständigen nativen
SOUN-Blöcke zusätzlich, nicht die anders gerahmten Teildateien. Die [gezielte Entnahme belegter Audio-Quelldateien](V6_EXPORT_AUDIO_RECOVERY_PLAN.md#nachweis-im-regulären-studio) ist separat nachgewiesen.

## Nachweis im regulären Studio

Unter **Ressourcen im Spielpaket** wurde der neue Professor-Export am
Desktop ohne weiteren Build geprüft. Am Handy wurde genau dasselbe ZIP
ausgewählt. Beide Ansichten zeigten fünf Räume und 144 Ressourcen. Der
COST-Filter zeigte die fünf tatsächlich verlinkten Kostüme. Sowohl die
einzeln ausgewählte Originalressource als auch das ZIP mit allen fünf
Kostümen waren zwischen Desktop, Handy und Referenzbytes identisch.
Ein Archiv ohne `tentacle.000` zeigte in beiden Ansichten eine verständliche
Meldung und entfernte den vorherigen Download.

[Chrome-Berichte und Downloads](https://github.com/nauen/adventure_studio/actions/runs/47975063214/artifacts/16129218051) ·
[Genau derselbe Spiel-Export in ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47969940079/artifacts/16127573040).
Der SHA-256 des spielbaren Pakets ist in beiden Nachweisen identisch.
Kein Nachweis für zusätzliche Archivprofile oder die einzelnen
Audio-Geräteformate, kein Ersatz für die spätere Release-Abnahme.
