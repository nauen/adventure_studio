# Das Spielpaket aus seinen tatsächlichen Linker-Eingaben reproduzieren

**2-V6, in Arbeit.** Der normale Export kann zusätzlich ein kleines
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

## Abnahme

Station 7 ohne und mit der Option exportieren. Desktop und 430 px erzeugen
bytegleiche ZIPs; alle Einträge des bisherigen spielbaren ZIPs bleiben
bytegleich. In einem leeren Verzeichnis allein aus dem Zusatzpaket mit
demselben ScummC-Linker erneut verlinken, .000/.001 vergleichen und das
neu verlinkte Paket im unveränderten ScummVM durch beide bisherigen Enden
spielen. Der Kontrollspielstand bleibt erhalten. Ausgabe einer Sprachdatei
ist im Datenformat vorgesehen; der konkrete Spielnachweis gilt für die
mitgegebene Variante.
