# Sichtbare Figurenänderung vor dem nächsten Schritt

**Arbeitszweig, noch nicht abgenommen.** Nach einer unmittelbar
gesetzten Figurposition kann der nächste Schritt sonst noch das alte
Bild lesen, etwa beim Entnehmen eines Mauszeigers aus dem Spielbild.
Im normalen Interaktions- oder Raumablauf steht zwischen Änderung und
Bildabfrage „Auf sichtbare Änderung der Figur warten“.

Der native ScummC-Befehl `waitForAnimation` prüft in klassischem
ScummVM den Zeichenstatus, nicht das Ende der Kostümanimation. Der
vorhandene Bewegungswartepunkt und der Animationsmarker bleiben
getrennt. Eine Figur in einem anderen Raum oder ohne Kostüm hat hier
kein zu zeichnendes Bild. Beim Abbrechen oder Überspringen wird kein
Wartepunkt nachgeholt.

## Abnahme vor Integration

- Station 7: Im Studio eine Figur an einen festen neuen Platz setzen.
  Dieselbe Bildschirmfarbe einmal ohne und einmal mit dem Wartepunkt
  unmittelbar danach als Wert erfassen. Der authentische Pixel am
  Zielpunkt muss zur neuen Figur statt zum alten Hintergrund gehören.
  Projekt speichern, in Chrome Desktop und 430 px wieder öffnen,
  bytegleiche normale Exporte im unveränderten ScummVM spielen.
- Zusätzlich kostümlose und raumfremde Figuren sowie einen bereits
  laufenden Animationszyklus prüfen. Ein dauerhaft angefordertes
  Neuzeichnen darf keinen unauflösbaren Wartepunkt erzeugen. Falls
  erforderlich zuerst einen verlässlichen Beendigungsweg vorsehen;
  ein kurzer fester Delay belegt den nativen Befehl nicht.
- Beide bisherigen Spielenden und den Kontrollspielstand bewahren.

## Einmaligen Positionswechsel im Studio und im Spiel geprüft

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49332227638/artifacts/16781530934):
Der über das normale Formular bearbeitete Station-7-Ablauf erzeugt am
Desktop und bei 430 px das bytegleiche Spiel-ZIP
`ad9c9bd53f5abcfe9da50cd5a29e7543a85353032147b8fba0207a51e6cfe3e7`.
Am selben Punkt (288, 117) liest die direkte Folgeaktion noch den
Hintergrund, mit Wartepunkt hingegen das aktualisierte Figurenbild.
Beide bestehenden Spielenden und der Kontrollspielstand bleiben erhalten.
Der native Wartepunkt bei dauerhaftem Neuzeichnen ist noch nicht geprüft;
dieser Nachweis gilt nur für die einzelne Positionsänderung.

## Animationsschleife: ursprünglichen Wartebefehl nicht freigeben

[Der Gegenversuch](https://github.com/nauen/adventure_studio/actions/runs/49338885228/artifacts/16782837396)
zeigt drei wechselnde Farben im Bild, aber die Folgeaktion wird nicht
ausgeführt. `waitForAnimation` verlangt ein nicht neu zu zeichnendes
Figurenbild; bei einer fortlaufenden Animation kann dieser Zustand
ausbleiben.

Der Studio-Wartepunkt gibt deshalb genau eine Runde an den klassischen
Spielinterpreter ab. Dieser zeichnet die Szene zwischen zwei
Skriptrunden. Die Folgeaktion sieht die nächste sichtbare Änderung,
auch wenn die Animation weiterläuft. Das ist keine Implementierung der
rohen ScummC-Variante „auf ein ruhendes Bild warten“. Der ursprüngliche
einmalige Positionswechsel und die Animationsschleife sind mit dieser
Änderung erneut zu prüfen.

[Erneut abgenommen für den Studio-Wartepunkt](https://github.com/nauen/adventure_studio/actions/runs/49345194723/artifacts/16786053960):
Desktop und Handy exportieren bytegleich
`dd5e9494daeec048e6e28fe17f6360286461da1b8a646894425546afdb92eda4`.
Im unveränderten ScummVM liest die Folgeaktion nach der Positionsänderung
die Figurenfarbe anstelle der Hintergrundfarbe. Bei der laufenden
Animationsschleife zeigt sie die Meldung, während die Figur sichtbar
weiter animiert. Beide bestehenden Spielenden und der Kontrollspielstand
bleiben erhalten. Das belegt die Bildaktualisierung im Studio, nicht
die direkte Nutzung der rohen ScummC-Variante.
