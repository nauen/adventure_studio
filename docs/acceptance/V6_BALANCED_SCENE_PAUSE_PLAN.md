# Station 7: Ein laufendes Rätsel während einer Einspielung anhalten

**Phase 2, nicht abgenommen.** Eine eingeblendete Wartungsanweisung soll
kein bereits gestartetes Rätselzeitfenster verbrauchen. Die Einspielung
läuft weiter; der Uhrablauf wartet und setzt danach mit der restlichen
Zeit fort, statt neu zu starten. Musik und Spielfiguren-Animation nicht
als pausiert bezeichnen; der Befehl stoppt Skriptausführung und die
native Skript-Wartezeit, nicht die gesamte Engine.

- Am bestehenden Statuspult regulär einstellen, speichern, erneut
  öffnen und exportieren. Der gleiche Timer erreicht mit und ohne
  Einspielung denselben Zustand. Escape und Raumwechsel dürfen keinen
  verbleibenden Stopp erzeugen; keine Warteabhängigkeit auf gerade
  angehaltene Skripte oder Klicks in dieser Szene anbieten.
- Die Quellprobe trennt zwei schon laufende Timer. Kontrollfall:
  regulärer Ablauf zuerst, dann der geschützte Ablauf. Beim weichen
  Einfrieren kommt der geschützte Ablauf trotzdem ans Ziel, der andere
  bleibt bis zur Freigabe und durchläuft danach seine Restwartezeit.
  Zeitpunkte und echte Farben im unveränderten Interpreter messen.
- [ScummC freezeUnfreeze](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L151-L159)
  und [ScummVM-Zähler](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/script.cpp#L859-L910):
  1 überspringt das aktive Skript und geschützte Skripte; 0 nimmt
  eine Stufe zurück. Eingefrorene Wartezeiten werden in
  [decreaseScriptDelay](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/script.cpp#L1418-L1443)
  nicht weiter heruntergezählt. [Start-Flag 1](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/script_v6.cpp#L930-L934)
  macht einen konkreten Skriptaufruf resistent gegen den weichen Stopp.
  Harte und verschachtelte Varianten sind nicht Teil dieser Vorprüfung.
- Keine neue Runtime. Die bereits vorhandene UI für begrenzte Szenen
  und ihre gemeinsame Endbehandlung wiederverwenden. Vor einer
  Integration den tatsächlichen Einfluss auf Stations-Eingaben, andere
  Abläufe und Raum-Ein-/Austritt im stock-Export prüfen.
