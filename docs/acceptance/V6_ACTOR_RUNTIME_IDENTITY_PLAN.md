# Im Spiel die Identität einer Figur enthüllen

**Nächster regulärer Autorenweg, noch nicht als erreicht zählen.**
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
