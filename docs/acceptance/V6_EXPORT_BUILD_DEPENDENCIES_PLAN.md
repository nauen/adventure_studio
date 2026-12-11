# Eingabedateien des Spielpakets nachvollziehen

**Browser-Abnahme ausstehend.** Im normalen Export kann ein Autor
einen lesbaren Abhängigkeitsbericht mitgeben. Er zeigt je Raum und
Spielstart, welche Skripte und Ressourcen der tatsächliche Compiler
eingelesen hat. Der Bericht kann helfen, zwei Builds zu vergleichen
oder festzustellen, wo ein Bild oder Skript verwendet wird.

Der gepinnte [scc -d-Pfad](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L2120-L2151)
erzeugt diese Liste für dieselben enthaltenen Quellen und Ressourcenpfade
wie der normale Export. Studio ordnet die Eingaben Raum bzw. Spielstart
zu und schreibt die Liste ohne temporäre Rechnerpfade. Die binären
Spieldateien und übrigen ZIP-Einträge bleiben unverändert. Ohne Auswahl
wird keine zusätzliche Compileranfrage ausgeführt und kein Bericht
angelegt. Das ist keine neue Compilerkonsole, keine Freigabe beliebiger
Eingabepfade und kein Nachweis aller scc-Optionen.

**Abnahme.** Das vorhandene Station-7-Projekt in Chrome bei 1440 und
430 Pixeln öffnen und die Option im normalen Export auswählen. Beide
ZIPs sind bytegleich. Die Liste enthält je Raum das tatsächlich
eingelesene Hintergrundbild und beim Spielstart unter anderem den
gemeinsamen Quelltext. Jedes Mitglied des normalen Archivs ist
bytegleich; hinzu kommt allein der Bericht. Gleichheit der nativen
Dateien erlaubt, die vorhandene unveränderte ScummVM-Evidenz ohne
erneutes Spielen zu verwenden.
