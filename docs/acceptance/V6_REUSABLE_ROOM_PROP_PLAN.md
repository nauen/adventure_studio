# Station 7: Eine Requisite aus einem anderen Raum einsetzen

**Im normalen Studio und unverändertem ScummVM nachgewiesen.** Eine Person verwendet die bereits gestaltete
Prüflampe aus dem Kontrollraum im Technikgang. Sie wählt die Requisite und
eine Position als normalen Interaktionsschritt am Statuspult. Nach Speichern
und Wiederöffnen erscheint die Lampe im regulären Export an der Zielposition
und reagiert auf ihre vorhandene Interaktion. Der ursprüngliche Aufstellort
bleibt unverändert. Ohne erneutes Auslösen erscheint die geladene Requisite
nach Verlassen und Betreten des Zielraums nicht erneut.

- Die Bild- und Interaktionsressource wird aus dem Ursprungsraum geladen.
  Kein Inventartransfer, keine neue Objekt-ID, kein automatisches Umräumen
  des Quellraums. Konsequenzen, die das ursprüngliche Objekt ändern, sind
  getrennt zu prüfen, da Objektzustand und Besitzer an der ID hängen.
- Prüfe den Altenort, Zielort, Klick auf die vorhandene Objektaktion und
  Rückkehr. Kontrollfall: zeichnen ohne Ressource zu laden, bei nachweislich
  ausgelöster Aktion. Danach beide vorhandenen Enden am regulären Export.
- Erst vorhandene Bedienung für Interaktionsschritt, Objektwahl und Raster
  wiederverwenden. Vor einer Implementierung die Abbildung der benutzten
  Bildindizes auf die Zielpalette klären; keine per Spiel fest kodierten
  Farben und keine stille Umsortierung vorhandener Raumfarben.
- Der native [Ladebefehl](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/script_v6.cpp#L1871-L1876)
  lädt Bild und Objektcode in den lokalen Objekttisch. [Bereits geladene
  Objekte und die Ressourcenplätze](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/object.cpp#L1928-L2028)
  werden im unveränderten Interpreter verwaltet. [Beim Raumwechsel](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/object.cpp#L761-L775)
  werden ungesperrte Fremdressourcen entfernt. Lokale und Floating-Objekte
  belegen unterschiedliche begrenzte Tabellen; die Werte stammen aus den
  [ScummC-Linkeroptionen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1273-L1287).
  Vor einer Produktintegration den wirklichen Bedarf aus dem Projekt und
  dem Bootstrap bestimmen und das Ergebnis beim Linken prüfen.
- Der Source-Versuch ist eine technische Vorprüfung, kein Studio-Nachweis.

[Vorprüfung in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48110973157/artifacts/16191251558):
Zeichnen ohne Laden bleibt leer. Geladen erscheint das Originalbild an der
Zielposition; Klick startet die mitgelieferte Aktion. Der Ursprungsraum
zeigt dieselbe Ressource an ihrem alten Ort. Beim neuen Betreten fehlt
sie im Technikgang bis zum nächsten expliziten Laden. Das Ausführen der
Aktion nach dem Raumwechsel ist am separaten Farbwechsel erkennbar.

Die integrierte Bedienung soll die normale Objektplatzierung verwenden.
Bildzustand 1 gilt für dieselbe Requisite in beiden Räumen; der Zielraum
bestimmt ihre aktuellen Palettenfarben. Raumgebundene Elternobjekte,
eingebackene Hintergründe, Ausgänge und aufgehängte Skript-/Inventarregeln
sind keine freistehenden Requisiten. Diese Kombinationen sind nicht in
diesem Paket abgenommen. Der vollständige ScummC-v6-Umfang ist damit nicht abgenommen.

## Nachweis im normalen Studio

[Chrome und gespeichertes Projekt](https://github.com/nauen/adventure_studio/actions/runs/48116167382/artifacts/16193051749): Prüflampe am vorhandenen
Statuspult auswählen, positionieren, speichern, bei 430 px wieder öffnen
und ohne Nacharbeit exportieren. Die gespeicherte Datei unterscheidet
sich ausschließlich durch diesen Schritt.

[Unverändertes ScummVM mit genau diesem Export](https://github.com/nauen/adventure_studio/actions/runs/48117161330/artifacts/16193797308):
Die Lampe ist im Technikgang an (112, 80) sichtbar und anklickbar;
„Ansehen“ zeigt ihre Beschreibung. Im Kontrollraum bleibt der Quellort
(208, 72) erhalten. Nach Rückkehr in den Technikgang erscheint sie erst,
wenn der Spieler die Aktion erneut auslöst. Beide bisherigen Endläufe
und der Kontrollspielstand bleiben erhalten.
