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
Die Behandlung als Release bleibt offen; es wurde nichts veröffentlicht.

## Leuchtturm: frisches Setup, bytegleicher Export, Spiel ohne Studio

Zwei isolierte Ubuntu-Runner führten das dokumentierte Setup und den
dokumentierten Start mit leerem Compiler-Cache aus. In Chrome haben beide
denselben Leuchtturm (Projekt-SHA-256
`dce87b23168ada71954bac4bc1acb7741782074bf214e92b0dfccde3be21e993`) geöffnet
und über den sichtbaren nativen Export gebaut. Der
[Vergleich beider Archive](https://github.com/nauen/adventure_studio/actions/runs/47609796580)
bestätigt alle sechs Dateien und das vollständige ZIP bytegleich
(SHA-256 `831ade63c4e38ae1649b1b4e509c514698dfcf188b8b61045de0532c1ab6945e`).
Chrome-Version und verwaltetes ScummC-Profil waren identisch; lediglich
die Diagnoseprogramme und Workflow-Dateien unterschieden sich.

[Das gleiche eingefrorene ZIP](https://github.com/nauen/adventure_studio/actions/runs/47614692661/artifacts/15972657694)
lief auf einem dritten Runner mit unverändertem ScummVM 2.8.0 ohne
Studio oder ScummC. Der Test löste das Schlüssel- und Sicherungsrätsel,
erstellte einen Spielstand, lud Raum, Inventar und Stromzustand in einem
frischen Interpreter und erreichte das Spielende mit und ohne Laden.
Beide Prozesse beendeten erfolgreich; der Eingabe-Hash wurde geprüft.

Dieser Nachweis betrifft die dokumentierte Linux-Einrichtung und den
aktuellen Entwicklungs-Export. Es fehlt weiter ein separates
Spielerpaket ohne Studio-Projekt und Story-JSON, eine reguläre Spielkennung
außerhalb des vorläufigen DOTT-Profils und die Abnahme des vorgesehenen
Release-Standes. Keine Veröffentlichung und kein Abschluss von 5-BUILD
oder 5-RELEASE.

### Von bearbeitbaren Projektdateien getrennt

[Ein weiterer Stock-ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47619551877/artifacts/15975101743)
benutzte denselben eingefrorenen Leuchtturm-Export. Im Spielerordner
lagen ausschließlich die beiden unveränderten Dateien `tentacle.000`
und `tentacle.001`; die Prüfdaten lagen getrennt außerhalb des
ScummVM-Pfads. Der Ablauf löste die Rätsel, speicherte, lud in einem
neuen Prozess und erreichte in beiden Läufen das Spielende. Ein
Spieler-ZIP muss folglich für dieses Profil keine bearbeitbaren
Projektdateien oder internen Zielbeschreibungen enthalten.
### Professor: Sprache gehört ins Spielerpaket

Ein [separater Lauf mit unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47645809717/artifacts/15985819706)
packte die drei Binärdateien des [früheren regulären Studio-Exports](https://github.com/nauen/adventure_studio/actions/runs/47278414053/artifacts/15814967904)
mit dem vorbereiteten Paket-Writer zweimal ein. Beide Archive waren
bytegleich (SHA-256 `397c210a0d2e52c7f5e2493a2448fa63f4edc5adf37059b07afa9c5e3be6c6a4`).
Neben der Anleitung enthielten sie nur `tentacle.000`, `tentacle.001`
und die bitgenau erhaltene `tentacle.sou`. ScummVM sah ausschließlich
diese drei Spieldateien: Stimme und Untertitel waren vorhanden, der Mund
öffnete sichtbar mehrmals, und Escape beendete die Sprache. Beide
bisherigen Spielenden liefen mit Status 0.

Das prüft den Paket-Writer mit einem bereits im Studio erzeugten Export,
nicht den neuen Download im normalen Editor. Dessen Abnahme, die
eigenständige Spielkennung und die vereinbarte Distribution bleiben offen.
Kein Release.
