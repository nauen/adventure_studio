# Phase 5: Dasselbe Projekt reproduzierbar und spielbar ausliefern

Vorbereitung für **5-SETUP** und **5-BUILD**, keine Freigabe. Die
vorhandenen ZIP-Tests verwenden einen Ersatz-Linker; sie prüfen
Archiv- und Ausgabeverhalten, aber nicht die Reproduzierbarkeit von ScummC.

1. In zwei unabhängigen, frischen Umgebungen nach der vorgesehenen
   Studio-Anleitung starten, ohne Entwicklerpfade oder Zugangsschlüssel.
   Den gleichen Git-Stand, Python-/Paketstand, ScummC-Profil und exakten
   gemeinsamen Leuchtturm-Projektstand dokumentieren. Eine Umgebung allein
   mit zwei Exportklicks genügt nicht als Nachweis des Setups.
2. Dieselbe Projektdatei regulär öffnen und mit identischen Optionen
   exportieren; nicht erneut authorieren, keine einzelne Binärdatei
   austauschen. Die Ausgabe beider ZIPs getrennt sichern. Die Prüfung
   vergleicht Archiv und jede Nutzdatei und zeigt bei Abweichungen,
   ob Spiel, Audio oder nur die Verpackung betroffen sind. Einen bewusst
   fehlgeschlagenen Export (fehlendes Profil) auf Lesbarkeit der
   Diagnose und unveränderte Eingabedatei prüfen.
3. Das vorgesehene Spielerpaket unabhängig in einer sauberen Umgebung
   ohne Studio oder ScummC starten. Mit der vorgesehenen unmodifizierten
   ScummVM-Version anhand der mitgelieferten Anleitung installieren,
   Schlüsselrätsel lösen, speichern, laden und zum Ende spielen.
   Falls eine Profil-/Spielkennung noch auf das experimentelle
   `tentacle`-Kompatibilitätsprofil verweist, ist das ein
   Entwicklungsnachweis, keine Freigabe eines allgemein verteilbaren Spiels.
4. Bearbeitbare Story und Projektressourcen von zu verteilenden Daten
   unterscheiden. Der aktuelle Entwicklungs-ZIP enthält Projekt- und
   Story-JSON; nicht als öffentliches Spielerpaket behandeln und nichts
   veröffentlichen. Die Format- und Lizenzentscheidung vor Freigabe
   separat nach dem vorhandenen Release-Vertrag prüfen.

Das Prüfskript `tests/compare_studio_export_archives.py` vergleicht zwei
bereits erzeugte Entwicklungs-ZIPs ohne sie zu entpacken oder neu zu
schreiben. Ein grüner Vergleich prüft allein die Bytegleichheit, nicht
die Einrichtung, Laufzeit, Spielkennung, Lizenz oder Freigabe.

## Früher Kontrollnachweis mit Station 7

Zwei unabhängige GitHub-Runner haben das gleiche unveränderte
Station-7-Studio-Projekt (SHA-256
`ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c`)
im normalen Editor frisch geöffnet und mit ScummC `2f61ce0` jeweils als
`control.zip` exportiert. Die beiden
[Chrome-Exporte](https://github.com/nauen/adventure_studio/actions/runs/47501049336/artifacts/15924897022)
und [der zweite Export](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15926667689)
stimmen in allen sechs Archivdateien und im kompletten ZIP überein
(SHA-256 `b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`).
Als Negativkontrolle meldet dasselbe Prüfskript für den bearbeiteten
Timeline-Export genau `project.json`, `tentacle.000` und `tentacle.001`
als geändert. Es vergleicht somit nicht versehentlich den Kontrollstand
mit sich selbst oder nur die Dateinamen.

Das belegt Reproduzierbarkeit für diesen unveränderten Inhalt und zwei
Testumgebungen. Die Runner wurden über die Entwicklungs-Workflows
eingerichtet und verwendeten unterschiedliche Kandidaten-Commits.
Die Abnahmen einer dokumentierten Installation auf dem vorgesehenen
Release-Stand, des Leuchtturm-Exports und des separaten Spielerpakets
bleiben offen; es wurde nichts veröffentlicht.
