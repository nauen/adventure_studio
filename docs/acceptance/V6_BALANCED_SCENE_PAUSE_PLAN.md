# Station 7: Ein laufendes Rätsel während einer Einspielung anhalten

**Phase 2, dieser Autorenablauf ist abgenommen.** Eine eingeblendete Wartungsanweisung soll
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

[Quellprobe in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48122482065/artifacts/16194957729):
Ohne Pause lagen die beiden Signale 1,001 s auseinander. Mit Pause
endete der geschützte Ablauf nach 3,045 s mitten in der Szene; bei
Freigabe nach 4,045 s war der reguläre Ablauf noch unverändert.
Er verbrauchte danach seine verbliebenen 2,062 s. Dies ist kein
Studio- oder Escape-Nachweis.

Der normale Szenenregler sperrt auch Eingaben, bis der Ablauf wieder
freigegeben wurde. So kann ein durch den Spieler ausgelöster Raumwechsel
nicht den Aufruf beenden, der die Freigabe ausführen muss. Explizite
Raumwechsel folgen der gemeinsamen Freigabe. Ein aktueller Zeiger wird
durch die Pausenoption nicht automatisch versteckt.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48123225418/artifacts/16198005876): Im Statuspult für
„Öffnen“ und „Ziehen“ im Bereich „Szenenbedienung“ die Rätselzeit anhalten;
„Schließen“ bleibt unverändert. Der gespeicherte Stand ändert genau diese
zwei Einstellungen. Nach frischem Öffnen bei 430 px exportiert das Studio
das getestete Spiel. Die beiden Spieldateien stimmen bytegenau mit den vom
nativen Test verwendeten Dateien überein.

In der 7,062-s-Szene blieb der laufende Timer stehen. Er lief nach normalem
Ende noch 3,941 s, nach Escape noch 3,888 s, ohne Neustart. Escape verkürzte
die Szene im Test auf 1,031 s. Die Bedienung und der Rückweg waren wieder
frei. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.

Das belegt nicht das pauschale Anhalten von Bewegung oder Sound, frei
verschachtelte Stopps oder die harte Variante.
