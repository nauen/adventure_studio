# Phase 5: Spielpaket ohne Autorenprojekt prüfen

**Vorbereitung für 5-BUILD, keine Produktabnahme oder Veröffentlichung.**
Die reguläre Studio-Projektdatei bleibt für Autoren vollständig.
Die Stock-Prüfung trennt den spielbaren Teil eines bereits belegten
Studio-Downloads von Story- und Diagnosematerial.

1. Ein gespeichertes Projekt im dokumentierten Studio öffnen, mit
   demselben v6-Profil zweimal exportieren und beide Archive vergleichen.
   Der Prüflauf protokolliert ZIP-Hash, Profil und die nativen Dateien.
2. In einem frischen Spielordner nur `tentacle.000`, `tentacle.001`
   und, falls enthalten, `tentacle.sou` bereitstellen. Die Dateien
   stammen bytegleich aus genau diesem Download. `project.json`,
   `story.json` und die erwarteten Enden bleiben außerhalb des
   Spielordners.
3. Unverändertes ScummVM mit genau diesem Spielordner starten. In
   Station 7 beide ursprünglichen Enden und die vorhandene native
   Laden-/Speichernprobe nachweisen. Separat ein bereits vertontes
   Referenzspiel mit seiner SOU prüfen: Bild, Untertitel und Audio
   funktionieren aus demselben Paket.
4. Eine falsche Paket-Summe oder fehlende Spieldateien erklären, bevor
   der Prüflauf versucht, damit ein Spiel zu starten. Einen bereits
   existierenden Autorenstand nicht überschreiben.

Der isolierte [Station-Prüfpfad](../../tests/replay_station_player_files.py)
verwendet die native Spielprobe mit getrennter Diagnose. Ein Lokaltest
bestätigt die Trennung für Archive mit und ohne das optionale SOU.
[Station 7 in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47769228702/artifacts/16037163357)
bestand beide ursprünglichen Enden und die native Laden-/Speichernprobe.
Der Spielordner enthielt ausschließlich die zwei unveränderten Spieldateien
aus dem gestarteten Studio-Export. Die zusammenhängende Distributionsabnahme
steht noch aus; Studio-Exportfunktion und Autorenpaket bleiben unverändert.

Die getrennte Sprachprobe verwendet den bereits erzeugten [Professor-Export
mit nativer SOU](https://github.com/nauen/adventure_studio/actions/runs/47278414053/artifacts/15814967904)
und prüft ihn gegen die drei gespeicherten Dateihashes. Der Player-Ordner
enthält ausschließlich diese drei Dateien. Projekt und Zielbeschreibung
liegen nur außerhalb für den Test; unverändertes ScummVM erhält deren
Pfad nie. Der vorhandene Office-Test prüft hörbare Sprache, Untertitel,
Mundbewegung und Escape, danach beide ursprünglichen Enden. Ein gezielter
Test stellt sicher, dass bei abweichenden SOU-Bytes kein Player startet.

[Die isolierte Professor-Sprachprobe](https://github.com/nauen/adventure_studio/actions/runs/47770358882/artifacts/16037762680)
ist grün. Neben den beiden unveränderten Spieldateien lag ausschließlich
die native SOU im Spielerordner. Die alte Aufnahme blieb hörbar,
Untertitel und Mundwechsel sichtbar und Escape beendete die Wiedergabe.
Beide ursprünglichen Enden bestanden. Dieser Nachweis ergänzt Station 7,
ist aber keine durchgehende 5-BUILD-Abnahme oder Veröffentlichung.
