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
