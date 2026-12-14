# Spielpaket ohne Projekt prüfen und einen Befund teilen

Im vorhandenen Export-Inspektor ein Spielpaket aus dem Studio oder als
fertiges SCUMM-v6-ZIP wählen, „Spielpaket prüfen“ klicken und den
„Prüfbericht herunterladen (JSON)“. Das Studio-Projekt ist dafür
nicht erforderlich. Die Prüfung verändert das Spielpaket nicht.

Der Bericht enthält die SHA-256-Prüfsummen des ZIPs und der enthaltenen
.000/.001-Dateien, die Raum-IDs sowie die gefundenen Ressourcen mit
Typ, absoluter Byteposition in .001 und Größe. Nummern aus dem
Ressourcenindex und reine strukturelle Positionen sind getrennt.
Das Raumfilter ändert den Bericht nicht. Bei einem Paketwechsel
oder einer fehlgeschlagenen Prüfung wird der alte Download entfernt.

Der Bericht enthält weder lokale Pfade noch Projekt- oder Spieldaten.
Er belegt die erkannten Paketstrukturen, nicht die Spielbarkeit oder
dass alle Ressourcenvarianten unterstützt werden.

## Unabhängige Kontrolle am vorhandenen Export

Das [unveränderte Station-7-ZIP aus #972](https://github.com/nauen/adventure_studio/actions/runs/49238223716/artifacts/16728522216)
enthält fünf vollständige, unverändert entnehmbare Raumblöcke und
144 eindeutig identifizierte Ressourcen. Die Raumblöcke wurden
byteweise mit den Positionen in der tatsächlichen .001 verglichen.
Darunter sind Grafik, Dialogschriften, Kostüme, Sound und native
Skripte. Das belegt den vorhandenen Parser, nicht den neuen Bericht.
Der separate Spieltest dieses Exports hat beide Enden bestätigt.

## Nachweis im normalen Studio

[Station 7 am Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/49247133047/artifacts/16731857285):
Chrome speichert und öffnet das Projekt bei 1440 und 430 Pixeln,
exportiert bytegleich und erzeugt nach dem erneuten ZIP-Upload
denselben Bericht. Fünf Raumblöcke und 141 Ressourcen wurden anhand
der originalen .001-Datei auf Typ, Position und Länge geprüft.
Das absichtlich fehlende .000 führt zur konkreten Fehlermeldung
und entfernt den bisherigen Download.

Der Export ist bytegleich mit dem
[separat erfolgreich in unverändertem ScummVM gespielten Paket](https://github.com/nauen/adventure_studio/actions/runs/48940468876/artifacts/16603100859).
Beide Spielenden und der Kontrollspielstand sind für genau diese
Spieldateien nachgewiesen. Das ist der Spielnachweis, nicht das
Ergebnis des Strukturberichts.
