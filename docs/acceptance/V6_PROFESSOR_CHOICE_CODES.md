# Professor: Archivwerte anhand der Platznummer auswählen

Im normalen Editor ordnet die Aktion **Wert anhand einer Auswahl setzen**
einem Spielwert eine geordnete Liste von Zahlen zu. Die Platznummern beginnen
bei 1. Mit leerem Ersatzwert bleibt der bisherige Zielwert bei ungültigen
Plätzen erhalten; mit einem ausdrücklich gewählten Ersatzwert übernimmt
die Aktion diesen Wert. 100 Werte entsprechen der belegten nativen
Stack-Listenobergrenze, nicht einer kleineren Produktquote.

## Nachweis

- Im Professor-Spiel beide Formen als getrennte Aktionen anlegen, speichern
  und am Desktop sowie am Handy erneut öffnen. Archiv und relevante
  Spielressourcen sind in beiden Exporten bytegleich.
- Unverändertes ScummVM bestätigt die Codes 41, 7 und 83, die Grenzen
  0 und 4 mit und ohne Ersatz, den gespeicherten Ersatzwert nach dem Laden
  und die ursprünglichen Enden.
- Die Auswahl und Veröffentlichung bestehender Interaktionsvarianten bleiben
  unverändert. Die bestehende Variantenabnahme wurde mit demselben Studio-Code wiederholt.

[Autoren- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/47960976000/artifacts/16124500878) · [Separate Opcode-Kontrolle](https://github.com/nauen/adventure_studio/actions/runs/47942732132/artifacts/16113159237)
· [Bestehende Variantenabnahme](https://github.com/nauen/adventure_studio/actions/runs/47961419981/job/147124492931)
· [Eigenständige native Leerlistenprüfung](https://github.com/nauen/adventure_studio/actions/runs/47961718024/artifacts/16124520958)

Der Befund zählt als zwei Teilnachweise, nicht als eine neue
Pflichtabnahme. Die nachfolgende Vergleichsbedingung **ist einer von**
sowie native Escape-, Leerlisten- und dynamische Listenplatzproben sind nicht enthalten.
