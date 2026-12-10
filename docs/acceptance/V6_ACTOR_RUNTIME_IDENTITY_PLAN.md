# Im Spiel die Identität einer Figur enthüllen

**Für die nachgewiesenen Abläufe abgenommen; keine vollständige Phase.**
Die Projektbeschriftung einer Figur ist der Startzustand. Für eine
Enttarnung oder Rollenänderung braucht eine Interaktion einen neuen
sichtbaren Namen im laufenden Spiel. Das ist keine neue Schriftfunktion
und kein Ersatz durch ein separates unsichtbares Raumobjekt.

- Im vorhandenen Interaktionsformular neben den Actor-Aktionen eine Figur
  und ihren neuen Namen wählen. Derselbe Actor behält Kostüm, Dialogbindung
  und interne ID. Zeichen wie ein Prozentzeichen sind Autorentext, kein
  ScummC-Formatplatzhalter. Namensgrenzen erst anhand Compiler/Interpreter
  und der tatsächlichen Spieloberfläche nachweisen, nicht aus einer
  Modellkonstante übernehmen.
- Der Compiler übernimmt bereits Startnamen; das belegt noch keine
  Umbenennung. [Stock `SO_ACTOR_NAME`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp)
  schreibt die separate Actor-Namensressource. [Die Spieloberfläche](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp)
  ermittelt bei Actor-Objektreferenzen deren tatsächlichen Namen.
  Das Studio bindet solche Actors an vorhandene Talk-Ziele über
  `actorObject` und blendet dafür den alten Objektplatzhalter aus.
  Die Labels ungebundener Raumobjekte dürfen sich dabei nicht ändern.
- Kleinste vollständige Abnahme: Im normalen Station-7-Editor einen
  Namen nach einer sichtbaren Handlung ändern. Am Desktop speichern,
  bei 430 px wieder öffnen, dasselbe Spielpaket bauen. In unverändertem
  ScummVM am tatsächlich sichtbaren Actor vor/nach der Handlung die
  Beschriftung prüfen, eine zweite Figur unverändert lassen und dieselbe
  Dialogaktion weiter auslösen. Raumwechsel und Sichern/Laden separat
  nachweisen; bei Szenen-Escape den endgültigen Namen bestimmen.
  Beide bisherigen Enden und Kontrollspielstand bleiben erhalten.
- [`waitForAnimation`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp)
  ist **keine** Autorenfunktion „bis die Animation endet“: Klassisches
  ScummVM prüft `_needRedraw` im aktuellen Raum. Animationsmarker nicht
  durch diesen Opcode ersetzen. Das ist eine eigene Interpreternotiz.

## Nachweis im regulären Studio

- [Desktop und 430 px](https://github.com/nauen/adventure_studio/actions/runs/48578392868/artifacts/16419883953): dieselbe regulär angelegte und wieder
  geöffnete Station-7-Datei. Beide Studio-Exporte haben denselben
  SHA-256 `49012be7f247accfb71ddab832a962857cb975a383a5f9c67fb6a5cf3dd00909`.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48580631084/artifacts/16420814654) spielt exakt dieses Paket.
  Der sichtbare Name des Roboters ändert sich nach der Interaktion und
  nach Escape; die Vergleichsfigur bleibt unverändert. „Schließen“
  stellt den alten Namen wieder her; das Laden eines echten Spielstands
  bringt den neuen Namen zurück. Beide Station-7-Enden bestehen und
  der Kontrollspielstand bleibt unverändert.
- Der vorhandene Roboterdialog und sein Aufruf beim Raumstart sind
  gegenüber dem Kontrollpaket bytegleich. Das ist kein zusätzlicher
  visueller Dialogtest. Namenswechsel über Raumgrenzen und zusätzliche
  Zeichensatzfälle bleiben gesonderte Nachweise.
