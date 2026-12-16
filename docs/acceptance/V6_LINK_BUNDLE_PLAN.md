# Das Spielpaket aus seinen tatsächlichen Linker-Eingaben reproduzieren

**2-V6, Teilnachweis für den klassischen Linkschritt.** Der normale Export kann zusätzlich ein kleines
Linkerpaket mitgeben. Es enthält genau die verlinkten Raum-/Startobjekte,
ihre Reihenfolge, die tatsächlichen Linkeroptionen und Prüfsummen für
Eingaben, Linkerdatei und veröffentlichte Spieldateien. Der Linker und
ausführbare Skripte werden nicht mitgeliefert. Das Spiel-ZIP bleibt ohne
diese Option wie bisher.

Der gepinnte [ScummC-Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1387-L1526)
lädt die kompilierten Objekte in der angegebenen Reihenfolge und schreibt
Spielindex, Raumdaten und bei Bedarf Sprache. Nachträgliche Studio-
Aufbereitung der Raumobjekte gehört zu den tatsächlichen Linker-Eingaben.
Das Paket reproduziert nur den finalen Linkschritt, nicht den Compilerlauf
aus ursprünglichen Studio-Projektdaten. Der vorhandene Abhängigkeitsbericht
bleibt ein separater, lesbarer Überblick.

## Nachweis im normalen Studio

[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/49180878031/artifacts/16704057834)
exportierte Station 7 am Desktop und bei 430 px bytegleich
(SHA-256 `0eaec8cf3991aa3aed286a46c1f88bdff15a6630b2988788929e06b8ae538bdf`).
Abgesehen vom Linker-Zusatzpaket bleiben alle Einträge des bisherigen
spielbaren ZIPs bytegleich. In einem leeren Verzeichnis wurde das Spiel
allein aus den fünf archivierten Objekten mit denselben Linkeroptionen
erneut verlinkt. Index und Raumdaten sind bytegleich zum Studio-Export;
unverändertes ScummVM spielte das erneut verlinkte Paket bis zu beiden
bisherigen Enden, der Kontrollspielstand blieb erhalten. Dieser Lauf verwendet keine klassische SOU-Sprachdatei.

[Nach der Korrektur für deutsche Sonderzeichen](https://github.com/nauen/adventure_studio/actions/runs/49183775664/artifacts/16704593597) blieb das vollständige Paket aus Desktop- und Handy-Export bytegleich zum zuvor nachgebauten und gespielten ZIP.

## Sprachdatei beim Nachbauen erhalten

Der Leuchtturm wurde mit klassischen deutschen und englischen Stimmen
am Desktop und bei 430 px bytegleich exportiert. Index, Raumdaten und die
SOU-Sprachdatei wurden allein aus den Linker-Eingaben reproduziert; alle
drei Dateien sind zum Browser-Export bytegleich. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49190980579/artifacts/16707939230)
spielte die neue Verlinkung mit beiden Sprachen ab und stellte nach dem
Laden den deutschen Untertitel, Objektnamen und die deutsche Stimme wieder
her. Für diese klassische Sprachwiedergabe wurden Untertitel im Test
explizit eingeschaltet; das Spielpaket musste nicht geändert werden.
