# Spielpaket ohne Projekt prüfen und einen Befund teilen

**Vorbereitung für E03/P0.1, keine Abnahme.** Der reguläre
Export-Inspektor liest schon fertige SCUMM-v6-ZIPs und lädt originale
Einzelressourcen und ganze Raumblöcke herunter. Was noch fehlt, ist ein
kleiner Bericht, mit dem sich ein konkreter Export vergleichen und ein
Paketproblem weitergeben lässt, ohne Projekt oder Spieldateien zu teilen.

- Im vorhandenen Export-Inspektor „Prüfbericht herunterladen“. Der
  Bericht nennt das exakte Paket, die Prüfsummen von .000 und .001,
  die gefundenen Raum-IDs und die geprüften Ressourcen mit Kennung,
  Position und Größe. Namen nur übernehmen, wenn sie im Paket stehen.
  Keine lokalen Pfade und keine Projekt- oder Spieldaten in den Bericht.
- Dieselbe Parserausgabe verwenden, die der Inspektor bereits für
  Ressourcen und Raumblöcke nutzt. Keinen zweiten Parser, keine neue
  Ansicht und keinen Zugriff auf die Projektgeschichte. Ein Fehler im
  Paketindex muss den normalen, konkreten Fehler anzeigen und einen
  alten Bericht unbrauchbar machen.
- Eine unveränderte Standardausgabe aus Studio und dasselbe später
  hochgeladene ZIP müssen denselben Bericht ergeben. Die Wahl eines
  Raums ändert nicht den Befund zum gesamten Paket. Bei einer fehlenden
  Spieldatei oder einem ungültigen Ressourcenindex keinen Bericht als
  „geprüft“ anbieten. Keine Aussage über die Spielbarkeit allein auf
  Basis des Strukturberichts.

## Unabhängige Kontrolle am vorhandenen Export

Das [unveränderte Station-7-ZIP aus #972](https://github.com/nauen/adventure_studio/actions/runs/49238223716/artifacts/16728522216)
enthält fünf vollständige, unverändert entnehmbare Raumblöcke und
144 eindeutig identifizierte Ressourcen. Die Raumblöcke wurden
byteweise mit den Positionen in der tatsächlichen .001 verglichen.
Darunter sind Grafik, Dialogschriften, Kostüme, Sound und native
Skripte. Das belegt den vorhandenen Parser, nicht den neuen Bericht.
Der separate Spieltest dieses Exports hat beide Enden bestätigt.

Die kleinste Abnahme nutzt ein normales exportiertes Spielpaket bei
1440 px und 430 px, lädt denselben Export erneut als ZIP, vergleicht
die Berichte bytegleich und gleicht ihre Positionen mit den Originaldateien
ab. Ein strukturell unvollständiges Paket muss die Fehlermeldung
anstelle eines verbliebenen Downloads zeigen. Der ursprüngliche
SCUMM-Export darf durch die Prüfung nicht verändert werden.
