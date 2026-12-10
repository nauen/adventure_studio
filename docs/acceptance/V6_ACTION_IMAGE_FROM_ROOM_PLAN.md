# Ein vorhandenes Raumbild als Spielaktions-Symbol verwenden

Ein Rätsel kann denselben Menüplatz und dieselbe Taste je nach Raum mit
einem anderen sichtbaren Symbol versehen, etwa mit den gerade gefundenen
Zeichen einer Maschine. Das Studio kann Spielaktionen bislang mit einem
vorab zugewiesenen Inventarbild exportieren. Das ist nicht der gleiche
Autorenablauf wie ein vorhandenes Bild aus dem aktuellen Raum im Spiel
auf die sichtbare Aktion zu übernehmen.

- Im normalen Editor bei Spielaktionen eine vorhandene Aktion und
  ein sichtbares Raumobjekt wählen. Tastenkürzel und Verfügbarkeit
  der Zielaktion bleiben unverändert. Eine ausdrückliche Rückkehr zum
  Projekttext gehört zum selben Arbeitsablauf.
- [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2192-L2204)
  ruft bei `SO_VERB_IMAGE` `setVerbObject` mit der **physischen**
  aktuellen Raumressource auf; eine über ein gemeinsames Ziel erreichte
  Szene bleibt damit korrekt. Es wird das erste Ressourcenbild des
  Raumobjekts verwendet, nicht die laufende Bildschirmzeichnung.
- Die Symbolfläche muss in die tatsächliche Leiste passen. Vorhandenes
  Raumobjekt mit gültigem Bild, native Streifenposition und Klickrahmen
  prüfen. Kein pauschales 24×8-Importlimit für das bereits verwendete
  Raumobjekt übernehmen. Der Interpreter akzeptiert hierfür keine nur
  als schwebende Fremdressource in den Raum geladenen Objekte.
- In Station 7 ein erkennbares Symbol aus dem Raum auf eine vorhandene
  eigene Aktion übernehmen. Vor und nach Bildwechsel dieselbe Aktion
  per Maus und Taste auslösen. Nach Wiederherstellung wieder den Text
  zeigen. Der Mauszeiger selbst, zwei andere Aktionen und beide
  Referenz-Endläufe bleiben unverändert. Speichern, bei 430 px öffnen,
  exakt denselben Export nativ abspielen.

## Nachweis im regulären Studio

Station 7 schaltet eine vorhandene Spielaktion auf das Bild eines
Raumobjekts und danach zurück zum Projekttext an seiner ursprünglichen
Position. Mausklick und Tastenkürzel funktionieren vor und nach dem
Zurückschalten. Die Bildschirmmessung beobachtet Bild und Text direkt
in unverändertem ScummVM; im verlinkten Spiel ist die native Operation
`9E7C` vorhanden.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48463774515/artifacts/16363516563) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die beiden bisherigen Enden samt unverändertem
Kontrollspielstand. Der geprüfte Weg nutzt ein statisches Bild desselben
Raums, keine andere Raumressource.
